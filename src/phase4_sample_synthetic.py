"""
Phase 4 step 2: Sample synthetic data from fitted parametric BNs.

Per locked design decisions:
  D25 - synthetic data N=500,000 per BN, ancestral sampling
  D24 - discretized features only (apples-to-apples with BN)

For each dataset, loads its parametric BN (built in step 1), uses
forward (ancestral) sampling to generate 500K synthetic rows, and writes
as parquet matching the real-data schema.

Inputs:
  --dataset : 'nf-unsw-nb15-v2' or 'nf-cse-cic-ids2018-v2'
  --bn-dir  : where the BN pickle lives (results/phase4/parametric_bns/)
  --out-dir : where to write synthetic parquet (results/phase4/synthetic_data/)
  --n       : sample size (default 500000, locked in D25)
  --seed    : random seed for sampling (default 42)

Outputs:
  - <out-dir>/<dataset>_synthetic.parquet  -- N rows, all 38 features + Label
  - <out-dir>/<dataset>_sample_log.md      -- timing, distribution check
"""

import argparse
import os
import pickle
import sys
import time
import warnings
from datetime import datetime
from pathlib import Path

warnings.filterwarnings("ignore", category=FutureWarning)
os.environ.setdefault("PYTHONWARNINGS", "ignore::FutureWarning")

import numpy as np
import pandas as pd
from pgmpy.sampling import BayesianModelSampling

ROOT = Path("/home/pg708/ml")
PROCESSED_DIR = ROOT / "data/processed"
LABEL_COLS = ["Label", "Attack", "Attack_original"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True,
                    choices=["nf-unsw-nb15-v2", "nf-cse-cic-ids2018-v2"])
    ap.add_argument("--bn-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--n", type=int, default=500_000)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    bn_path = Path(args.bn_dir) / f"{args.dataset}_bn.pkl"
    print(f"[load] BN from {bn_path}", file=sys.stderr)
    with open(bn_path, "rb") as f:
        model = pickle.load(f)
    print(f"[load] {len(model.nodes())} nodes, {len(model.edges())} edges", file=sys.stderr)

    # Set numpy seed for sampling reproducibility
    np.random.seed(args.seed)

    print(f"[sample] forward_sample n={args.n:,} (ancestral sampling, seed={args.seed})",
          file=sys.stderr)
    t0 = time.time()
    sampler = BayesianModelSampling(model)
    synthetic = sampler.forward_sample(size=args.n, show_progress=True)
    elapsed = time.time() - t0
    print(f"[sample] done in {elapsed:.1f}s ({elapsed/60:.1f} min)", file=sys.stderr)
    print(f"[sample] synthetic shape: {synthetic.shape}", file=sys.stderr)
    print(f"[sample] columns: {list(synthetic.columns)}", file=sys.stderr)

    # Save synthetic parquet
    out_path = out_dir / f"{args.dataset}_synthetic.parquet"
    # Cast to int8 to match real discretized data format
    synthetic_int8 = synthetic.astype(np.int8)
    synthetic_int8.to_parquet(out_path, index=False)
    file_mb = out_path.stat().st_size / 1e6
    print(f"[written] {out_path} ({file_mb:.1f} MB)", file=sys.stderr)

    # Quick distribution sanity check vs. real
    real_path = PROCESSED_DIR / f"{args.dataset}_discretized.parquet"
    print(f"[check] loading real data for distribution comparison", file=sys.stderr)
    real = pd.read_parquet(real_path)

    real_label_counts = real["Label"].value_counts(normalize=True).sort_index()
    syn_label_counts = synthetic["Label"].value_counts(normalize=True).sort_index()
    print(f"[check] real Label distribution: {dict(real_label_counts.round(4))}",
          file=sys.stderr)
    print(f"[check] synthetic Label distribution: {dict(syn_label_counts.round(4))}",
          file=sys.stderr)

    # Per-feature marginal comparison
    feature_cols = [c for c in synthetic.columns if c not in LABEL_COLS]
    feature_marginal_diffs = {}
    for col in feature_cols:
        if col in real.columns:
            real_dist = real[col].value_counts(normalize=True).sort_index()
            syn_dist = synthetic[col].value_counts(normalize=True).sort_index()
            # Align indices
            all_vals = sorted(set(real_dist.index) | set(syn_dist.index))
            real_aligned = pd.Series([real_dist.get(v, 0) for v in all_vals], index=all_vals)
            syn_aligned = pd.Series([syn_dist.get(v, 0) for v in all_vals], index=all_vals)
            l1_diff = float((real_aligned - syn_aligned).abs().sum())
            feature_marginal_diffs[col] = l1_diff

    sorted_diffs = sorted(feature_marginal_diffs.items(), key=lambda x: -x[1])
    print(f"\n[check] top-5 features by L1 marginal distance (real vs syn):", file=sys.stderr)
    for col, diff in sorted_diffs[:5]:
        print(f"  {col}: L1 = {diff:.4f}", file=sys.stderr)
    print(f"[check] mean L1 marginal distance across features: "
          f"{sum(feature_marginal_diffs.values()) / len(feature_marginal_diffs):.4f}",
          file=sys.stderr)

    # Sample log
    log_lines = [
        f"# Phase 4 Step 2 — Synthetic Data Sampling Log: {args.dataset}",
        "",
        f"Generated {datetime.utcnow().isoformat()}Z by `src/phase4_sample_synthetic.py`.",
        "",
        f"## Configuration",
        f"- Dataset: `{args.dataset}`",
        f"- BN source: `{bn_path}`",
        f"- Sample size (D25): {args.n:,}",
        f"- Random seed: {args.seed}",
        f"- Sampling method: pgmpy `BayesianModelSampling.forward_sample`",
        "",
        f"## Timing",
        f"- Sampling time: {elapsed:.1f}s ({elapsed/60:.1f} min)",
        "",
        f"## Distribution checks",
        f"- Real Label distribution: {dict(real_label_counts.round(4))}",
        f"- Synthetic Label distribution: {dict(syn_label_counts.round(4))}",
        f"- Mean L1 marginal distance across {len(feature_marginal_diffs)} features: "
        f"{sum(feature_marginal_diffs.values()) / len(feature_marginal_diffs):.4f}",
        "",
        f"### Top-10 features by L1 marginal distance (real vs synthetic)",
        f"",
        f"| Feature | L1 distance |",
        f"|---|---|",
    ]
    for col, diff in sorted_diffs[:10]:
        log_lines.append(f"| `{col}` | {diff:.4f} |")
    log_lines.append("")
    log_lines.append(f"## Outputs")
    log_lines.append(f"- `{out_path}` ({file_mb:.1f} MB)")

    log_path = out_dir / f"{args.dataset}_sample_log.md"
    log_path.write_text("\n".join(log_lines))
    print(f"[written] {log_path}", file=sys.stderr)
    print(f"[done] phase 4 step 2 complete for {args.dataset}", file=sys.stderr)


if __name__ == "__main__":
    main()
