# Assumptions, Simplifications, and Limitations

This document collects every methodological assumption, simplification,
and scope limit that affects how the project's findings should be read.
It is structured by what assumption was made, why it was made, what it
costs, and (where applicable) what evidence we have about its
consequences.

This is not a list of excuses for a difficult result. It is a transparent
audit so a reader can decide for themselves how seriously to take each
finding. Three of the assumptions below were directly tested by ablation
(Phase 4 Section 5) and several were ruled out as substantial sources of
error.

For per-phase methodology, see `results/phase{0..4}/*_design_decisions.md`
and `*_analysis.md`. The central findings of the project are summarized
in `TRIANGULATION.md`. Course-material connections are in
`COURSE_MATERIAL_CONNECTIONS.md`.

## 1. Data scope

### 1.1 Two datasets, one extractor
We tested two benchmark datasets: `NF-UNSW-NB15-v2` and
`NF-CSE-CIC-IDS2018-v2`. Both come from the *same* feature extractor
(`nProbe`-based NetFlow v2, prepared by Sarhan et al. 2022 from the
respective raw PCAP collections). This means our cross-dataset
comparisons control for the extractor — observed differences are
attributable to the underlying traffic captures, not to feature-extractor
choices.

**Cost:** we cannot generalize our findings to all NIDS benchmark
collections. Two datasets is a small sample of "the space of NIDS
benchmarks." A finding of "limited shared structure" between *two*
specific datasets does not establish that all benchmark pairs share
limited structure.

**Mitigation deferred:** A planned but un-run experiment was to compare
NF-CSE-CIC-IDS2018-v2 against the original CIC-IDS2017 (CIC-extracted)
to measure cross-extractor effects within the same data source. This
was scoped out for time. Future work could test multiple extractor
× dataset combinations.

### 1.2 500K-row stratified subsample per dataset
The full datasets are 2.39M (UNSW) and 18.89M (CIC) rows. For tractability
of bootstrap structure learning (Phase 2 fits took 14–18 hours each at
N=500K; full-data fits would take days each), we used a stratified
500K-row sample per dataset, preserving each dataset's class balance.

**Cost:** results are about *the 500K-row samples*, not the full datasets.
The bootstrap calibration (within-dataset SHD ≈ 94 ± 17 / 102 ± 23) is
an estimate of structural variance at this sample size.

**What we know:** the within-dataset noise floor is substantially smaller
than the cross-dataset distance (240 vs. ~98). This holds within the
sample size; it does not directly inform whether the floor would be
smaller (more reliable structure) at full data size.

### 1.3 Discretization to K=5 quantile bins
Continuous and high-cardinality features were discretized to K=5 quantile
bins per feature for use with discrete BN learners (PC-Stable, pgmpy CPDs).

**Cost:** information loss. A continuous classifier can in principle
exploit feature variations within bins.

**What we tested (Phase 4 ablation 5.3):** continuous-feature classifier
(RF + HGB) self-test F1 on each dataset was at most 1.65 pp better than
the discretized baseline. Discretization is *not* a substantial
contributor to the BN-fidelity finding.

**What we did not test:** whether a *continuous-variable* BN (e.g.,
Conditional Linear Gaussian, hybrid CLG) would have different fidelity
properties. This would require a different model class entirely.

### 1.4 Feature drops (Phase 1, D1–D7)
We dropped 4 identifier columns (IPV4_*, L4_SRC_PORT, L4_DST_PORT) from
both datasets, applied throughput caps to extreme outliers, dropped
FTP_COMMAND_RET_CODE due to extreme sparsity, and merged low-frequency
categorical levels.

**Cost:** the resulting structure-learning operates on a subset of
available features (38 effective features). Other choices would have
produced different consensus graphs.

**What we did:** decisions were locked in `results/phase1/preprocessing_log.md`
before any structure learning, with explicit rationale per decision.

## 2. Methodology assumptions

### 2.1 PC-Stable's faithfulness assumption
PC-Stable assumes the joint distribution's conditional independencies are
exactly those entailed by the true DAG. Real network-flow data has
known algebraic dependencies (`IN_BYTES = sum of packet bytes`;
`MAX_TTL ≈ MIN_TTL`; throughput = bytes/duration; packet-length-bin
counts that algebraically constrain each other).

**What we tested (Phase 4 ablation 5.6):** for each high-confidence
consensus edge {X, Y}, we computed `min(H(X|Y)/H(X), H(Y|X)/H(Y))`
on the discretized 500K rows. Edges with min ratio < 0.10 are classified
as near-deterministic.

**Result:** only 4.6% (UNSW) and 2.4% (CIC) of consensus edges are
near-deterministic. The detected ones match domain expectations
(MAX_TTL ↔ MIN_TTL; LONGEST_FLOW_PKT ↔ MAX_IP_PKT_LEN; ICMP_IPV4_TYPE
↔ ICMP_TYPE).

**Conclusion:** faithfulness violations exist but are not a substantial
contributor to BN fidelity loss. The hypothesis that they explained the
problem was falsified.

