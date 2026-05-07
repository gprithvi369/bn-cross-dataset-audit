# Phase 4 Step 2 — Synthetic Data Sampling Log: nf-cse-cic-ids2018-v2

Generated 2026-05-07T02:06:28.448483Z by `src/phase4_sample_synthetic.py`.

## Configuration
- Dataset: `nf-cse-cic-ids2018-v2`
- BN source: `/home/pg708/ml/results/phase4/parametric_bns/nf-cse-cic-ids2018-v2_bn.pkl`
- Sample size (D25): 500,000
- Random seed: 42
- Sampling method: pgmpy `BayesianModelSampling.forward_sample`

## Timing
- Sampling time: 27.7s (0.5 min)

## Distribution checks
- Real Label distribution: {0: np.float64(0.8805), 1: np.float64(0.1195)}
- Synthetic Label distribution: {0: np.float64(0.9037), 1: np.float64(0.0963)}
- Mean L1 marginal distance across 38 features: 0.0777

### Top-10 features by L1 marginal distance (real vs synthetic)

| Feature | L1 distance |
|---|---|
| `MAX_IP_PKT_LEN` | 0.5227 |
| `SRC_TO_DST_AVG_THROUGHPUT` | 0.3379 |
| `SERVER_TCP_FLAGS` | 0.3032 |
| `LONGEST_FLOW_PKT` | 0.2507 |
| `SRC_TO_DST_SECOND_BYTES` | 0.2227 |
| `NUM_PKTS_256_TO_512_BYTES` | 0.2025 |
| `IN_BYTES` | 0.1752 |
| `NUM_PKTS_UP_TO_128_BYTES` | 0.1619 |
| `OUT_PKTS` | 0.1509 |
| `IN_PKTS` | 0.1228 |

## Outputs
- `/home/pg708/ml/results/phase4/synthetic_data/nf-cse-cic-ids2018-v2_synthetic.parquet` (5.1 MB)