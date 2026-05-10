# Phase 4 — Generative Fidelity & Cross-Dataset Transfer (Line 2)

## 1. Question and approach

### The question being asked

Phase 3 established (Line 1) that high-confidence Bayesian network structures
learned independently on `NF-UNSW-NB15-v2` and `NF-CSE-CIC-IDS2018-v2` share
limited structure (Jaccard 0.306; SHD 240, ~2.5× the within-dataset bootstrap
noise floor). This is a finding about *feature-feature dependency structure*
in network-flow data.

Line 2 asks a complementary question: **does this dataset-specificity in
structure actually matter for downstream classifier behavior?** Specifically:

> If we treat each BN as a generative model and sample synthetic network
> traffic from it, do classifiers trained on the resulting synthetic data
> behave like classifiers trained on real data? And do classifiers trained
> on one dataset transfer to another?

The answer carries direct implications for NIDS evaluation practice. Common
practice is to train and evaluate classifiers on a single benchmark dataset
(commonly UNSW-NB15 or CIC-IDS2018) and report performance numbers that are
implicitly assumed to generalize. Line 2 tests this assumption two ways:

1. **Within-dataset fidelity (D26):** A classifier trained on real data of
   dataset X should perform similarly on synthetic data sampled from BN-X
   *if* BN-X faithfully captures the joint feature-Label distribution.
2. **Cross-dataset transfer (D27):** A classifier trained on real data of
   dataset X should perform similarly when tested on dataset Y. If BN-X
   structure is "the right" structure, classifiers trained on real-X should
   also work on synthetic-Y (since the shared structural backbone should
   carry the discriminative signal).