### 2.2 PC-Stable's causal sufficiency
PC-Stable assumes no unmeasured confounders. NIDS data has many
unmeasured variables: client/server hardware, network conditions,
attack execution details, latency, timing of capture.

**Cost:** edges learned by PC may reflect common-cause structure that
we cannot disentangle.

**What we did:** we did not interpret edges as causal. The Line 1
question is about *whether the same dependency structure exists across
datasets* — a structural similarity question, which is well-posed
regardless of causal interpretation. The Line 2 question is about
generative fidelity and classifier transfer — also independent of
causal claims.

This limitation matters more for any claims about "what causes attack
detection" — which we deliberately do not make.

### 2.3 PC-Stable hyperparameter choices (D8–D14)
We used: alpha=0.01, max_cond_vars=3 (depth=4 timed out), B=50 bootstrap
fits with replacement at N=500K, K=5 zero-aware quantile binning. These
were locked in `results/phase2/phase2_design_decisions.md` before any
fitting.

**Cost:** different choices would produce different consensus graphs.
A more permissive alpha (0.05) would add more edges; a higher max_cond_vars
would test more conditional independence relations and might prune more
edges. We did not run these as full ablations.

**What we know:** within our hyperparameter setup, the within-dataset
noise floor is ~98 ± 20 SHD, the cross-dataset distance is 240, and
this gap is robust across all 2,400 cross-pairs.

### 2.4 Discrete-CPT BN model class (Phase 4)
Phase 4 fits parametric BNs with **discrete conditional probability
tables** (CPTs). Each CPT for a node X with parents Pa(X) has
`|X| × prod(|Pa_i|)` cells, estimated by maximum-likelihood + Laplace
smoothing.

**Cost:** discrete CPTs scale exponentially in parent-set size. With
K=5 and N=500K, we hit a statistical-capacity ceiling.

**What we tested:**
- 5.4 (cap=7 ablation): relaxing the parent cap *hurts* fidelity by
  0–4 pp. The cap=5 choice was already at-or-beyond capacity.
- 5.5 (label-parents=10 ablation): increasing Label parents *catastrophically*
  hurts fidelity (drops up to 34 pp).

**Conclusion:** the BN model class is the bottleneck for fidelity, not
specific cap or label-parent choices. We document this transparently;
it does not invalidate Line 2's verdict (which is "Poor BN fidelity"
under D30) but reframes what "Poor" means: not "we made bad choices,"
rather "discrete BNs at this data scale cannot do this well."

### 2.5 Maximum-likelihood + Laplace smoothing for CPDs (D22)
We estimated CPDs by maximum-likelihood with Dirichlet prior
`pseudo_counts=1` (Laplace smoothing). This prevents zero-probability
cells (which would break ancestral sampling) but biases probabilities
toward uniform within poorly-sampled cells.

**Cost:** in cells with very few observations, the CPD is dominated by
the prior, not the data.

**What this contributes to:** the Phase 4 fidelity finding. As cell
occupancy decreases (more parents → smaller cell counts), Laplace
smoothing increasingly dominates, pushing CPDs toward uniform. This
is part of why 5.4 and 5.5 found that more parents hurt — they pushed
more cells into the prior-dominated regime.

### 2.6 Classifier choice and tuning (D23)
We used Random Forest and HistGradientBoosting with `class_weight='balanced'`
and otherwise default parameters. No hyperparameter search.

**Cost:** classifiers might perform differently with tuning. A
less-imbalance-sensitive classifier might transfer differently across
datasets.

**What we did:** running both classifier families is itself a robustness
check. The two families have different bias-variance profiles and
different reactions to imbalance. The finding (poor fidelity, broken
cross-transfer) holds across both families. This makes the Line 2
verdict robust to classifier choice within the families tested.

### 2.7 80/20 train-test split with fixed seed (D29)
We used a single 80/20 train-test split with `random_state=0` across all
seeds, and varied the *classifier* `random_state` only.

**Cost:** the test-set composition is fixed. Different splits would
produce different absolute F1 numbers (not different verdicts).

**What we did:** seeds vary classifier randomness only. This isolates
classifier variance under fixed data, which is what we report (mean ± std
across 10 seeds). It does not measure data-split variance, but data-split
variance was not the question.

## 3. Pre-commitment thresholds and degenerate regimes

### 3.1 D18 (Phase 3 verdict thresholds)
D18 specified: Strong if Jaccard ≥ 0.70 AND SHD < within-floor; Moderate
if Jaccard 0.40–0.70 AND SHD ~ within-floor (±2σ); Limited otherwise.

**Cost / discipline note:** locked before computation. The actual result
(Jaccard 0.306) is below the moderate threshold, so the verdict is
"Limited" without ambiguity. No degenerate-regime issue.

### 3.2 D30 (Phase 4 verdict thresholds)
D30 specified: Faithful if synthetic-test within 5 pp of real-self test
AND D-score < 0.65; Moderate if within 10 pp; Poor if > 10 pp gap. For
cross-transfer: matches BN structure if real-cross and synth-cross are
within 5 pp.

**Within-dataset:** straightforward — all four (dataset × classifier)
pairs show drops > 10 pp, classified as **Poor**.

