# Phase 4 Ablation 5.4 — Within-Fidelity Comparison (labelp10)

Generated 2026-05-10T15:32:53.716150Z by `src/phase4_ablation_54_train.py`.

## Comparison: production (cap=5) vs ablation

| Dataset | Classifier | Real-self F1 | Cap=5 synth F1 | labelp10 synth F1 | Drop@cap=5 | Drop@labelp10 | Recovery |
|---|---|---|---|---|---|---|---|
| nf-cse-cic-ids2018-v2 | HistGradientBoosting | 0.9699 | 0.4018 | 0.2946 ± 0.0228 | +56.81 pp | +67.53 pp | -10.72 pp |
| nf-cse-cic-ids2018-v2 | RandomForest | 0.9700 | 0.2471 | 0.0377 ± 0.0013 | +72.29 pp | +93.23 pp | -20.94 pp |
| nf-unsw-nb15-v2 | HistGradientBoosting | 0.9401 | 0.5872 | 0.2774 ± 0.0066 | +35.30 pp | +66.28 pp | -30.98 pp |
| nf-unsw-nb15-v2 | RandomForest | 0.9451 | 0.5017 | 0.1639 ± 0.0072 | +44.34 pp | +78.12 pp | -33.78 pp |

**Recovery = ablation_synth_f1 - production_synth_f1**.
Positive = relaxing the cap helped fidelity. Negative = relaxing made it worse.

## Compute
- 40 trainings in 91.4s (1.5 min)