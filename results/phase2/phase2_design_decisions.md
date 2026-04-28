# Phase 2 Design Decisions

Locked at the start of Phase 2 (noise calibration). These decisions determine
how within-dataset BN structure-learning noise is measured, which sets the
floors for cross-dataset thresholds in Phase 3 (per the threshold-management
rule from Artifact 1).

References:
- `results/phase0/phase1_design_decisions.md` — D1–D7 (data preparation)
- `results/phase0/project_brief.md` Section 4 — discretization rules

---

## D8. BN structure-learning algorithm

**Question:** Which structure-learning algorithm do we use for the bootstrap fits?

**Options considered:**
- PC-Stable (constraint-based, CI-test driven)
- Hill-Climbing with BIC (score-based greedy)
- MMHC (hybrid)
- NOTEARS (continuous optimization, smooth approximation)

**Decision:** **PC-Stable**, with significance threshold `alpha = 0.05`.

**Reasoning:**
- *Bootstrap-friendly:* PC-Stable is deterministic given the same data and CI test — no random initialization to confound bootstrap variability with algorithmic noise (unlike hill-climbing).
- *Scalability:* known to handle ~40-feature problems well in NIDS literature (Sarhan et al., Schoen et al.).
- *Interpretability:* outputs a CPDAG (partially directed acyclic graph) where edge presence is well-defined; matches our skeleton-primary metric choice (D12).
- *pgmpy support:* mature `PC` estimator with `chi2` (discrete) variant.

**Trade-off acknowledged:** PC-Stable can leave edges undirected in the CPDAG. This is *expected* for observational data and aligns with our decision (D12) to lead with skeleton metrics.

**Reconsider if:** the chi-square test produces unstable results due to sparse contingency tables (some discretized cells with very few observations). Fallback: switch to G-test or adjust K (bin count) for low-occupancy features.

---

## D9. Discrete vs mixed BN representation

**Question:** Do we use a discrete-only BN, a mixed (continuous + discrete) BN, or all-continuous?

**Options considered:**
- Discretize everything (K=5 equal-frequency for all features regardless of skewness)
- Mixed BN (continuous nodes via Gaussian conditionals, discrete nodes via CPDs)
- Continuous everywhere with log1p where appropriate

**Decision:** **Discretize all features uniformly at K=5 equal-frequency.**

**Reasoning:**
- *Tractability:* mixed BNs (conditional Gaussian) require additional assumptions (Gaussian conditionals on continuous nodes given discrete parents) that are brittle for the skewed network-flow features in our data.
- *Algorithm consistency:* PC-Stable with chi-square test operates on discrete data uniformly; mixing test types across feature types adds noise sources unrelated to our research question.
- *Reproducibility:* equal-frequency binning at K=5 is fully reproducible given the data; no representation choice ambiguity.

**Trade-off acknowledged:** features that `feature_stats.md` recommends keeping continuous (skew < 1) are still binned. This loses some information but preserves uniform treatment. The discretization-sensitivity robustness check from `project_brief.md` Section 4 will probe whether this matters.

**Reconsider if:** within-dataset bootstrap edge agreement is implausibly low (< 50%) — suggests discretization is destroying signal. Fallback: re-run with feature-by-feature representation per `feature_stats.md`'s recommendations using a CG-BN.

---

## D10. Bootstrap count and resample size

**Question:** How many bootstrap fits per dataset, and what sample size per fit?

**Options considered:**
- Lean: B=20, size=250K
- Standard: B=50, size=500K
- Heavy: B=100, size=500K

**Decision:** **B=50 bootstrap fits, size=500K (i.e., the full subsample), with pre-committed escalation rule.**

**Reasoning:**
- B=50 is standard in NIDS bootstrap literature (Sarhan 2022, Engelen 2021); follows community practice without requiring extra justification.
- At B=50 the standard error of edge-frequency estimates is ≈ 1/√50 ≈ 0.14 (95% CI half-width ~7pp), sufficient to distinguish noise floors from cross-dataset thresholds with usable margin.
- Sample size = 500K matches the full subsample produced in Phase 1; the bootstrap is *over rows* (with replacement), not a sub-sample.

**Pre-committed escalation rule:** if Phase 2 results show the noise floor for any metric is within ±5pp of the threshold we would set in Phase 3, re-run that dataset's bootstrap at B=100 to tighten the estimate before committing. The escalation decision is logged in `results/phase2/calibration_log.md` with the noise statistic that triggered it.