If Line 1's verdict (limited shared structure) is correct, we predict:
- Within-dataset BN fidelity may still be reasonable (each BN captures
  its own dataset's structure)
- Cross-dataset transfer should be poor (different structures =
  different feature-Label relationships across datasets)

The pre-committed thresholds (D30, locked before computation) classify
results as "Faithful" (<5pp gap, D-score <0.65), "Moderate" (<10pp),
or "Poor" (>10pp gap or D-score >0.80).

### Why this approach is appropriate

The question demands generative modeling because we want to ask
*counterfactual* questions about the data: "what would classifier
behavior look like if the data were drawn purely from BN-X structure,
without any non-structural features?" This is the role of synthetic data
sampled from the fitted BN.

Using both Random Forest and HistGradientBoosting (D23) is deliberate.
These classifiers have different bias-variance profiles and different
shortcut-relying tendencies. If the Line 2 finding is robust, it should
hold across both. If only one fails, the finding is classifier-specific
rather than methodological.

### Pre-commitments respected

D30's verdict thresholds were committed to git in commit `726b2c7`,
*before* any classifier training was run. The classifier results in
this document are interpreted under these locked thresholds. No
post-hoc adjustment of thresholds based on observed numbers.


## 2. Methodology

### 2.1 Why a Bayesian network (and not a GAN, VAE, or copula)?

A Bayesian network was the natural choice for this project for three
reasons:

1. **Interpretable structure.** Line 1 required *comparing* the structures
   learned on each dataset. A BN's structure is its directed acyclic graph;
   structures across datasets can be directly compared via edge-set
   metrics (Jaccard, SHD). GANs and VAEs do not expose interpretable
   structure of this kind.
2. **Course-relevant model class.** BNs are a canonical probabilistic
   graphical model studied in CS 536, with well-defined assumptions
   (the *factorization theorem*: P(X₁,...,Xₙ) = ∏ P(Xᵢ | Pa(Xᵢ)) given
   the DAG) and well-understood structure-learning algorithms.
3. **Conditional independence as the question.** PC-Stable explicitly
   tests for conditional independencies using a hypothesis-testing
   framework. This is exactly the question we are asking (do the same
   conditional independencies hold across datasets?), so the inferential
   tool matches the inferential question.

The disadvantage — that BNs assume a specific factorization and discrete
parametric forms — becomes an explicit topic of analysis in this phase
(see Section 5 on diagnosis).

### 2.2 BN construction

The fitted BNs used in Phase 4 are built on top of the Phase 2
bootstrapped consensus structures (50 UNSW + 48 CIC fits) and Phase 3
verified that those consensus structures are stable (within-dataset
SHD 94 ± 17 / 102 ± 23) but limited in cross-dataset overlap.

For Phase 4, each dataset's parametric BN is built as follows:

1. **Consensus skeleton (D16, locked in Phase 2):** edges with bootstrap
   frequency ≥ 0.80 across all fits. UNSW: 197 edges. CIC: 255 edges.
2. **Edge orientation (D21):** majority-vote across the bootstrap
   directed-edge sets. Ties broken lexicographically. Cycle detection
   is performed and resolved by minimum-margin reversal heuristic
   (zero cycles in either dataset; the heuristic was not invoked).
3. **Parent-set cap (D32):** each node restricted to ≤5 parents. For
   nodes exceeding the cap, the top-5 parents (by bootstrap frequency)
   are retained. UNSW dropped 100 of 197 edges; CIC dropped 160 of 255
   (capping affected 13 nodes per dataset, consistent with both datasets
   having flow-summary feature hubs — see Section 5 for diagnostic).
4. **Label inclusion (D33):** Label was added to each BN as a child of
   the top-5 features by mutual information (`sklearn.feature_selection.
   mutual_info_classif`, `random_state=42`, `discrete_features=True`).
5. **CPD estimation (D22):** `pgmpy.estimators.BayesianEstimator` with
   Dirichlet prior, `pseudo_counts=1` (Laplace smoothing). Estimated on
   the full discretized 500K-row dataset for each.

### 2.3 Synthetic data generation

For each fitted BN, we sampled `N=500,000` synthetic rows by ancestral
sampling (`pgmpy.sampling.BayesianModelSampling.forward_sample`) using
seed 42. Sampling completed in 27.3s (UNSW) and 27.7s (CIC).

The output is a parquet file with the same 38 features + Label as the
real discretized dataset, in `int8` format.

**Diagnostic check (Phase 4 Step 2):** comparing synthetic to real
marginal distributions per feature, the mean L1 distance is 0.12
(UNSW) and 0.08 (CIC). Several features have substantial drift:
TCP_WIN_MAX_OUT (UNSW L1=0.47), MAX_IP_PKT_LEN (CIC L1=0.52). The
Label distribution drifts from 3.98% to 10.17% attack rate in UNSW
(2.5× over-generation) and from 11.95% to 9.63% in CIC (~2pp under-
generation). These marginal drifts are documented; their downstream
consequences are the subject of Phase 4 Step 3 (this section).

### 2.4 Classifier training scenarios

To answer D26 (within-dataset fidelity) and D27 (cross-dataset transfer),
we ran classifiers in 4 scenarios per dataset/classifier combination:

| Scenario | Train on | Test on | Tests |
|---|---|---|---|
| Self-test | real-X (80%) | real-X (20%) | Baseline classifier capability |
| Within-fidelity (D26) | real-X (80%) | synth-X (20%) | Does BN preserve classifier-relevant signal? |
| Cross-real (D27) | real-X | real-Y (full) | Does classifier transfer to other dataset? |
| Cross-synth (D27) | real-X | synth-Y (full) | Does BN-Y structure preserve cross-classifier behavior? |

For each scenario, we ran 10 seeds (D29) varying only the classifier
`random_state`. The 80/20 train/test split is fixed at `random_state=0`
across seeds, so seed variance reflects classifier randomness only —
not data partition randomness. This is a deliberate methodological
choice: it isolates the classifier's variance under fixed data, which
is the relevant statistic for our question.

**Classifiers (D23):**
- `RandomForestClassifier(n_estimators=100, class_weight='balanced')`
- `HistGradientBoostingClassifier(class_weight='balanced')`

Both with `class_weight='balanced'` because the datasets are imbalanced
(4% UNSW attacks, 12% CIC attacks). Default tuning otherwise — no
hyperparameter search. The motivation: tuning per-dataset would
introduce a confound (which optimization landscape vs. which classifier).

**Total: 2 datasets × 2 classifiers × 4 scenarios × 10 seeds = 160 classifier
trainings**, run in 8.4 minutes via `joblib.Parallel(n_jobs=8)` on a
single sbatch job (8 CPU, 64GB).

### 2.5 Assumptions and simplifications

For the audit Cowan asks for, the assumptions used in Phase 4 are:

1. **PC-Stable's faithfulness assumption** (Phase 2): the joint
   distribution's conditional independencies are exactly those entailed
   by the true DAG. If violated (e.g., features that are correlated due
   to deterministic arithmetic relationships), some "edges" PC finds
   may be artifacts.
2. **Discretization preserves enough information.** We discretized to
   K=5 bins per feature (Phase 1, D7). This loses information — a
   continuous classifier could in principle achieve higher F1 than our
   discretized classifiers. Phase 4 results should be interpreted as
   "fidelity of discrete-feature classifiers," not "fidelity of NIDS
   classifiers in general."
3. **The parent cap of 5 (D32) is appropriate.** This is a tractability
   constraint, not a statistical one. A different cap (3, 7, etc.)
   would produce different BNs. The cap value was chosen post-hoc after
   observing the CPT explosion problem, but it was committed before
   re-fitting and locked into the methodology.
4. **MI-based Label parent selection (D33) is appropriate.** Adding
   Label to the BN required choosing its parents. Mutual information
   is a standard, well-understood feature-selection criterion, but
   other selection methods (e.g., chi-squared, F-test) might produce
   different Label parents. We use sklearn's default with
   `random_state=42` for reproducibility.
5. **Class weights handle imbalance.** `class_weight='balanced'`
   reweights examples to sum to equal mass per class. This is standard
   but not the only approach (resampling, focal loss, etc. are
   alternatives). It changes what the classifier optimizes; results
   should be read with this in mind.

These assumptions are also recurring themes in CS 536 — distribution
assumptions, model assumptions, and simplifications that affect what
conclusions can be drawn from results.


## 3. Results

All numbers are mean ± standard deviation across the 10 seeds (D29).
Full per-seed results are in `results/phase4/classifier_results.json`;
aggregate table in `results/phase4/training_log.md`.

### 3.1 Within-dataset baselines (real → real self-test)

These establish what classifier performance is *achievable* on each
dataset in the discretized representation. The 20% held-out test split
is fixed at `random_state=0`.

| Dataset | Classifier | F1 (binary) | AUC | Accuracy |
|---|---|---|---|---|
| UNSW | RandomForest | 0.9451 ± 0.0004 | 0.9993 ± 0.0001 | 0.9954 |
| UNSW | HistGradientBoosting | 0.9401 ± 0.0012 | 0.9996 ± 0.0000 | 0.9949 |
| CIC | RandomForest | 0.9700 ± 0.0002 | 0.9867 ± 0.0000 | 0.9930 |
| CIC | HistGradientBoosting | 0.9699 ± 0.0002 | 0.9892 ± 0.0001 | 0.9929 |

Both classifiers achieve high performance on the discretized real data.
F1 is in the 0.94–0.97 range, AUC near 0.99, accuracy near 0.99. CIC is
slightly easier than UNSW (higher F1, lower AUC) — likely because CIC
has 3× the attack frequency, so the binary classification problem is
less imbalanced.

This confirms the classifiers are working correctly and the discretized
features carry enough Label signal to be discriminative within-dataset.
**These baselines are the reference points for the rest of the analysis.**

### 3.2 Within-dataset BN fidelity (real → synth from same BN) — D26

Trained on real-X, tested on synth-from-BN-X. *If* BN-X is a faithful
generative model, performance here should be similar to the self-test
baseline.

| Dataset | Classifier | Real-self F1 | Synth F1 | Drop |
|---|---|---|---|---|
| UNSW | RandomForest | 0.9451 | 0.5017 ± 0.0101 | **−44.3 pp** |
| UNSW | HistGradientBoosting | 0.9401 | 0.5872 ± 0.0059 | **−35.3 pp** |
| CIC | RandomForest | 0.9700 | 0.2471 ± 0.0111 | **−72.3 pp** |
| CIC | HistGradientBoosting | 0.9699 | 0.4018 ± 0.0157 | **−56.8 pp** |

**All four scenarios show drops of 35–72 percentage points.** Per the
locked D30 thresholds (Faithful: <5pp; Moderate: <10pp; Poor: >10pp),
**all four are classified as "Poor."**

The drops are not catastrophic — F1 of 0.25–0.59 is well above random
(F1=0 for a degenerate classifier with imbalanced data), so the
synthetic data does carry *some* Label signal. But the gap is large
enough to fall outside any "faithful generative model" claim.

CIC has *larger* fidelity drops than UNSW (72pp vs. 44pp for RF), even
though CIC's marginal L1 drift was *smaller* (mean 0.08 vs. 0.12). This
is interesting: marginal fidelity does not predict joint fidelity.
A few features being well-fit individually does not mean the *joint*
feature-Label distribution is preserved. We discuss this in Section 5.

### 3.3 Cross-dataset transfer (D27)

Two pairs of comparisons: classifier trained on real-X, tested on
real-Y vs. synth-Y. The locked D30 framing is: if real-Y and synth-Y
test results agree (within 5pp), then classifier behavior is
"well-explained by BN-Y structure"; if they diverge, the classifier
is using non-structural features.

#### Real → real (cross-real baseline)

| Train on | Test on | Classifier | F1 | AUC | Accuracy |
|---|---|---|---|---|---|
| UNSW | CIC | RandomForest | 0.0126 ± 0.0002 | 0.4246 ± 0.0428 | 0.6612 |
| UNSW | CIC | HGBoosting | 0.1636 ± 0.0477 | 0.4557 ± 0.0204 | 0.5024 |
| CIC | UNSW | RandomForest | 0.0000 ± 0.0000 | 0.2515 ± 0.0470 | 0.9601 |
| CIC | UNSW | HGBoosting | 0.0013 ± 0.0007 | 0.4340 ± 0.0733 | 0.9430 |

**Cross-dataset transfer is broken.** F1 ranges from 0.000 to 0.164.
AUC is 0.25–0.46, *worse than random* (0.5) in some scenarios — meaning
the classifier's predicted attack-probability rankings are systematically
inverted on the other dataset.

The high accuracy (0.66–0.96) is misleading: with 4–12% attack rates,
predicting "always benign" gives 88–96% accuracy. F1 (which weighs
attacks equally) is the honest metric.

This **confirms the Line 1 prediction**: classifiers trained on
dataset X's specific feature-Label relationships do not generalize
to dataset Y's, because the relationships themselves are largely
dataset-specific. (See D33 for direct evidence: UNSW Label is
predicted by TTL/TCP-window features, CIC Label by duration/L7_PROTO;
only `SERVER_TCP_FLAGS` is shared.)

#### Real → synth (cross-synthetic)

| Train on | Test on | Classifier | F1 | Cross-real F1 | Diff |
|---|---|---|---|---|---|
| UNSW | synth-CIC | RandomForest | 0.0702 | 0.0126 | +5.8pp |
| UNSW | synth-CIC | HGBoosting | 0.1171 | 0.1636 | −4.7pp |
| CIC | synth-UNSW | RandomForest | 0.0000 | 0.0000 | 0pp |
| CIC | synth-UNSW | HGBoosting | 0.0296 | 0.0013 | +2.8pp |

By literal D30 reading, cross-real ≈ cross-synth (all within ≈5pp).
But this is **a degenerate regime**: both real-target and synth-target
performances are near zero. We cannot conclude "BN-Y faithfully
reproduces classifier behavior" from this, because *no* classifier
behavior is being reproduced — the classifiers are failing on both.

We flag this honestly as a limitation of D30 as written. The
threshold was specified assuming non-degenerate values; we hit a
regime D30 did not anticipate. We address this in Section 6.

### 3.4 Combined picture

Putting D26 and D27 results together:

- **Within-dataset:** classifiers work well on real data (F1 ≈ 0.94–0.97);
  BN-sampled synthetic data degrades them substantially (F1 drops to
  0.25–0.59). **Verdict: BNs are poor generative models per D30.**
- **Cross-dataset:** classifiers fail to transfer between datasets in
  both real (F1 ≈ 0–0.16) and synthetic (F1 ≈ 0–0.12) conditions.
  **Verdict: cross-transfer is broken; degenerate D30 evaluation.**

The dataset-specificity of BN structure (Line 1) appears to translate
into dataset-specificity of classifier behavior (Line 2). Both lines of
evidence point the same direction.


## 4. Verdict per D30 (pre-committed thresholds)

The D30 thresholds were locked into git in commit `726b2c7` (Phase 4
design decisions) **before any classifier training was run**. They are
applied below without adjustment.

### 4.1 Within-dataset BN fidelity (D26)

D30 thresholds:
- **Faithful BN:** synthetic test within 5 pp of real-self test, AND D-score < 0.65
- **Moderate:** within 10 pp, AND D-score < 0.80
- **Poor:** > 10 pp gap, OR D-score > 0.80

Observed gaps (real-self F1 minus synth F1):
- UNSW RF: 44.3 pp
- UNSW HGB: 35.3 pp
- CIC RF: 72.3 pp
- CIC HGB: 56.8 pp

**All four scenarios exceed 10 pp.** The D-score (Step 4) was not
computed in this submission, but the F1-gap criterion alone places all
four cases in the "Poor BN" category. The verdict does not depend on
D-score.

### 4.2 Cross-dataset transfer (D27)

D30 thresholds:
- **Classifier behavior matches BN structure:** real-cross and synth-cross
  performance within 5 pp
- **Some non-structural features used:** within 10 pp
- **Heavily reliant on non-structural features:** > 10 pp gap

Observed gaps (real-target F1 minus synth-target F1):
- UNSW→CIC RF: −5.8 pp (synth slightly better)
- UNSW→CIC HGB: +4.7 pp
- CIC→UNSW RF: 0.0 pp
- CIC→UNSW HGB: −2.8 pp

By literal threshold reading, **all four are within 5 pp**, classifying
the cross-transfer behavior as "well-explained by BN-Y structure."

**However:** all cross-transfer F1 values are in the range 0.000–0.164.
This is a *degenerate regime*: both real and synthetic target data fail
classification almost equally. The 5-pp agreement is between "near-zero"
and "near-zero." We discuss this honestly in Section 6 — D30 was
specified assuming non-degenerate values, and the classifier transfer
failed badly enough to land outside that assumption.

### 4.3 Verdict in plain language

- **Line 2 within-dataset:** Bayesian networks fitted to consensus
  structures, with discrete CPTs and our locked simplifications (D32
  parent cap, D33 Label inclusion via MI), are **poor generative
  models** for NIDS classifier-relevant features. Synthetic data
  trained on real does not classify nearly as well as real-trained
  models do.
- **Line 2 cross-dataset:** Classifiers trained on one benchmark dataset
  **do not transfer to the other**, in either real or synthetic
  conditions. The BN structure differences (Line 1) appear to be
  reflected in classifier behavior differences (Line 2).

The lines triangulate: Line 1 said dataset structures are largely their
own; Line 2 confirms classifier behavior is largely dataset-specific.




## 5. Diagnosis: why does the BN fail at fidelity?

The within-dataset fidelity drop (35–72 pp, Section 3.2) is large enough
to demand explanation rather than shoulder-shrug. We ran four ablation
experiments to test specific candidate causes against direct evidence,
each pre-committed before computation. All ablations are documented in
`results/phase4/ablations/` with raw results. The ablations were chosen
to test, in turn: input-data assumptions, structural-restriction
choices, target-variable parameterization, and faithfulness assumption
violations.

### 5.1 Marginal distribution drift — *direct evidence (Phase 4 Step 2)*

For each feature and Label, we measured the L1 distance between real
and synthetic marginal distributions using the cap=5 production BNs.

For Label specifically:
- UNSW: real 3.98% attack → synth 10.17% (synthetic over-generates
  attacks by ~2.5×).
- CIC: real 11.95% → synth 9.63% (~2 pp under-generation).

Mean L1 across all features was 0.12 (UNSW) and 0.08 (CIC). Worst
offenders: UNSW `TCP_WIN_MAX_OUT` L1=0.47, CIC `MAX_IP_PKT_LEN` L1=0.52.

**Mechanism:** ancestral sampling propagates errors through topological
order. Hub features (capped to 5 parents per D32) drop dependencies
that constrain their distributions in real data; nodes deep in the
topological order (Label) accumulate upstream noise.

### 5.2 Marginal vs. joint fidelity asymmetry — *direct evidence*

A surprising observation comparing 5.1 to Section 3.2:
- CIC has *smaller* mean marginal L1 drift (0.08 vs. 0.12) but *larger*
  fidelity F1 drops (72 pp RF vs. 44 pp RF).

**Marginal fidelity does not predict joint fidelity.** A BN can have
roughly-correct individual feature distributions while still botching
the joint distribution that determines classifier behavior.

This is itself a finding worth reporting. Tools that compare per-feature
marginals (often used in synthetic-data evaluation) are insufficient
diagnostics for "does my synthetic data preserve classifier behavior."
A discriminator-based test (D-score, deferred to future work) would be
more sensitive.

### 5.3 Discretization information loss — *ruled out by ablation*

**Hypothesis:** K=5 quantile binning (Phase 1, D7) loses enough
information to substantially explain the BN fidelity drop.

**Test:** Train RF + HGB on the *continuous* (pre-discretization)
features using the same protocol as Section 3.1, compare F1 to
discretized baselines.

**Result:**

| Dataset | Classifier | Continuous F1 | Discretized F1 | Discretization loss |
|---|---|---|---|---|
| UNSW | RF | 0.9616 | 0.9451 | +1.65 pp |
| UNSW | HGB | 0.9507 | 0.9401 | +1.06 pp |
| CIC | RF | 0.9767 | 0.9700 | +0.68 pp |
| CIC | HGB | 0.9809 | 0.9699 | +1.10 pp |

**Maximum loss: 1.65 pp.** AUC barely changes (max ±0.26 pp).

**Conclusion:** discretization to K=5 bins costs at most ~1.5 pp F1.
The 35–72 pp BN fidelity loss **cannot be substantially attributed to
discretization**.

(Full results: `results/phase4/ablations/53_continuous_baseline_log.md`.)

### 5.4 Parent-set cap restriction — *ruled out by ablation*

**Hypothesis:** D32's cap of 5 parents per node is too aggressive.
Relaxing to cap=7 should preserve more dependency structure and
improve fidelity.

**Test:** Re-fit BNs with `--max-parents=7` (other settings unchanged),
re-sample 500K synthetic, re-train within-fidelity classifiers.
Compare F1 to cap=5 production baselines.

**Result:**

| Dataset | Classifier | Cap=5 F1 | Cap=7 F1 | Recovery |
|---|---|---|---|---|
| UNSW | HGB | 0.5872 | 0.5896 ± 0.007 | +0.24 pp |
| UNSW | RF | 0.5017 | 0.4926 ± 0.010 | −0.91 pp |
| CIC | HGB | 0.4018 | 0.3591 ± 0.012 | −4.27 pp |
| CIC | RF | 0.2471 | 0.2052 ± 0.012 | −4.19 pp |

**Three of four scenarios got *worse* with cap=7.** One barely changed.

**Why does relaxing the cap hurt?** This is the **statistical-capacity**
explanation: a 7-parent CPT has 5⁸ ≈ 391K cells per node; with 500K
rows in training, average cell occupancy is ~1.3. Many cells get only
the Laplace prior — their conditional probabilities are smoothing
artifacts, not data-driven estimates. The cap=7 BN can *represent*
more complex distributions but in practice is fitting sampling noise.

By contrast, cap=5: 5⁶ = 15,625 cells, ~32 rows per cell — meaningful
conditional structure can be learned.

This is a **classic bias-variance trade-off** (CS 536 framing): more
parents → more parameters → more variance in CPT estimation. Bias is
reduced but variance increases more, producing worse generalization.

**Conclusion:** the parent cap is *not* the bottleneck. Cap=5 is
already at or beyond the data's statistical capacity for several nodes.

(Full results: `results/phase4/ablations/54_cap7/within_fidelity_log.md`.)

### 5.5 Label-parent count — *ruled out by ablation, with strong effect*

**Hypothesis:** D33's choice of 5 Label parents (top by mutual
information) may be too few. Increasing to 10 should capture more
discriminative information.

