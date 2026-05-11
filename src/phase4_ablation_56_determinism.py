"""
Phase 4 ablation 5.6: deterministic-dependency audit on consensus skeleton.

For each high-confidence consensus edge {X, Y} per dataset, compute on the
500K discretized rows:
  H(X) = entropy of X
  H(X | Y) = conditional entropy of X given Y
  ratio_X_given_Y = H(X | Y) / H(X)

ratio close to 0 -> Y deterministically predicts X
ratio close to 1 -> Y carries no information about X

We compute both directions per edge and report which edges are
predominantly deterministic in either direction (ratio < 0.10).

Inputs:
  - data/processed/<dataset>_discretized.parquet
  - results/phase2/edge_frequencies.json (or rebuild from bootstrap)

Outputs:
  - results/phase4/ablations/56_determinism.json
  - results/phase4/ablations/56_determinism_log.md
"""

import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT=Path("/home/pg708/ml")
PROCESSED_DIR=ROOT/"data/processed"
PHASE2_BOOTSTRAP=ROOT/"results/phase2/bootstrap"
OUT_DIR=ROOT/"results/phase4/ablations"

DATASETS=["nf-unsw-nb15-v2", "nf-cse-cic-ids2018-v2"]
LABEL_COLS=["Label", "Attack", "Attack_original"]
HC_THRESHOLD=0.80  # locked from D16
DETERMINISM_THRESHOLD=0.10  # ratio H(X|Y)/H(X) below this = effectively deterministic


def load_consensus_edges(dataset, threshold=HC_THRESHOLD):
    """Rebuild consensus edges from bootstrap fits."""
    boot_dir=PHASE2_BOOTSTRAP/dataset
    fits=[]
    for path in sorted(boot_dir.glob("bootstrap_*.json")):
        with open(path) as f:
            r=json.load(f)
        skel={frozenset(e) for e in r["structure"]["skeleton_edges"]}
        fits.append(skel)
    B=len(fits)
    counter=Counter()
    for skel in fits:
        for e in skel:
            counter[e]+=1
    # keep only edges that appear in at least `threshold` fraction of bootstraps
    consensus={e: c/B for e, c in counter.items() if c/B>=threshold}
    return consensus


def entropy_discrete(values):
    """Shannon entropy of a 1D array of integers, in bits."""
    counts=np.bincount(values)
    probs=counts/counts.sum()
    probs=probs[probs>0]  # avoid log(0) which would give NaN
    return -np.sum(probs*np.log2(probs))


