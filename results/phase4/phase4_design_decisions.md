# Phase 4 — Design Decisions (Generative Fidelity & Cross-Dataset Transfer)

## Purpose

Test **Line 2** of the triangulated audit: do BN structures learned on each
dataset (Phase 2-3) actually generate realistic synthetic traffic, and do
classifiers trained on real data behave the same on synthetic data sampled
from the BN? If yes, classifier behavior is well-explained by BN structure.
If no, classifiers rely on something the BN does not capture.

The Line 1 verdict (Phase 3) showed **limited shared BN structure across
datasets** (Jaccard 0.31). Phase 4 generates a hypothesis we can test:
*if classifiers transfer better than BN-sampled synthetic transfers, then
classifiers depend on dataset-specific non-structural features.*

This phase requires new compute (parametric BN fitting + sampling +
classifier training).

---

## D21. Structure for parametric BN fitting

**Decision:** Use the **per-dataset consensus skeleton** (high-confidence
edges, ≥80% bootstrap frequency, locked in Phase 2 D16). Recover
**edge orientations by majority vote** across the dataset's bootstrap
directed-edge sets:

For each consensus edge {u, v}:
- Count occurrences of (u → v) and (v → u) across all dataset bootstraps
- Pick the majority direction
- If tied or both directions appear roughly equally, mark as undirected
  and use a default lexicographic orientation for parametric estimation

**No new structure-learning compute required** — uses Phase 2 results
already in `results/phase2/bootstrap/`.

**Reasoning:** This combines (a) the methodological cleanliness of the
consensus graph (used in Phase 3) with (b) per-bootstrap orientation
information needed for parametric BN estimation. The consensus skeleton is
already validated against the noise floor; majority-vote orientation
adds the minimum-info needed for CPD specification.

**Reconsider if:** majority-vote produces an unacceptable number of
cycles in the resulting DAG (CPDAG → DAG conversion fails). Mitigation:
fall back to using a single representative bootstrap fit (median by
SHD-to-others) which is guaranteed to be a valid DAG.

---

## D22. Parametric estimation (CPDs)

**Decision:** **Maximum-likelihood with Laplace smoothing (alpha = 1)**.

For each node X with parent set Pa(X), estimate
P(X = x | Pa(X) = pa) = (count(X=x, Pa=pa) + 1) / (count(Pa=pa) + |X|)

where |X| is the cardinality of node X's variable.

Estimated on the full discretized 500K-row dataset (post-Phase 1 subsample,
post-Phase 2 discretization).

**Reasoning:** Laplace smoothing prevents zero-probability cells (which
would break ancestral sampling and propagate to all children). With 500K
rows and bin counts up to 5, smoothing is negligible for well-occupied
cells but rescues sparse cells. Maximum likelihood + Laplace smoothing
is standard in BN literature.

**Reconsider if:** the resulting BN produces synthetic data with very low
likelihood under the model itself (suggests overfitting or numerical
instability). Diagnostic: log-likelihood of synthetic vs. real on the
trained model.

---

## D23. Classifier choice

**Decision:** **Both Random Forest and Gradient Boosting**, default-tuned.

- **Random Forest (sklearn)**: n_estimators=100, default max_depth, default min_samples_split
- **Gradient Boosting (sklearn HistGradientBoosting)**: default parameters

Reported separately throughout. No hyperparameter search.

**Reasoning:** Two classifier families with different shortcut-relying
tendencies tests the robustness of the Line 2 finding. Default tuning
keeps the comparison apples-to-apples; per-dataset tuning would introduce
a confound (which optimization landscape, not which classifier).

---

## D24. Classifier feature representation

**Decision:** **Discretized features only** (38 columns, K∈{2..5} bins per feature).
Same representation BNs were learned on. Apples-to-apples with the BN
structural model.

**Reasoning:** Comparing real vs. synthetic with respect to BN structure
requires that *both* the classifier and the BN see the same feature
representation. Continuous features would let the classifier exploit
information the BN cannot model, conflating "BN didn't capture this"
with "discretization threw it away."

**Trade-off acknowledged:** real-world NIDS classifiers typically use
continuous features. Our finding will be specifically about classifier
behavior on the discretized representation. Worth flagging in the report.

---

## D25. Synthetic data sample size

**Decision:** **N = 500,000** samples per BN, ancestral sampling.

Matches real data size for fair classifier-training comparison.

---

## D26. Within-dataset fidelity check (Line 2 step 4B)

**Decision:** For each dataset X ∈ {UNSW, CIC} and each classifier C ∈ {RF, GBM}:

