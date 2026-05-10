# Phase 4 Step 2 — Synthetic Data Sampling Log: nf-unsw-nb15-v2

Generated 2026-05-10T15:17:48.902171Z by `src/phase4_sample_synthetic.py`.

## Configuration
- Dataset: `nf-unsw-nb15-v2`
- BN source: `/home/pg708/ml/results/phase4/ablations/54_cap7/parametric_bns/nf-unsw-nb15-v2_bn.pkl`
- Sample size (D25): 500,000
- Random seed: 42
- Sampling method: pgmpy `BayesianModelSampling.forward_sample`

## Timing
- Sampling time: 34.6s (0.6 min)

## Distribution checks
- Real Label distribution: {0: np.float64(0.9602), 1: np.float64(0.0398)}
- Synthetic Label distribution: {0: np.float64(0.8925), 1: np.float64(0.1075)}
- Mean L1 marginal distance across 38 features: 0.1058

### Top-10 features by L1 marginal distance (real vs synthetic)

| Feature | L1 distance |
|---|---|
| `TCP_WIN_MAX_OUT` | 0.3817 |
| `OUT_PKTS` | 0.3410 |
| `NUM_PKTS_256_TO_512_BYTES` | 0.3358 |
| `L7_PROTO` | 0.2751 |
| `NUM_PKTS_UP_TO_128_BYTES` | 0.2678 |
| `IN_BYTES` | 0.2495 |
| `IN_PKTS` | 0.2388 |
| `NUM_PKTS_128_TO_256_BYTES` | 0.2322 |
| `SRC_TO_DST_AVG_THROUGHPUT` | 0.2255 |
| `SRC_TO_DST_SECOND_BYTES` | 0.1990 |

## Outputs
- `/home/pg708/ml/results/phase4/ablations/54_cap7/synthetic_data/nf-unsw-nb15-v2_synthetic.parquet` (5.3 MB)