# Phase 4 Step 1 — Parametric BN Build Log: nf-cse-cic-ids2018-v2

Generated 2026-05-07T01:41:02.992517Z by `src/phase4_build_parametric_bn.py`.

## Configuration
- Dataset: `nf-cse-cic-ids2018-v2`
- HC threshold (D16): 0.8
- Max parents (D32): 5
- Bootstrap fits used: 48
- CPD estimator: BayesianEstimator, Dirichlet prior, pseudo_counts=1 (Laplace, D22)

## Structure summary
- Consensus skeleton size (>=80% freq): 255
- Edges after orientation: 255
- Edges after D32 cap: 95
- Total edges dropped by cap: 160
- Nodes with capped parent sets: 13
- Max in-degree before cap: 36
- Max in-degree after cap: 5
- Isolated nodes (no consensus edges): 1
- Cycles broken (orientation + cap): 0

### Nodes with capped parent sets

| Child node | In-degree before | In-degree after | Top-5 kept | Lowest dropped |
|---|---|---|---|---|
| `SERVER_TCP_FLAGS` | 7 | 5 | NUM_PKTS_1024_TO_1514_BYTES(1.00), MIN_TTL(1.00), RETRANSMITTED_OUT_PKTS(1.00)... | RETRANSMITTED_IN_BYTES(0.88) |
| `IN_PKTS` | 16 | 5 | ICMP_TYPE(1.00), NUM_PKTS_1024_TO_1514_BYTES(1.00), NUM_PKTS_512_TO_1024_BYTES(1.00)... | ICMP_IPV4_TYPE(1.00) |
| `LONGEST_FLOW_PKT` | 18 | 5 | ICMP_IPV4_TYPE(1.00), NUM_PKTS_1024_TO_1514_BYTES(1.00), DURATION_IN(1.00)... | NUM_PKTS_512_TO_1024_BYTES(1.00) |
| `MAX_IP_PKT_LEN` | 20 | 5 | ICMP_IPV4_TYPE(1.00), LONGEST_FLOW_PKT(1.00), OUT_PKTS(1.00)... | ICMP_TYPE(1.00) |
| `OUT_PKTS` | 17 | 5 | DST_TO_SRC_AVG_THROUGHPUT(1.00), L7_PROTO(1.00), MAX_TTL(1.00)... | DURATION_OUT(0.96) |
| `DST_TO_SRC_AVG_THROUGHPUT` | 16 | 5 | DST_TO_SRC_SECOND_BYTES(1.00), TCP_FLAGS(1.00), RETRANSMITTED_OUT_BYTES(1.00)... | NUM_PKTS_1024_TO_1514_BYTES(1.00) |
| `L7_PROTO` | 27 | 5 | DST_TO_SRC_SECOND_BYTES(1.00), NUM_PKTS_512_TO_1024_BYTES(1.00), TCP_WIN_MAX_OUT(1.00)... | DURATION_OUT(1.00) |
| `IN_BYTES` | 8 | 5 | MIN_IP_PKT_LEN(1.00), FLOW_DURATION_MILLISECONDS(0.96), DST_TO_SRC_SECOND_BYTES(0.96)... | OUT_BYTES(0.90) |
| `SRC_TO_DST_AVG_THROUGHPUT` | 36 | 5 | DURATION_IN(1.00), MIN_IP_PKT_LEN(1.00), DNS_TTL_ANSWER(1.00)... | RETRANSMITTED_IN_PKTS(1.00) |
| `TCP_WIN_MAX_OUT` | 15 | 5 | MIN_TTL(1.00), MAX_TTL(1.00), DURATION_OUT(1.00)... | RETRANSMITTED_OUT_BYTES(1.00) |
| `NUM_PKTS_128_TO_256_BYTES` | 16 | 5 | DURATION_IN(1.00), NUM_PKTS_1024_TO_1514_BYTES(1.00), RETRANSMITTED_OUT_PKTS(1.00)... | CLIENT_TCP_FLAGS(1.00) |
| `NUM_PKTS_UP_TO_128_BYTES` | 20 | 5 | ICMP_IPV4_TYPE(1.00), MIN_TTL(1.00), RETRANSMITTED_IN_PKTS(1.00)... | DURATION_OUT(1.00) |
| `CLIENT_TCP_FLAGS` | 9 | 5 | RETRANSMITTED_OUT_PKTS(1.00), MIN_TTL(1.00), RETRANSMITTED_IN_PKTS(1.00)... | RETRANSMITTED_IN_BYTES(1.00) |

### Isolated nodes
- `SHORTEST_FLOW_PKT`

## Validation
- All 38 CPDs estimated and pass normalization check

## Outputs
- `/home/pg708/ml/results/phase4/parametric_bns/nf-cse-cic-ids2018-v2_bn.pkl` — pickled pgmpy DiscreteBayesianNetwork
- `/home/pg708/ml/results/phase4/parametric_bns/nf-cse-cic-ids2018-v2_structure.json` — structure summary JSON