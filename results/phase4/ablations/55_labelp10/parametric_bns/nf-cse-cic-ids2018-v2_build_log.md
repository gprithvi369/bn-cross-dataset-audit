# Phase 4 Step 1 — Parametric BN Build Log: nf-cse-cic-ids2018-v2

Generated 2026-05-10T15:30:12.502461Z by `src/phase4_build_parametric_bn.py`.

## Configuration
- Dataset: `nf-cse-cic-ids2018-v2`
- HC threshold (D16): 0.8
- Max feature parents (D32): 5
- Label parents (D33): 10
- Bootstrap fits used: 48

## Structure summary
- Consensus skeleton size: 255
- Feature->feature edges after D32 cap: 95
- Label edges (D33): 10
- Total directed edges in BN: 105
- Total nodes (features + Label): 39
- Isolated feature nodes: 1
- Cycles broken: 0

## D33: Label parents (by sklearn mutual_info_classif)

| Rank | Feature | MI score |
|---|---|---|
| 1 | `FLOW_DURATION_MILLISECONDS` | 0.2199 (Label parent) |
| 2 | `DURATION_IN` | 0.2083 (Label parent) |
| 3 | `DURATION_OUT` | 0.1742 (Label parent) |
| 4 | `SERVER_TCP_FLAGS` | 0.1532 (Label parent) |
| 5 | `L7_PROTO` | 0.1527 (Label parent) |
| 6 | `LONGEST_FLOW_PKT` | 0.1076 (Label parent) |
| 7 | `MAX_IP_PKT_LEN` | 0.1076 (Label parent) |
| 8 | `TCP_WIN_MAX_IN` | 0.1048 (Label parent) |
| 9 | `NUM_PKTS_UP_TO_128_BYTES` | 0.0996 (Label parent) |
| 10 | `OUT_PKTS` | 0.0975 (Label parent) |

## D32: capped feature nodes

| Child | In-degree (before / after) |
|---|---|
| `L7_PROTO` | 27 / 5 |
| `NUM_PKTS_128_TO_256_BYTES` | 16 / 5 |
| `OUT_PKTS` | 17 / 5 |
| `SERVER_TCP_FLAGS` | 7 / 5 |
| `IN_PKTS` | 16 / 5 |
| `SRC_TO_DST_AVG_THROUGHPUT` | 36 / 5 |
| `NUM_PKTS_UP_TO_128_BYTES` | 20 / 5 |
| `LONGEST_FLOW_PKT` | 18 / 5 |
| `MAX_IP_PKT_LEN` | 20 / 5 |
| `TCP_WIN_MAX_OUT` | 15 / 5 |
| `DST_TO_SRC_AVG_THROUGHPUT` | 16 / 5 |
| `IN_BYTES` | 8 / 5 |
| `CLIENT_TCP_FLAGS` | 9 / 5 |

## Isolated nodes
- `SHORTEST_FLOW_PKT`

## Validation
- All 39 CPDs estimated and pass normalization check

## Outputs
- `/home/pg708/ml/results/phase4/ablations/55_labelp10/parametric_bns/nf-cse-cic-ids2018-v2_bn.pkl` — pickled pgmpy DiscreteBayesianNetwork (with Label)
- `/home/pg708/ml/results/phase4/ablations/55_labelp10/parametric_bns/nf-cse-cic-ids2018-v2_structure.json` — structure summary JSON