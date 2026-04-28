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

---

## D6. Throughput-feature outlier capping

**Question:** Several throughput-related features in the data have values that are
physically impossible (e.g., `SRC_TO_DST_SECOND_BYTES` reaches 8.889e+213 in
NF-CSE-CIC-IDS2018-v2, far beyond any meaningful network throughput). These
appear to be artifacts of `bytes / duration` divisions where duration is
effectively zero. They cause numerical overflow when computing variance/skewness
and would distort BN structure learning.

**Audit findings:**
- NF-CSE-CIC-IDS2018-v2: `SRC_TO_DST_SECOND_BYTES` max = 8.889e+213 (overflow), `DST_TO_SRC_SECOND_BYTES` max = 4.177e+15
- NF-UNSW-NB15-v2: same features have max ≈ 2e+14 (less extreme but still nonsense)
- The standard-deviation computation overflowed during preprocessing, producing `inf` for std and `NaN` for skewness on the worst-affected column.

**Decision:** **Cap each of the four throughput features (`SRC_TO_DST_SECOND_BYTES`,
`DST_TO_SRC_SECOND_BYTES`, `SRC_TO_DST_AVG_THROUGHPUT`, `DST_TO_SRC_AVG_THROUGHPUT`)
at the 99.9th percentile of its own dataset's distribution.** Capping is
applied independently per dataset (we do not share the cap value across
datasets, since the underlying network environments differ).

**Reasoning:**
- Data-driven: the cap value comes from the distribution itself, not an
  arbitrary external threshold.
- Conservative: only ~0.1% of rows are affected per feature, preserving
  > 99.9% of the data unchanged.
- Reversible: if a result depends on the capped values, we can re-run with a
  different percentile and check stability.
- Avoids the alternative of dropping rows (loses data) or log-transforming
  with extreme outliers (still distorted) or accepting overflow (broken
  statistics propagate downstream).

**Implementation:** in `phase1_preprocess.py`, after the stratified subsample
is taken, compute the 99.9th percentile per dataset for each of the four
features and clip values above it. Log the cap values and the count of capped
rows to `preprocessing_log.md` for transparency.

**Reconsider if:** the cap value falls in a range where capping a meaningful
fraction of attack flows (e.g., legitimate DDoS bursts producing real high
throughput) would distort the analysis. Mitigation: report the by-class
breakdown of capped rows in the preprocessing log.

---

## D7. Drop `FTP_COMMAND_RET_CODE`

**Question:** Should we keep a feature that is constant in one dataset?

**Audit findings:**
- NF-CSE-CIC-IDS2018-v2: `FTP_COMMAND_RET_CODE` is **identically zero in every row** (zeros_frac = 1.0, max = 0). The dataset contains no FTP traffic.
- NF-UNSW-NB15-v2: same feature is non-trivial (skew ≈ 2, 82% zeros, range 0–350).

**Decision:** **Drop `FTP_COMMAND_RET_CODE` from both datasets.** Effective
feature count drops from 39 to 38.

**Reasoning:**
- A constant feature carries no information for structure learning.
  Including it in CIC-IDS2018 would produce a trivial "no edges" result for
  the wrong reason, confounding the cross-dataset structural comparison.
- Asymmetric handling (keeping it in UNSW only) would break the
  same-feature-set premise that motivated using Sarhan's datasets in the
  first place.
- The decision must be logged transparently because it actively changes
  cross-dataset feature alignment.

**Reconsider if:** subsequent re-extraction of CIC-IDS2018 (e.g., from PCAPs
with different FTP-detection logic) recovers non-zero FTP return codes. Not
expected, since the underlying CSE-CIC-IDS2018 dataset is what it is.

---

## Updated cross-decision implications

After D6 and D7, the effective preprocessing pipeline is:

1. Drop the 4 identifier columns (D4) → 41 cols remain
2. Stratified subsample to 500K per dataset (D1) → 500K rows × 41 cols
3. Cap the 4 throughput features at the 99.9th percentile per dataset (D6)
4. Drop `FTP_COMMAND_RET_CODE` (D7) → **38 features** + Label + Attack columns
5. Merge attack classes < 2K samples in subsample into "Other" (D5)

Resulting feature space: **38 features** (was 39 before D7).
Resulting feature groupings (project_brief.md Section 3): the **FTP-specific** group is empty. The brief should be updated to reflect 11 groups (was 12).

---

## D3 ↔ D5 interaction (clarification)

**Discovered during Phase 1 implementation:** the D5 low-frequency-merge
threshold (2,000 samples) interacts with the D1 subsample size (500K) such
that NF-UNSW-NB15-v2's `DoS` class (~1,213 samples post-subsample) falls
below the threshold and is merged into `Other`. This would have eliminated
the only attack vocabulary overlap between the two datasets, breaking the
D3 sub-analysis.

**Resolution:** the preprocessing script preserves the un-merged column as
`Attack_original` in both datasets. The D3 DoS sub-analysis uses
`Attack_original`; all other downstream analyses (descriptive statistics,
class-stratified BN structure if used, multi-class reporting) use the
merged `Attack` column.

**Methodological note for the report:** this dual-column approach is
preferable to lowering the D5 threshold because it keeps each analysis
working with the right granularity for its purpose — coarse-grained
`Attack` for overall description, fine-grained `Attack_original` for
specific-attack-type analyses.
