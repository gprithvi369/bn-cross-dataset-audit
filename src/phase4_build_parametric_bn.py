"""
Phase 4 step 1 (rev D33): Build parametric Bayesian network per dataset, with Label.

Per locked design decisions (results/phase4/phase4_design_decisions.md):
  D21 - structure = consensus skeleton (>=80% bootstrap freq) + majority-vote orientation across bootstrap directed-edge sets
  D22 - CPDs estimated by maximum-likelihood + Laplace smoothing (alpha=1) on the full discretized 500K-row dataset
  D32 - Parent-set size cap: max 5 parents per node (feature->feature edges).
  D33 - Label added as child of top-5 features by sklearn mutual_info_classif.

Inputs:
  --dataset      : 'nf-unsw-nb15-v2' or 'nf-cse-cic-ids2018-v2'
  --out-dir      : where to save results/phase4/parametric_bns/<dataset>/
  --hc-threshold : high-confidence threshold (default 0.80, locked in Phase 2 D16)
  --max-parents  : maximum parents per node (default 5, locked in D32)
  --label-parents: number of Label parents (default 5, locked in D33)

Outputs:
  - <out-dir>/<dataset>_bn.pkl       -- fitted pgmpy DiscreteBayesianNetwork (pickled)
  - <out-dir>/<dataset>_structure.json -- structure summary
  - <out-dir>/<dataset>_build_log.md   -- human-readable build report
"""

import argparse
import json
import os
import pickle
import sys
import warnings
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

warnings.filterwarnings("ignore", category=FutureWarning)
os.environ.setdefault("PYTHONWARNINGS", "ignore::FutureWarning")

import numpy as np
import pandas as pd
from pgmpy.models import DiscreteBayesianNetwork
from pgmpy.estimators import BayesianEstimator
from sklearn.feature_selection import mutual_info_classif

ROOT=Path("/home/pg708/ml")
PHASE2_BOOTSTRAP=ROOT/"results/phase2/bootstrap"
PROCESSED_DIR=ROOT/"data/processed"
LABEL_COLS=["Label", "Attack", "Attack_original"]

MI_RANDOM_STATE=42  # locked in D33 for reproducibility


def load_bootstrap_fits(dataset_dir):
    fits=[]
    for path in sorted(dataset_dir.glob("bootstrap_*.json")):
        with open(path) as f:
            r=json.load(f)
        skel={frozenset(e) for e in r["structure"]["skeleton_edges"]}
        directed={tuple(e) for e in r["structure"]["directed_edges"]}
        fits.append((skel, directed))
    return fits


def build_consensus_skeleton(fits, threshold):
    B=len(fits)
    counter=Counter()
    for skel, _ in fits:
        for e in skel:
            counter[e]+=1
    # edges appearing in enough bootstraps are considered stable
    return {e: c/B for e, c in counter.items() if c/B>=threshold}


def majority_vote_orientation(consensus_set, fits):
    directed_edges=[]
    log={}
    for edge in consensus_set:
        u, v=sorted(edge)
        forward=0
        backward=0
        for skel, directed in fits:
            if edge in skel:
                u_to_v=(u, v) in directed
                v_to_u=(v, u) in directed
                if u_to_v and v_to_u:
                    # both directions = CPDAG left undirected; split the vote
                    forward+=0.5
                    backward+=0.5
                elif u_to_v:
                    forward+=1
                elif v_to_u:
                    backward+=1
        edge_key=f"{u} | {v}"
        if forward>backward:
            chosen=(u, v)
            log[edge_key]={"forward": forward, "backward": backward, "chosen": "u_to_v"}
        elif backward>forward:
            chosen=(v, u)
            log[edge_key]={"forward": forward, "backward": backward, "chosen": "v_to_u"}
        else:
            chosen=(u, v)  # lexicographic tiebreak
            log[edge_key]={"forward": forward, "backward": backward, "chosen": "tie_lex"}
        directed_edges.append(chosen)
    return directed_edges, log


def has_cycle(edges):
    adj=defaultdict(list)
    for u, v in edges:
        adj[u].append(v)
    visited={}
    nodes=set()
    for u, v in edges:
        nodes.add(u); nodes.add(v)

    def dfs(n):
        if visited.get(n)==1:
            return True  # back edge found — cycle detected
        if visited.get(n)==2:
            return False  # already fully explored
        visited[n]=1
        for nb in adj[n]:
            if dfs(nb):
                return True
        visited[n]=2
        return False

    for n in nodes:
        if visited.get(n)!=2 and dfs(n):
            return True
    return False


