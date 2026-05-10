# Phase 4 Step 2 — Synthetic Data Sampling Log: nf-unsw-nb15-v2

Generated 2026-05-10T15:30:47.007205Z by `src/phase4_sample_synthetic.py`.

## Configuration
- Dataset: `nf-unsw-nb15-v2`
- BN source: `/home/pg708/ml/results/phase4/ablations/55_labelp10/parametric_bns/nf-unsw-nb15-v2_bn.pkl`
- Sample size (D25): 500,000
- Random seed: 42
- Sampling method: pgmpy `BayesianModelSampling.forward_sample`

## Timing
- Sampling time: 29.9s (0.5 min)

## Distribution checks
- Real Label distribution: {0: np.float64(0.9602), 1: np.float64(0.0398)}
- Synthetic Label distribution: {0: np.float64(0.6383), 1: np.float64(0.3617)}
- Mean L1 marginal distance across 38 features: 0.1219

### Top-10 features by L1 marginal distance (real vs synthetic)

| Feature | L1 distance |
|---|---|
| `TCP_WIN_MAX_OUT` | 0.4692 |
| `SRC_TO_DST_AVG_THROUGHPUT` | 0.3941 |
| `NUM_PKTS_UP_TO_128_BYTES` | 0.3538 |
| `IN_PKTS` | 0.3447 |
| `OUT_PKTS` | 0.3387 |
| `IN_BYTES` | 0.2722 |
| `NUM_PKTS_256_TO_512_BYTES` | 0.2672 |
| `MAX_IP_PKT_LEN` | 0.2663 |
| `SRC_TO_DST_SECOND_BYTES` | 0.2556 |
| `LONGEST_FLOW_PKT` | 0.2439 |

## Outputs
- `/home/pg708/ml/results/phase4/ablations/55_labelp10/synthetic_data/nf-unsw-nb15-v2_synthetic.parquet` (5.2 MB)