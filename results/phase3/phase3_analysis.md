# Phase 3 — Cross-Dataset BN Structure Comparison (Line 1)

Generated 2026-05-07T00:19:47.776199Z by `src/phase3_analyze.py`.

## Overview

Comparing high-confidence Bayesian network structures learned independently
on **nf-unsw-nb15-v2** (B=50 bootstrap fits) and
**nf-cse-cic-ids2018-v2** (B=48 bootstrap fits).

Strict edge matching (same node-pair). Verdict thresholds were locked
before computation per D18 (`results/phase3/phase3_design_decisions.md`).

## Primary metrics (consensus graphs, D17)

- **Consensus graph sizes:** UNSW 197 edges, CIC 255 edges
- **Edges shared (in both consensus):** 106
- **Edges only in UNSW consensus:** 91
- **Edges only in CIC consensus:** 149
- **Union size:** 346

### Jaccard similarity
`Jaccard = 106 / 346 = `**0.3064**

### Skeleton SHD between consensus graphs
**SHD = 240** edges in symmetric difference

### Comparison to within-dataset noise floors (Phase 2 calibration)

- **nf-unsw-nb15-v2:** mean within-floor SHD = 93.88 +/- 16.56
- **nf-cse-cic-ids2018-v2:** mean within-floor SHD = 101.67 +/- 22.97
- **Average within-floor:** 97.77 +/- 19.77
- **Cross-dataset SHD (240) vs avg floor (97.8):** substantially ABOVE floor

## All-pairs cross-dataset diagnostic (D15-C)

Computed across all 2400 (UNSW bootstrap × CIC bootstrap) pairs.

- **All-pairs cross SHD:** mean 243.19 +/- 16.41 (range [185, 287])
- **All-pairs cross Jaccard:** mean 0.4401 +/- 0.0393

_Compare:_
- Within-UNSW SHD: 93.9 +/- 16.6
- Within-CIC SHD: 101.7 +/- 23.0
- **Cross-dataset SHD: 243.2 +/- 16.4**

If cross > within, structures are *less similar* across datasets than within. If cross ~ within, datasets share substantial structural backbone.

## Per-edge agreement breakdown (D19)

- **High-confidence in BOTH datasets:** 106 edges (shared backbone)
- **High-confidence only in UNSW:** 91 edges
- **High-confidence only in CIC:** 149 edges
- **Observed in some bootstraps but not HC anywhere:** 228
- **Total unique edges observed across both datasets:** 574

## Line 1 verdict (per D18 thresholds, locked before computation)

### **Limited / dataset-specific structure**

Jaccard=0.306 (vs threshold 0.40) OR SHD=240 is substantially above noise floor (97.8 +/- 19.8). Each dataset's stable BN structure is largely its own.

### Thresholds applied
- **Jaccard strong threshold:** >= 0.70
- **Jaccard moderate threshold:** >= 0.40
- **SHD within-floor tolerance:** within +/-2.0sigma of average floor

These thresholds were committed to `results/phase3/phase3_design_decisions.md`
and into git **before** any cross-dataset computation, defending against
post-hoc adjustment.

## Files written
- `results/phase3/jaccard_and_shd.json` — primary metric values
- `results/phase3/all_pairs_shd.json` — D15-C diagnostic distribution
- `results/phase3/edge_agreement.json` — per-edge agreement breakdown (full edge lists)