**Cross-dataset (degenerate regime):** real-cross F1 and synth-cross F1
are both in the range 0.000–0.164. The 5-pp agreement is between two
near-zero values — a co-failure rather than a successful match. We do
not retroactively adjust D30; we report the literal verdict and flag
the degenerate-regime caveat in `phase4_analysis.md` Section 6.

**Lesson logged:** pre-commitment thresholds protect against post-hoc
rationalization but rely on implicit assumptions about the value range
in which they will be evaluated. When the data violates those
assumptions (here: that classifier transfer would produce non-degenerate
F1 values), the right response is honest meta-analysis, not threshold
adjustment.

## 4. What we deliberately did not do

### 4.1 Phase 5: Counterfactual probing (Line 3)
We deferred Phase 5 to do Phase 4 with more depth (four ablations
instead of zero). The triangulated audit was reframed from "three lines"
to "two lines plus mechanistic supporting evidence (D33 finding)."

**Cost:** less independent triangulation. Phase 5 would have probed
classifier behavior under counterfactual feature perturbations,
providing a different kind of evidence than the structural (Line 1)
or generative (Line 2) lines.

**What we have instead:** the D33 finding that the top-5 features
predictive of Label differ between datasets (only SERVER_TCP_FLAGS
shared) is a third *related* line of evidence supporting the same
conclusion.

### 4.2 D-score (D28)
D28 specified a discriminator-based score for synthetic-vs-real
distinguishability (per Cantone 2024). We deferred this in favor of
the four ablations.

**Cost:** we lack a single distribution-level number for "how
distinguishable is BN-sampled synthetic from real?"

**What we have instead:** classifier-level fidelity drops (35–72 pp)
and per-feature L1 marginal distances. These are arguably more
*interpretable* than D-score for the question we're asking, but
D-score is more sensitive to subtle distribution differences.

### 4.3 Cross-extractor experiment (CIC-IDS2017 vs CIC-IDS2018)
A planned stretch goal: compare two CIC datasets using different feature
extractors (the original CIC vs. nProbe) to disentangle "datasets
differ" from "extractors differ."

**Cost:** we cannot say whether our Line 1 finding (dataset-specific
structure) is partly an extractor effect.

**What we did:** by using two datasets prepared by the *same* extractor
(nProbe v2, Sarhan), we hold extractor constant. The finding is at least
not driven by extractor differences.

### 4.4 Continuous-variable BN (CLG or hybrid)
A potential follow-up would be to fit a Conditional Linear Gaussian BN
or hybrid model on continuous features, escaping the discrete-CPT
capacity ceiling.

**Cost:** we cannot say whether *non-discrete* BNs would also fail at
fidelity on this data, or only the discrete variant we tested.

### 4.5 Hyperparameter sensitivity studies for PC-Stable
Different alpha values, different max_cond_vars, different binning
strategies — none of these were tested as full ablations.

**Cost:** all our findings are conditional on the specific PC-Stable
configuration (alpha=0.01, max_cond_vars=3, K=5 quantile bins).

## 5. Pre-commitment integrity audit

To support reproducibility and transparency:
- **Phase 0 design:** committed before Phase 1 (commit `b1298bc`)
- **Phase 1 preprocessing decisions:** committed before any preprocessing
  (commit `8ff60aa`)
- **Phase 2 design decisions:** committed before any bootstrap (commit `9d81106`)
- **Phase 3 verdict thresholds (D18):** committed before any
  cross-dataset computation (commit `dccde99`)
- **Phase 4 design decisions including D30 verdict thresholds:**
  committed before any classifier training (commit `726b2c7`)
- **D32 (parent cap), D33 (Label parents):** added during Phase 4
  implementation in response to discovered tractability constraints,
  committed *before* re-fitting (commits `9ac9080`, `50d46fe`).

We retroactively adjusted no verdict threshold based on observed
results. Where the data violated a threshold's implicit assumptions
(D30 cross-transfer in degenerate regime), we report the literal
verdict and flag the issue rather than adjusting the threshold.

## 6. Summary

The findings of this project are well-evidenced *within their stated
scope*. The scope is:
- Two specific NIDS benchmarks (UNSW-NB15, CIC-IDS2018) prepared by
  the same nProbe-v2 extractor
- 500K stratified subsamples per dataset
- 38 features after Phase 1 cleanup, K=5 quantile bins
- PC-Stable with locked hyperparameters; discrete-CPT BN parameterization
- Random Forest + HistGradientBoosting classifiers, default-tuned

Within this scope: Line 1 finds limited shared structure (Jaccard 0.31);
Line 2 finds poor BN-as-generator fidelity and broken classifier
cross-transfer; ablations rule out three candidate causes (discretization,
parent cap restriction, faithfulness violations) and identify a
bias-variance ceiling as the core mechanistic explanation.

Outside this scope, we make no claims. The methodology — bootstrap
calibration, pre-committed verdict thresholds, ablation-based diagnosis,
honest meta-analysis of degenerate regimes — is designed to be
transferable to broader future work, even where specific findings are not.
