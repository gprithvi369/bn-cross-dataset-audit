# Phase 1 Design Decisions

Locked after audit (commit `b1298bc`). These decisions translate audit findings
into concrete data-preparation choices. Each decision documents the question,
relevant audit findings, options considered, the locked choice, and what would
trigger reconsideration.

---

## D1. Subsample size for BN structure learning

**Question:** How much do we subsample the data for tractable BN structure learning?

**Audit findings:**
- NF-UNSW-NB15-v2: 2,390,275 rows
- NF-CSE-CIC-IDS2018-v2: 18,893,708 rows
- Bootstrap-based confidence (50 BNs per dataset) on full data is computationally infeasible.

**Decision:** **500,000 rows per dataset, stratified by `Label`.**

**Reasoning:**
- Equal sample sizes eliminate dataset-size as a confound when comparing structures cross-dataset.
- 500K samples at 43 features is well above standard rules of thumb for stable structure learning.
- Stratification preserves each dataset's natural class imbalance so the BN learns the true distribution per dataset.
- Computationally tractable for bootstrap (50 fits × 500K rows × 43 features is feasible on Amarel).

**Reconsider if:** Phase 2 noise calibration shows within-dataset bootstrap edge agreement < 80% at this size. Then increase to 1M. Do not increase to "fix" disappointing cross-dataset results (per the threshold-management rule).

---

## D2. Class imbalance handling

**Question:** Both datasets have severe class imbalance (96/4 vs 88/12). How do we handle it?

**Audit findings:**
- NF-UNSW-NB15-v2: 96.02% benign, 3.98% attack
- NF-CSE-CIC-IDS2018-v2: 88.05% benign, 11.95% attack

**Decision:** **Per-class structure learning — fit separate BNs for benign and attack flows.**

**Reasoning:**
- Our central research question is *what is the structure of attack behavior*. A single BN over imbalanced data is dominated by benign-flow patterns, burying the attack signal.
- Per-class BNs directly answer the structural question and produce two parallel cross-dataset comparisons (benign-stability and attack-stability), expanding the analysis surface.
- Avoids the cost of class-balanced subsampling (data loss) or oversampling (synthetic noise).

**Implementation:** four BNs total — `BN_benign(D1)`, `BN_attack(D1)`, `BN_benign(D2)`, `BN_attack(D2)`. Cross-dataset comparison is then attack-structure stability (primary) plus benign-structure stability (control).

**Reconsider if:** the attack subset within a dataset's 500K subsample is too small for stable structure learning (<10K). Fallback: class-balanced subsample within the attack subset.

---

## D3. Multi-class vs. binary labels for cross-dataset analysis

**Question:** The two datasets have largely disjoint attack vocabularies. How do we compare across them?

**Audit findings:**
- NF-UNSW-NB15-v2 attack types: Exploits, Fuzzers, Generic, Reconnaissance, DoS, Analysis, Backdoor, Shellcode, Worms (9)
- NF-CSE-CIC-IDS2018-v2 attack types: 14 types, mostly DoS/DDoS variants and Bruteforce families
- Direct vocabulary overlap: only "DoS" (and even that is type-vs-family ambiguous)

**Decision:** **Binary `Label` for primary cross-dataset analysis; DoS-only sub-analysis as a secondary check.**

**Reasoning:**
- Binary classification is the only honest cross-dataset comparison given the vocabulary mismatch.
- DoS is the one overlap. We use it as a sanity check on Line 2 (generative transfer): can a DoS-classifier trained on D2 recognize synthetic-DoS-from-D1?
- Manual mapping of UNSW types to CIC-IDS2018 categories would inject our interpretation bias into the experiment.

**Reconsider if:** nothing realistic. The vocabulary mismatch is empirical; a manual mapping wouldn't make it less arbitrary.

---

## D4. Identifier features (IPs, ports) handling

**Question:** Should we drop the four identifier columns (IPV4_SRC_ADDR, IPV4_DST_ADDR, L4_SRC_PORT, L4_DST_PORT)?

**Audit findings:**
- IPs are stored as strings (object dtype); ports are int64.
- Sarhan 2022 explicitly recommends dropping these for valid cross-dataset NIDS work, citing label-leakage concerns (specific IPs map to specific attackers in a closed-world test set).

**Decision:** **Drop all four identifier columns.**

**Reasoning:**
- Following Sarhan 2022's standard practice. Deviating from a published methodology requires a strong justification, and we don't have one strong enough here.
- Including these features would conflate cross-dataset structure differences with shortcut exploitation — exactly the failure mode our methodology is designed to study at the *non-trivial* feature level.
- We considered keeping them as a "positive control" to validate the methodology's shortcut-detection ability, but rejected this on scope grounds: it adds an entire validation sub-experiment to defend, and our methodology's validity stems from its construction (BN structure + bootstrap + multiple lines of evidence), not from passing a positive control.

**Reconsider if:** during the report-writing phase we have spare bandwidth and a clean way to add a positive-control sub-analysis. It would be reversible: re-include the four columns in a separate run.

---

## D5. Low-frequency attack class handling

**Question:** Several attack classes have <1K samples after subsampling. How do we handle them?

**Audit findings (projected after a 500K stratified subsample of NF-UNSW-NB15-v2):**
- Worms: ~34 samples
- Shellcode: ~298
- Backdoor: ~454
- Analysis: ~481

**Decision:** **Merge attack classes with <2,000 samples in the subsample into a single "Other" category.**

**Reasoning:**
- Per-class statistical analysis below 2K samples is unreliable.
- "Other" preserves the attack flag while not pretending to have power for tiny classes.
- Per-class BN structure learning (D2) operates on `Label`, not `Attack`, so this merge does not affect Line 1 directly. It primarily affects descriptive reporting and the DoS sub-analysis (D3).

**Reconsider if:** a small attack class has very distinctive feature signatures that get masked by the merge. Mitigation: descriptive statistics in the report should report the per-class breakdown both before and after the merge.

---

## Cross-decision implications

- D1 + D2 means we will fit and bootstrap **2 datasets × 2 classes × 50 bootstraps = 200 BN structure learning runs.** Plan compute accordingly in Phase 2.
- D3 + D5 mean Line 2's transfer test is binary, with one DoS sanity check. The headline metric is binary cross-dataset transfer accuracy.
- D4 means our feature space is **39 features** (43 original − 4 identifiers).

---

## Status

All five decisions locked. Subject to the "reconsider if" triggers above. Phase 1
implementation proceeds against this plan.