**Reconsider if:** PC-Stable per-fit time exceeds budget such that B=50 cannot complete in available compute. Fallback: B=20 with documented justification.

---

## D11. Bootstrap resampling protocol

**Question:** Sample with or without replacement? What sample size relative to N?

**Decision:** **With replacement, sample size = N (= 500K).** Standard non-parametric bootstrap.

**Reasoning:**
- Standard bootstrap convention: same size as original, with replacement. Each resample contains ≈ 63% unique rows from the original — this is what produces legitimate sampling variance.
- Without-replacement subsamples (e.g., jackknife-like) systematically underestimate variance and are inappropriate for our purpose of *characterizing* noise.

**Reconsider if:** none expected. This is a settled methodological choice.

---

## D12. Stability metrics — what we compute and report

**Question:** Which structural-comparison metrics do we compute, and which do we lead with in conclusions?

**Decision:** **Skeleton-based metrics as primary; AHD-based directed metrics as secondary diagnostic.**

**Specifically, per dataset, we compute:**

*Primary (skeleton-based, used for thresholds and headline claims):*
1. Per-edge presence frequency across the B bootstraps (range [0, 1])
2. Within-dataset skeleton SHD: distribution of pairwise SHDs between bootstrap-fit CPDAGs (skeleton view)
3. High-confidence edge count: edges with presence frequency ≥ 0.8

*Secondary (directed, used as diagnostic):*
4. AHD (Adjacency Hamming Distance) over directed edges — pairwise distribution
5. Of high-confidence edges, the fraction with consistent orientation across bootstraps

**Reasoning:**
- *Why skeleton primary:* edge orientation in CPDAGs from observational data is genuinely under-identified for many edges. PC-Stable explicitly leaves some edges undirected. Comparing on undirected skeleton avoids conflating "shared dependency" (the question we care about) with "orientation identifiability" (a known limitation of observational data).
- *Why include AHD:* if skeleton agreement is high *and* AHD is low, that's a substantive finding we should report ("dependencies are stable, direction is not identifiable from observational data alone"). Secondary status preserves the headline claim's interpretability.

**Reconsider if:** during Phase 3 cross-dataset comparison, we discover that orientation patterns *do* transfer in interesting ways — we might promote AHD to a co-primary status. This is a Phase 3 decision, not Phase 2.

---

## D13. SLURM job structure for bootstrap

**Question:** How do we parallelize the B=50 fits across compute resources?

**Decision:** **One SLURM array job per dataset. Array size = 50. Each array task fits one bootstrap.** Outputs as JSON per fit (edge list, fit metadata, runtime). Aggregation happens in a separate post-processing step that reads all JSONs and computes the D12 metrics.

**Resources per task:** 1 CPU, 16 GB RAM (generous; per-fit memory is much lower but PC-Stable can spike during CI test caching), 60 minute time limit (~4× our estimated per-fit time). Partition: `p_za175_1`.

**Reasoning:**
- *Embarrassingly parallel:* each bootstrap fit is independent. Array jobs are the canonical SLURM pattern.
- *Failure isolation:* if one fit fails (e.g., CI test divergence on a bad resample), only that array task fails — re-run only the failed ones, not the whole bootstrap.
- *Provenance:* per-fit JSON makes downstream debugging straightforward. We can inspect any individual fit's edges and runtime.

**Reconsider if:** queue contention makes array jobs slow (>1hr wall-clock for the array to complete). Fallback: serial Python script using `multiprocessing` on a single high-CPU node, or partition to a less busy queue.

---

## Cross-decision implications

- D8 + D9 together commit us to **PC-Stable on discrete K=5 data** for all bootstrap fits.
- D10 + D11 commit us to **50 fits × 500K resampled rows × 38 features** per dataset = 100 total fits across the project (50 per dataset).
- D12 means **post-processing computes both skeleton metrics and AHD** but reports skeleton as headline.
- D13 means **wall-clock time depends on queue, not on bootstrap count** (parallel execution).

---

## Status

All six decisions locked. Phase 2 implementation proceeds against this plan.
The Phase 2 calibration script (`src/phase2_calibration.py`) will be the
companion artifact, implementing each decision faithfully.
