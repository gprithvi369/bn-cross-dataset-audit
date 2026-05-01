# Phase 2 Step 1 — Discretization Log

Generated 2026-04-28T20:28:31.675252Z by `src/phase2_discretize.py`.
Bins per feature: K=**5** maximum.
Zero-aware binning threshold (D14): zeros_frac > **0.5**.
Bin edges computed **per dataset**.

Strategies used:
- **zero-aware**: bin 0 = feature value == 0; bins 1..K-1 = equal-freq quantiles of positives.
- **equal-freq**: equal-freq quantiles over full distribution; <=K bins after duplicate-drop.


## nf-unsw-nb15-v2

- **Source:** `/home/pg708/ml/data/processed/nf-unsw-nb15-v2_subsample.parquet`
- **Rows:** 500,000
- **Features to discretize:** 38 (expected: 38)
- **Saved:** `/home/pg708/ml/data/processed/nf-unsw-nb15-v2_discretized.parquet` (5.3 MB)

### Per-feature binning summary

| Feature | Effective bins | Strategy | Note |
|---|---|---|---|
| PROTOCOL | 3 | equal-freq (3 bins) | low occupancy: rarest bin = 0.5220% |
| L7_PROTO | 3 | zero-aware (3 bins) | — |
| IN_BYTES | 5 | equal-freq (5 bins) | — |
| IN_PKTS | 5 | equal-freq (5 bins) | — |
| OUT_BYTES | 5 | equal-freq (5 bins) | — |
| OUT_PKTS | 5 | equal-freq (5 bins) | — |
| TCP_FLAGS | 3 | equal-freq (3 bins) | low occupancy: rarest bin = 0.0022% |
| CLIENT_TCP_FLAGS | 3 | equal-freq (3 bins) | low occupancy: rarest bin = 0.0002% |
| SERVER_TCP_FLAGS | 3 | equal-freq (3 bins) | low occupancy: rarest bin = 0.0002% |
| FLOW_DURATION_MILLISECONDS | 4 | zero-aware (4 bins) | low occupancy: rarest bin = 0.0094% |
| DURATION_IN | 4 | zero-aware (4 bins) | low occupancy: rarest bin = 0.7594% |
| DURATION_OUT | 4 | zero-aware (4 bins) | low occupancy: rarest bin = 0.7000% |
| MIN_TTL | 2 | equal-freq (2 bins) | — |
| MAX_TTL | 2 | equal-freq (2 bins) | — |
| LONGEST_FLOW_PKT | 5 | equal-freq (5 bins) | — |
| SHORTEST_FLOW_PKT | 2 | equal-freq (2 bins) | — |
| MIN_IP_PKT_LEN | 2 | equal-freq (2 bins) | — |
| MAX_IP_PKT_LEN | 5 | equal-freq (5 bins) | — |
| SRC_TO_DST_SECOND_BYTES | 5 | equal-freq (5 bins) | — |
| DST_TO_SRC_SECOND_BYTES | 5 | equal-freq (5 bins) | — |
| RETRANSMITTED_IN_BYTES | 4 | equal-freq (4 bins) | — |
| RETRANSMITTED_IN_PKTS | 3 | equal-freq (3 bins) | — |
| RETRANSMITTED_OUT_BYTES | 4 | equal-freq (4 bins) | — |
| RETRANSMITTED_OUT_PKTS | 4 | equal-freq (4 bins) | — |
| SRC_TO_DST_AVG_THROUGHPUT | 5 | equal-freq (5 bins) | — |
| DST_TO_SRC_AVG_THROUGHPUT | 5 | equal-freq (5 bins) | — |
| NUM_PKTS_UP_TO_128_BYTES | 5 | equal-freq (5 bins) | — |
| NUM_PKTS_128_TO_256_BYTES | 4 | zero-aware (4 bins) | — |
| NUM_PKTS_256_TO_512_BYTES | 5 | zero-aware (5 bins) | — |
| NUM_PKTS_512_TO_1024_BYTES | 4 | zero-aware (4 bins) | — |
| NUM_PKTS_1024_TO_1514_BYTES | 5 | zero-aware (5 bins) | — |
| TCP_WIN_MAX_IN | 4 | equal-freq (4 bins) | — |
| TCP_WIN_MAX_OUT | 4 | equal-freq (4 bins) | — |
| ICMP_TYPE | 4 | equal-freq (4 bins) | — |
| ICMP_IPV4_TYPE | 4 | equal-freq (4 bins) | — |
| DNS_QUERY_ID | 5 | zero-aware (5 bins) | — |
| DNS_QUERY_TYPE | 2 | zero-aware (2 bins) | — |
| DNS_TTL_ANSWER | 3 | zero-aware (3 bins) | low occupancy: rarest bin = 0.4828% |

### Diagnostics

- **Degenerate (still 1-bin) features:** 0
- **Low-occupancy (<1% in rarest bin) features:** 8
  - `PROTOCOL` (rarest bin: 0.5220%)
  - `TCP_FLAGS` (rarest bin: 0.0022%)
  - `CLIENT_TCP_FLAGS` (rarest bin: 0.0002%)
  - `SERVER_TCP_FLAGS` (rarest bin: 0.0002%)
  - `FLOW_DURATION_MILLISECONDS` (rarest bin: 0.0094%)
  - `DURATION_IN` (rarest bin: 0.7594%)
  - `DURATION_OUT` (rarest bin: 0.7000%)
  - `DNS_TTL_ANSWER` (rarest bin: 0.4828%)


