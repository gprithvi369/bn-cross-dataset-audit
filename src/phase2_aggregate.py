"""
Phase 2 final step: aggregate bootstrap fits into noise calibration metrics.

Reads all results/phase2/bootstrap/<dataset>/bootstrap_NNN.json files and
computes the D12 metrics (per phase2_design_decisions.md):
  - Edge presence frequency (how often each edge appears across bootstraps)
  - Skeleton SHD distribution (pairwise edit distance between bootstrap skeletons)
  - High-confidence edge count (edges in >=80% of bootstraps)
  - AHD diagnostic (directional disagreement, secondary)

Outputs:
  - results/phase2/calibration_log.md  (human-readable summary, locks Phase 3 thresholds)
  - results/phase2/edge_frequencies.json (per-dataset, every (u,v) -> frequency)
  - results/phase2/per_bootstrap_summary.json (per-fit edge counts, density, timing)

Per locked thresholds:
  - High-confidence edge: present in >=80% of bootstraps (pre-committed)
  - Skeleton SHD reported as mean +/- std across all pairs
"""

import json
from pathlib import Path
from itertools import combinations
from collections import Counter
from datetime import datetime
import sys

HC_THRESHOLD = 0.80  # pre-committed: edges in >=80% of bootstraps are "high-confidence"

ROOT = Path("/home/pg708/ml/results/phase2/bootstrap")
OUT_DIR = Path("/home/pg708/ml/results/phase2")
DATASETS = ["nf-unsw-nb15-v2", "nf-cse-cic-ids2018-v2"]


def load_bootstrap_results(dataset_dir):
    """Load all bootstrap_*.json files. Returns list of dicts (one per fit)."""
    fits = []
    for path in sorted(dataset_dir.glob("bootstrap_*.json")):
        try:
            with open(path) as f:
                fits.append(json.load(f))
        except Exception as e:
            print(f"[warn] failed to read {path}: {e}", file=sys.stderr)
    return fits


def edge_set(fit):
    """Extract skeleton edges as a frozenset of frozensets (unordered pairs)."""
    return {frozenset(e) for e in fit["structure"]["skeleton_edges"]}


def directed_set(fit):
    """Extract directed edges as set of (u, v) tuples (preserving direction)."""
    return {tuple(e) for e in fit["structure"]["directed_edges"]}


