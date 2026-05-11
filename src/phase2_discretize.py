"""
Phase 2 step 1: Discretize the preprocessed parquets.

Per D9 + D14 (results/phase2/phase2_design_decisions.md):
- For features with >50% zeros: zero-aware binning
    Bin 0 = feature value is exactly 0
    Bins 1..K-1 = equal-frequency quantiles of strictly-positive values
- For features with <=50% zeros: equal-frequency K=5 on full distribution
- Bin edges computed PER DATASET.

Inputs (from Phase 1):
- data/processed/nf-unsw-nb15-v2_subsample.parquet
- data/processed/nf-cse-cic-ids2018-v2_subsample.parquet

Outputs:
- data/processed/nf-unsw-nb15-v2_discretized.parquet
- data/processed/nf-cse-cic-ids2018-v2_discretized.parquet
- results/phase2/discretization_log.md
"""

import sys
from pathlib import Path
from datetime import datetime
import pandas as pd
import numpy as np

K_BINS=5
ZERO_AWARE_THRESHOLD=0.5  # if zeros_frac > this -> use zero-aware binning

PROCESSED_DIR=Path("/home/pg708/ml/data/processed")
PHASE2_RESULTS=Path("/home/pg708/ml/results/phase2")
LOG_PATH=PHASE2_RESULTS/"discretization_log.md"

DATASETS=["nf-unsw-nb15-v2", "nf-cse-cic-ids2018-v2"]
LABEL_COLS=["Label", "Attack", "Attack_original"]


def discretize_feature(series, k):
    """Return (codes_int8, n_effective_bins, strategy_used).

    Strategy:
    - If zeros_frac > 0.5 (D14 zero-aware): code 0 = zero; codes 1..K-1 come from equal-frequency quantiles of the strictly-positive subset.
    - Otherwise (D9 standard): equal-frequency quantiles over the full distribution at q=K, with duplicates dropped (returns <= K bins).

    Codes are int8. NaN-out-of-range values are mapped to 0 defensively.
    """
    n=len(series)
    zeros_frac=(series==0).mean()

    if zeros_frac>ZERO_AWARE_THRESHOLD:
        # zero-aware path: bin 0 reserved for exact zeros
        positive=series[series>0]
        codes=np.zeros(n, dtype=np.int8)  # default all to bin 0 (the zero bin)
        if len(positive)==0:
            return codes, 1, "zero-aware (all-zero degenerate)"
        # quantile bins over positives, K-1 bins (since bin 0 is reserved for zeros)
        n_pos_bins=k-1
        try:
            edges=pd.qcut(positive, q=n_pos_bins, retbins=True, duplicates="drop")[1]
        except Exception:
            return codes, 1, "zero-aware (qcut failed on positives)"
        n_pos_effective=len(edges)-1
        if n_pos_effective<1:
            return codes, 1, "zero-aware (positives too uniform)"
        # shift positive codes by 1 so they land in bins 1..K-1
        pos_coded=pd.cut(positive, bins=edges, labels=False, include_lowest=True)
        pos_coded=pos_coded.fillna(0).astype(np.int8)+1
        codes_series=pd.Series(codes, index=series.index)
        codes_series.loc[positive.index]=pos_coded
        return codes_series.astype(np.int8).values, 1+n_pos_effective, f"zero-aware ({1+n_pos_effective} bins)"
    else:
        # D9 standard path: equal-frequency quantiles on full distribution
        try:
            edges=pd.qcut(series, q=k, retbins=True, duplicates="drop")[1]
        except Exception:
            codes=np.zeros(n, dtype=np.int8)
            return codes, 1, "equal-freq (qcut failed)"
        n_effective=len(edges)-1
        if n_effective<1:
            return np.zeros(n, dtype=np.int8), 1, "equal-freq (degenerate)"
        coded=pd.cut(series, bins=edges, labels=False, include_lowest=True)
        coded=coded.fillna(0).astype(np.int8)
        return coded.values, n_effective, f"equal-freq ({n_effective} bins)"