## nf-cse-cic-ids2018-v2

- **Source:** `/home/pg708/ml/data/processed/nf-cse-cic-ids2018-v2_subsample.parquet`
- **Rows:** 500,000
- **Features to discretize:** 38 (expected: 38)
- **Saved:** `/home/pg708/ml/data/processed/nf-cse-cic-ids2018-v2_discretized.parquet` (5.4 MB)

### Per-feature binning summary

| Feature | Effective bins | Strategy | Note |
|---|---|---|---|
| PROTOCOL | 3 | equal-freq (3 bins) | low occupancy: rarest bin = 0.0034% |
| L7_PROTO | 5 | zero-aware (5 bins) | — |
| IN_BYTES | 5 | equal-freq (5 bins) | — |
| IN_PKTS | 3 | equal-freq (3 bins) | — |
| OUT_BYTES | 5 | equal-freq (5 bins) | — |
| OUT_PKTS | 4 | equal-freq (4 bins) | — |
| TCP_FLAGS | 3 | equal-freq (3 bins) | — |
| CLIENT_TCP_FLAGS | 3 | equal-freq (3 bins) | — |
| SERVER_TCP_FLAGS | 3 | equal-freq (3 bins) | — |
| FLOW_DURATION_MILLISECONDS | 5 | zero-aware (5 bins) | — |
| DURATION_IN | 5 | zero-aware (5 bins) | — |
| DURATION_OUT | 5 | zero-aware (5 bins) | — |
| MIN_TTL | 4 | equal-freq (4 bins) | low occupancy: rarest bin = 0.1194% |
| MAX_TTL | 4 | equal-freq (4 bins) | low occupancy: rarest bin = 0.1676% |
| LONGEST_FLOW_PKT | 5 | equal-freq (5 bins) | — |
| SHORTEST_FLOW_PKT | 4 | equal-freq (4 bins) | — |
| MIN_IP_PKT_LEN | 4 | equal-freq (4 bins) | — |
| MAX_IP_PKT_LEN | 5 | equal-freq (5 bins) | — |
| SRC_TO_DST_SECOND_BYTES | 5 | equal-freq (5 bins) | — |
| DST_TO_SRC_SECOND_BYTES | 5 | equal-freq (5 bins) | — |
| RETRANSMITTED_IN_BYTES | 4 | zero-aware (4 bins) | — |
| RETRANSMITTED_IN_PKTS | 4 | zero-aware (4 bins) | low occupancy: rarest bin = 0.4062% |
| RETRANSMITTED_OUT_BYTES | 5 | zero-aware (5 bins) | low occupancy: rarest bin = 0.6936% |
| RETRANSMITTED_OUT_PKTS | 3 | zero-aware (3 bins) | low occupancy: rarest bin = 0.7178% |
| SRC_TO_DST_AVG_THROUGHPUT | 5 | equal-freq (5 bins) | — |
| DST_TO_SRC_AVG_THROUGHPUT | 5 | equal-freq (5 bins) | — |
| NUM_PKTS_UP_TO_128_BYTES | 4 | equal-freq (4 bins) | — |
| NUM_PKTS_128_TO_256_BYTES | 3 | equal-freq (3 bins) | — |
| NUM_PKTS_256_TO_512_BYTES | 3 | zero-aware (3 bins) | — |
| NUM_PKTS_512_TO_1024_BYTES | 2 | zero-aware (2 bins) | — |
| NUM_PKTS_1024_TO_1514_BYTES | 3 | zero-aware (3 bins) | — |
| TCP_WIN_MAX_IN | 2 | equal-freq (2 bins) | — |
| TCP_WIN_MAX_OUT | 3 | equal-freq (3 bins) | — |
| ICMP_TYPE | 4 | zero-aware (4 bins) | — |
| ICMP_IPV4_TYPE | 4 | zero-aware (4 bins) | — |
| DNS_QUERY_ID | 5 | zero-aware (5 bins) | — |
| DNS_QUERY_TYPE | 3 | zero-aware (3 bins) | low occupancy: rarest bin = 0.2598% |
| DNS_TTL_ANSWER | 4 | zero-aware (4 bins) | low occupancy: rarest bin = 0.0006% |

### Diagnostics

- **Degenerate (still 1-bin) features:** 0
- **Low-occupancy (<1% in rarest bin) features:** 8
  - `PROTOCOL` (rarest bin: 0.0034%)
  - `MIN_TTL` (rarest bin: 0.1194%)
  - `MAX_TTL` (rarest bin: 0.1676%)
  - `RETRANSMITTED_IN_PKTS` (rarest bin: 0.4062%)
  - `RETRANSMITTED_OUT_BYTES` (rarest bin: 0.6936%)
  - `RETRANSMITTED_OUT_PKTS` (rarest bin: 0.7178%)
  - `DNS_QUERY_TYPE` (rarest bin: 0.2598%)
  - `DNS_TTL_ANSWER` (rarest bin: 0.0006%)
