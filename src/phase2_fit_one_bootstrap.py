"""
Phase 2 production bootstrap fitter.

Called by SLURM array tasks. Each task fits ONE PC-Stable BN on ONE
bootstrap resample (with replacement) of one dataset.

Args:
  --dataset  : 'nf-unsw-nb15-v2' or 'nf-cse-cic-ids2018-v2'
  --seed     : random seed for the bootstrap resample (use SLURM_ARRAY_TASK_ID)
  --out-dir  : directory for result.json output. Filename will be
               bootstrap_<seed>.json inside this directory.
  --n        : sample size for each resample (default 500000, matches subsample)
  --depth    : max_cond_vars for PC-Stable (default 3, per D8 reconsidered)
  --alpha    : significance level (default 0.01, per D8)

Per locked decisions (results/phase2/phase2_design_decisions.md):
  D8 reconsidered: PC-Stable, alpha=0.01, max_cond_vars=3
  D10: B=50 fits per dataset
  D11: with-replacement sampling, sample size = N
  D12: output edges (skeleton + directed) for downstream skeleton/AHD metrics
"""

import argparse
import json
import os
import sys
import time
import warnings
from pathlib import Path

# Suppress pgmpy FutureWarnings (best-effort; subprocess workers may still emit)
warnings.filterwarnings("ignore", category=FutureWarning)
os.environ.setdefault("PYTHONWARNINGS", "ignore::FutureWarning")

import pandas as pd
from pgmpy.estimators import PC

LABEL_COLS = ["Label", "Attack", "Attack_original"]
DATA_DIR = Path("/home/pg708/ml/data/processed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True,
                    choices=["nf-unsw-nb15-v2", "nf-cse-cic-ids2018-v2"])
    ap.add_argument("--seed", type=int, required=True,
                    help="random seed (use SLURM_ARRAY_TASK_ID)")
    ap.add_argument("--out-dir", required=True,
                    help="output directory; file written to bootstrap_<seed>.json")
    ap.add_argument("--n", type=int, default=500_000)
    ap.add_argument("--depth", type=int, default=3)
    ap.add_argument("--alpha", type=float, default=0.01)
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"bootstrap_{args.seed:03d}.json"

    print(f"[bootstrap] dataset={args.dataset} seed={args.seed} n={args.n} depth={args.depth}",
          file=sys.stderr)
    print(f"[bootstrap] out={out_path}", file=sys.stderr)

    data_path = DATA_DIR / f"{args.dataset}_discretized.parquet"
    print(f"[load] {data_path}", file=sys.stderr)
    t0 = time.time()
    df = pd.read_parquet(data_path)
    t1 = time.time()
    print(f"[load done] {len(df):,} rows × {df.shape[1]} cols in {t1-t0:.1f}s",
          file=sys.stderr)

    # Bootstrap resample: with replacement, size = N (D11)
    print(f"[resample] bootstrap n={args.n} with replacement, seed={args.seed}",
          file=sys.stderr)
    df_boot = df.sample(n=args.n, replace=True, random_state=args.seed).reset_index(drop=True)

    feature_df = df_boot.drop(columns=[c for c in LABEL_COLS if c in df_boot.columns])
    n_features = feature_df.shape[1]
    n_rows = feature_df.shape[0]
    n_unique = feature_df.drop_duplicates().shape[0]
    print(f"[fit input] {n_rows:,} rows × {n_features} feature cols "
          f"({n_unique:,} unique row patterns)", file=sys.stderr)

    print(f"[fit start] PC-Stable, chi_square, alpha={args.alpha}, "
          f"max_cond_vars={args.depth}, n_jobs=-1", file=sys.stderr)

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

    # Edge extraction
    edges = list(cpdag.edges())
    skeleton = sorted({frozenset((u, v)) for u, v in edges if u != v})
    skeleton_list = [sorted(list(e)) for e in skeleton]
    n_skeleton = len(skeleton)
    n_directed_entries = len(edges)
    n_undirected = n_directed_entries - n_skeleton
    n_oriented = 2 * n_skeleton - n_directed_entries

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
            "with_replacement": True,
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
            "skeleton_edges": skeleton_list,
            "directed_edges": [list(e) for e in edges],
        },
    }

    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)

    print(f"\n[fit done] {fit_elapsed:.1f}s ({fit_elapsed/60:.1f} min)", file=sys.stderr)
    print(f"[result] {n_skeleton} skeleton, {n_oriented} oriented, "
          f"{n_undirected} undirected, density={density:.1%}", file=sys.stderr)
    print(f"[written] {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
