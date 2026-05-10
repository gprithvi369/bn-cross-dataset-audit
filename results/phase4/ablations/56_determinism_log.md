# Phase 4 Ablation 5.6 — Deterministic-Dependency Audit

Generated 2026-05-10T14:48:29.224604Z by `src/phase4_ablation_56_determinism.py`.

## Method

For each high-confidence consensus edge {X, Y} (bootstrap freq >= 0.8),
compute conditional entropy ratios on the 500K-row discretized data:

- `ratio(X | Y) = H(X | Y) / H(X)`
- `ratio(Y | X) = H(Y | X) / H(Y)`

An edge is classified as **deterministic** if `min(ratio(X|Y), ratio(Y|X)) < 0.1`,
meaning the lower-entropy direction nearly determines the other.

## Results

| Dataset | Consensus edges | Deterministic | Fraction |
|---|---|---|---|
| nf-unsw-nb15-v2 | 197 | 9 | 4.6% |
| nf-cse-cic-ids2018-v2 | 255 | 6 | 2.4% |

### nf-unsw-nb15-v2 — top deterministic edges

| Edge | Bootstrap freq | min ratio | Direction |
|---|---|---|---|
| DURATION_IN ↔ FLOW_DURATION_MILLISECONDS | 1.00 | 0.0343 | DURATION_IN -> FLOW_DURATION_MILLISECONDS (determinism) |
| DNS_QUERY_ID ↔ DNS_QUERY_TYPE | 1.00 | 0.0007 | DNS_QUERY_ID -> DNS_QUERY_TYPE (determinism) |
| ICMP_IPV4_TYPE ↔ ICMP_TYPE | 1.00 | 0.0003 | ICMP_TYPE -> ICMP_IPV4_TYPE (determinism) |
| MAX_TTL ↔ MIN_TTL | 1.00 | 0.0000 | MIN_TTL -> MAX_TTL (determinism) |
| DURATION_OUT ↔ FLOW_DURATION_MILLISECONDS | 1.00 | 0.0595 | DURATION_OUT -> FLOW_DURATION_MILLISECONDS (determinism) |
| LONGEST_FLOW_PKT ↔ MAX_IP_PKT_LEN | 1.00 | 0.0000 | MAX_IP_PKT_LEN -> LONGEST_FLOW_PKT (determinism) |
| DST_TO_SRC_SECOND_BYTES ↔ OUT_BYTES | 1.00 | 0.0741 | DST_TO_SRC_SECOND_BYTES -> OUT_BYTES (determinism) |
| OUT_BYTES ↔ RETRANSMITTED_OUT_BYTES | 0.92 | 0.0182 | OUT_BYTES -> RETRANSMITTED_OUT_BYTES (determinism) |
| NUM_PKTS_UP_TO_128_BYTES ↔ SHORTEST_FLOW_PKT | 1.00 | 0.0323 | NUM_PKTS_UP_TO_128_BYTES -> SHORTEST_FLOW_PKT (determinism) |

### nf-cse-cic-ids2018-v2 — top deterministic edges

| Edge | Bootstrap freq | min ratio | Direction |
|---|---|---|---|
| ICMP_IPV4_TYPE ↔ ICMP_TYPE | 1.00 | 0.0000 | ICMP_TYPE -> ICMP_IPV4_TYPE (determinism) |
| RETRANSMITTED_OUT_BYTES ↔ RETRANSMITTED_OUT_PKTS | 1.00 | 0.0771 | RETRANSMITTED_OUT_BYTES -> RETRANSMITTED_OUT_PKTS (determinism) |
| MAX_TTL ↔ MIN_TTL | 1.00 | 0.0074 | MAX_TTL -> MIN_TTL (determinism) |
| DNS_QUERY_ID ↔ DNS_QUERY_TYPE | 1.00 | 0.0227 | DNS_QUERY_ID -> DNS_QUERY_TYPE (determinism) |
| LONGEST_FLOW_PKT ↔ MAX_IP_PKT_LEN | 1.00 | 0.0000 | MAX_IP_PKT_LEN -> LONGEST_FLOW_PKT (determinism) |
| DNS_QUERY_TYPE ↔ MIN_IP_PKT_LEN | 0.85 | 0.0667 | MIN_IP_PKT_LEN -> DNS_QUERY_TYPE (determinism) |