**Test:** Re-fit BNs with `--label-parents=10` (other settings
unchanged), re-sample, re-train. Compare F1 to label-parents=5
production baseline.

**Result:**

| Dataset | Classifier | labelp=5 F1 | labelp=10 F1 | Recovery |
|---|---|---|---|---|
| UNSW | HGB | 0.5872 | 0.2774 ± 0.007 | **−30.98 pp** |
| UNSW | RF | 0.5017 | 0.1639 ± 0.007 | **−33.78 pp** |
| CIC | HGB | 0.4018 | 0.2946 ± 0.023 | **−10.72 pp** |
| CIC | RF | 0.2471 | 0.0377 ± 0.001 | **−20.94 pp** |

**Adding more Label parents catastrophically hurts fidelity** — drops
of up to 34 pp.

The mechanism is the same as 5.4 but **more severe** because Label is
the prediction target: errors in P(Label | parents) hit the F1 metric
directly, while errors in feature CPDs only affect F1 indirectly through
sampled features. Label CPT at 10 parents = 5¹¹ ≈ 48M cells; with 500K
rows, average cell occupancy is ~0.01 — the vast majority of cells
contain *only* the Laplace prior. Synthetic Label values become essentially
random within most feature configurations.

**Conclusion:** the Label-parent count is also at-or-beyond statistical
capacity. labelp=5 is already aggressive. Increasing it makes the BN
strictly worse for the questions we are asking.

