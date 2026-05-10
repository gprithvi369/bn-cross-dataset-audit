# Phase 4 Ablation 5.4 — Within-Fidelity Comparison (cap7)

Generated 2026-05-10T15:20:00.844200Z by `src/phase4_ablation_54_train.py`.

## Comparison: production (cap=5) vs ablation

| Dataset | Classifier | Real-self F1 | Cap=5 synth F1 | cap7 synth F1 | Drop@cap=5 | Drop@cap7 | Recovery |
|---|---|---|---|---|---|---|---|
| nf-cse-cic-ids2018-v2 | HistGradientBoosting | 0.9699 | 0.4018 | 0.3591 ± 0.0120 | +56.81 pp | +61.08 pp | -4.27 pp |
| nf-cse-cic-ids2018-v2 | RandomForest | 0.9700 | 0.2471 | 0.2052 ± 0.0115 | +72.29 pp | +76.48 pp | -4.19 pp |
| nf-unsw-nb15-v2 | HistGradientBoosting | 0.9401 | 0.5872 | 0.5896 ± 0.0068 | +35.30 pp | +35.05 pp | +0.24 pp |
| nf-unsw-nb15-v2 | RandomForest | 0.9451 | 0.5017 | 0.4926 ± 0.0099 | +44.34 pp | +45.25 pp | -0.91 pp |

**Recovery = ablation_synth_f1 - production_synth_f1**.
Positive = relaxing the cap helped fidelity. Negative = relaxing made it worse.

## Compute
- 40 trainings in 91.7s (1.5 min)