# Course-material connections

This document maps explicit CS 536 concepts to specific places they appear
in the project. Cowan asked: *"What are you assuming about the underlying
distributions? If you're fitting a model, what are the assumptions inherent
in that model? How do you know you've avoided overfitting?"*

This document answers those questions concept by concept.

For full methodology see `results/phase{0..4}/`. For the project's central
finding see `TRIANGULATION.md`. For assumptions and scope see `LIMITATIONS.md`.

## 1. Probabilistic graphical models

### 1.1 Bayesian network factorization theorem
The core theoretical object of this project is a discrete Bayesian network.
Given a DAG G over variables X₁, …, Xₙ, the factorization theorem states:

  P(X₁, …, Xₙ) = ∏ᵢ P(Xᵢ | Pa(Xᵢ))

This factorization is what makes BNs *useful*: a joint distribution with
~5³⁸ possible value combinations is represented by per-node CPTs whose
total parameter count is the sum of `|Xᵢ| × ∏ⱼ |Pa_j(Xᵢ)|` across nodes.

**Where this appears:** every parametric BN we fit (Phase 4, D22) relies
on this factorization. Each node's CPT is estimated independently
conditional on its parent set, which is only valid because the factorization
theorem says that's all we need.

**The cost:** the factorization theorem assumes the DAG correctly encodes
the *true* conditional independencies of the joint distribution. PC-Stable
attempts to learn this DAG from data, but does so under the **faithfulness
assumption** (Section 1.3 below), which may be violated.

### 1.2 d-separation and conditional independence
The DAG's edges encode conditional independence statements via d-separation:
two variables are conditionally independent given a separating set if and
only if every path between them is blocked.

**Where this appears:** PC-Stable (Phase 2 structure learning) tests
conditional independence statements via χ² tests on contingency tables
and uses the results to add or remove edges. The whole structure-learning
algorithm is built on the equivalence between graphical d-separation
and statistical conditional independence.

**Connection to the bootstrap calibration (Phase 2 D8–D14):** because
finite-sample CI tests are noisy, the same conditional independence
question can return different answers across bootstraps. We measured
the resulting structural variance (within-dataset SHD ≈ 94 ± 17 / 102 ± 23)
explicitly, which gives us a noise floor against which to compare
cross-dataset distance.

### 1.3 Faithfulness assumption
PC-Stable assumes that the joint distribution's conditional independencies
match exactly those entailed by the DAG via d-separation. This is the
**faithfulness assumption**.

For real-world data, faithfulness can be violated by:
- Algebraic relationships (deterministic functional dependencies)
- Adversarial coincidences (variables that happen to be independent due
  to specific parameter values)

**What we did to test this:** Phase 4 ablation 5.6 directly measured the
fraction of consensus edges that are *near-deterministic* (conditional
entropy ratio < 0.10). On both datasets, only 2.4–4.6% of edges are
near-deterministic — the obvious arithmetic and extractor-redundancy
identities. Faithfulness is *largely* respected by our data.

This is a CS 536-relevant move: rather than just citing the assumption,
we tested its empirical violations and found them small.

### 1.4 Causal sufficiency
PC-Stable also assumes no unmeasured confounders (causal sufficiency).
We do not interpret learned edges causally — our questions are about
*structural similarity across datasets* and *generative fidelity*, both
of which are well-posed without causal claims (see `LIMITATIONS.md` §2.2).

## 2. Structure learning algorithms

### 2.1 PC-Stable as constraint-based learning
PC-Stable is a *constraint-based* structure learner: it builds the DAG
by testing conditional independencies and using the results to constrain
which edges must, must-not, or might exist.

**Why we chose it (D8 reasoning):**
- *Conditional-independence-based*. The questions we're asking are
  fundamentally about CIs ("do the same CIs hold across datasets?"), so
  the algorithm matches the question.
- *Order-independent*. PC-Stable's stable variant produces the same
  output regardless of variable ordering.
- *Has known soundness/completeness theorems* under faithfulness +
  causal sufficiency.

**Trade-off vs. score-based methods (e.g., GES, MMHC):**
- Score-based methods optimize a global criterion (BIC, BDe) and may be
  more robust to noise.
- Constraint-based methods make local decisions (each CI test is
  independent), which makes their output structure interpretable as
  "which CIs were detected" — directly useful for our cross-dataset
  comparison.

We did not run a score-based comparison; this is a documented limitation.

### 2.2 Hyperparameters and the bias-variance trade-off in PC
The two key PC hyperparameters we set:
- **alpha (significance threshold):** lower alpha = fewer edges (more
  conservative). We used 0.01 (D9).
- **max_cond_vars:** maximum size of conditioning set in CI tests.
  Higher = more thorough but exponentially slower. We used 3 after
  measuring that depth=4 timed out at 48h (D10).

Both choices are bias-variance trade-offs:
- Lower alpha → more bias (we miss real edges) but lower variance
  (consensus is more reproducible).