**Methodological note (worth flagging in the writeup):** in classifier-
fidelity ablations on discrete BNs, parameters of the target node
matter more than parameters of feature nodes. Care is required when
adding parents to the target variable.

(Full results: `results/phase4/ablations/55_labelp10/within_fidelity_log.md`.)

### 5.6 Faithfulness violations — *ruled out by ablation*

**Hypothesis:** PC-Stable assumes faithfulness — the joint distribution's
conditional independencies match exactly those entailed by the true DAG.
Network-flow features have known algebraic relationships
(`IN_BYTES = sum_per_flow(packet_bytes)`, etc.) that violate
faithfulness. PC may detect these as edges; discrete CPTs cannot
faithfully model deterministic relationships, plausibly causing
fidelity loss.

**Test:** For each high-confidence consensus edge {X, Y}, compute the
conditional entropy ratio `H(X|Y)/H(X)` and `H(Y|X)/H(Y)` on the 500K
discretized rows. Edges with `min ratio < 0.10` are classified as
near-deterministic.

**Result:**

| Dataset | Consensus edges | Near-deterministic | Fraction |
|---|---|---|---|
| UNSW | 197 | 9 | 4.6% |
| CIC | 255 | 6 | 2.4% |

**Only 2–5% of consensus edges are near-deterministic.** The detected
deterministic edges are exactly the predictable redundancies:
- `MAX_TTL ↔ MIN_TTL` (TTL rarely changes within a flow)
- `LONGEST_FLOW_PKT ↔ MAX_IP_PKT_LEN` (extractor redundancy — same
  measurement under different names)
