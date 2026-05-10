# Phase 4 Step 2 — Synthetic Data Sampling Log: nf-cse-cic-ids2018-v2

Generated 2026-05-10T15:18:26.968620Z by `src/phase4_sample_synthetic.py`.

## Configuration
- Dataset: `nf-cse-cic-ids2018-v2`
- BN source: `/home/pg708/ml/results/phase4/ablations/54_cap7/parametric_bns/nf-cse-cic-ids2018-v2_bn.pkl`
- Sample size (D25): 500,000
- Random seed: 42
- Sampling method: pgmpy `BayesianModelSampling.forward_sample`

## Timing
- Sampling time: 35.1s (0.6 min)

## Distribution checks
- Real Label distribution: {0: np.float64(0.8805), 1: np.float64(0.1195)}
- Synthetic Label distribution: {0: np.float64(0.9055), 1: np.float64(0.0945)}
- Mean L1 marginal distance across 38 features: 0.0812

### Top-10 features by L1 marginal distance (real vs synthetic)

| Feature | L1 distance |
|---|---|
| `SERVER_TCP_FLAGS` | 0.3262 |
| `LONGEST_FLOW_PKT` | 0.3016 |
| `OUT_PKTS` | 0.2966 |
| `L7_PROTO` | 0.2515 |
| `NUM_PKTS_UP_TO_128_BYTES` | 0.2450 |
| `SRC_TO_DST_SECOND_BYTES` | 0.2256 |
| `IN_BYTES` | 0.2119 |
| `IN_PKTS` | 0.2081 |
| `NUM_PKTS_256_TO_512_BYTES` | 0.2038 |
| `MAX_IP_PKT_LEN` | 0.1712 |

## Outputs
- `/home/pg708/ml/results/phase4/ablations/54_cap7/synthetic_data/nf-cse-cic-ids2018-v2_synthetic.parquet` (5.1 MB)