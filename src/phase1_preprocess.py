"""
Phase 1 preprocessing.

Implements decisions D1, D4, D5, D6, D7 from
results/phase0/phase1_design_decisions.md:
- D1: Stratified subsample to 500K rows per dataset (stratified by Label)
- D4: Drop the 4 identifier columns
- D5: Merge attack classes with <2,000 samples in the subsample into "Other"
- D6: Cap 4 throughput features at the 99.9th percentile (per dataset)
- D7: Drop FTP_COMMAND_RET_CODE (constant zero in CIC-IDS2018)

Computes per-feature statistics needed for the discretization plan
(Section 4 of project_brief.md): skewness, fraction of zeros,
basic descriptive stats, and applies the rule-based recommendation.

Outputs:
- data/processed/<dataset>_subsample.parquet
- results/phase1/preprocessing_log.md
- results/phase1/feature_stats.md
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime

# --- Configuration --------------------------------------------------------

RANDOM_SEED=42
SUBSAMPLE_SIZE=500_000
LOW_FREQ_ATTACK_THRESHOLD=2_000
IDENTIFIER_COLS=["IPV4_SRC_ADDR", "IPV4_DST_ADDR", "L4_SRC_PORT", "L4_DST_PORT"]
THROUGHPUT_COLS=[
    "SRC_TO_DST_SECOND_BYTES",
    "DST_TO_SRC_SECOND_BYTES",
    "SRC_TO_DST_AVG_THROUGHPUT",
    "DST_TO_SRC_AVG_THROUGHPUT",
]
THROUGHPUT_CAP_PERCENTILE=99.9
CONSTANT_DROP_COLS=["FTP_COMMAND_RET_CODE"]

DATASETS={
    "nf-unsw-nb15-v2": {
        "path": "/scratch/pg708/nids-data/nf-unsw-nb15-v2/NF-UNSW-NB15-v2.csv",
    },
    "nf-cse-cic-ids2018-v2": {
        "path": "/scratch/pg708/nids-data/nf-cse-cic-ids2018-v2/NF-CSE-CIC-IDS2018-v2.csv",
    },
}

PROCESSED_DIR=Path("/home/pg708/ml/data/processed")
RESULTS_DIR=Path("/home/pg708/ml/results/phase1")
LOG_PATH=RESULTS_DIR/"preprocessing_log.md"
STATS_PATH=RESULTS_DIR/"feature_stats.md"


def stratified_subsample(df, label_col, target_size, seed):
    rng=np.random.default_rng(seed)
    counts=df[label_col].value_counts()
    total=counts.sum()
    # compute how many rows to take per class proportionally
    proportions=counts/total
    target_per_class=(proportions*target_size).round().astype(int)
    pieces=[]
    for cls, n_target in target_per_class.items():
        cls_df=df[df[label_col]==cls]
        n_take=min(n_target, len(cls_df))  # can't take more than exists
        idx=rng.choice(len(cls_df), size=n_take, replace=False)
        pieces.append(cls_df.iloc[idx])
    out=pd.concat(pieces, ignore_index=True)
    # shuffle so class groups aren't contiguous
    return out.sample(frac=1.0, random_state=seed).reset_index(drop=True)


def cap_throughput_features(df, cols, percentile):
    """Cap each named col at its own `percentile` (per dataset). Returns (df_with_caps_applied, dict of {col: (cap_value, n_rows_capped)})."""
    summary={}
    df=df.copy()
    for c in cols:
        if c not in df.columns:
            continue
        # use float64 explicitly to avoid overflow during quantile computation
        vals=df[c].astype(np.float64)
        cap=float(np.nanpercentile(vals, percentile))
        n_above=int((vals>cap).sum())
        df[c]=vals.clip(upper=cap)
        summary[c]=(cap, n_above)
    return df, summary


def merge_low_freq_attacks(df, attack_col, threshold):
    counts=df[attack_col].value_counts()
    keep=set(counts[counts>=threshold].index)  # only keep classes with enough samples
    merged=df[attack_col].where(df[attack_col].isin(keep), other="Other")
    n_merged_classes=len(counts)-len(keep)
    n_merged_rows=(~df[attack_col].isin(keep)).sum()
    return merged, n_merged_classes, n_merged_rows


def feature_stats(df, exclude_cols):
    feature_cols=[c for c in df.columns if c not in exclude_cols]
    rows=[]
    for col in feature_cols:
        s=df[col]
        is_numeric=pd.api.types.is_numeric_dtype(s)
        if is_numeric:
            # cast to float64 to avoid overflow in skewness/std computation
            s64=s.astype(np.float64)
            zeros_frac=(s==0).mean()
            try:
                skew=float(s64.skew())
            except Exception:
                skew=float("nan")
            mn, mx=float(s.min()), float(s.max())
            mean=float(s64.mean())
            std=float(s64.std())
        else:
            zeros_frac=float("nan")
            skew=float("nan")
            mn=mx=mean=std=float("nan")
        rows.append(
            {
                "feature": col,
                "dtype": str(s.dtype),
                "skew": skew,
                "zeros_frac": zeros_frac,
                "min": mn,
                "max": mx,
                "mean": mean,
                "std": std,
            }
        )
    return pd.DataFrame(rows)


def discretization_recommendation(row):
    # categorical columns don't need any numeric transform
    if row["dtype"]=="object":
        return "categorical / no transform"
    if pd.isna(row["skew"]):
        return "unknown — investigate"
    skew=abs(row["skew"])
    zeros=row["zeros_frac"]
    # heavy zero-inflation means equal-frequency bins won't work well
    if zeros>0.5:
        return f"discretize K=5 (>50% zeros: {zeros:.2%})"
    if skew>=5:
        return f"discretize K=5 (skew={skew:.2f})"
    if skew>=1:
        return f"log1p then continuous (skew={skew:.2f})"
    return f"keep continuous (skew={skew:.2f})"


def process_one(name, cfg, log_lines, stats_sections):
    log_lines.append(f"\n## {name}\n")
    print(f"[load] {name}", file=sys.stderr)
    log_lines.append(f"- **Source:** `{cfg['path']}`")
    df=pd.read_csv(cfg["path"], low_memory=False)
    n_orig=len(df)
    log_lines.append(f"- **Original rows:** {n_orig:,}")

    # D4: Drop identifier columns (IP addresses, ports — not useful as features)
    present_idents=[c for c in IDENTIFIER_COLS if c in df.columns]
    df=df.drop(columns=present_idents)
    log_lines.append(f"- **D4 — dropped identifiers:** {present_idents}")

    # D7: Drop columns that are constant across the dataset
    present_const=[c for c in CONSTANT_DROP_COLS if c in df.columns]
    df=df.drop(columns=present_const)
    log_lines.append(f"- **D7 — dropped constant columns:** {present_const}")
    log_lines.append(f"- **Columns after drops:** {df.shape[1]} (expected: 40 — 38 features + Label + Attack)")

    # D1: Stratified subsample to keep class balance intact
    print(f"[subsample] {name}", file=sys.stderr)
    df_sub=stratified_subsample(df, label_col="Label", target_size=SUBSAMPLE_SIZE, seed=RANDOM_SEED)
    log_lines.append(f"- **D1 — subsample size:** {len(df_sub):,} (target: {SUBSAMPLE_SIZE:,})")
    label_dist=df_sub["Label"].value_counts(normalize=True).sort_index()
    log_lines.append(f"- **Label distribution post-subsample:** {dict(label_dist.round(4))}")

    # D6: Cap throughput features to remove extreme outliers
    print(f"[cap-throughput] {name}", file=sys.stderr)
    df_sub, cap_summary=cap_throughput_features(
        df_sub, THROUGHPUT_COLS, THROUGHPUT_CAP_PERCENTILE
    )
    log_lines.append(f"- **D6 — throughput cap at p{THROUGHPUT_CAP_PERCENTILE}:**")
    for c, (cap, n_above) in cap_summary.items():
        log_lines.append(f"  - `{c}`: cap = {cap:.4g}, rows capped = {n_above:,} ({100*n_above/len(df_sub):.3f}%)")

    # D5: Merge rare attack classes into a catch-all "Other" bucket
    merged_attack, n_merged_classes, n_merged_rows=merge_low_freq_attacks(
        df_sub, attack_col="Attack", threshold=LOW_FREQ_ATTACK_THRESHOLD
    )
    df_sub["Attack_original"]=df_sub["Attack"]  # preserve original before overwriting
    df_sub["Attack"]=merged_attack
    log_lines.append(
        f"- **D5 — low-freq attack merge:** {n_merged_classes} classes merged into 'Other' "
        f"({n_merged_rows:,} rows). Original Attack preserved as `Attack_original`."
    )
    attack_dist=df_sub["Attack"].value_counts()
    log_lines.append(f"- **Attack distribution post-merge:**")
    for cls, cnt in attack_dist.items():
        log_lines.append(f"  - {cls}: {cnt:,}")

    # save preprocessed subsample to disk for downstream phases
    out_path=PROCESSED_DIR/f"{name}_subsample.parquet"
    df_sub.to_parquet(out_path, index=False)
    log_lines.append(f"- **Saved:** `{out_path}` ({out_path.stat().st_size/1e6:.1f} MB)")

    # compute per-feature stats to inform discretization decisions
    print(f"[stats] {name}", file=sys.stderr)
    stats=feature_stats(df_sub, exclude_cols=["Label", "Attack", "Attack_original"])
    stats["recommended_representation"]=stats.apply(discretization_recommendation, axis=1)

    stats_sections.append(f"\n## {name}\n")
    stats_sections.append(
        "| Feature | dtype | skew | zeros_frac | min | max | mean | std | Recommended representation |"
    )
    stats_sections.append("|---|---|---|---|---|---|---|---|---|")
    for _, r in stats.iterrows():
        def fmt(v):
            if isinstance(v, float):
                if pd.isna(v):
                    return ""
                if abs(v)>=1e6 or (abs(v)<1e-3 and v!=0):
                    return f"{v:.3e}"
                return f"{v:.4g}"
            return str(v)
        stats_sections.append(
            f"| {r['feature']} | {r['dtype']} | {fmt(r['skew'])} | {fmt(r['zeros_frac'])} | "
            f"{fmt(r['min'])} | {fmt(r['max'])} | {fmt(r['mean'])} | {fmt(r['std'])} | "
            f"{r['recommended_representation']} |"
        )

    print(f"[done] {name}", file=sys.stderr)
    return df_sub


def main():
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    log_lines=[
        "# Phase 1 Preprocessing Log",
        "",
        f"Generated {datetime.utcnow().isoformat()}Z by `src/phase1_preprocess.py`.",
        f"Random seed: **{RANDOM_SEED}** (pinned).",
        f"Subsample size target: **{SUBSAMPLE_SIZE:,}** rows per dataset, stratified by `Label`.",
        f"Low-frequency attack threshold (D5): **{LOW_FREQ_ATTACK_THRESHOLD:,}** samples.",
        f"Identifier columns dropped (D4): **{IDENTIFIER_COLS}**.",
        f"Throughput features capped at p{THROUGHPUT_CAP_PERCENTILE} (D6): **{THROUGHPUT_COLS}**.",
        f"Constant columns dropped (D7): **{CONSTANT_DROP_COLS}**.",
        "",
    ]
    stats_sections=[
        "# Phase 1 Feature Statistics",
        "",
        f"Generated {datetime.utcnow().isoformat()}Z by `src/phase1_preprocess.py`.",
        "",
        "Per-feature statistics on the 500K stratified subsample of each dataset, "
        "after D6 (throughput capping) and D7 (constant-column drop).",
        "",
        "Discretization rules (project_brief.md Section 4):",
        "- skew < 1 → keep continuous",
        "- 1 ≤ skew < 5 → log1p then continuous",
        "- skew ≥ 5 OR zeros_frac > 0.5 → discretize K=5 equal-frequency",
        "- object dtype → categorical / no transform",
        "",
    ]

    for name, cfg in DATASETS.items():
        process_one(name, cfg, log_lines, stats_sections)

    LOG_PATH.write_text("\n".join(log_lines))
    STATS_PATH.write_text("\n".join(stats_sections))
    print(f"[done] log: {LOG_PATH}", file=sys.stderr)
    print(f"[done] stats: {STATS_PATH}", file=sys.stderr)


if __name__=="__main__":
    main()
