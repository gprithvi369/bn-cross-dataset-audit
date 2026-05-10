# Triangulation: how Lines 1 and 2 fit together

This document is the project's central-finding synthesis. It pulls from
Phases 0–4 to answer: *what does this project find, and how confident
are we?*

For per-phase methodology and detailed results, see `results/phase{0..4}/*.md`.
For the assumptions and simplifications underlying these findings, see
`LIMITATIONS.md`. For explicit course-material connections, see
`COURSE_MATERIAL_CONNECTIONS.md`.

## The central question

> **Is there a stable underlying dependency structure in network intrusion
> data shared across independently-collected benchmark datasets, and can
> it generate realistic synthetic traffic that classifiers can use as a
> stand-in for real data?**

The question is motivated by a common practice in NIDS evaluation: train
and report classifier metrics on a single benchmark (commonly UNSW-NB15
or CIC-IDS2018) and assume the result generalizes. Our project tests this
assumption by triangulating two independent lines of evidence:

- **Line 1 (Phase 3, structural):** do high-confidence Bayesian network
  structures learned independently on each dataset overlap?
- **Line 2 (Phase 4, generative + behavioral):** do BNs sample synthetic
  data that classifiers can use, and do classifiers transfer between
  datasets?

A third planned line — counterfactual probing (Phase 5) — was deferred
in favor of doing Lines 1 and 2 with more depth and ablations.

## What Line 1 found (Phase 3)

We learned bayesian networks via PC-Stable on each of the two datasets,
boostrap-resampled 50 (UNSW) and 48 (CIC) times, then computed:

- **Within-dataset noise floor** (how variable is the structure across
  bootstraps of the *same* dataset?) — measured by skeleton SHD between
  bootstrap pairs.
- **Cross-dataset distance** (how variable is structure between
  consensus graphs of *different* datasets?) — Jaccard and SHD between
  per-dataset high-confidence consensus graphs.

The pre-committed verdict thresholds (D18, locked in git before computing)
classified the result as **"Limited / dataset-specific structure."**

Concretely:
- **Consensus Jaccard: 0.306** (vs. 0.40 moderate threshold).
- **Consensus SHD: 240** edges in symmetric difference (vs. average
  within-dataset noise floor of ~98 ± 20). This is ~7σ above noise.
- **All-pairs cross SHD: 243 ± 16** across 2,400 cross-pairs — confirming
  the consensus comparison is representative, not an outlier.
- **106 edges share** between the two consensus graphs — a real but
  limited shared backbone.

The *all-pairs* analysis is critical: cross-dataset distance is
*systematically* higher than within-dataset distance, with the
distributions barely overlapping. This is not sampling noise.

## What Line 2 found (Phase 4)

Using the consensus structures from Phase 3, we built parametric BNs
(with Label as a child of top-5 features by mutual information),
sampled 500K rows of synthetic data, and tested classifier behavior.

### Within-dataset BN fidelity (D26)

For each dataset, classifier trained on real data tested on synthetic
data sampled from the same dataset's BN:

| Dataset | Classifier | Real-self F1 | Synth F1 | Drop |
|---|---|---|---|---|
| UNSW | RF | 0.9451 | 0.5017 | −44.3 pp |
| UNSW | HGB | 0.9401 | 0.5872 | −35.3 pp |
| CIC | RF | 0.9700 | 0.2471 | −72.3 pp |
| CIC | HGB | 0.9699 | 0.4018 | −56.8 pp |

Per locked D30 thresholds: **all four classified as "Poor BN."**

Four ablations (Section 5 of `phase4_analysis.md`) tested why this
happens. Three candidate explanations were ruled out by direct
measurement:

- Discretization to K=5 bins: only ~1.5 pp F1 cost (5.3).
- Relaxing the parent cap to 7: makes fidelity *worse*, not better (5.4).
- Relaxing label-parents to 10: makes fidelity *much* worse — 11–34 pp
  degradation (5.5).
- Faithfulness violations from algebraic features: only 2–5% of edges
  are deterministic (5.6).

The remaining explanation is structural: discrete-CPT BNs at N=500K
**hit a statistical-capacity ceiling** before they can adequately
parameterize a NIDS-classification distribution. This is a bias-variance
ceiling visible in the data itself.

### Cross-dataset transfer (D27)

Classifiers trained on real-X tested on real-Y or synthetic-Y:

