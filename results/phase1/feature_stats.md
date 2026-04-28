# Phase 1 Feature Statistics

Generated 2026-04-28T17:37:36.815000Z by `src/phase1_preprocess.py`.

Per-feature statistics on the 500K stratified subsample of each dataset, after D6 (throughput capping) and D7 (constant-column drop).

Discretization rules (project_brief.md Section 4):
- skew < 1 → keep continuous
- 1 ≤ skew < 5 → log1p then continuous
- skew ≥ 5 OR zeros_frac > 0.5 → discretize K=5 equal-frequency
- object dtype → categorical / no transform


## nf-unsw-nb15-v2

| Feature | dtype | skew | zeros_frac | min | max | mean | std | Recommended representation |
|---|---|---|---|---|---|---|---|---|
| PROTOCOL | int64 | 13.5 | 2.000e-05 | 0 | 255 | 9.159 | 11.07 | discretize K=5 (skew=13.50) |
| L7_PROTO | float64 | 6.429 | 0.6359 | 0 | 248 | 3.049 | 13.62 | discretize K=5 (>50% zeros: 63.59%) |
| IN_BYTES | int64 | 267.8 | 0 | 1 | 3.024e+07 | 4634 | 7.768e+04 | discretize K=5 (skew=267.77) |
| IN_PKTS | int64 | 92.19 | 0 | 1 | 2.289e+04 | 36.1 | 83.97 | discretize K=5 (skew=92.19) |
| OUT_BYTES | int64 | 16.43 | 0.02227 | 0 | 1.466e+07 | 3.541e+04 | 1.616e+05 | discretize K=5 (skew=16.43) |
| OUT_PKTS | int64 | 15.85 | 0.02227 | 0 | 1.108e+04 | 45.84 | 121.3 | discretize K=5 (skew=15.85) |
| TCP_FLAGS | int64 | -1.187 | 0.2342 | 0 | 30 | 19.89 | 11.14 | log1p then continuous (skew=1.19) |
| CLIENT_TCP_FLAGS | int64 | -1.146 | 0.2343 | 0 | 30 | 19.6 | 11.05 | log1p then continuous (skew=1.15) |
| SERVER_TCP_FLAGS | int64 | -1.112 | 0.2362 | 0 | 30 | 19.5 | 11.09 | log1p then continuous (skew=1.11) |
| FLOW_DURATION_MILLISECONDS | int64 | 3.697 | 0.9398 | 0 | 4.295e+06 | 2.586e+05 | 1.022e+06 | discretize K=5 (>50% zeros: 93.98%) |
| DURATION_IN | int64 | 30.66 | 0.9408 | 0 | 734 | 1.305 | 9.97 | discretize K=5 (>50% zeros: 94.08%) |
| DURATION_OUT | int64 | 26.02 | 0.9417 | 0 | 625 | 1.154 | 6.758 | discretize K=5 (>50% zeros: 94.17%) |
| MIN_TTL | int64 | 4.991 | 0.005066 | 0 | 254 | 39 | 41.07 | log1p then continuous (skew=4.99) |
| MAX_TTL | int64 | 4.988 | 0.005066 | 0 | 255 | 39.83 | 41.02 | log1p then continuous (skew=4.99) |
| LONGEST_FLOW_PKT | int64 | 0.1464 | 0 | 28 | 1508 | 722.9 | 615.9 | keep continuous (skew=0.15) |
| SHORTEST_FLOW_PKT | int64 | 22.85 | 0 | 28 | 1508 | 57.58 | 38.24 | discretize K=5 (skew=22.85) |
| MIN_IP_PKT_LEN | int64 | 1.056 | 0.02227 | 0 | 680 | 54.07 | 11.97 | log1p then continuous (skew=1.06) |
| MAX_IP_PKT_LEN | int64 | 0.1464 | 0 | 28 | 1508 | 722.9 | 615.9 | keep continuous (skew=0.15) |
| SRC_TO_DST_SECOND_BYTES | float64 | 24.21 | 0 | 52 | 1.316e+06 | 5946 | 4.839e+04 | discretize K=5 (skew=24.21) |
| DST_TO_SRC_SECOND_BYTES | float64 | 7.558 | 0.02227 | 0 | 2.403e+06 | 3.724e+04 | 1.668e+05 | discretize K=5 (skew=7.56) |
| RETRANSMITTED_IN_BYTES | int64 | 268.4 | 0.2916 | 0 | 1.512e+07 | 1643 | 3.881e+04 | discretize K=5 (skew=268.41) |
| RETRANSMITTED_IN_PKTS | int64 | 248.9 | 0.2916 | 0 | 1.144e+04 | 5.393 | 29.97 | discretize K=5 (skew=248.94) |
| RETRANSMITTED_OUT_BYTES | int64 | 16.5 | 0.2858 | 0 | 7.329e+06 | 1.733e+04 | 8.062e+04 | discretize K=5 (skew=16.50) |
| RETRANSMITTED_OUT_PKTS | int64 | 18.22 | 0.2858 | 0 | 5536 | 16.28 | 56.93 | discretize K=5 (skew=18.22) |
| SRC_TO_DST_AVG_THROUGHPUT | float64 | 4.507 | 1.600e-05 | 0 | 5.447e+08 | 2.618e+07 | 5.702e+07 | log1p then continuous (skew=4.51) |
| DST_TO_SRC_AVG_THROUGHPUT | float64 | 8.315 | 0.02228 | 0 | 3.722e+09 | 9.815e+07 | 2.340e+08 | discretize K=5 (skew=8.31) |
| NUM_PKTS_UP_TO_128_BYTES | int64 | 5.617 | 0.007334 | 0 | 4824 | 55.49 | 79.32 | discretize K=5 (skew=5.62) |
| NUM_PKTS_128_TO_256_BYTES | int64 | 12.44 | 0.7422 | 0 | 298 | 1.688 | 5.467 | discretize K=5 (>50% zeros: 74.22%) |
| NUM_PKTS_256_TO_512_BYTES | int64 | 159.5 | 0.6868 | 0 | 2240 | 1.466 | 6.923 | discretize K=5 (>50% zeros: 68.68%) |
| NUM_PKTS_512_TO_1024_BYTES | int64 | 12.12 | 0.7988 | 0 | 600 | 1.541 | 7.149 | discretize K=5 (>50% zeros: 79.88%) |
| NUM_PKTS_1024_TO_1514_BYTES | int64 | 33.63 | 0.5807 | 0 | 1.968e+04 | 23.93 | 116.5 | discretize K=5 (>50% zeros: 58.07%) |
| TCP_WIN_MAX_IN | int64 | 1.205 | 0.2525 | 0 | 6.552e+04 | 1.74e+04 | 1.695e+04 | log1p then continuous (skew=1.20) |
| TCP_WIN_MAX_OUT | int64 | 1.78 | 0.2354 | 0 | 6.552e+04 | 1.222e+04 | 1.099e+04 | log1p then continuous (skew=1.78) |
| ICMP_TYPE | int64 | 0.963 | 0.2915 | 0 | 6.528e+04 | 1.894e+04 | 2.037e+04 | keep continuous (skew=0.96) |
| ICMP_IPV4_TYPE | int64 | 0.963 | 0.2915 | 0 | 255 | 73.98 | 79.58 | keep continuous (skew=0.96) |
| DNS_QUERY_ID | int64 | 2.885 | 0.8449 | 0 | 6.554e+04 | 4968 | 1.382e+04 | discretize K=5 (>50% zeros: 84.49%) |
| DNS_QUERY_TYPE | int64 | 251.6 | 0.8449 | 0 | 3.277e+04 | 2.986 | 125.1 | discretize K=5 (>50% zeros: 84.49%) |
| DNS_TTL_ANSWER | int64 | 332.7 | 0.8498 | 0 | 4.187e+09 | 3.411e+04 | 1.001e+07 | discretize K=5 (>50% zeros: 84.98%) |