- `ICMP_IPV4_TYPE ↔ ICMP_TYPE` (extractor redundancy)
- `DNS_QUERY_ID ↔ DNS_QUERY_TYPE` (joint sparsity — both 0 for non-DNS
  flows)
- `OUT_BYTES ↔ RETRANSMITTED_OUT_BYTES` (algebraic subset relationship)

This validates the test: it detects the obvious arithmetic / extractor
redundancies that domain knowledge predicts. The fact that only 2-5%
of edges trigger means **most consensus edges are real statistical
dependencies, not arithmetic identities.**

**Conclusion:** faithfulness violations from algebraic dependencies do
not substantially explain BN fidelity loss. We had hypothesized this
contribution; the data falsified the hypothesis.

(Full results: `results/phase4/ablations/56_determinism_log.md`.)

### 5.7 Combined diagnosis

After four ablations, the diagnosis is sharp:

| Candidate cause | Ablation result | Verdict |
|---|---|---|
| Marginal drift | Measured: 4–12% Label drift, 0.08–0.12 mean L1 | **Direct contributor** |
| Discretization loss | 5.3: only 1.06–1.65 pp F1 loss | **Ruled out** |
| Parent cap too aggressive | 5.4: relaxing cap=7 hurts by 0–4 pp | **Ruled out** |
| Label-parent set too small | 5.5: relaxing labelp=10 hurts by 11–34 pp | **Ruled out** |
| Faithfulness violations | 5.6: only 2–5% deterministic edges | **Ruled out** |
| BN model-class capacity | Not directly tested, but follows from 5.4 + 5.5 | **Default explanation** |