1. Train C on real-X data (80/20 split, train on 80%).
2. Test C on real-X test set → baseline score.
3. Train C on synthetic-from-BN-X data (also 80/20 split).
4. Test C on real-X test set → fidelity score.
5. Compute relative drop: (baseline − fidelity) / baseline.

Metrics: **F1 (binary Label), AUC, accuracy**, all averaged over D29 = 10 seeds.

**Interpretation:** if synthetic-from-BN-X classifiers transfer back to
real-X with similar performance, BN-X is a faithful generative model of
classifier-relevant features.

---

## D27. Cross-dataset transfer test (Line 2 step 4C)

**Decision:** For each (source X, target Y) ∈ {(UNSW, CIC), (CIC, UNSW)} × {RF, GBM}:

1. Train C on real-X. Test on real-Y → real cross-transfer.
2. Train C on real-X. Test on synthetic-from-BN-Y → synthetic cross-transfer.
3. Compare:
   - If real cross-transfer ≈ synthetic cross-transfer (within 5pp): classifier
     behavior is well-explained by BN-Y structure
   - If real cross-transfer >> synthetic cross-transfer (more than 10pp gap):
     classifier uses non-structural features of real-Y

**Reasoning:** Pre-committed test for the central Line 2 question. Already
hypothesized given Line 1's "limited shared structure" finding: classifiers
likely use dataset-specific shortcuts.

---

## D28. Discriminator score (D-score)

**Decision:** Train a separate binary classifier (Random Forest, default tuning)
to distinguish real-X data from synthetic-from-BN-X data:

- Pool: 500K real-X + 500K synthetic-from-BN-X (1M rows total)
- Label: 0 = real, 1 = synthetic
- 80/20 train/test split
- D-score = ROC AUC of this classifier on the test set

**Interpretation:** D-score = 0.5 → real and synthetic indistinguishable
(BN is a faithful generative model). D-score → 1.0 → BN captures few
data characteristics. Per Cantone 2024.

Computed for each dataset.

---

## D29. Repeats and statistical reporting

**Decision:** **10 random seeds** per classifier training run. Report each
metric as mean ± standard deviation.

For D26 and D27, this means 10 × 4 scenarios × 2 classifiers = 80 trainings
per dataset = 160 total.

Plus D-score computation: 1 × 10 seeds × 2 datasets = 20 trainings.

---

## D30. Pre-committed verdict thresholds for Line 2

**LOCKED BEFORE COMPUTATION.** All thresholds are on a 0-100 percentage scale.

For *within-dataset fidelity* (D26):
- **Faithful BN:** synthetic-from-X test on real-X within 5 pp of baseline real-X self-test, AND D-score < 0.65
- **Moderately faithful BN:** within 10 pp AND D-score < 0.80
- **Poor BN:** > 10 pp gap OR D-score > 0.80

For *cross-dataset transfer* (D27):
- **Classifier behavior matches BN structure:** real cross-transfer and synthetic cross-transfer within 5 pp of each other
- **Classifier uses some non-structural features:** within 10 pp
- **Classifier relies heavily on non-structural features:** > 10 pp gap

These thresholds are committed to git **before** any computation. Findings
will be reported per these thresholds without adjustment.

---

## D31. Outputs

- `results/phase4/phase4_design_decisions.md` — this document
- `results/phase4/phase4_analysis.md` — Phase 4 deliverable: Line 2 verdict
- `results/phase4/parametric_bns/<dataset>.pkl` — fitted BN models (per pgmpy serialization)
- `results/phase4/synthetic_data/<dataset>.parquet` — sampled synthetic data
- `results/phase4/classifier_results.json` — all classifier performance numbers (per dataset, per scenario, per seed)
- `results/phase4/d_scores.json` — discriminator scores per dataset
- `src/phase4_*.py` — production scripts (one per major step)

---

## Hard pre-commitment

D30 thresholds are locked. After computing performance numbers, the verdict
is read off these thresholds without adjustment. If results are awkward
(e.g., 6 pp gap — between thresholds), we report it as such. We do not
refine the thresholds after seeing data.

---

## D32. Parent-set size cap (CPT explosion mitigation)

**Discovered during Phase 4 implementation.** Initial parametric BN fitting
on the consensus skeletons (D21) failed with NumPy memory errors:

- UNSW: attempted to allocate 1.47 PiB for one node's CPT
- CIC: attempted to allocate 1.96 TiB

Diagnosis: the consensus skeletons (197 UNSW, 255 CIC edges over 38 nodes)
contain hub nodes with very large in-degrees. With K=5 bins per feature, a
node with k parents has a CPT of 5^(k+1) cells. Hubs with 15+ parents
produce trillion-cell CPTs that are computationally intractable and have
no statistical content (5^16 cells from 500K samples → most cells are
empty/spurious).