def compute_metrics(fits, dataset_name):
    """Compute all D12 metrics for one dataset's bootstrap collection."""
    B = len(fits)
    print(f"\n=== {dataset_name}: B={B} fits ===", file=sys.stderr)

    if B == 0:
        return None

    # Edge presence frequency (skeleton)
    edge_counter = Counter()
    for fit in fits:
        for e in edge_set(fit):
            edge_counter[e] += 1
    edge_frequencies = {
        # Use sorted-tuple-as-string as key (JSON-serializable)
        " | ".join(sorted(e)): count / B
        for e, count in edge_counter.items()
    }

    # High-confidence edges
    hc_edges = [e for e, freq in edge_frequencies.items() if freq >= HC_THRESHOLD]
    n_hc = len(hc_edges)

    # Edge frequency distribution (for histogram-style summary)
    freq_buckets = {"100%": 0, "90-99%": 0, "80-89%": 0, "50-79%": 0, "20-49%": 0, "<20%": 0}
    for freq in edge_frequencies.values():
        if freq == 1.0:
            freq_buckets["100%"] += 1
        elif freq >= 0.90:
            freq_buckets["90-99%"] += 1
        elif freq >= 0.80:
            freq_buckets["80-89%"] += 1
        elif freq >= 0.50:
            freq_buckets["50-79%"] += 1
        elif freq >= 0.20:
            freq_buckets["20-49%"] += 1
        else:
            freq_buckets["<20%"] += 1

    # Pairwise skeleton SHD: |A symmetric_difference B| for each fit pair
    skel_sets = [edge_set(fit) for fit in fits]
    pairwise_shd = []
    for i, j in combinations(range(B), 2):
        shd = len(skel_sets[i].symmetric_difference(skel_sets[j]))
        pairwise_shd.append(shd)
    n_pairs = len(pairwise_shd)
    shd_mean = sum(pairwise_shd) / n_pairs if n_pairs else 0
    shd_var = sum((s - shd_mean) ** 2 for s in pairwise_shd) / n_pairs if n_pairs else 0
    shd_std = shd_var ** 0.5
    shd_min = min(pairwise_shd) if pairwise_shd else 0
    shd_max = max(pairwise_shd) if pairwise_shd else 0

    # AHD diagnostic: pairwise directional Hamming distance
    # For each pair of fits, count edges that exist in both skeletons but with
    # different orientation (or one directed, one undirected)
    dir_sets = [directed_set(fit) for fit in fits]
    pairwise_ahd = []
    for i, j in combinations(range(B), 2):
        common_skeleton = skel_sets[i] & skel_sets[j]
        # For each common skeleton edge, check if directed-edge sets agree
        ahd = 0
        for e in common_skeleton:
            u, v = list(e)
            in_i = (u, v) in dir_sets[i] or (v, u) in dir_sets[i]
            in_j = (u, v) in dir_sets[j] or (v, u) in dir_sets[j]
            # Same orientation iff (u,v) in both, or (v,u) in both, or both have both
            i_directions = ((u, v) in dir_sets[i], (v, u) in dir_sets[i])
            j_directions = ((u, v) in dir_sets[j], (v, u) in dir_sets[j])
            if i_directions != j_directions:
                ahd += 1
        pairwise_ahd.append(ahd)
    ahd_mean = sum(pairwise_ahd) / len(pairwise_ahd) if pairwise_ahd else 0

    # Per-fit summary
    per_fit = []
    for fit in fits:
        s = fit["structure"]
        per_fit.append({
            "seed": fit["config"]["seed"],
            "n_skeleton_edges": s["n_skeleton_edges"],
            "n_oriented": s["n_oriented"],
            "n_undirected": s["n_undirected"],
            "density": s["density"],
            "fit_hours": fit["timing"]["fit_hours"],
        })

    return {
        "dataset": dataset_name,
        "B": B,
        "edge_frequencies": edge_frequencies,
        "high_confidence_edges": sorted(hc_edges),
        "n_high_confidence_edges": n_hc,
        "freq_buckets": freq_buckets,
        "skeleton_shd": {
            "n_pairs": n_pairs,
            "mean": shd_mean,
            "std": shd_std,
            "min": shd_min,
            "max": shd_max,
        },
        "ahd_mean": ahd_mean,
        "per_fit": per_fit,
        "n_total_unique_edges": len(edge_frequencies),
    }


