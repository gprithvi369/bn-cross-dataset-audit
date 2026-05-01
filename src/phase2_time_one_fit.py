"""
Phase 2 timing experiment: ONE PC-Stable fit, parametrized.

Takes CLI args:
  --n        : subsample size (rows). Default = 500000.
  --depth    : max_cond_vars for PC-Stable. Default = 3.
  --dataset  : 'nf-unsw-nb15-v2' or 'nf-cse-cic-ids2018-v2'. Default = nf-unsw.
  --out      : path to write result JSON. Required.
  --seed     : random seed for subsampling. Default = 42.

On success: writes JSON with timing, edge list, and density stats.
On failure (timeout/crash): no JSON written; SLURM stderr captures the cause.

This is a TIMING experiment, not a production bootstrap fit. Used to
characterize PC-Stable runtime at various (N, depth) configurations
before committing to a full B=50 bootstrap array.
"""

import argparse
import json
import os
import sys
import time
import warnings
from pathlib import Path

# Suppress pgmpy FutureWarnings everywhere we can. (Workers still print
# them — that's a known limitation of joblib subprocesses.)
warnings.filterwarnings("ignore", category=FutureWarning)
os.environ.setdefault("PYTHONWARNINGS", "ignore::FutureWarning")

import pandas as pd
from pgmpy.estimators import PC

LABEL_COLS = ["Label", "Attack", "Attack_original"]
DATA_DIR = Path("/home/pg708/ml/data/processed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=500_000)
    ap.add_argument("--depth", type=int, default=3)
    ap.add_argument("--dataset", default="nf-unsw-nb15-v2")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--alpha", type=float, default=0.01)
    args = ap.parse_args()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    data_path = DATA_DIR / f"{args.dataset}_discretized.parquet"
    print(f"[load] {data_path}", file=sys.stderr)
    t0 = time.time()
    df = pd.read_parquet(data_path)
    t1 = time.time()
    print(f"[load done] {len(df):,} rows × {df.shape[1]} cols in {t1-t0:.1f}s", file=sys.stderr)

    # Subsample if requested
    if args.n < len(df):
        print(f"[subsample] taking {args.n:,} rows (seed={args.seed})", file=sys.stderr)
        df = df.sample(n=args.n, random_state=args.seed).reset_index(drop=True)
    else:
        print(f"[subsample] using all {len(df):,} rows", file=sys.stderr)

    feature_df = df.drop(columns=[c for c in LABEL_COLS if c in df.columns])
    n_features = feature_df.shape[1]
    n_rows = feature_df.shape[0]
    print(f"[fit input] {n_rows:,} rows × {n_features} feature cols", file=sys.stderr)
    print(
        f"[fit start] PC-Stable (parallel), chi_square, "
        f"alpha={args.alpha}, max_cond_vars={args.depth}",
        file=sys.stderr,
    )

    fit_start = time.time()
    est = PC(data=feature_df)
    cpdag = est.estimate(
        variant="parallel",
        ci_test="chi_square",
        return_type="cpdag",
        significance_level=args.alpha,
        max_cond_vars=args.depth,
        n_jobs=-1,
        show_progress=True,
    )
    fit_elapsed = time.time() - fit_start

    # Compute edge stats
    edges = list(cpdag.edges())
    skeleton_edges = sorted({frozenset((u, v)) for u, v in edges if u != v})
    skeleton_edges_list = [list(e) for e in skeleton_edges]
    n_skeleton = len(skeleton_edges)
    n_directed_entries = len(edges)
    n_undirected = n_directed_entries - n_skeleton  # both-directions = undirected
    n_oriented = 2 * n_skeleton - n_directed_entries  # one-direction = oriented

    max_edges = n_features * (n_features - 1) // 2
    density = n_skeleton / max_edges if max_edges > 0 else 0.0

    result = {
        "config": {
            "dataset": args.dataset,
            "n_rows": n_rows,
            "n_features": n_features,
            "depth": args.depth,
            "alpha": args.alpha,
            "seed": args.seed,
        },
        "timing": {
            "fit_seconds": fit_elapsed,
            "fit_minutes": fit_elapsed / 60.0,
            "fit_hours": fit_elapsed / 3600.0,
        },
        "structure": {
            "n_skeleton_edges": n_skeleton,
            "n_directed_entries": n_directed_entries,
            "n_oriented": n_oriented,
            "n_undirected": n_undirected,
            "max_possible_edges": max_edges,
            "density": density,
            "skeleton_edges": skeleton_edges_list,
            "directed_edges": [list(e) for e in edges],
        },
    }

    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)

    print(f"\n[fit done] {fit_elapsed:.1f}s ({fit_elapsed/60:.1f} min)", file=sys.stderr)
    print(f"[result] {n_skeleton} skeleton edges, {n_oriented} oriented, {n_undirected} undirected", file=sys.stderr)
    print(f"[density] {density:.1%} of max possible {max_edges} edges", file=sys.stderr)
    print(f"[written] {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