- **Real-X → real-Y F1**: 0.000–0.164 across all combinations and
  classifiers. AUC 0.25–0.46 — *worse than random* in some cases.
- **Real-X → synth-Y F1**: similarly 0.000–0.117.

Cross-dataset classifier transfer is **broken in both real and synthetic
conditions**. We flag the "real-cross ≈ synth-cross within 5pp" outcome
as a **degenerate regime** that does not validate D30's intended
"matches BN structure" claim — both are co-failing.

D33's MI-based Label parent selection produced different top-5 features
for each dataset:
- UNSW: MIN_TTL, MAX_TTL, SERVER_TCP_FLAGS, TCP_WIN_MAX_IN, TCP_WIN_MAX_OUT
- CIC: FLOW_DURATION_MILLISECONDS, DURATION_IN, DURATION_OUT, SERVER_TCP_FLAGS, L7_PROTO

Only `SERVER_TCP_FLAGS` is shared. **The features predictive of Label
are themselves dataset-specific.**

## How the two lines triangulate

The two lines provide *independent* evidence for the same underlying
phenomenon:

| Line | Object measured | Verdict |
|---|---|---|
| Line 1 | Feature-feature dependency structure (DAG skeletons) | Limited / dataset-specific |
| Line 2 | Classifier-relevant joint distribution + transfer behavior | Poor BN fidelity + broken cross-transfer |

These are *not* the same measurement. Line 1 looks at PC-Stable's
inferred structure (set-of-edges level). Line 2 looks at how a
parametric BN actually performs as a generative model and how
classifiers behave across datasets. They could in principle disagree —
e.g., shared structure might still produce different classifier
behavior, or different structure might produce similar classifier
behavior. They don't disagree.

The D33 finding (Label-parent features differ across datasets) provides
a *third* line of supporting evidence within the same project,
mechanistically explaining why classifiers fail to transfer: the very
features that discriminate Label are different in the two datasets.

## What we can and cannot claim

### Claims supported by direct evidence
- High-confidence Bayesian network structures learned independently on
  NF-UNSW-NB15-v2 and NF-CSE-CIC-IDS2018-v2 share a small backbone
  (~30% Jaccard) but disagree substantially in structure.
- Discrete-CPT Bayesian networks at the parent-set sizes tested (5, 7,
  10) cannot faithfully reproduce within-dataset NIDS classifier
  behavior on these datasets at N=500K.
- Cross-dataset classifier transfer between these two NIDS benchmarks
  fails: F1 < 0.20 in all directions and classifier choices.
- The features most predictive of Label (binary attack vs. benign)
  differ between datasets, with only `SERVER_TCP_FLAGS` shared.

### Claims we cannot make from this evidence alone
- We **cannot** claim that *all* NIDS benchmarks share limited structure
  — we tested two. The CIC-IDS2017 cross-extractor experiment (a
  stretch goal) was deferred.
- We **cannot** claim BN-as-generator is fundamentally inadequate for
  NIDS — only that *discrete CPT-based* BNs at the data scale tested
  hit capacity ceilings. Continuous-variable BNs (CLG, hybrid models)
  may behave differently and were beyond Phase 4's scope.
- We **cannot** claim classifiers will fail to transfer between *every*
  pair of NIDS datasets — only this specific pair. Other pairs may
  share more structure (or less).

### What the triangulated finding does support
The combined evidence supports the following position with multiple
lines of agreement:

> *"Within the discrete-feature, single-extractor, two-dataset scope
> of this project, the practice of evaluating NIDS classifiers on a
> single benchmark and assuming generalization is empirically risky.
> Underlying feature-Label relationships, BN structure, and classifier
> behavior are all dataset-specific to a degree that exceeds within-
> dataset bootstrap noise."*

This is a methodology finding, not a fundamental result about NIDS or
about Bayesian networks. It is constrained in scope but well-evidenced
within that scope.

## Pointer to other documents
- `results/phase3/phase3_analysis.md` — full Line 1 methodology and result
- `results/phase4/phase4_analysis.md` — full Line 2 methodology, results, and ablation diagnosis
- `LIMITATIONS.md` — full assumption audit and scope statement
- `COURSE_MATERIAL_CONNECTIONS.md` — explicit course-concept mapping
- `results/phase{0,1,2}/*.md` — preprocessing and bootstrap calibration
