# Phase 4 Step 1 — Parametric BN Build Log: nf-unsw-nb15-v2

Generated 2026-05-10T15:29:26.364562Z by `src/phase4_build_parametric_bn.py`.

## Configuration
- Dataset: `nf-unsw-nb15-v2`
- HC threshold (D16): 0.8
- Max feature parents (D32): 5
- Label parents (D33): 10
- Bootstrap fits used: 50

## Structure summary
- Consensus skeleton size: 197
- Feature->feature edges after D32 cap: 97
- Label edges (D33): 10
- Total directed edges in BN: 107
- Total nodes (features + Label): 39
- Isolated feature nodes: 1
- Cycles broken: 0

## D33: Label parents (by sklearn mutual_info_classif)

| Rank | Feature | MI score |
|---|---|---|
| 1 | `MIN_TTL` | 0.1449 (Label parent) |
| 2 | `MAX_TTL` | 0.1449 (Label parent) |
| 3 | `SERVER_TCP_FLAGS` | 0.0316 (Label parent) |
| 4 | `TCP_WIN_MAX_IN` | 0.0267 (Label parent) |
| 5 | `TCP_WIN_MAX_OUT` | 0.0265 (Label parent) |
| 6 | `OUT_PKTS` | 0.0204 (Label parent) |
| 7 | `NUM_PKTS_UP_TO_128_BYTES` | 0.0182 (Label parent) |
| 8 | `DST_TO_SRC_AVG_THROUGHPUT` | 0.0169 (Label parent) |
| 9 | `DST_TO_SRC_SECOND_BYTES` | 0.0169 (Label parent) |
| 10 | `OUT_BYTES` | 0.0167 (Label parent) |

## D32: capped feature nodes

| Child | In-degree (before / after) |
|---|---|
| `MAX_IP_PKT_LEN` | 24 / 5 |
| `SRC_TO_DST_AVG_THROUGHPUT` | 20 / 5 |
| `L7_PROTO` | 9 / 5 |
| `TCP_WIN_MAX_OUT` | 8 / 5 |
| `NUM_PKTS_128_TO_256_BYTES` | 8 / 5 |
| `DST_TO_SRC_AVG_THROUGHPUT` | 10 / 5 |
| `SRC_TO_DST_SECOND_BYTES` | 11 / 5 |
| `NUM_PKTS_UP_TO_128_BYTES` | 10 / 5 |
| `TCP_WIN_MAX_IN` | 14 / 5 |
| `IN_BYTES` | 10 / 5 |
| `IN_PKTS` | 9 / 5 |
| `LONGEST_FLOW_PKT` | 24 / 5 |
| `NUM_PKTS_256_TO_512_BYTES` | 8 / 5 |

## Isolated nodes
- `NUM_PKTS_512_TO_1024_BYTES`

## Validation
- All 39 CPDs estimated and pass normalization check

## Outputs
- `/home/pg708/ml/results/phase4/ablations/55_labelp10/parametric_bns/nf-unsw-nb15-v2_bn.pkl` — pickled pgmpy DiscreteBayesianNetwork (with Label)
- `/home/pg708/ml/results/phase4/ablations/55_labelp10/parametric_bns/nf-unsw-nb15-v2_structure.json` — structure summary JSON