## nf-cse-cic-ids2018-v2

| Feature | dtype | skew | zeros_frac | min | max | mean | std | Recommended representation |
|---|---|---|---|---|---|---|---|---|
| PROTOCOL | int64 | 0.371 | 0 | 1 | 58 | 10.54 | 5.43 | keep continuous (skew=0.37) |
| L7_PROTO | float64 | 2.588 | 0.5854 | 0 | 248 | 12.5 | 28.83 | discretize K=5 (>50% zeros: 58.54%) |
| IN_BYTES | int64 | 98.88 | 0 | 28 | 1.312e+07 | 1832 | 6.805e+04 | discretize K=5 (skew=98.88) |
| IN_PKTS | int64 | 94.57 | 0 | 1 | 1.296e+05 | 23.6 | 1093 | discretize K=5 (skew=94.57) |
| OUT_BYTES | int64 | 132 | 0.06258 | 0 | 1.029e+08 | 7870 | 4.981e+05 | discretize K=5 (skew=132.03) |
| OUT_PKTS | int64 | 130.8 | 0.06258 | 0 | 6.888e+04 | 10.39 | 335.4 | discretize K=5 (skew=130.84) |
| TCP_FLAGS | int64 | 0.743 | 0.414 | 0 | 223 | 76.54 | 99.16 | keep continuous (skew=0.74) |
| CLIENT_TCP_FLAGS | int64 | 0.7467 | 0.414 | 0 | 223 | 75.83 | 98.93 | keep continuous (skew=0.75) |
| SERVER_TCP_FLAGS | int64 | 2.243 | 0.4649 | 0 | 223 | 21.3 | 28.91 | log1p then continuous (skew=2.24) |
| FLOW_DURATION_MILLISECONDS | int64 | 2.15 | 0.8661 | 0 | 4.295e+06 | 5.752e+05 | 1.463e+06 | discretize K=5 (>50% zeros: 86.61%) |
| DURATION_IN | int64 | 92.49 | 0.8713 | 0 | 1.063e+05 | 24.59 | 1085 | discretize K=5 (>50% zeros: 87.13%) |
| DURATION_OUT | int64 | 17.1 | 0.8811 | 0 | 4984 | 11.42 | 73.53 | discretize K=5 (>50% zeros: 88.11%) |
| MIN_TTL | int64 | -0.341 | 0.3628 | 0 | 255 | 71.61 | 56.9 | keep continuous (skew=0.34) |
| MAX_TTL | int64 | -0.3337 | 0.3628 | 0 | 255 | 71.71 | 57 | keep continuous (skew=0.33) |
| LONGEST_FLOW_PKT | int64 | 0.5414 | 0 | 28 | 1.125e+04 | 566 | 537.5 | keep continuous (skew=0.54) |
| SHORTEST_FLOW_PKT | int64 | 26.3 | 0 | 28 | 1478 | 53.59 | 37.24 | discretize K=5 (skew=26.30) |
| MIN_IP_PKT_LEN | int64 | -0.2254 | 0.06258 | 0 | 330 | 49.37 | 19.53 | keep continuous (skew=0.23) |
| MAX_IP_PKT_LEN | int64 | 0.5414 | 0 | 28 | 1.125e+04 | 566 | 537.5 | keep continuous (skew=0.54) |
| SRC_TO_DST_SECOND_BYTES | float64 | 27.01 | 1.080e-04 | 0 | 9.581e+07 | 1.614e+05 | 3.362e+06 | discretize K=5 (skew=27.01) |
| DST_TO_SRC_SECOND_BYTES | float64 | 16.21 | 0.06258 | 0 | 5.240e+07 | 1.977e+05 | 2.650e+06 | discretize K=5 (skew=16.21) |
| RETRANSMITTED_IN_BYTES | int64 | 56.9 | 0.9226 | 0 | 7.965e+04 | 39.23 | 299.8 | discretize K=5 (>50% zeros: 92.26%) |
| RETRANSMITTED_IN_PKTS | int64 | 19.04 | 0.9226 | 0 | 347 | 0.5482 | 3 | discretize K=5 (>50% zeros: 92.26%) |
| RETRANSMITTED_OUT_BYTES | int64 | 337.3 | 0.9588 | 0 | 1.581e+06 | 52.4 | 3288 | discretize K=5 (>50% zeros: 95.88%) |
| RETRANSMITTED_OUT_PKTS | int64 | 222.6 | 0.9588 | 0 | 1054 | 0.1184 | 2.839 | discretize K=5 (>50% zeros: 95.88%) |
| SRC_TO_DST_AVG_THROUGHPUT | float64 | 2.95 | 4.540e-04 | 0 | 7.591e+07 | 4.667e+06 | 6.757e+06 | log1p then continuous (skew=2.95) |
| DST_TO_SRC_AVG_THROUGHPUT | float64 | 15.22 | 0.06274 | 0 | 1.384e+09 | 1.285e+07 | 6.632e+07 | discretize K=5 (skew=15.22) |
| NUM_PKTS_UP_TO_128_BYTES | int64 | 94.56 | 0.002702 | 0 | 1.296e+05 | 26.53 | 1093 | discretize K=5 (skew=94.56) |
| NUM_PKTS_128_TO_256_BYTES | int64 | 108.9 | 0.4658 | 0 | 1510 | 1.345 | 6.239 | discretize K=5 (skew=108.91) |
| NUM_PKTS_256_TO_512_BYTES | int64 | 67.55 | 0.6136 | 0 | 864 | 0.7519 | 4.715 | discretize K=5 (>50% zeros: 61.36%) |
| NUM_PKTS_512_TO_1024_BYTES | int64 | 193.8 | 0.6146 | 0 | 1630 | 0.6153 | 4.75 | discretize K=5 (>50% zeros: 61.46%) |
| NUM_PKTS_1024_TO_1514_BYTES | int64 | 131.9 | 0.727 | 0 | 6.85e+04 | 4.846 | 331.3 | discretize K=5 (>50% zeros: 72.70%) |
| TCP_WIN_MAX_IN | int64 | 2.162 | 0.4146 | 0 | 6.554e+04 | 1.153e+04 | 1.91e+04 | log1p then continuous (skew=2.16) |
| TCP_WIN_MAX_OUT | int64 | 0.7868 | 0.4713 | 0 | 6.554e+04 | 2.1e+04 | 2.503e+04 | keep continuous (skew=0.79) |
| ICMP_TYPE | int64 | 3.672 | 0.9219 | 0 | 6.528e+04 | 3271 | 1.21e+04 | discretize K=5 (>50% zeros: 92.19%) |
| ICMP_IPV4_TYPE | int64 | 3.672 | 0.9219 | 0 | 255 | 12.78 | 47.28 | discretize K=5 (>50% zeros: 92.19%) |
| DNS_QUERY_ID | int64 | 1.238 | 0.5929 | 0 | 6.554e+04 | 1.333e+04 | 2.012e+04 | discretize K=5 (>50% zeros: 59.29%) |
| DNS_QUERY_TYPE | int64 | 11.77 | 0.5929 | 0 | 255 | 3.868 | 15.34 | discretize K=5 (>50% zeros: 59.29%) |
| DNS_TTL_ANSWER | int64 | 0.8363 | 0.6008 | 0 | 600 | 19.06 | 26.34 | discretize K=5 (>50% zeros: 60.08%) |