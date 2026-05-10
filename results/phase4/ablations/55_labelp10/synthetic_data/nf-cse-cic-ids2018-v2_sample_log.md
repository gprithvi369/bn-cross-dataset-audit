# Phase 4 Step 2 — Synthetic Data Sampling Log: nf-cse-cic-ids2018-v2

Generated 2026-05-10T15:31:20.020743Z by `src/phase4_sample_synthetic.py`.

## Configuration
- Dataset: `nf-cse-cic-ids2018-v2`
- BN source: `/home/pg708/ml/results/phase4/ablations/55_labelp10/parametric_bns/nf-cse-cic-ids2018-v2_bn.pkl`
- Sample size (D25): 500,000
- Random seed: 42
- Sampling method: pgmpy `BayesianModelSampling.forward_sample`

## Timing
- Sampling time: 30.0s (0.5 min)

## Distribution checks
- Real Label distribution: {0: np.float64(0.8805), 1: np.float64(0.1195)}
- Synthetic Label distribution: {0: np.float64(0.6717), 1: np.float64(0.3283)}
- Mean L1 marginal distance across 38 features: 0.0998

### Top-10 features by L1 marginal distance (real vs synthetic)

| Feature | L1 distance |
|---|---|
| `MAX_IP_PKT_LEN` | 0.5537 |
| `LONGEST_FLOW_PKT` | 0.4865 |
| `L7_PROTO` | 0.3305 |
| `SERVER_TCP_FLAGS` | 0.3026 |
| `NUM_PKTS_UP_TO_128_BYTES` | 0.2984 |
| `SRC_TO_DST_AVG_THROUGHPUT` | 0.2683 |
| `OUT_PKTS` | 0.2493 |
| `NUM_PKTS_256_TO_512_BYTES` | 0.2035 |
| `SRC_TO_DST_SECOND_BYTES` | 0.1997 |
| `IN_BYTES` | 0.1856 |

## Outputs
- `/home/pg708/ml/results/phase4/ablations/55_labelp10/synthetic_data/nf-cse-cic-ids2018-v2_synthetic.parquet` (5.1 MB)