- Lower max_cond_vars → more bias (we miss edges that are independent
  conditional on larger sets) but lower variance (faster fitting,
  less small-sample noise).

We picked the lower-variance side of both knobs *because* we wanted to
report findings that are stable across bootstraps. The within-dataset
noise floor of ~98 SHD is the empirical measure of how much variance
our choices produce.

## 3. Bootstrap as a non-parametric variance estimator

### 3.1 Why bootstrap
The bootstrap is a textbook (Efron, 1979) non-parametric method for
estimating the sampling distribution of a statistic. Given a single
finite sample of size N, generate B resamples (with replacement) of
size N from the original sample, compute the statistic on each, and
report the empirical distribution.

**Where it appears in this project:** Phase 2 generates B=50 (UNSW)
and B=48 (CIC) bootstrap fits of the structure-learning algorithm.
Our "statistic" is the learned DAG skeleton. The bootstrap distribution
is the distribution of skeletons we would get under resampling.

**Why this matters for Line 1 (cross-dataset comparison):** without
the bootstrap, we cannot tell if a cross-dataset distance of "240 SHD"
is large or small. The bootstrap tells us: within a single dataset,
SHD between bootstrap pairs is 98 ± 20. Cross-dataset SHD of 240 is
~7σ above this — distinguishable from sampling noise.

This is *exactly* the use of bootstrap as a variance estimator that
the course covers.

### 3.2 Cost of bootstrap
The cost is computational: B fits per dataset. Phase 2 took ~14h × 50
= ~700 hours of CPU time per dataset. We managed this via SLURM array
parallelization across 50 simultaneous bootstrap fits, completing in
~18 hours wall-clock per dataset.

## 4. Information theory

### 4.1 Mutual information for feature selection (D33)
For Phase 4 D33, we needed to select which features should be Label's
parents in the parametric BN. The chosen criterion was
**mutual information**:

  I(X; Y) = H(X) − H(X | Y) = ∑_{x,y} P(x,y) log₂(P(x,y) / [P(x) P(y)])

We used `sklearn.feature_selection.mutual_info_classif` (continuous-X,
discrete-Y variant), `random_state=42`, on the discretized 500K rows.

**Why this works:** MI is a non-parametric measure of dependency. It
captures non-linear relationships that linear methods (correlation,
F-test) miss, and is symmetric (`I(X;Y) = I(Y;X)`). For categorical
target variables, MI directly quantifies "how much information about
the target is in this feature."

**The course connection:** information theory provides a principled,
non-parametric way to do feature selection independent of any
particular classifier's biases.

### 4.2 Conditional entropy for the determinism audit (5.6)
For Phase 4 ablation 5.6, we measured the conditional entropy
`H(X | Y) = ∑_y P(Y=y) · H(X | Y=y)` for each consensus edge.

The ratio `H(X | Y) / H(X)` quantifies *information loss* in the
direction Y → X:
- If `ratio = 0`: knowing Y comple
- If `ratio = 1`: knowing Y tells us noth
- Intermediate: partial reduction in uncertainty

We used `< 0.10`
2.4–4.6% of edges a