def conditional_entropy(X, Y):
    """H(X | Y) = sum_y P(Y=y) * H(X | Y=y), in bits."""
    Y_vals, Y_counts=np.unique(Y, return_counts=True)
    N=len(Y)
    h=0.0
    for y_val, y_count in zip(Y_vals, Y_counts):
        mask=(Y==y_val)
        X_given_y=X[mask]
        h_x_given_y=entropy_discrete(X_given_y)
        h+=(y_count/N)*h_x_given_y
    return h


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    all_results={}
    for dataset in DATASETS:
        print(f"\n[load] {dataset}", file=sys.stderr)
        df=pd.read_parquet(PROCESSED_DIR/f"{dataset}_discretized.parquet")
        feature_cols=[c for c in df.columns if c not in LABEL_COLS]
        print(f"[load] {len(df):,} rows x {len(feature_cols)} features", file=sys.stderr)

        consensus=load_consensus_edges(dataset)
        print(f"[load] {len(consensus)} consensus edges", file=sys.stderr)

        # pre-compute all marginal entropies upfront to avoid redundant work
        print(f"[compute] marginal entropies", file=sys.stderr)
        marginal_h={}
        for col in feature_cols:
            marginal_h[col]=entropy_discrete(df[col].values.astype(int))

        # for each edge check both directions — determinism may be asymmetric
        print(f"[compute] conditional entropies for {len(consensus)} edges", file=sys.stderr)
        edge_results=[]
        for edge, freq in consensus.items():
            u, v=sorted(edge)
            X_u=df[u].values.astype(int)
            X_v=df[v].values.astype(int)

            h_u=marginal_h[u]
            h_v=marginal_h[v]
            h_u_given_v=conditional_entropy(X_u, X_v)
            h_v_given_u=conditional_entropy(X_v, X_u)
            # ratio close to 0 = knowing Y nearly determines X
            ratio_u_given_v=h_u_given_v/h_u if h_u>0 else 1.0
            ratio_v_given_u=h_v_given_u/h_v if h_v>0 else 1.0

            edge_results.append({
                "u": u, "v": v,
                "bootstrap_freq": freq,
                "H(u)": float(h_u),
                "H(v)": float(h_v),
                "H(u|v)": float(h_u_given_v),
                "H(v|u)": float(h_v_given_u),
                "ratio_u_given_v": float(ratio_u_given_v),
                "ratio_v_given_u": float(ratio_v_given_u),
                "min_ratio": float(min(ratio_u_given_v, ratio_v_given_u)),
            })

        # classify edges as deterministic if either direction ratio is very low
        deterministic=[e for e in edge_results if e["min_ratio"]<DETERMINISM_THRESHOLD]
        edge_results.sort(key=lambda e: e["min_ratio"])  # sort most deterministic first

        n_total=len(edge_results)
        n_deterministic=len(deterministic)
        print(f"\n[result] {n_deterministic}/{n_total} edges have min ratio < {DETERMINISM_THRESHOLD}", file=sys.stderr)
        print(f"[result] = {100*n_deterministic/n_total:.1f}% of consensus edges look deterministic", file=sys.stderr)

        all_results[dataset]={
            "n_consensus_edges": n_total,
            "n_deterministic": n_deterministic,
            "fraction_deterministic": n_deterministic/n_total,
            "threshold": DETERMINISM_THRESHOLD,
            "deterministic_edges": deterministic,
            "all_edges_sorted": edge_results,
        }

    out_json=OUT_DIR/"56_determinism.json"
    with open(out_json, "w") as f:
        json.dump(all_results, f, indent=2)
    print(f"\n[written] {out_json}", file=sys.stderr)

    lines=[
        "# Phase 4 Ablation 5.6 — Deterministic-Dependency Audit",
        "",
        f"Generated {datetime.utcnow().isoformat()}Z by `src/phase4_ablation_56_determinism.py`.",
        "",
        "## Method",
        "",
        f"For each high-confidence consensus edge {{X, Y}} (bootstrap freq >= {HC_THRESHOLD}),",
        f"compute conditional entropy ratios on the 500K-row discretized data:",
        "",
        f"- `ratio(X | Y) = H(X | Y) / H(X)`",
        f"- `ratio(Y | X) = H(Y | X) / H(Y)`",
        "",
        f"An edge is classified as **deterministic** if `min(ratio(X|Y), ratio(Y|X)) < {DETERMINISM_THRESHOLD}`,",
        f"meaning the lower-entropy direction nearly determines the other.",
        "",
        "## Results",
        "",
        "| Dataset | Consensus edges | Deterministic | Fraction |",
        "|---|---|---|---|",
    ]
    for ds, r in all_results.items():
        lines.append(f"| {ds} | {r['n_consensus_edges']} | {r['n_deterministic']} | {r['fraction_deterministic']:.1%} |")
    lines.append("")

    for ds, r in all_results.items():
        lines.append(f"### {ds} — top deterministic edges")
        lines.append("")
        lines.append("| Edge | Bootstrap freq | min ratio | Direction |")
        lines.append("|---|---|---|---|")
        for e in r["deterministic_edges"][:15]:
            direction=f"{e['u']} -> {e['v']}" if e["ratio_v_given_u"]<e["ratio_u_given_v"] else f"{e['v']} -> {e['u']}"
            lines.append(f"| {e['u']} ↔ {e['v']} | {e['bootstrap_freq']:.2f} | {e['min_ratio']:.4f} | {direction} (determinism) |")
        lines.append("")

    out_md=OUT_DIR/"56_determinism_log.md"
    out_md.write_text("\n".join(lines))
    print(f"[written] {out_md}", file=sys.stderr)
    print(f"\n[done] ablation 5.6", file=sys.stderr)


if __name__=="__main__":
    main()
