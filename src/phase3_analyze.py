"""
Phase 3 analysis: cross-dataset BN structure comparison (Line 1).

Per locked design decisions in results/phase3/phase3_design_decisions.md:
  - D15: consensus-graph (B) primary + all-pairs (C) diagnostic, strict matching
  - D16: consensus = edges with bootstrap freq >= 0.80 per dataset
  - D17: Jaccard, SHD, noise-floor comparison
  - D18: verdict thresholds (LOCKED BEFORE COMPUTATION)
        Strong:  Jaccard >= 0.70 AND SHD < within-floor
        Moderate: Jaccard 0.40-0.70 AND SHD ~within-floor (within +/-2sigma)
        Limited:  Jaccard < 0.40 OR SHD substantially above floor (>2sigma)
  - D19: per-edge agreement breakdown
  - D20: outputs (analysis md, jaccard/shd json, all-pairs json, edge agreement json)

Inputs:
  - results/phase2/bootstrap/<dataset>/bootstrap_NNN.json (98 fits)
  - results/phase2/edge_frequencies.json
  - results/phase2/calibration_log.md (for documented within-floor stats)

Outputs:
  - results/phase3/phase3_analysis.md
  - results/phase3/jaccard_and_shd.json
  - results/phase3/all_pairs_shd.json
  - results/phase3/edge_agreement.json
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from itertools import product

HC_THRESHOLD = 0.80  # Locked in Phase 2 (D16)

ROOT = Path("/home/pg708/ml")
PHASE2_BOOTSTRAP = ROOT / "results/phase2/bootstrap"
PHASE2_AGG = ROOT / "results/phase2"
PHASE3_OUT = ROOT / "results/phase3"

DATASETS = ["nf-unsw-nb15-v2", "nf-cse-cic-ids2018-v2"]

# D18 verdict thresholds (LOCKED BEFORE COMPUTATION)
JACCARD_STRONG = 0.70
JACCARD_MODERATE = 0.40
SHD_WITHIN_TOL_SIGMA = 2.0  # SHD ~within-floor means within +/-2sigma


def load_bootstrap_skeletons(dataset_dir):
    """Return list of frozensets of frozensets (each = one fit's skeleton)."""
    skeletons = []
    for path in sorted(dataset_dir.glob("bootstrap_*.json")):
        with open(path) as f:
            r = json.load(f)
        skel = {frozenset(e) for e in r["structure"]["skeleton_edges"]}
        skeletons.append(skel)
    return skeletons


def consensus_graph(skeletons, threshold=HC_THRESHOLD):
    """Build consensus skeleton: edges in >= threshold fraction of fits."""
    if not skeletons:
        return set()
    B = len(skeletons)
    edge_counts = {}
    for skel in skeletons:
        for e in skel:
            edge_counts[e] = edge_counts.get(e, 0) + 1
    return {e for e, c in edge_counts.items() if c / B >= threshold}


def jaccard(set_a, set_b):
    if not set_a and not set_b:
        return 1.0
    return len(set_a & set_b) / len(set_a | set_b)


def shd(set_a, set_b):
    """Skeleton SHD = symmetric difference size."""
    return len(set_a ^ set_b)


def main():
    PHASE3_OUT.mkdir(parents=True, exist_ok=True)

    print("[load] Phase 2 bootstrap collections", file=sys.stderr)
    skel_per_ds = {}
    for ds in DATASETS:
        skels = load_bootstrap_skeletons(PHASE2_BOOTSTRAP / ds)
        skel_per_ds[ds] = skels
        print(f"  {ds}: B={len(skels)}", file=sys.stderr)

    # ---- D16: build consensus graphs ----
    print("[compute] consensus graphs (>=80% bootstrap freq)", file=sys.stderr)
    consensus = {ds: consensus_graph(skel_per_ds[ds]) for ds in DATASETS}
    for ds in DATASETS:
        print(f"  {ds} consensus: {len(consensus[ds])} edges", file=sys.stderr)

    # ---- D17 primary metrics ----
    a, b = consensus[DATASETS[0]], consensus[DATASETS[1]]
    j_consensus = jaccard(a, b)
    shd_consensus = shd(a, b)
    intersection = a & b
    only_a = a - b
    only_b = b - a
    union = a | b
    print(f"\n[primary] Jaccard(consensus): {j_consensus:.4f}", file=sys.stderr)
    print(f"[primary] SHD(consensus): {shd_consensus}", file=sys.stderr)
    print(f"  shared edges (in both consensus graphs): {len(intersection)}", file=sys.stderr)
    print(f"  only in {DATASETS[0]}: {len(only_a)}", file=sys.stderr)
    print(f"  only in {DATASETS[1]}: {len(only_b)}", file=sys.stderr)

    # ---- Within-dataset noise floors (recompute for self-containment) ----
    from itertools import combinations
    print("\n[compute] within-dataset noise floors", file=sys.stderr)
    floor = {}
    for ds in DATASETS:
        skels = skel_per_ds[ds]
        n = len(skels)
        pairs_shd = [shd(skels[i], skels[j]) for i, j in combinations(range(n), 2)]
        m = sum(pairs_shd) / len(pairs_shd)
        v = sum((s - m) ** 2 for s in pairs_shd) / len(pairs_shd)
        sd = v ** 0.5
        floor[ds] = {"mean": m, "std": sd, "min": min(pairs_shd), "max": max(pairs_shd), "n_pairs": len(pairs_shd)}
        print(f"  {ds}: SHD = {m:.2f} +/- {sd:.2f}", file=sys.stderr)

    # ---- D15-C: all-pairs cross-dataset SHD ----
    print("\n[compute] all-pairs cross-dataset SHD", file=sys.stderr)
    skels_a = skel_per_ds[DATASETS[0]]
    skels_b = skel_per_ds[DATASETS[1]]
    cross_pairs_shd = [shd(sa, sb) for sa, sb in product(skels_a, skels_b)]
    cross_pairs_jaccard = [jaccard(sa, sb) for sa, sb in product(skels_a, skels_b)]
    n_cross_pairs = len(cross_pairs_shd)
    cross_shd_mean = sum(cross_pairs_shd) / n_cross_pairs
    cross_shd_var = sum((s - cross_shd_mean) ** 2 for s in cross_pairs_shd) / n_cross_pairs
    cross_shd_std = cross_shd_var ** 0.5
    cross_jacc_mean = sum(cross_pairs_jaccard) / n_cross_pairs
    cross_jacc_var = sum((j - cross_jacc_mean) ** 2 for j in cross_pairs_jaccard) / n_cross_pairs
    cross_jacc_std = cross_jacc_var ** 0.5
    print(f"  cross SHD: mean={cross_shd_mean:.2f} +/- {cross_shd_std:.2f} "
          f"(n_pairs={n_cross_pairs})", file=sys.stderr)
    print(f"  cross Jaccard: mean={cross_jacc_mean:.4f} +/- {cross_jacc_std:.4f}", file=sys.stderr)

    # ---- D19: per-edge agreement ----
    print("\n[compute] per-edge agreement breakdown", file=sys.stderr)
    # Edge frequencies per dataset
    edge_freq = {}
    for ds in DATASETS:
        skels = skel_per_ds[ds]
        B = len(skels)
        counts = {}
        for skel in skels:
            for e in skel:
                counts[e] = counts.get(e, 0) + 1
        edge_freq[ds] = {e: c / B for e, c in counts.items()}
    # Union of all edges
    all_edges = set(edge_freq[DATASETS[0]].keys()) | set(edge_freq[DATASETS[1]].keys())
    hc_a = {e for e in edge_freq[DATASETS[0]] if edge_freq[DATASETS[0]][e] >= HC_THRESHOLD}
    hc_b = {e for e in edge_freq[DATASETS[1]] if edge_freq[DATASETS[1]][e] >= HC_THRESHOLD}
    breakdown = {
        "hc_in_both": len(hc_a & hc_b),
        "hc_only_in_unsw": len(hc_a - hc_b),
        "hc_only_in_cic": len(hc_b - hc_a),
        "observed_in_either_not_hc_anywhere": len((all_edges - hc_a - hc_b)),
        "total_unique_edges_observed": len(all_edges),
    }
    print(f"  HC in both datasets: {breakdown['hc_in_both']}", file=sys.stderr)
    print(f"  HC only in UNSW: {breakdown['hc_only_in_unsw']}", file=sys.stderr)
    print(f"  HC only in CIC: {breakdown['hc_only_in_cic']}", file=sys.stderr)
    print(f"  observed but not HC in either: {breakdown['observed_in_either_not_hc_anywhere']}", file=sys.stderr)

    # ---- D18: apply verdict thresholds ----
    floor_unsw = floor[DATASETS[0]]
    floor_cic = floor[DATASETS[1]]
    smaller_floor_mean = min(floor_unsw["mean"], floor_cic["mean"])
    avg_floor_mean = (floor_unsw["mean"] + floor_cic["mean"]) / 2
    avg_floor_std = (floor_unsw["std"] + floor_cic["std"]) / 2

    shd_below_floor = shd_consensus < smaller_floor_mean
    shd_within_floor_2sigma = abs(shd_consensus - avg_floor_mean) <= SHD_WITHIN_TOL_SIGMA * avg_floor_std
    shd_substantially_above = shd_consensus > avg_floor_mean + SHD_WITHIN_TOL_SIGMA * avg_floor_std

    if j_consensus >= JACCARD_STRONG and shd_below_floor:
        verdict = "Strong shared structure"
        verdict_reasoning = (
            f"Jaccard={j_consensus:.3f} >= 0.70 AND SHD={shd_consensus} < "
            f"smaller within-dataset floor ({smaller_floor_mean:.1f}). "
            f"The two consensus graphs are AS SIMILAR or MORE SIMILAR to each "
            f"other than typical bootstrap pairs of the same dataset are."
        )
    elif j_consensus >= JACCARD_MODERATE and shd_within_floor_2sigma:
        verdict = "Moderate shared structure"
        verdict_reasoning = (
            f"Jaccard={j_consensus:.3f} in [0.40, 0.70] AND SHD={shd_consensus} "
            f"is within +/-2sigma of average within-dataset floor "
            f"({avg_floor_mean:.1f} +/- {avg_floor_std:.1f}). Some structural "
            f"backbone is shared across datasets, but disagreement is "
            f"comparable to within-dataset bootstrap noise."
        )
    elif j_consensus < JACCARD_MODERATE or shd_substantially_above:
        verdict = "Limited / dataset-specific structure"
        verdict_reasoning = (
            f"Jaccard={j_consensus:.3f} (vs threshold 0.40) OR SHD={shd_consensus} "
            f"is substantially above noise floor ({avg_floor_mean:.1f} +/- "
            f"{avg_floor_std:.1f}). Each dataset's stable BN structure is "
            f"largely its own."
        )
    else:
        verdict = "Borderline / mixed signal"
        verdict_reasoning = (
            f"Jaccard={j_consensus:.3f}, SHD={shd_consensus}, floor="
            f"{avg_floor_mean:.1f} +/- {avg_floor_std:.1f}. Metrics straddle "
            f"D18 verdict categories. Reporting as borderline rather than "
            f"forcing a category."
        )

    print(f"\n[verdict] {verdict}", file=sys.stderr)
    print(f"  {verdict_reasoning}", file=sys.stderr)

    # ---- Write outputs ----
    print("\n[write] outputs", file=sys.stderr)

    # Convert frozenset edges to sorted-list strings for JSON
    def edge_to_str(e):
        return " | ".join(sorted(e))

    jaccard_shd_out = {
        "consensus_jaccard": j_consensus,
        "consensus_shd": shd_consensus,
        "consensus_size_unsw": len(a),
        "consensus_size_cic": len(b),
        "intersection_size": len(intersection),
        "only_unsw": len(only_a),
        "only_cic": len(only_b),
        "union_size": len(union),
        "within_dataset_floors": floor,
        "verdict": verdict,
        "verdict_reasoning": verdict_reasoning,
        "thresholds_applied": {
            "JACCARD_STRONG": JACCARD_STRONG,
            "JACCARD_MODERATE": JACCARD_MODERATE,
            "SHD_WITHIN_TOL_SIGMA": SHD_WITHIN_TOL_SIGMA,
        },
    }
    (PHASE3_OUT / "jaccard_and_shd.json").write_text(json.dumps(jaccard_shd_out, indent=2))

    all_pairs_out = {
        "n_cross_pairs": n_cross_pairs,
        "cross_shd": {
            "mean": cross_shd_mean,
            "std": cross_shd_std,
            "min": min(cross_pairs_shd),
            "max": max(cross_pairs_shd),
            "values": cross_pairs_shd,
        },
        "cross_jaccard": {
            "mean": cross_jacc_mean,
            "std": cross_jacc_std,
            "min": min(cross_pairs_jaccard),
            "max": max(cross_pairs_jaccard),
            "values": cross_pairs_jaccard,
        },
    }
    (PHASE3_OUT / "all_pairs_shd.json").write_text(json.dumps(all_pairs_out, indent=2))

    edge_agreement_out = {
        "breakdown": breakdown,
        "hc_in_both_edges": sorted(edge_to_str(e) for e in (hc_a & hc_b)),
        "hc_only_in_unsw_edges": sorted(edge_to_str(e) for e in (hc_a - hc_b)),
        "hc_only_in_cic_edges": sorted(edge_to_str(e) for e in (hc_b - hc_a)),
    }
    (PHASE3_OUT / "edge_agreement.json").write_text(json.dumps(edge_agreement_out, indent=2))

    # ---- Analysis markdown ----
    lines = [
        "# Phase 3 — Cross-Dataset BN Structure Comparison (Line 1)",
        "",
        f"Generated {datetime.utcnow().isoformat()}Z by `src/phase3_analyze.py`.",
        "",
        "## Overview",
        "",
        "Comparing high-confidence Bayesian network structures learned independently",
        f"on **{DATASETS[0]}** (B={len(skel_per_ds[DATASETS[0]])} bootstrap fits) and",
        f"**{DATASETS[1]}** (B={len(skel_per_ds[DATASETS[1]])} bootstrap fits).",
        "",
        "Strict edge matching (same node-pair). Verdict thresholds were locked",
        "before computation per D18 (`results/phase3/phase3_design_decisions.md`).",
        "",
        "## Primary metrics (consensus graphs, D17)",
        "",
        f"- **Consensus graph sizes:** UNSW {len(a)} edges, CIC {len(b)} edges",
        f"- **Edges shared (in both consensus):** {len(intersection)}",
        f"- **Edges only in UNSW consensus:** {len(only_a)}",
        f"- **Edges only in CIC consensus:** {len(only_b)}",
        f"- **Union size:** {len(union)}",
        "",
        f"### Jaccard similarity",
        f"`Jaccard = {len(intersection)} / {len(union)} = `**{j_consensus:.4f}**",
        "",
        f"### Skeleton SHD between consensus graphs",
        f"**SHD = {shd_consensus}** edges in symmetric difference",
        "",
        "### Comparison to within-dataset noise floors (Phase 2 calibration)",
        "",
        f"- **{DATASETS[0]}:** mean within-floor SHD = {floor_unsw['mean']:.2f} +/- {floor_unsw['std']:.2f}",
        f"- **{DATASETS[1]}:** mean within-floor SHD = {floor_cic['mean']:.2f} +/- {floor_cic['std']:.2f}",
        f"- **Average within-floor:** {avg_floor_mean:.2f} +/- {avg_floor_std:.2f}",
        f"- **Cross-dataset SHD ({shd_consensus}) vs avg floor ({avg_floor_mean:.1f}):** "
        f"{'BELOW floor (more similar than typical bootstrap pair)' if shd_below_floor else ('within +/-2sigma of floor' if shd_within_floor_2sigma else 'substantially ABOVE floor')}",
        "",
        "## All-pairs cross-dataset diagnostic (D15-C)",
        "",
        f"Computed across all {n_cross_pairs} (UNSW bootstrap × CIC bootstrap) pairs.",
        "",
        f"- **All-pairs cross SHD:** mean {cross_shd_mean:.2f} +/- {cross_shd_std:.2f} "
        f"(range [{min(cross_pairs_shd)}, {max(cross_pairs_shd)}])",
        f"- **All-pairs cross Jaccard:** mean {cross_jacc_mean:.4f} +/- {cross_jacc_std:.4f}",
        "",
        "_Compare:_",
        f"- Within-UNSW SHD: {floor_unsw['mean']:.1f} +/- {floor_unsw['std']:.1f}",
        f"- Within-CIC SHD: {floor_cic['mean']:.1f} +/- {floor_cic['std']:.1f}",
        f"- **Cross-dataset SHD: {cross_shd_mean:.1f} +/- {cross_shd_std:.1f}**",
        "",
        "If cross > within, structures are *less similar* across datasets than within. "
        "If cross ~ within, datasets share substantial structural backbone.",
        "",
        "## Per-edge agreement breakdown (D19)",
        "",
        f"- **High-confidence in BOTH datasets:** {breakdown['hc_in_both']} edges (shared backbone)",
        f"- **High-confidence only in UNSW:** {breakdown['hc_only_in_unsw']} edges",
        f"- **High-confidence only in CIC:** {breakdown['hc_only_in_cic']} edges",
        f"- **Observed in some bootstraps but not HC anywhere:** {breakdown['observed_in_either_not_hc_anywhere']}",
        f"- **Total unique edges observed across both datasets:** {breakdown['total_unique_edges_observed']}",
        "",
        "## Line 1 verdict (per D18 thresholds, locked before computation)",
        "",
        f"### **{verdict}**",
        "",
        verdict_reasoning,
        "",
        "### Thresholds applied",
        f"- **Jaccard strong threshold:** >= 0.70",
        f"- **Jaccard moderate threshold:** >= 0.40",
        f"- **SHD within-floor tolerance:** within +/-{SHD_WITHIN_TOL_SIGMA}sigma of average floor",
        "",
        "These thresholds were committed to `results/phase3/phase3_design_decisions.md`",
        "and into git **before** any cross-dataset computation, defending against",
        "post-hoc adjustment.",
        "",
        "## Files written",
        "- `results/phase3/jaccard_and_shd.json` — primary metric values",
        "- `results/phase3/all_pairs_shd.json` — D15-C diagnostic distribution",
        "- `results/phase3/edge_agreement.json` — per-edge agreement breakdown (full edge lists)",
        "",
    ]
    (PHASE3_OUT / "phase3_analysis.md").write_text("\n".join(lines))

    print(f"\n[done] all outputs written to {PHASE3_OUT}", file=sys.stderr)


if __name__ == "__main__":
    main()