def write_calibration_log(metrics_per_dataset):
    """Write the human-readable calibration log."""
    lines = [
        "# Phase 2 — Bootstrap Calibration Log",
        "",
        f"Generated {datetime.utcnow().isoformat()}Z by `src/phase2_aggregate.py`.",
        "",
        f"**Pre-committed high-confidence threshold:** edges present in "
        f"≥{HC_THRESHOLD:.0%} of bootstraps (locked before aggregation per Artifact 1).",
        "",
    ]
    for m in metrics_per_dataset:
        if m is None:
            continue
        lines.append(f"\n## {m['dataset']}\n")
        lines.append(f"- **B (completed bootstrap fits):** {m['B']}")
        lines.append(f"- **Total unique edges seen across all bootstraps:** {m['n_total_unique_edges']}")
        lines.append(f"- **High-confidence edges (≥80% frequency):** {m['n_high_confidence_edges']}")

        # Per-fit summary stats
        densities = [f["density"] for f in m["per_fit"]]
        n_skel = [f["n_skeleton_edges"] for f in m["per_fit"]]
        hours = [f["fit_hours"] for f in m["per_fit"]]
        lines.append(f"")
        lines.append(f"### Per-fit summary stats")
        lines.append(f"- Skeleton edge count: mean={sum(n_skel)/len(n_skel):.1f}, "
                     f"min={min(n_skel)}, max={max(n_skel)}")
        lines.append(f"- Density: mean={sum(densities)/len(densities):.1%}, "
                     f"min={min(densities):.1%}, max={max(densities):.1%}")
        lines.append(f"- Fit hours: mean={sum(hours)/len(hours):.1f}, "
                     f"min={min(hours):.1f}, max={max(hours):.1f}")

        # Edge frequency distribution
        lines.append(f"")
        lines.append(f"### Edge frequency distribution")
        lines.append(f"| Frequency bucket | Edge count |")
        lines.append(f"|---|---|")
        for bucket, count in m["freq_buckets"].items():
            lines.append(f"| {bucket} | {count} |")

        # Skeleton SHD
        shd = m["skeleton_shd"]
        lines.append(f"")
        lines.append(f"### Skeleton SHD (pairwise across {shd['n_pairs']} fit pairs)")
        lines.append(f"- **Mean SHD:** {shd['mean']:.2f}")
        lines.append(f"- **Std SHD:** {shd['std']:.2f}")
        lines.append(f"- **Range:** [{shd['min']}, {shd['max']}]")
        lines.append(f"")
        lines.append(f"_Interpretation: average pair of bootstrap fits differs by "
                     f"{shd['mean']:.1f} edges. This is the **within-dataset noise floor.**_")

        # AHD
        lines.append(f"")
        lines.append(f"### AHD diagnostic")
        lines.append(f"- Mean directional disagreement (over common skeleton edges): {m['ahd_mean']:.2f}")

    # Cross-dataset implications
    if len(metrics_per_dataset) >= 2 and all(m is not None for m in metrics_per_dataset):
        m1, m2 = metrics_per_dataset[0], metrics_per_dataset[1]
        lines.append(f"\n## Phase 3 implications: locked thresholds")
        lines.append(f"")
        lines.append(f"Based on within-dataset noise floors:")
        lines.append(f"- **{m1['dataset']}:** mean skeleton SHD = "
                     f"{m1['skeleton_shd']['mean']:.2f} ± {m1['skeleton_shd']['std']:.2f}")
        lines.append(f"- **{m2['dataset']}:** mean skeleton SHD = "
                     f"{m2['skeleton_shd']['mean']:.2f} ± {m2['skeleton_shd']['std']:.2f}")
        lines.append(f"")
        avg_floor = (m1['skeleton_shd']['mean'] + m2['skeleton_shd']['mean']) / 2
        lines.append(f"**Cross-dataset SHD signal threshold:** to claim cross-dataset "
                     f"structural agreement is meaningful (above noise), the cross-dataset "
                     f"SHD must be **clearly above** the average within-dataset floor of "
                     f"~{avg_floor:.0f}. Concretely: cross-dataset SHD < {avg_floor:.0f} would "
                     f"mean structures are *as similar* as bootstrap replicates of the same data.")
        lines.append(f"")
        lines.append(f"**High-confidence edge agreement metric:** for Phase 3, we will compare "
                     f"the high-confidence edge sets between datasets. Pre-committed metric: "
                     f"Jaccard similarity of high-confidence edges.")
        lines.append(f"- {m1['dataset']} has {m1['n_high_confidence_edges']} HC edges")
        lines.append(f"- {m2['dataset']} has {m2['n_high_confidence_edges']} HC edges")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    log_path = OUT_DIR / "calibration_log.md"
    log_path.write_text("\n".join(lines))
    print(f"[written] {log_path}", file=sys.stderr)
    return log_path


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    metrics = []
    for ds in DATASETS:
        ds_dir = ROOT / ds
        fits = load_bootstrap_results(ds_dir)
        m = compute_metrics(fits, ds)
        metrics.append(m)

    # Write calibration log
    write_calibration_log(metrics)

    # Save edge frequencies as JSON for downstream use
    edge_freq_out = {}
    for m in metrics:
        if m is not None:
            edge_freq_out[m["dataset"]] = m["edge_frequencies"]
    with open(OUT_DIR / "edge_frequencies.json", "w") as f:
        json.dump(edge_freq_out, f, indent=2)
    print(f"[written] {OUT_DIR / 'edge_frequencies.json'}", file=sys.stderr)

    # Save per-bootstrap summary
    summary_out = {}
    for m in metrics:
        if m is not None:
            summary_out[m["dataset"]] = m["per_fit"]
    with open(OUT_DIR / "per_bootstrap_summary.json", "w") as f:
        json.dump(summary_out, f, indent=2)
    print(f"[written] {OUT_DIR / 'per_bootstrap_summary.json'}", file=sys.stderr)


if __name__ == "__main__":
    main()