### 4.3 Information loss from discretization
Theorem (d
`I(f(X); Y) ≤ I(X; Y)`, with equality only if `f` is sufficient for
p

**Where this appears:*
continuous features to K=5 quantile bins. The theorem tells us t
discretized features cannot have *more* information about Label tha
the original continuous features.

**What we tested:** Phase 4 ablati
continuous fe

classification-relevant information at K=5 on this data.

## 5. Bias-vari

### 5.1 Bias-variance for CPT estimation (Phase 4 ablations 5
The cleanest course-material moment in
BN with N samples, K-bin features, and a node X with k parents:
- *Nu
- *Average cell occupancy:* `N / K^

For Laplace-smoothed estimates, cells with low occupancy are domi
by the prior (here, `pseudo_counts = 1`). Cells with high occupanc
data-driven.

The bias-variance trade-off:
- **M

  so estimates are noisier).
- **Optimal k

**What we directly observed:**
- Cap=5 (k≤5): occupancy ≈ N/5
�- Cap=7 (k≤7): occupancy ≈ N/5
�  Result: F1 *worsens* by 0–4 pp.
- Label-parents=10: occupancy ≈ N
  Result: F1 worsens by 11–34 pp.

This is a textbook bias-vari
matching the theoretical pr


### 5.2 Bias-variance for ensemble classifiers (D23)
Random Forest re
high-variance, low-bias decision trees. HistGradientBoosting reduces


We chose to use *both* deliberately (D23). Different bias-variance

fidelity is poor on 


**What this rules out:** the verdict is not specific 

the same generative d

## 6. Overfitting and how we addressed it

### 6.1 Bootstrap calib
The bootstrap calibration is in part an overfitting check: if PC-St
were heavily overfitting to specific resamples, the within-dataset 
would be very high (each bootstrap producing a very different DAG).
observed within-dataset SHD ≈ 94

"some sampling noise but largely-stable structure."

### 6.2 Pre-co
Pre-committed thresholds (D18, D30) are an overfitting safeguard: 
prevent us from looking at data and choosing thresholds that produce
th
the corresponding computations.

When D30 produced a degenerateime outcome (cross-transfer in the
near-zero regime), we reported the verdict as specified and flagged
the issue rather than retroactively adjusting D30.

### 6.3 Train/test split (D29)
Standard 80/20 train-test split with stratified sampling. The split is
fixed at `random_state=0` across seeds; only classifier randomness
varies. Test set is always held out from training.

This is the standard course approach to avoid overfitting estimates.

### 6.4 Where overfitting *was* observed
Phase 4 ablations 5.4 and 5.5 explicitly document overfitting in CPT
estimation: more parents → smaller cells → CPDs dominated by smoothing
prior → synthetic data has more random Label sampling → classifier F1
drops.

This is overfitting at the *generative model* level, not the
discriminative-classifier level. We were looking for and characterizing
it via ablation.

## 7. Hypothesis testing and pre-commitment discipline

### 7.1 Pre-committed verdicts (D18, D30)
Pre-committing verdict thresholds before computation is methodologically
similar to pre-registration in clinical trials. It defends against:
- *Cherry-picking thresholds* to make a result look stronger
- *Post-hoc rationalization* of inconvenient findings

We used this technique twice (D18 for Phase 3 verdict, D30 for Phase 4
verdict). Both threshold sets are documented in
`phase{3,4}_design_decisions.md` and committed in commits `dccde99` and
`726b2c7` respectively.

This connects to broader course themes around responsible empirical
practice — the distinction between *exploratory* and *confirmatory*
analysis, and the discipline of stating predictions before observation.

### 7.2 The degenerate regime as pre-commitment lesson
D30's cross-transfer threshold ("within 5pp = matches BN structure")
was met by all four (dataset × classifier) cross-pairs — but in a
degenerate regime where both real-cross and synth-cross F1 are near
zero. This is a *learning* about pre-commitment thresholds: they have
implicit assumptions about where in value-space they will be evaluated,
and those assumptions can be violated.

The right response (documented in Section 6 of `phase4_analysis.md`) is
honest meta-analysis, not threshold adjustment.

## 8. Class imbalance handling

The data is imbalanced (4% UNSW attacks, 12% CIC attacks). Default
classifier behavior is to optimize accuracy, which on imbalanced data
yields trivially high accuracy by predicting majority class.

**What we did (D23):** `class_weight='balanced'` for both classifiers,
reweighting examples to give equal total weight to each class. This
forces classifiers to take the minority class seriously.

**What we report:** F1-binary (which weights attack class equally with
benign), AUC, *and* accuracy (for transparency that accuracy alone is
misleading on imbalanced data). In Section 3.3 of `phase4_analysis.md`
we explicitly call out where high accuracy (96%+) hides poor F1 on
cross-transfer.

**Connection to course material:** sample reweighting is one of the
standard techniques covered for handling class imbalance, alongside
resampling and threshold adjustment.

## 9. Cross-validation we didn't use

We did *not* use k-fold cross-validation. We used a single 80/20 split
with stratified sampling.

**Why not k-fold:**
- Our questions are about *cross-dataset* generalization, not
  within-dataset model selection. K-fold within-dataset doesn't address
  cross-dataset transfer.
- Each fold would multiply compute cost by k. Phase 4's 160 trainings
  would become 800 with 5-fold CV. Diminishing returns relative to the
  10-seed averaging we already do.
- 10 seeds with fixed train/test split give us per-classifier variance,
  which is what we report.

**Cost:** we don't have data-split variance estimates. If the test set
happens to have an unusual distribution, our F1 estimates could be off.
We mitigated by using stratified split and large test sizes (100K rows
per dataset).

This is a documented choice rather than oversight.

## 10. Summary

| Course concept | Project application |
|---|---|
| BN factorization theorem | Every parametric BN fit (Phase 4 D22) |
| d-separation / CI | PC-Stable structure learning (Phase 2) |
| Faithfulness | Tested empirically (Ablation 5.6) — mostly holds |
| Bootstrap variance estimation | Within-dataset noise floor (Phase 2) |
| Mutual information | Label parent selection (D33) |
| Conditional entropy | Determinism audit (5.6) |
| Bias-variance trade-off | CPT capacity ceiling (Ablations 5.4, 5.5) |
| Pre-committed thresholds | D18 (Phase 3), D30 (Phase 4) |
| Class imbalance | `class_weight='balanced'` (D23) |
| Train/test split | 80/20 stratified, fixed seed (D29) |
| RF vs. boosting bias-variance | Two classifiers chosen for robustness (D23) |
| Information loss from preprocessing | Discretization tested (Ablation 5.3) |

The project's core methodological move — bootstrap calibration to set a
noise floor, then compare cross-dataset distance against it — is exactly
the kind of rigor that course material on hypothesis testing and bias-
variance encourages but doesn't always force students to operationalize.