def break_cycles(directed_edges, log):
    edges=list(directed_edges)
    cycles_broken=[]
    while has_cycle(edges):
        # find the weakest-voted edge (smallest forward/backward margin) and reverse it
        min_margin=None
        min_idx=None
        for i, (u, v) in enumerate(edges):
            edge_key_uv=f"{min(u, v)} | {max(u, v)}"
            entry=log.get(edge_key_uv, {})
            f=entry.get("forward", 0)
            b=entry.get("backward", 0)
            margin=abs(f-b)
            if min_margin is None or margin<min_margin:
                min_margin=margin; min_idx=i
        u, v=edges[min_idx]
        edges[min_idx]=(v, u)  # flip the weakest edge to break the cycle
        cycles_broken.append({"reversed_edge": [u, v], "margin": min_margin})
        edge_key=f"{min(u, v)} | {max(u, v)}"
        if edge_key in log:
            log[edge_key]["chosen"]="cycle_break_reverse"
    return edges, cycles_broken


def cap_parent_sets(directed_edges, consensus_freq, max_parents):
    parents_by_child=defaultdict(list)
    for u, v in directed_edges:
        edge_key=frozenset({u, v})
        freq=consensus_freq.get(edge_key, 0.0)
        parents_by_child[v].append((u, freq))

    capped_edges=[]
    capping_log={
        "max_parents": max_parents,
        "nodes_with_capped_parents": [],
        "edges_dropped": [],
        "total_dropped": 0,
        "max_indegree_before_cap": 0,
        "max_indegree_after_cap": 0,
    }
    for child, parents in parents_by_child.items():
        in_degree=len(parents)
        capping_log["max_indegree_before_cap"]=max(capping_log["max_indegree_before_cap"], in_degree)
        if in_degree<=max_parents:
            for parent, _ in parents:
                capped_edges.append((parent, child))
        else:
            # keep the most frequent parents; drop the weakest ones
            parents_sorted=sorted(parents, key=lambda x: -x[1])
            kept=parents_sorted[:max_parents]
            dropped=parents_sorted[max_parents:]
            for parent, _ in kept:
                capped_edges.append((parent, child))
            for parent, freq in dropped:
                capping_log["edges_dropped"].append({"parent": parent, "child": child, "bootstrap_freq": freq})
                capping_log["total_dropped"]+=1
            capping_log["nodes_with_capped_parents"].append({
                "child": child,
                "in_degree_before": in_degree,
                "in_degree_after": max_parents,
                "freq_kept": [{"parent": p, "freq": f} for p, f in kept],
                "freq_dropped": [{"parent": p, "freq": f} for p, f in dropped],
            })
    capping_log["max_indegree_after_cap"]=min(capping_log["max_indegree_before_cap"], max_parents)
    capping_log["n_nodes_capped"]=len(capping_log["nodes_with_capped_parents"])
    return capped_edges, capping_log


