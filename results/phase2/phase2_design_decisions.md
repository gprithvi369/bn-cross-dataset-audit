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

---

## D14. Zero-aware binning for zero-inflated features

**Discovered during Phase 2 implementation.** D9's "K=5 equal-frequency" rule
collapses to a single bin for heavily zero-inflated features because
`pd.qcut` cannot produce 5 distinct quantile edges when >80% of values
share the same scalar. On the first run of `phase2_discretize.py`, 6
features in NF-UNSW-NB15-v2 and 9 features in NF-CSE-CIC-IDS2018-v2
collapsed to a single bin (constant), making them useless for BN structure
learning and breaking cross-dataset feature alignment (different features
collapsed in each dataset).

This triggers the D9 "reconsider if" clause: discretization is destroying
signal.

**Decision:** **For features with >50% zeros, use a zero-aware binning
scheme:**
- Bin 0 = feature value is exactly zero
- Bins 1..K-1 = equal-frequency quantile bins over the strictly-positive
  subset of the feature
- Total bins remain ≤ K (= 5)

For features with ≤50% zeros, the original D9 rule (equal-frequency K=5
on the full distribution) applies unchanged.

**Reasoning:**
- *Preserves information.* Zero-vs-positive is a meaningful semantic
  distinction in network flow data (zero = protocol-specific feature was
  irrelevant for this flow).
- *Maintains feature alignment across datasets.* No features are lost from
  either dataset.
- *Maintains uniform K.* All features still produce ≤5 categories, keeping
  PC-Stable's chi-square test conditions consistent.
- *Per-dataset bins still hold.* Each dataset computes its own positive-
  subset quantiles.

**Trade-off acknowledged:** treating zero as a distinct category injects a
small structural prior into the BN. We expect (and hope) the BN structure
learning will discover that protocol-specific features (DNS, ICMP, etc.)
have edges from `L7_PROTO` because the zero-vs-positive split correlates
strongly with protocol identity. This is methodologically clean — we are
*not* hiding the zero-inflation, we are explicitly modeling it.

**Reconsider if:** Phase 2 noise calibration shows the zero-bin dominates
edge-finding to the point that all detected edges trivially route through
zero-vs-positive distinctions. Mitigation: report zero-bin occupancy per
feature and analyze whether high-confidence edges are predominantly
zero-driven.

**Implementation:** modify `phase2_discretize.py` to dispatch on
zero-fraction: `>50%` → zero-aware binning, `≤50%` → original equal-
frequency K=5.

---

## D8 reconsidered — empirical depth selection

**Discovered during Phase 2 timing experiments.** D8 originally locked
PC-Stable at `max_cond_vars=5`. Empirical timing on the production
discretized data (N=500K, 38 features, NF-UNSW-NB15-v2) showed:

| Depth | Result |
|---|---|
| 5 | Killed at ~1h17m, still in early CI tests (interactive run) |
| 3 | **Completed in 14h 9m** (sbatch, 16 CPU, 64GB) — 269 skeleton edges, 38.3% density |
| 4 | Killed by SLURM at 48h walltime; depth iteration completed in 14h but orientation/CPDAG-finalization phase ran for 32+h without completing |

**Decision (D8 reconsidered):** **`max_cond_vars = 3`** for the production
bootstrap. Locked.

**Reasoning:**
- *Empirically tractable:* depth=3 produces a complete result in ~14h per fit.
  At B=50 fits per dataset run as a SLURM array, total wall time ~14h per
  dataset with parallelism.
- *Methodologically defensible:* depth=3 conditional independence tests catch
  all dependencies that require conditioning on up to 3 other variables.
  Most network-flow feature dependencies in published BN-NIDS literature
  fall well within this range.
- *Empirical evidence against deeper:* depth=4's orientation phase did not
  complete in 32+ hours after the depth iteration finished, indicating
  super-linear scaling that would make B=50 bootstrap infeasible at depth ≥ 4.

**Trade-off acknowledged:** any conditional independencies that require
conditioning sets of size ≥ 4 will be missed. The published BN-NIDS work
on NetFlow features (Sarhan-related papers, Ammara 2024) does not report
results requiring such depth, so this is unlikely to be a substantive limit.

**Reconsider if:** within-dataset bootstrap edge agreement is unexpectedly
unstable (< 70% on common edges) — could indicate that depth=3 is too
shallow to detect genuine dependencies. Mitigation: the calibration noise
floor would diagnose this, and we could fall back to a smaller subsample
size at depth=4 (e.g., N=100K, depth=4) for a focused robustness check.

**Pointer to evidence:** raw timing artifacts in
`results/phase2/test/d3_500k/result.json` (succeeded) and
`results/phase2/test/d4_500k/stderr.log` (timed out).

---

## D10/D13 reality — bootstrap execution log

**D10 locked B=50 per dataset; D13 locked SLURM array execution. Reality:**

**NF-UNSW-NB15-v2:** all 50 array tasks completed cleanly across two array
jobs (52177176 on `p_za175_1` for tasks 1-16, 52413676 on `main` for tasks
17-50). **Final: B=50 ✅**

**NF-CSE-CIC-IDS2018-v2:** initial array (52177177 on `main`) had 19 tasks
fail with transient `FileNotFoundError: fnmatch.py` on `halk*` nodes
(diagnosed as transient cross-node filesystem state at task start; the file
was confirmed present after the fact). 6 additional tasks were preempted on
`main` due to higher-priority job arrivals. Two retry arrays
(52421138, 52544286) recovered most of these; 2 tasks (seeds 15 and 42)
were preempted *again* during retries, after ~3h of compute each.
**Final: B=48 (decision: accept rather than re-retry, given marginal
statistical impact of ~0.14pp on CI half-width).**

**Pre-aggregation B summary:**
- UNSW: B=50
- CIC: B=48 (10 transient failures fully recovered; 2 preemption losses accepted)

**Methodology cost of unbalanced B:** the noise floor for CIC is computed
from B=48 instead of B=50. Confidence interval on edge presence frequency
widens negligibly (±7.07pp → ±7.21pp). Cross-dataset comparisons in Phase 3
proceed with these slightly-different B values, which is standard practice
when bootstrap budgets vary.

**Pointer to evidence:** raw failure logs archived in
`results/phase2/bootstrap/nf-cse-cic-ids2018-v2/logs/{failed_attempt_1,preempted_attempt_2}/`.
