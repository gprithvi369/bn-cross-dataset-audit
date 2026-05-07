# Phase 4 Step 1 — Parametric BN Build Log: nf-unsw-nb15-v2

Generated 2026-05-07T01:41:02.632960Z by `src/phase4_build_parametric_bn.py`.

## Configuration
- Dataset: `nf-unsw-nb15-v2`
- HC threshold (D16): 0.8
- Max parents (D32): 5
- Bootstrap fits used: 50
- CPD estimator: BayesianEstimator, Dirichlet prior, pseudo_counts=1 (Laplace, D22)

## Structure summary
- Consensus skeleton size (>=80% freq): 197
- Edges after orientation: 197
- Edges after D32 cap: 97
- Total edges dropped by cap: 100
- Nodes with capped parent sets: 13
- Max in-degree before cap: 24
- Max in-degree after cap: 5
- Isolated nodes (no consensus edges): 1
- Cycles broken (orientation + cap): 0

### Nodes with capped parent sets

| Child node | In-degree before | In-degree after | Top-5 kept | Lowest dropped |
|---|---|---|---|---|
| `TCP_WIN_MAX_OUT` | 8 | 5 | RETRANSMITTED_OUT_PKTS(1.00), RETRANSMITTED_IN_PKTS(1.00), RETRANSMITTED_IN_BYTES(1.00)... | NUM_PKTS_1024_TO_1514_BYTES(0.92) |
| `NUM_PKTS_128_TO_256_BYTES` | 8 | 5 | SERVER_TCP_FLAGS(1.00), CLIENT_TCP_FLAGS(1.00), RETRANSMITTED_OUT_PKTS(0.98)... | RETRANSMITTED_IN_BYTES(0.96) |
| `IN_PKTS` | 9 | 5 | DURATION_IN(1.00), CLIENT_TCP_FLAGS(1.00), SERVER_TCP_FLAGS(1.00)... | NUM_PKTS_UP_TO_128_BYTES(0.98) |
| `MAX_IP_PKT_LEN` | 24 | 5 | TCP_WIN_MAX_OUT(1.00), RETRANSMITTED_OUT_PKTS(1.00), TCP_FLAGS(1.00)... | RETRANSMITTED_IN_BYTES(1.00) |
| `NUM_PKTS_256_TO_512_BYTES` | 8 | 5 | RETRANSMITTED_IN_PKTS(1.00), RETRANSMITTED_OUT_PKTS(1.00), CLIENT_TCP_FLAGS(0.96)... | SERVER_TCP_FLAGS(0.94) |
| `LONGEST_FLOW_PKT` | 24 | 5 | CLIENT_TCP_FLAGS(1.00), NUM_PKTS_128_TO_256_BYTES(1.00), SERVER_TCP_FLAGS(1.00)... | OUT_BYTES(1.00) |
| `TCP_WIN_MAX_IN` | 14 | 5 | RETRANSMITTED_OUT_PKTS(1.00), RETRANSMITTED_IN_PKTS(1.00), SERVER_TCP_FLAGS(1.00)... | TCP_FLAGS(1.00) |
| `NUM_PKTS_UP_TO_128_BYTES` | 10 | 5 | RETRANSMITTED_OUT_PKTS(1.00), SHORTEST_FLOW_PKT(1.00), RETRANSMITTED_IN_PKTS(1.00)... | CLIENT_TCP_FLAGS(1.00) |
| `SRC_TO_DST_SECOND_BYTES` | 11 | 5 | RETRANSMITTED_OUT_PKTS(1.00), IN_PKTS(1.00), CLIENT_TCP_FLAGS(1.00)... | DURATION_IN(1.00) |
| `SRC_TO_DST_AVG_THROUGHPUT` | 20 | 5 | CLIENT_TCP_FLAGS(1.00), DST_TO_SRC_SECOND_BYTES(1.00), SERVER_TCP_FLAGS(1.00)... | SHORTEST_FLOW_PKT(1.00) |
| `IN_BYTES` | 10 | 5 | IN_PKTS(1.00), RETRANSMITTED_OUT_PKTS(1.00), SHORTEST_FLOW_PKT(1.00)... | RETRANSMITTED_IN_PKTS(1.00) |
| `DST_TO_SRC_AVG_THROUGHPUT` | 10 | 5 | RETRANSMITTED_IN_BYTES(1.00), RETRANSMITTED_OUT_PKTS(1.00), FLOW_DURATION_MILLISECONDS(1.00)... | OUT_BYTES(1.00) |
| `L7_PROTO` | 9 | 5 | DURATION_IN(1.00), DST_TO_SRC_SECOND_BYTES(1.00), DURATION_OUT(0.98)... | RETRANSMITTED_OUT_PKTS(0.80) |

### Isolated nodes
- `NUM_PKTS_512_TO_1024_BYTES`

## Validation
- All 38 CPDs estimated and pass normalization check

## Outputs
- `/home/pg708/ml/results/phase4/parametric_bns/nf-unsw-nb15-v2_bn.pkl` — pickled pgmpy DiscreteBayesianNetwork
- `/home/pg708/ml/results/phase4/parametric_bns/nf-unsw-nb15-v2_structure.json` — structure summary JSON