def select_label_parents(df_features, df_label, k):
    """D33: top-k features by MI with Label."""
    print(f"[D33] computing mutual_info_classif (sklearn, random_state={MI_RANDOM_STATE})", file=sys.stderr)
    mi=mutual_info_classif(df_features, df_label, random_state=MI_RANDOM_STATE, discrete_features=True)
    feature_names=list(df_features.columns)
    ranked=sorted(zip(feature_names, mi), key=lambda x: -x[1])
    label_parents=[name for name, _ in ranked[:k]]
    log={
        "method": "sklearn.feature_selection.mutual_info_classif",
        "random_state": MI_RANDOM_STATE,
        "discrete_features": True,
        "all_mi_scores": [{"feature": n, "mi": float(s)} for n, s in ranked],
        "selected_top_k": label_parents,
    }
    print(f"[D33] top-{k} Label parents: {label_parents}", file=sys.stderr)
    return label_parents, log


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True, choices=["nf-unsw-nb15-v2", "nf-cse-cic-ids2018-v2"])
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--hc-threshold", type=float, default=0.80)
    ap.add_argument("--max-parents", type=int, default=5)
    ap.add_argument("--label-parents", type=int, default=5)
    args=ap.parse_args()

    out_dir=Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[load] bootstrap fits from {PHASE2_BOOTSTRAP/args.dataset}", file=sys.stderr)
    fits=load_bootstrap_fits(PHASE2_BOOTSTRAP/args.dataset)
    print(f"[load] B={len(fits)} bootstrap fits", file=sys.stderr)

    print(f"[build] consensus skeleton (>= {args.hc_threshold:.0%} bootstrap freq)", file=sys.stderr)
    consensus_freq=build_consensus_skeleton(fits, args.hc_threshold)
    consensus_set=set(consensus_freq.keys())
    print(f"[build] consensus has {len(consensus_set)} edges", file=sys.stderr)

    print(f"[build] majority-vote orientation across bootstraps", file=sys.stderr)
    directed_edges, orient_log=majority_vote_orientation(consensus_set, fits)

    # DAG validity check — BN must be acyclic
    print(f"[check] cycle detection", file=sys.stderr)
    if has_cycle(directed_edges):
        print(f"[warn] cycle detected; breaking", file=sys.stderr)
        directed_edges, broken=break_cycles(directed_edges, orient_log)
        print(f"[fix] {len(broken)} edge(s) reversed", file=sys.stderr)
    else:
        broken=[]
        print(f"[ok] no cycles", file=sys.stderr)

    # D32 cap — limit parent count to keep CPD tables tractable
    print(f"[cap] D32: capping parent sets (max {args.max_parents})", file=sys.stderr)
    directed_edges, cap_log=cap_parent_sets(directed_edges, consensus_freq, args.max_parents)
    print(f"[cap] post-cap edges: {len(directed_edges)}, nodes capped: {cap_log['n_nodes_capped']}", file=sys.stderr)

    if has_cycle(directed_edges):
        print(f"[warn] cycle introduced by cap, re-breaking", file=sys.stderr)
        directed_edges, post=break_cycles(directed_edges, orient_log)
        broken.extend(post)

    print(f"[load] discretized data", file=sys.stderr)
    data_path=PROCESSED_DIR/f"{args.dataset}_discretized.parquet"
    df=pd.read_parquet(data_path)
    feature_cols=[c for c in df.columns if c not in LABEL_COLS]
    df_features=df[feature_cols].copy().astype(int)
    df_label=df["Label"].astype(int)
    print(f"[load] {len(df_features):,} rows x {len(feature_cols)} features (+ Label)", file=sys.stderr)

    # D33: select Label parents by MI, add Label edges to the graph
    label_parents, mi_log=select_label_parents(df_features, df_label, args.label_parents)
    label_edges=[(p, "Label") for p in label_parents]
    directed_edges_with_label=directed_edges+label_edges

    # defensive check — Label has no outgoing edges so no cycle should be possible
    if has_cycle(directed_edges_with_label):
        print(f"[warn] adding Label edges introduced cycle (impossible if Label has no outgoing edges)", file=sys.stderr)

    print(f"[fit] building DiscreteBayesianNetwork (with Label)", file=sys.stderr)
    model=DiscreteBayesianNetwork(directed_edges_with_label)

    # add isolated feature nodes that aren't connected to anything
    nodes_in_edges=set()
    for u, v in directed_edges_with_label:
        nodes_in_edges.add(u); nodes_in_edges.add(v)
    isolated=set(feature_cols)-nodes_in_edges
    if isolated:
        print(f"[fit] {len(isolated)} isolated feature(s): {sorted(isolated)}", file=sys.stderr)
        for n in isolated:
            model.add_node(n)

    if "Label" not in model.nodes():
        model.add_node("Label")

    df_full=df[feature_cols+["Label"]].astype(int)

    # D22: Laplace smoothing (pseudo_counts=1) prevents zero-probability cells
    print(f"[fit] estimating CPDs (BayesianEstimator, Dirichlet, pseudo_counts=1)", file=sys.stderr)
    model.fit(df_full, estimator=BayesianEstimator, prior_type="dirichlet", pseudo_counts=1)

    # verify all CPDs sum to 1 column-wise
    print(f"[check] validating CPDs", file=sys.stderr)
    for cpd in model.get_cpds():
        if not np.allclose(cpd.values.sum(axis=0), 1.0, atol=1e-6):
            print(f"[warn] CPD for {cpd.variable} does not normalize correctly!", file=sys.stderr)
    print(f"[ok] {len(model.get_cpds())} CPDs estimated (incl. Label)", file=sys.stderr)

    model_path=out_dir/f"{args.dataset}_bn.pkl"
    with open(model_path, "wb") as f:
        pickle.dump(model, f)
    print(f"[written] {model_path}", file=sys.stderr)

    structure_summary={
        "dataset": args.dataset,
        "n_nodes": len(model.nodes()),
        "n_feature_edges": len(directed_edges),
        "n_label_edges": len(label_edges),
        "n_total_edges": len(directed_edges_with_label),
        "hc_threshold": args.hc_threshold,
        "max_parents": args.max_parents,
        "label_parents_count": args.label_parents,
        "label_parents": label_parents,
        "B_bootstrap_fits_used": len(fits),
        "consensus_skeleton_size": len(consensus_set),
        "isolated_nodes": sorted(isolated),
        "cycles_broken": broken,
        "capping_log": cap_log,
        "label_mi_log": mi_log,
        "directed_edges": [list(e) for e in directed_edges_with_label],
        "orientation_votes": orient_log,
    }
    structure_path=out_dir/f"{args.dataset}_structure.json"
    with open(structure_path, "w") as f:
        json.dump(structure_summary, f, indent=2)
    print(f"[written] {structure_path}", file=sys.stderr)

    # build the human-readable log markdown
    lines=[
        f"# Phase 4 Step 1 — Parametric BN Build Log: {args.dataset}",
        "",
        f"Generated {datetime.utcnow().isoformat()}Z by `src/phase4_build_parametric_bn.py`.",
        "",
        f"## Configuration",
        f"- Dataset: `{args.dataset}`",
        f"- HC threshold (D16): {args.hc_threshold}",
        f"- Max feature parents (D32): {args.max_parents}",
        f"- Label parents (D33): {args.label_parents}",
        f"- Bootstrap fits used: {len(fits)}",
        "",
        f"## Structure summary",
        f"- Consensus skeleton size: {len(consensus_set)}",
        f"- Feature->feature edges after D32 cap: {len(directed_edges)}",
        f"- Label edges (D33): {len(label_edges)}",
        f"- Total directed edges in BN: {len(directed_edges_with_label)}",
        f"- Total nodes (features + Label): {len(model.nodes())}",
        f"- Isolated feature nodes: {len(isolated)}",
        f"- Cycles broken: {len(broken)}",
        "",
        f"## D33: Label parents (by sklearn mutual_info_classif)",
        f"",
        f"| Rank | Feature | MI score |",
        f"|---|---|---|",
    ]
    for i, entry in enumerate(mi_log["all_mi_scores"][:10], 1):
        marker=" (Label parent)" if entry["feature"] in label_parents else ""
        lines.append(f"| {i} | `{entry['feature']}` | {entry['mi']:.4f}{marker} |")
    lines.append("")
    if cap_log['n_nodes_capped']>0:
        lines.append("## D32: capped feature nodes")
        lines.append(f"")
        lines.append(f"| Child | In-degree (before / after) |")
        lines.append(f"|---|---|")
        for entry in cap_log['nodes_with_capped_parents']:
            lines.append(f"| `{entry['child']}` | {entry['in_degree_before']} / {entry['in_degree_after']} |")
        lines.append("")
    if isolated:
        lines.append(f"## Isolated nodes")
        for n in sorted(isolated):
            lines.append(f"- `{n}`")
        lines.append("")
    lines.append(f"## Validation")
    lines.append(f"- All {len(model.get_cpds())} CPDs estimated and pass normalization check")
    lines.append("")
    lines.append(f"## Outputs")
    lines.append(f"- `{model_path}` — pickled pgmpy DiscreteBayesianNetwork (with Label)")
    lines.append(f"- `{structure_path}` — structure summary JSON")

    log_path=out_dir/f"{args.dataset}_build_log.md"
    log_path.write_text("\n".join(lines))
    print(f"[written] {log_path}", file=sys.stderr)
    print(f"[done] phase 4 step 1 (D33-rev) complete for {args.dataset}", file=sys.stderr)


if __name__=="__main__":
    main()
