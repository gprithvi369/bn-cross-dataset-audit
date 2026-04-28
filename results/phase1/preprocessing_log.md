# Phase 1 Preprocessing Log

Generated 2026-04-28T17:37:36.814975Z by `src/phase1_preprocess.py`.
Random seed: **42** (pinned).
Subsample size target: **500,000** rows per dataset, stratified by `Label`.
Low-frequency attack threshold (D5): **2,000** samples.
Identifier columns dropped (D4): **['IPV4_SRC_ADDR', 'IPV4_DST_ADDR', 'L4_SRC_PORT', 'L4_DST_PORT']**.
Throughput features capped at p99.9 (D6): **['SRC_TO_DST_SECOND_BYTES', 'DST_TO_SRC_SECOND_BYTES', 'SRC_TO_DST_AVG_THROUGHPUT', 'DST_TO_SRC_AVG_THROUGHPUT']**.
Constant columns dropped (D7): **['FTP_COMMAND_RET_CODE']**.


## nf-unsw-nb15-v2

- **Source:** `/scratch/pg708/nids-data/nf-unsw-nb15-v2/NF-UNSW-NB15-v2.csv`
- **Original rows:** 2,390,275
- **D4 — dropped identifiers:** ['IPV4_SRC_ADDR', 'IPV4_DST_ADDR', 'L4_SRC_PORT', 'L4_DST_PORT']
- **D7 — dropped constant columns:** ['FTP_COMMAND_RET_CODE']
- **Columns after drops:** 40 (expected: 40 — 38 features + Label + Attack)
- **D1 — subsample size:** 500,000 (target: 500,000)
- **Label distribution post-subsample:** {0: np.float64(0.9602), 1: np.float64(0.0398)}
- **D6 — throughput cap at p99.9:**
  - `SRC_TO_DST_SECOND_BYTES`: cap = 1.316e+06, rows capped = 500 (0.100%)
  - `DST_TO_SRC_SECOND_BYTES`: cap = 2.403e+06, rows capped = 499 (0.100%)
  - `SRC_TO_DST_AVG_THROUGHPUT`: cap = 5.447e+08, rows capped = 500 (0.100%)
  - `DST_TO_SRC_AVG_THROUGHPUT`: cap = 3.722e+09, rows capped = 500 (0.100%)
- **D5 — low-freq attack merge:** 5 classes merged into 'Other' (2,451 rows). Original Attack preserved as `Attack_original`.
- **Attack distribution post-merge:**
  - Benign: 480,117
  - Exploits: 6,470
  - Fuzzers: 4,802
  - Generic: 3,468
  - Reconnaissance: 2,692
  - Other: 2,451
- **Saved:** `/home/pg708/ml/data/processed/nf-unsw-nb15-v2_subsample.parquet` (16.8 MB)

## nf-cse-cic-ids2018-v2

- **Source:** `/scratch/pg708/nids-data/nf-cse-cic-ids2018-v2/NF-CSE-CIC-IDS2018-v2.csv`
- **Original rows:** 18,893,708
- **D4 — dropped identifiers:** ['IPV4_SRC_ADDR', 'IPV4_DST_ADDR', 'L4_SRC_PORT', 'L4_DST_PORT']
- **D7 — dropped constant columns:** ['FTP_COMMAND_RET_CODE']
- **Columns after drops:** 40 (expected: 40 — 38 features + Label + Attack)
- **D1 — subsample size:** 500,000 (target: 500,000)
- **Label distribution post-subsample:** {0: np.float64(0.8805), 1: np.float64(0.1195)}
- **D6 — throughput cap at p99.9:**
  - `SRC_TO_DST_SECOND_BYTES`: cap = 9.581e+07, rows capped = 500 (0.100%)
  - `DST_TO_SRC_SECOND_BYTES`: cap = 5.24e+07, rows capped = 499 (0.100%)
  - `SRC_TO_DST_AVG_THROUGHPUT`: cap = 7.591e+07, rows capped = 500 (0.100%)
  - `DST_TO_SRC_AVG_THROUGHPUT`: cap = 1.384e+09, rows capped = 500 (0.100%)
- **D5 — low-freq attack merge:** 8 classes merged into 'Other' (2,120 rows). Original Attack preserved as `Attack_original`.
- **Attack distribution post-merge:**
  - Benign: 440,241
  - DDOS attack-HOIC: 28,635
  - DoS attacks-Hulk: 11,490
  - DDoS attacks-LOIC-HTTP: 8,126
  - Bot: 3,778
  - Infilteration: 3,070
  - SSH-Bruteforce: 2,540
  - Other: 2,120
- **Saved:** `/home/pg708/ml/data/processed/nf-cse-cic-ids2018-v2_subsample.parquet` (16.4 MB)