**Decision:** **Cap each node's parent set at max 5 parents.** For nodes
exceeding the cap, retain the top-5 parents ranked by *bootstrap edge
frequency* in the dataset (most consistently detected dependencies kept).
Edges discarded by the cap are logged for the build report.

**Reasoning:**
- *Standard BN-learning practice.* Algorithms like K2, MMHC, GES use
  `max_indegree` as a built-in parameter. We apply the same principle
  post-hoc.
- *Tractable.* 5^6 = 15,625 cells per CPT; total CPT memory across the
  BN ≤ 38 × 15,625 ≈ 600K cells. Fits easily.
- *Information-preserving.* The retained parents are by definition the
  most reliably-detected dependencies in the bootstrap calibration.
  Dropped edges are below the top-5 in confidence.
- *Doesn't change the model class.* Still discrete BN with CPTs +
  Laplace smoothing per D22.

**Trade-off acknowledged:** for nodes where the cap binds (k > 5 parents
in the consensus), some structural information is lost. This is reported
in the Phase 4 build log per dataset (count of nodes affected, total edges
dropped, max-degree node before capping). If the cap binds for many
nodes, we report this as a finding ("BN structure inherently hub-like in
this data, requiring parent-set restriction for tractable parametric
estimation").

**Reconsider if:** the cap binds for >50% of nodes — would suggest cap=5
is too restrictive and we should reconsider the model class entirely
(e.g., switch to noisy-OR or logistic-CPD parameterizations as in D32-
alternative). Mitigation already documented as Option 2 in design notes.

**Implementation:** edit `src/phase4_build_parametric_bn.py` to compute,
per node, the bootstrap frequency of each incoming edge in the consensus,
sort by frequency descending, keep top 5.

---

## D33. Label inclusion in parametric BN

**Discovered during Phase 4 implementation.** Phase 2 bootstrap fits dropped
the `Label` column before structure learning (per `phase2_fit_one_bootstrap.py`,
`LABEL_COLS = ["Label", "Attack", "Attack_original"]` excluded). This means
the consensus skeletons (Phase 3) and the parametric BN built per D21-D32
do not contain Label as a node.

For Phase 4 Line 2 classifier-transfer experiments (D26, D27), synthetic
data must include Label correlated with features. Labels drawn independently
of features would produce trivially-failing classifiers (synthetic = noise).

**Decision:** Add `Label` to the parametric BN as a *child* of the **top-5
features most strongly associated with Label** by **`sklearn.feature_selection.mutual_info_classif`**.

Specifications:
- Same procedure per dataset (each dataset selects its own top-5 Label parents)
- All 500K discretized rows used for MI estimation
- Default sklearn parameters (`random_state=42` for reproducibility)
- Top-5 chosen to match D32's parent cap (consistency)
- Label CPD then estimated by Laplace-smoothed Bayesian estimation per D22

**Reasoning:**
- *Necessary for Line 2.* Without Label in the BN, classifier transfer
  cannot be tested — synthetic Labels would be uncorrelated with synthetic
  features.
- *Standard, non-tunable default.* sklearn's `mutual_info_classif` is the
  canonical method for feature-Label association in sklearn, with
  well-defined behavior. No hyperparameter tuning involved.
- *Symmetric across datasets.* Each dataset selects its own top-5, but the
  selection method is identical — no asymmetry in methodology.
- *Limit to 5 parents.* Matches D32 cap; keeps Label CPD tractable
  (5^6 = 15,625 cells).

**Trade-off acknowledged:** if a dataset has features that strongly predict
Label but were *not* in the consensus structural skeleton, those features
become Label-parents in the BN even though they have no other structural
context. This is intended — Label-prediction is a separate question from
feature-feature dependency.

**Reconsider if:** the top-5 Label-parents are nearly identical between
datasets — would suggest Label is determined by a small set of shared
features. We would still proceed with D33 but flag this as a finding for
the report ("classifier-relevant features are mostly shared across
datasets even though full BN structure is largely dataset-specific").

**Implementation:** modify `src/phase4_build_parametric_bn.py` to:
1. Compute MI(feature, Label) for each feature using sklearn
2. Select top-5 Label parents per dataset
3. Add Label as a node with those 5 parents, then fit Label's CPD

This ALSO requires re-fitting the BNs (one extra node, one extra CPD).
The structural part (consensus + cap) is unchanged; only Label and its
incoming edges are added.