def discretize_one(name, log_lines):
    in_path=PROCESSED_DIR/f"{name}_subsample.parquet"
    out_path=PROCESSED_DIR/f"{name}_discretized.parquet"

    log_lines.append(f"\n## {name}\n")
    print(f"[load] {name}", file=sys.stderr)
    df=pd.read_parquet(in_path)
    log_lines.append(f"- **Source:** `{in_path}`")
    log_lines.append(f"- **Rows:** {len(df):,}")

    # only discretize non-label columns
    feature_cols=[c for c in df.columns if c not in LABEL_COLS]
    log_lines.append(f"- **Features to discretize:** {len(feature_cols)} (expected: 38)")

    discrete_df=df[LABEL_COLS].copy()  # start with label columns, add features below

    bin_summary=[]
    degenerate=[]  # features that collapsed to a single bin
    low_occupancy=[]  # features where at least one bin is nearly empty

    for col in feature_cols:
        s=df[col]
        codes, n_bins, strategy=discretize_feature(s, K_BINS)
        discrete_df[col]=codes

        if n_bins<2:
            degenerate.append((col, strategy))
            bin_summary.append((col, n_bins, strategy, "DEGENERATE"))
            continue

        # warn if any bin holds less than 1% of rows — could hurt CPD estimation
        unique, counts=np.unique(codes, return_counts=True)
        min_occ=counts.min()/len(codes)
        warning=""
        if min_occ<0.01:
            low_occupancy.append((col, float(min_occ)))
            warning=f"low occupancy: rarest bin = {min_occ:.4%}"

        bin_summary.append((col, n_bins, strategy, warning or "—"))

    discrete_df.to_parquet(out_path, index=False)
    log_lines.append(f"- **Saved:** `{out_path}` ({out_path.stat().st_size/1e6:.1f} MB)")

    log_lines.append(f"\n### Per-feature binning summary\n")
    log_lines.append("| Feature | Effective bins | Strategy | Note |")
    log_lines.append("|---|---|---|---|")
    for col, n_bins, strategy, note in bin_summary:
        log_lines.append(f"| {col} | {n_bins} | {strategy} | {note} |")

    log_lines.append(f"\n### Diagnostics\n")
    log_lines.append(f"- **Degenerate (still 1-bin) features:** {len(degenerate)}")
    if degenerate:
        for col, strat in degenerate:
            log_lines.append(f"  - `{col}` ({strat})")
    log_lines.append(f"- **Low-occupancy (<1% in rarest bin) features:** {len(low_occupancy)}")
    if low_occupancy:
        for col, occ in low_occupancy:
            log_lines.append(f"  - `{col}` (rarest bin: {occ:.4%})")
    log_lines.append("")

    return discrete_df


def main():
    PHASE2_RESULTS.mkdir(parents=True, exist_ok=True)
    log_lines=[
        "# Phase 2 Step 1 — Discretization Log",
        "",
        f"Generated {datetime.utcnow().isoformat()}Z by `src/phase2_discretize.py`.",
        f"Bins per feature: K=**{K_BINS}** maximum.",
        f"Zero-aware binning threshold (D14): zeros_frac > **{ZERO_AWARE_THRESHOLD}**.",
        f"Bin edges computed **per dataset**.",
        "",
        "Strategies used:",
        "- **zero-aware**: bin 0 = feature value == 0; bins 1..K-1 = equal-freq quantiles of positives.",
        "- **equal-freq**: equal-freq quantiles over full distribution; <=K bins after duplicate-drop.",
        "",
    ]

    for name in DATASETS:
        discretize_one(name, log_lines)

    LOG_PATH.write_text("\n".join(log_lines))
    print(f"[done] log: {LOG_PATH}", file=sys.stderr)


if __name__=="__main__":
    main()