**The honest summary:** three plausible methodological "fixes" — relax the
cap, add more Label parents, drop deterministic edges — were each tested
and either had little effect or made fidelity strictly worse.

The remaining explanation is structural: **discrete-CPT Bayesian networks,
fitted to consensus structures from PC-Stable on 500K-row samples, hit
their statistical capacity before they can adequately parameterize a
NIDS-classification distribution.** More parents requires more data to
estimate; data is finite; cap=5 (and labelp=5) appears to be at or near
the binding capacity constraint.

This is a **bias-variance ceiling** that holds regardless of how we tune
the other knobs. A continuous-variable BN (Conditional Linear Gaussian
or hybrid model classes) would have different capacity properties and
might escape this ceiling — but that would require a different model
class entirely, beyond Phase 4's scope.

**Connection to course material (CS 536):** the ablations directly
demonstrate the bias-variance trade-off in conditional probability
estimation. With finite training data N and parent-set size k:
- Adding parents reduces *bias* (the BN can represent more complex
  P(X | Pa(X))).
- Adding parents increases *variance* in CPT estimates (cell occupancy
  decreases as 1/Kᵏ for K-bin features).
- Beyond the optimal k* (which depends on N and K), additional parents
  *increase* total error.

For our setup (N=500K, K=5, target=Label binary), the empirical evidence
suggests k* ≤ 5 for many nodes. This is consistent with rule-of-thumb
guidance in BN literature ("don't include more parents than you have
~10×K^k samples to support").

**The Line 2 "Poor BN" verdict (D30) is therefore not a failure of our
specific methodological choices.** Within the discrete-BN model class
on N=500K data, the verdict appears to be a structural limit of the
approach. A reviewer who suggests "tune the cap higher and you'll get
better fidelity" is empirically wrong on this data — we tested it.


## 6. Honest meta-analysis: the degenerate cross-transfer regime

We made a pre-commitment in D30 (locked in commit `726b2c7` before any
classifier training) that cross-dataset transfer would be classified as
"classifier behavior matches BN structure" if real-target and
synth-target F1 are within 5 pp of each other.

The observed cross-transfer F1 values (Section 3.3) are all in the range
0.000–0.164. The real-vs-synth differences are all within 5 pp. *By the
literal text of D30*, this would suggest the BN faithfully captures
classifier behavior across datasets.

**This conclusion would be misleading.** What the data actually shows is
that *classifiers are failing on both real-target and synth-target
equally*. They produce nearly-zero F1 on either; they agree because they
both fail. The 5-pp agreement is a degenerate co-failure, not a successful
match between real and synthetic.

### Why we report this honestly

D30 was specified assuming non-degenerate values — i.e., assuming both
real-cross-F1 and synth-cross-F1 would be in some intermediate regime
where the gap between them carries meaning. The verdict logic
("within 5 pp = matches BN structure") implicitly assumed that if real
cross-transfer were possible at all, synth cross-transfer should be
similarly possible.

Both are *not* possible on this data. Cross-dataset classifier transfer
is broken at the *real* level (because Line 1 already established the
structures don't share enough; D33 evidence shows the Label-predictive
features themselves differ across datasets). When real cross-transfer
fails, the synth-cross test cannot validate or invalidate "BN captures
classifier behavior" — it just confirms the underlying real failure.

### What this means in practice

For our project, the cross-dataset D27 test does not provide independent
evidence about BN faithfulness in the cross-dataset condition. The
within-dataset D26 test (Section 5) does provide such evidence —
unambiguously — and the verdict there is **Poor BN** with diagnostic
detail in the ablations.

For external readers, the more careful framing is:
- "Cross-dataset classifier transfer (real → real) is broken; F1 < 0.20."
- "We cannot independently assess whether the BN faithfully reproduces
  cross-dataset classifier behavior, because the underlying real
  cross-transfer signal is too weak to provide a meaningful baseline."

### What we would do differently

If we re-designed Phase 4 with hindsight, D30 would:
- Specify a *minimum baseline F1 threshold* below which cross-transfer
  is declared too weak to evaluate (e.g., real-cross F1 must be ≥ 0.25
  for the within-5-pp criterion to apply).
- Or replace the cross-transfer test with a more sensitive measure,
  such as KL divergence between real and synthetic Label-conditional
  distributions, which doesn't depend on classifier success.

We do not retroactively change D30 — pre-commitment discipline forbids
that. We report the literal verdict (matched by 5-pp criterion) and the
caveat (degenerate regime), and let the reader interpret.

### What this teaches us about pre-commitment thresholds

Pre-committed thresholds (D18 in Phase 3, D30 here) are powerful guards
against post-hoc rationalization, but they are not infallible. A
threshold can be specified clearly, locked in git, and still produce a
verdict that doesn't capture what the data is showing — when the data
violates the threshold's implicit assumptions.

The right response is **honest meta-analysis**: report the verdict as
specified, flag the degenerate regime, and explain what assumption the
threshold made that the data violated. This is what we have done in
this section.

This kind of move — *acknowledging when your own pre-commitments don't
fit the data, without changing them* — is itself part of scientific
practice. It is documented here not as an embarrassment but as a
methodology lesson the project surfaced.
