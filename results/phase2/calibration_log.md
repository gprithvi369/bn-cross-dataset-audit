# Phase 2 — Bootstrap Calibration Log

Generated 2026-05-06T14:49:32.507485Z by `src/phase2_aggregate.py`.

**Pre-committed high-confidence threshold:** edges present in ≥80% of bootstraps (locked before aggregation per Artifact 1).


## nf-unsw-nb15-v2

- **B (completed bootstrap fits):** 50
- **Total unique edges seen across all bootstraps:** 430
- **High-confidence edges (≥80% frequency):** 197

### Per-fit summary stats
- Skeleton edge count: mean=278.6, min=237, max=315
- Density: mean=39.6%, min=33.7%, max=44.8%
- Fit hours: mean=18.0, min=15.4, max=21.0

### Edge frequency distribution
| Frequency bucket | Edge count |
|---|---|
| 100% | 107 |
| 90-99% | 60 |
| 80-89% | 30 |
| 50-79% | 92 |
| 20-49% | 67 |
| <20% | 74 |

### Skeleton SHD (pairwise across 1225 fit pairs)
- **Mean SHD:** 93.88
- **Std SHD:** 16.56
- **Range:** [42, 143]

_Interpretation: average pair of bootstrap fits differs by 93.9 edges. This is the **within-dataset noise floor.**_

### AHD diagnostic
- Mean directional disagreement (over common skeleton edges): 14.48

## nf-cse-cic-ids2018-v2

- **B (completed bootstrap fits):** 48
- **Total unique edges seen across all bootstraps:** 527
- **High-confidence edges (≥80% frequency):** 255

### Per-fit summary stats
- Skeleton edge count: mean=347.4, min=266, max=386
- Density: mean=49.4%, min=37.8%, max=54.9%
- Fit hours: mean=29.4, min=20.7, max=41.3

### Edge frequency distribution
| Frequency bucket | Edge count |
|---|---|
| 100% | 142 |
| 90-99% | 68 |
| 80-89% | 45 |
| 50-79% | 112 |
| 20-49% | 48 |
| <20% | 112 |

### Skeleton SHD (pairwise across 1128 fit pairs)
- **Mean SHD:** 101.67
- **Std SHD:** 22.97
- **Range:** [33, 173]

_Interpretation: average pair of bootstrap fits differs by 101.7 edges. This is the **within-dataset noise floor.**_

### AHD diagnostic
- Mean directional disagreement (over common skeleton edges): 14.60

## Phase 3 implications: locked thresholds

Based on within-dataset noise floors:
- **nf-unsw-nb15-v2:** mean skeleton SHD = 93.88 ± 16.56
- **nf-cse-cic-ids2018-v2:** mean skeleton SHD = 101.67 ± 22.97

**Cross-dataset SHD signal threshold:** to claim cross-dataset structural agreement is meaningful (above noise), the cross-dataset SHD must be **clearly above** the average within-dataset floor of ~98. Concretely: cross-dataset SHD < 98 would mean structures are *as similar* as bootstrap replicates of the same data.

**High-confidence edge agreement metric:** for Phase 3, we will compare the high-confidence edge sets between datasets. Pre-committed metric: Jaccard similarity of high-confidence edges.
- nf-unsw-nb15-v2 has 197 HC edges
- nf-cse-cic-ids2018-v2 has 255 HC edges