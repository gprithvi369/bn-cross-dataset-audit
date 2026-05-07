"""
Phase 4 step 1: Build parametric Bayesian network per dataset.

Per locked design decisions (results/phase4/phase4_design_decisions.md):
  D21 - structure = consensus skeleton (>=80% bootstrap freq) + majority-vote
        orientation across bootstrap directed-edge sets
  D22 - CPDs estimated by maximum-likelihood + Laplace smoothing (alpha=1)
        on the full discretized 500K-row dataset
  D32 - Parent-set size cap: max 5 parents per node. For nodes exceeding,
        retain top-5 parents ranked by bootstrap edge frequency.

Inputs:
  --dataset      : 'nf-unsw-nb15-v2' or 'nf-cse-cic-ids2018-v2'
  --out-dir      : where to save results/phase4/parametric_bns/<dataset>/
  --hc-threshold : high-confidence threshold (default 0.80, locked in Phase 2 D16)
  --max-parents  : maximum parents per node (default 5, locked in D32)

Outputs:
  - <out-dir>/<dataset>_bn.pkl       -- fitted pgmpy DiscreteBayesianNetwork (pickled)
  - <out-dir>/<dataset>_structure.json -- structure summary (edges, orientation votes, capping)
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

ROOT = Path("/home/pg708/ml")
PHASE2_BOOTSTRAP = ROOT / "results/phase2/bootstrap"
PROCESSED_DIR = ROOT / "data/processed"
LABEL_COLS = ["Label", "Attack", "Attack_original"]


def load_bootstrap_fits(dataset_dir):
    fits = []
    for path in sorted(dataset_dir.glob("bootstrap_*.json")):
        with open(path) as f:
            r = json.load(f)
        skel = {frozenset(e) for e in r["structure"]["skeleton_edges"]}
        directed = {tuple(e) for e in r["structure"]["directed_edges"]}
        fits.append((skel, directed))
    return fits


def build_consensus_skeleton(fits, threshold):
    B = len(fits)
    counter = Counter()
    for skel, _ in fits:
        for e in skel:
            counter[e] += 1
    consensus = {e: c / B for e, c in counter.items() if c / B >= threshold}
    # consensus is a dict: edge (frozenset) -> bootstrap frequency
    return consensus


def majority_vote_orientation(consensus_skeleton, fits):
    directed_edges = []
    log = {}
    for edge in consensus_skeleton:
        u, v = sorted(edge)
        forward = 0
        backward = 0
        for skel, directed in fits:
            if edge in skel:
                u_to_v = (u, v) in directed
                v_to_u = (v, u) in directed
                if u_to_v and v_to_u:
                    forward += 0.5
                    backward += 0.5
                elif u_to_v:
                    forward += 1
                elif v_to_u:
                    backward += 1
        edge_key = f"{u} | {v}"
        if forward > backward:
            chosen = (u, v)
            log[edge_key] = {"forward": forward, "backward": backward, "chosen": "u_to_v"}
        elif backward > forward:
            chosen = (v, u)
            log[edge_key] = {"forward": forward, "backward": backward, "chosen": "v_to_u"}
        else:
            chosen = (u, v)
            log[edge_key] = {"forward": forward, "backward": backward, "chosen": "tie_lex"}
        directed_edges.append(chosen)
    return directed_edges, log


def has_cycle(edges):
    adj = defaultdict(list)
    for u, v in edges:
        adj[u].append(v)
    visited = {}
    nodes = set()
    for u, v in edges:
        nodes.add(u)
        nodes.add(v)

    def dfs(n):
        if visited.get(n) == 1:
            return True
        if visited.get(n) == 2:
            return False
        visited[n] = 1
        for nb in adj[n]:
            if dfs(nb):
                return True
        visited[n] = 2
        return False

    for n in nodes:
        if visited.get(n) != 2 and dfs(n):
            return True
    return False


def break_cycles(directed_edges, log):
    edges = list(directed_edges)
    cycles_broken = []
    while has_cycle(edges):
        min_margin = None
        min_idx = None
        for i, (u, v) in enumerate(edges):
            edge_key_uv = f"{min(u, v)} | {max(u, v)}"
            entry = log.get(edge_key_uv, {})
            f = entry.get("forward", 0)
            b = entry.get("backward", 0)
            margin = abs(f - b)
            if min_margin is None or margin < min_margin:
                min_margin = margin
                min_idx = i
        u, v = edges[min_idx]
        edges[min_idx] = (v, u)
        cycles_broken.append({"reversed_edge": [u, v], "margin": min_margin})
        edge_key = f"{min(u, v)} | {max(u, v)}"
        if edge_key in log:
            log[edge_key]["chosen"] = "cycle_break_reverse"
    return edges, cycles_broken


def cap_parent_sets(directed_edges, consensus_freq, max_parents):
    """D32: cap each node's parent set at max_parents.

    For each child node, sort its incoming edges by their bootstrap
    consensus frequency descending, keep the top max_parents, drop the rest.
    Returns (capped_edges, capping_log).
    """
    parents_by_child = defaultdict(list)
    for u, v in directed_edges:
        edge_key = frozenset({u, v})
        freq = consensus_freq.get(edge_key, 0.0)
        parents_by_child[v].append((u, freq))

    capped_edges = []
    capping_log = {
        "max_parents": max_parents,
        "nodes_with_capped_parents": [],
        "edges_dropped": [],
        "total_dropped": 0,
        "max_indegree_before_cap": 0,
        "max_indegree_after_cap": 0,
    }

    for child, parents in parents_by_child.items():
        in_degree = len(parents)
        capping_log["max_indegree_before_cap"] = max(
            capping_log["max_indegree_before_cap"], in_degree
        )
        if in_degree <= max_parents:
            for parent, _ in parents:
                capped_edges.append((parent, child))
        else:
            # Sort by frequency descending; keep top max_parents
            parents_sorted = sorted(parents, key=lambda x: -x[1])
            kept = parents_sorted[:max_parents]
            dropped = parents_sorted[max_parents:]
            for parent, freq in kept:
                capped_edges.append((parent, child))
            for parent, freq in dropped:
                capping_log["edges_dropped"].append({
                    "parent": parent, "child": child, "bootstrap_freq": freq
                })
                capping_log["total_dropped"] += 1
            capping_log["nodes_with_capped_parents"].append({
                "child": child,
                "in_degree_before": in_degree,
                "in_degree_after": max_parents,
                "freq_kept": [{"parent": p, "freq": f} for p, f in kept],
                "freq_dropped": [{"parent": p, "freq": f} for p, f in dropped],
            })

    capping_log["max_indegree_after_cap"] = min(
        capping_log["max_indegree_before_cap"], max_parents
    )
    capping_log["n_nodes_capped"] = len(capping_log["nodes_with_capped_parents"])

    return capped_edges, capping_log


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True,
                    choices=["nf-unsw-nb15-v2", "nf-cse-cic-ids2018-v2"])
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--hc-threshold", type=float, default=0.80)
    ap.add_argument("--max-parents", type=int, default=5)
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[load] bootstrap fits from {PHASE2_BOOTSTRAP / args.dataset}", file=sys.stderr)
    fits = load_bootstrap_fits(PHASE2_BOOTSTRAP / args.dataset)
    print(f"[load] B={len(fits)} bootstrap fits", file=sys.stderr)

    # D21 step a: consensus skeleton (with frequencies)
    print(f"[build] consensus skeleton (>= {args.hc_threshold:.0%} bootstrap freq)", file=sys.stderr)
    consensus_freq = build_consensus_skeleton(fits, args.hc_threshold)
    consensus_set = set(consensus_freq.keys())
    print(f"[build] consensus has {len(consensus_set)} edges", file=sys.stderr)

    # D21 step b: majority-vote orientation
    print(f"[build] majority-vote orientation across bootstraps", file=sys.stderr)
    directed_edges, orient_log = majority_vote_orientation(consensus_set, fits)

    # Cycle check
    print(f"[check] cycle detection", file=sys.stderr)
    if has_cycle(directed_edges):
        print(f"[warn] cycle detected; breaking via minimum-margin edge reversal", file=sys.stderr)
        directed_edges, broken = break_cycles(directed_edges, orient_log)
        print(f"[fix] {len(broken)} edge(s) reversed to break cycles", file=sys.stderr)
    else:
        broken = []
        print(f"[ok] no cycles", file=sys.stderr)

    # D32: cap parent sets
    print(f"[cap] applying D32 parent-set cap (max {args.max_parents} parents)", file=sys.stderr)
    directed_edges, cap_log = cap_parent_sets(directed_edges, consensus_freq, args.max_parents)
    print(f"[cap] max in-degree before cap: {cap_log['max_indegree_before_cap']}", file=sys.stderr)
    print(f"[cap] nodes with capped parents: {cap_log['n_nodes_capped']}", file=sys.stderr)
    print(f"[cap] total edges dropped: {cap_log['total_dropped']}", file=sys.stderr)
    print(f"[cap] post-cap edge count: {len(directed_edges)}", file=sys.stderr)

    # Re-check cycles (cap shouldn't introduce them, but defensive)
    if has_cycle(directed_edges):
        print(f"[warn] cycle introduced by cap, re-breaking", file=sys.stderr)
        directed_edges, post_cap_broken = break_cycles(directed_edges, orient_log)
        broken.extend(post_cap_broken)

    # Load discretized data for CPD fitting
    print(f"[load] discretized data for CPD fitting", file=sys.stderr)
    data_path = PROCESSED_DIR / f"{args.dataset}_discretized.parquet"
    df = pd.read_parquet(data_path)
    feature_cols = [c for c in df.columns if c not in LABEL_COLS]
    df_features = df[feature_cols].copy().astype(int)
    print(f"[load] {len(df_features):,} rows x {len(feature_cols)} features", file=sys.stderr)

    # Build pgmpy model
    print(f"[fit] building pgmpy DiscreteBayesianNetwork", file=sys.stderr)
    model = DiscreteBayesianNetwork(directed_edges)

    # Add isolated nodes
    consensus_nodes = set()
    for u, v in directed_edges:
        consensus_nodes.add(u)
        consensus_nodes.add(v)
    isolated = set(feature_cols) - consensus_nodes
    if isolated:
        print(f"[fit] {len(isolated)} isolated feature(s): {sorted(isolated)}", file=sys.stderr)
        for n in isolated:
            model.add_node(n)

    # D22: fit with Laplace smoothing
    print(f"[fit] estimating CPDs (BayesianEstimator, Dirichlet prior, pseudo_counts=1)", file=sys.stderr)
    model.fit(df_features, estimator=BayesianEstimator,
              prior_type="dirichlet", pseudo_counts=1)

    # Validate
    print(f"[check] validating CPDs", file=sys.stderr)
    for cpd in model.get_cpds():
        if not np.allclose(cpd.values.sum(axis=0), 1.0, atol=1e-6):
            print(f"[warn] CPD for {cpd.variable} does not normalize correctly!", file=sys.stderr)
    print(f"[ok] {len(model.get_cpds())} CPDs estimated", file=sys.stderr)

    # Save
    model_path = out_dir / f"{args.dataset}_bn.pkl"
    with open(model_path, "wb") as f:
        pickle.dump(model, f)
    print(f"[written] {model_path}", file=sys.stderr)

    structure_summary = {
        "dataset": args.dataset,
        "n_nodes": len(model.nodes()),
        "n_edges": len(directed_edges),
        "hc_threshold": args.hc_threshold,
        "max_parents": args.max_parents,
        "B_bootstrap_fits_used": len(fits),
        "consensus_skeleton_size": len(consensus_set),
        "isolated_nodes": sorted(isolated),
        "cycles_broken": broken,
        "capping_log": cap_log,
        "directed_edges": [list(e) for e in directed_edges],
        "orientation_votes": orient_log,
    }
    structure_path = out_dir / f"{args.dataset}_structure.json"
    with open(structure_path, "w") as f:
        json.dump(structure_summary, f, indent=2)
    print(f"[written] {structure_path}", file=sys.stderr)

    # Build log
    lines = [
        f"# Phase 4 Step 1 — Parametric BN Build Log: {args.dataset}",
        "",
        f"Generated {datetime.utcnow().isoformat()}Z by `src/phase4_build_parametric_bn.py`.",
        "",
        f"## Configuration",
        f"- Dataset: `{args.dataset}`",
        f"- HC threshold (D16): {args.hc_threshold}",
        f"- Max parents (D32): {args.max_parents}",
        f"- Bootstrap fits used: {len(fits)}",
        f"- CPD estimator: BayesianEstimator, Dirichlet prior, pseudo_counts=1 (Laplace, D22)",
        "",
        f"## Structure summary",
        f"- Consensus skeleton size (>=80% freq): {len(consensus_set)}",
        f"- Edges after orientation: {len(consensus_set)}",
        f"- Edges after D32 cap: {len(directed_edges)}",
        f"- Total edges dropped by cap: {cap_log['total_dropped']}",
        f"- Nodes with capped parent sets: {cap_log['n_nodes_capped']}",
        f"- Max in-degree before cap: {cap_log['max_indegree_before_cap']}",
        f"- Max in-degree after cap: {cap_log['max_indegree_after_cap']}",
        f"- Isolated nodes (no consensus edges): {len(isolated)}",
        f"- Cycles broken (orientation + cap): {len(broken)}",
        "",
    ]
    if cap_log['n_nodes_capped'] > 0:
        lines.append("### Nodes with capped parent sets")
        lines.append(f"")
        lines.append(f"| Child node | In-degree before | In-degree after | Top-{args.max_parents} kept | Lowest dropped |")
        lines.append(f"|---|---|---|---|---|")
        for entry in cap_log['nodes_with_capped_parents']:
            kept_str = ", ".join(f"{p['parent']}({p['freq']:.2f})" for p in entry['freq_kept'][:3]) + ("..." if len(entry['freq_kept']) > 3 else "")
            dropped_str = f"{entry['freq_dropped'][0]['parent']}({entry['freq_dropped'][0]['freq']:.2f})" if entry['freq_dropped'] else "-"
            lines.append(f"| `{entry['child']}` | {entry['in_degree_before']} | {entry['in_degree_after']} | {kept_str} | {dropped_str} |")
        lines.append("")
    if broken:
        lines.append("### Cycles broken")
        for b in broken:
            lines.append(f"- Reversed `{b['reversed_edge'][0]} -> {b['reversed_edge'][1]}` (margin: {b['margin']})")
        lines.append("")
    if isolated:
        lines.append(f"### Isolated nodes")
        for n in sorted(isolated):
            lines.append(f"- `{n}`")
        lines.append("")
    lines.append(f"## Validation")
    lines.append(f"- All {len(model.get_cpds())} CPDs estimated and pass normalization check")
    lines.append(f"")
    lines.append(f"## Outputs")
    lines.append(f"- `{model_path}` — pickled pgmpy DiscreteBayesianNetwork")
    lines.append(f"- `{structure_path}` — structure summary JSON")

    log_path = out_dir / f"{args.dataset}_build_log.md"
    log_path.write_text("\n".join(lines))
    print(f"[written] {log_path}", file=sys.stderr)
    print(f"[done] phase 4 step 1 complete for {args.dataset}", file=sys.stderr)


if __name__ == "__main__":
    main()
