# Phase 4 Ablation 5.3 — Continuous-Feature Classifier Baseline

Generated 2026-05-10T15:07:31.891628Z by `src/phase4_ablation_53_continuous.py`.

## Method

Train RandomForest + HistGradientBoosting on the **continuous (pre-discretization)** features
for each dataset, using the SAME protocol as Step 3 self-test:

- 80/20 train/test split, `random_state=0`
- `class_weight='balanced'`
- 10 seeds varying classifier `random_state`

Compare F1 mean to the existing discretized self-test results from
`results/phase4/classifier_results.json`.

## Results

| Dataset | Classifier | Continuous F1 (mean ± std) | Discretized F1 | Discretization loss |
|---|---|---|---|---|
| nf-cse-cic-ids2018-v2 | HistGradientBoosting | 0.9809 ± 0.0002 | 0.9699 ± 0.0002 | +1.10 pp |
| nf-cse-cic-ids2018-v2 | RandomForest | 0.9767 ± 0.0002 | 0.9700 ± 0.0002 | +0.68 pp |
| nf-unsw-nb15-v2 | HistGradientBoosting | 0.9507 ± 0.0005 | 0.9401 ± 0.0012 | +1.06 pp |
| nf-unsw-nb15-v2 | RandomForest | 0.9616 ± 0.0004 | 0.9451 ± 0.0004 | +1.65 pp |

### AUC comparison

| Dataset | Classifier | Continuous AUC | Discretized AUC | AUC loss |
|---|---|---|---|---|
| nf-cse-cic-ids2018-v2 | HistGradientBoosting | 0.9918 | 0.9892 | +0.26 pp |
| nf-cse-cic-ids2018-v2 | RandomForest | 0.9847 | 0.9867 | -0.21 pp |
| nf-unsw-nb15-v2 | HistGradientBoosting | 0.9996 | 0.9996 | +0.01 pp |
| nf-unsw-nb15-v2 | RandomForest | 0.9996 | 0.9993 | +0.03 pp |

## Compute
- 40 trainings in 144.5s (2.4 min)
- Mean per-training: 3.6s