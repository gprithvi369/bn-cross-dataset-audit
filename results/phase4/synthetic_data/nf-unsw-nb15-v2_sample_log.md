# Phase 4 Step 2 — Synthetic Data Sampling Log: nf-unsw-nb15-v2

Generated 2026-05-07T02:06:35.936111Z by `src/phase4_sample_synthetic.py`.

## Configuration
- Dataset: `nf-unsw-nb15-v2`
- BN source: `/home/pg708/ml/results/phase4/parametric_bns/nf-unsw-nb15-v2_bn.pkl`
- Sample size (D25): 500,000
- Random seed: 42
- Sampling method: pgmpy `BayesianModelSampling.forward_sample`

## Timing
- Sampling time: 27.3s (0.5 min)

## Distribution checks
- Real Label distribution: {0: np.float64(0.9602), 1: np.float64(0.0398)}
- Synthetic Label distribution: {0: np.float64(0.8983), 1: np.float64(0.1017)}
- Mean L1 marginal distance across 38 features: 0.1205

### Top-10 features by L1 marginal distance (real vs synthetic)

| Feature | L1 distance |
|---|---|
| `TCP_WIN_MAX_OUT` | 0.4684 |
| `NUM_PKTS_UP_TO_128_BYTES` | 0.3540 |
| `IN_PKTS` | 0.3439 |
| `OUT_PKTS` | 0.3391 |
| `LONGEST_FLOW_PKT` | 0.3112 |
| `MAX_IP_PKT_LEN` | 0.2931 |
| `IN_BYTES` | 0.2723 |
| `NUM_PKTS_256_TO_512_BYTES` | 0.2644 |
| `SRC_TO_DST_AVG_THROUGHPUT` | 0.2619 |
| `TCP_WIN_MAX_IN` | 0.2471 |

## Outputs
- `/home/pg708/ml/results/phase4/synthetic_data/nf-unsw-nb15-v2_synthetic.parquet` (5.3 MB)