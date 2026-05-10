# Phase 4 Step 3 — Classifier Training Log

Generated 2026-05-07T02:25:35.344301Z by `src/phase4_train_classifiers.py`.

## Configuration
- Total trainings: 160
- Seeds per scenario: 10
- Classifiers (D23): RandomForest, HistGradientBoosting
- class_weight: 'balanced' for both
- Train/test split (D29): 80/20 fixed at random_state=0
- Total elapsed: 504.5s (8.4 min)
- Mean per-training: 3.2s

## Aggregate metrics (mean across 10 seeds)

| Source | Target | Src Kind | Tgt Kind | Classifier | F1 (mean ± std) | AUC (mean ± std) | Accuracy |
|---|---|---|---|---|---|---|---|
| nf-cse-cic-ids2018-v2 | nf-cse-cic-ids2018-v2 | real | real | HistGradientBoosting | 0.9699 ± 0.0002 | 0.9892 ± 0.0001 | 0.9929 |
| nf-cse-cic-ids2018-v2 | nf-cse-cic-ids2018-v2 | real | real | RandomForest | 0.9700 ± 0.0002 | 0.9867 ± 0.0000 | 0.9930 |
| nf-cse-cic-ids2018-v2 | nf-cse-cic-ids2018-v2 | real | synth | HistGradientBoosting | 0.4018 ± 0.0157 | 0.7337 ± 0.0091 | 0.8580 |
| nf-cse-cic-ids2018-v2 | nf-cse-cic-ids2018-v2 | real | synth | RandomForest | 0.2471 ± 0.0111 | 0.7474 ± 0.0067 | 0.9148 |
| nf-cse-cic-ids2018-v2 | nf-unsw-nb15-v2 | real | real | HistGradientBoosting | 0.0013 ± 0.0007 | 0.4340 ± 0.0733 | 0.9430 |
| nf-cse-cic-ids2018-v2 | nf-unsw-nb15-v2 | real | real | RandomForest | 0.0000 ± 0.0000 | 0.2515 ± 0.0470 | 0.9601 |
| nf-cse-cic-ids2018-v2 | nf-unsw-nb15-v2 | real | synth | HistGradientBoosting | 0.0296 ± 0.0067 | 0.5262 ± 0.0239 | 0.8603 |
| nf-cse-cic-ids2018-v2 | nf-unsw-nb15-v2 | real | synth | RandomForest | 0.0000 ± 0.0000 | 0.3338 ± 0.0178 | 0.8982 |
| nf-unsw-nb15-v2 | nf-cse-cic-ids2018-v2 | real | real | HistGradientBoosting | 0.1636 ± 0.0477 | 0.4557 ± 0.0204 | 0.5024 |
| nf-unsw-nb15-v2 | nf-cse-cic-ids2018-v2 | real | real | RandomForest | 0.0126 ± 0.0002 | 0.4246 ± 0.0428 | 0.6612 |
| nf-unsw-nb15-v2 | nf-cse-cic-ids2018-v2 | real | synth | HistGradientBoosting | 0.1171 ± 0.0089 | 0.4413 ± 0.0044 | 0.5531 |
| nf-unsw-nb15-v2 | nf-cse-cic-ids2018-v2 | real | synth | RandomForest | 0.0702 ± 0.0091 | 0.4476 ± 0.0076 | 0.6644 |
| nf-unsw-nb15-v2 | nf-unsw-nb15-v2 | real | real | HistGradientBoosting | 0.9401 ± 0.0012 | 0.9996 ± 0.0000 | 0.9949 |
| nf-unsw-nb15-v2 | nf-unsw-nb15-v2 | real | real | RandomForest | 0.9451 ± 0.0004 | 0.9993 ± 0.0001 | 0.9954 |
| nf-unsw-nb15-v2 | nf-unsw-nb15-v2 | real | synth | HistGradientBoosting | 0.5872 ± 0.0059 | 0.8512 ± 0.0024 | 0.9054 |
| nf-unsw-nb15-v2 | nf-unsw-nb15-v2 | real | synth | RandomForest | 0.5017 ± 0.0101 | 0.9102 ± 0.0020 | 0.9216 |