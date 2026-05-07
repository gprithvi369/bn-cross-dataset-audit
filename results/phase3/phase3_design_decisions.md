# Phase 3 — Design Decisions (Cross-Dataset BN Structure Comparison)

## Purpose
Compare Bayesian-network structures learned across the two NIDS benchmark
datasets (NF-UNSW-NB15-v2 and NF-CSE-CIC-IDS2018-v2) to assess whether a
**stable underlying dependency structure** is shared across independently-
collected benchmark sources. This is **Line 1** of the triangulated audit
framing.

This phase **does not** require new BN fits — it consumes the 50 UNSW + 48
CIC bootstrap fits already in `results/phase2/bootstrap/` and the calibration
artifacts in `results/phase2/`.

---

## D15. Cross-dataset comparison method

**Decision:** Two complementary methods, both using **strict edge matching**
(edges match only if same node-pair).

- **Primary (B):** consensus graphs — for each dataset, the graph containing
  exactly the high-confidence edges from Phase 2 (≥80% bootstrap frequency,
  pre-committed in Artifact 1). Compute Jaccard similarity and SHD between
  the two consensus graphs.
- **Diagnostic (C):** all-pairs comparison — across all 50×48 = 2,400
  cross-dataset bootstrap pairs, compute pairwise SHD distribution. This
  shows the *cross-dataset noise floor* against the *within-dataset noise
  floor* from Phase 2.

**Reasoning:** The consensus-graph comparison gives one clean primary metric.
The all-pairs distribution reveals whether the consensus comparison is
representative or an outlier among the bootstrap landscape.

**Reconsider if:** consensus graphs differ wildly from a typical bootstrap
fit (e.g., consensus has ~200 edges but most fits have ~280) — would
indicate the 80% threshold is too strict for one dataset.

---

## D16. Consensus graph definition

**Decision:** For each dataset, the consensus graph is the **undirected**
skeleton containing exactly those edges with frequency ≥0.80 in the
dataset's bootstrap collection. Both consensus graphs share the same 38
feature nodes (post-D4 drops, post-D7 FTP drop). They differ only in
edge sets.

- UNSW consensus: 197 edges (per `calibration_log.md`)
- CIC consensus: 255 edges

**Reasoning:** The 80% threshold was pre-committed in Artifact 1 and locked
in Phase 2. Using it directly here keeps thresholds consistent across phases.

---

## D17. Primary metrics for Line 1 verdict

**Decision:** Three metrics computed at the consensus-graph level:

1. **Jaccard similarity** of edge sets:
   `J = |A ∩ B| / |A ∪ B|`
2. **Cross-dataset SHD** (number of edges in symmetric difference):
   `SHD = |A △ B|`
3. **Cross-dataset noise comparison:** SHD compared against within-dataset
   bootstrap noise floors (UNSW: 93.9 ± 16.6, CIC: 101.7 ± 23.0).

Plus a richer diagnostic from D15-C:
4. **All-pairs SHD distribution** across 50×48 bootstrap pairs — does
   cross-dataset SHD systematically exceed within-dataset SHD?

---

## D18. Pre-committed verdict thresholds (LOCKED BEFORE COMPUTING)

Verdict on Line 1 ("is there a stable underlying dependency structure shared
across independently-collected benchmarks?") will be reported per these
**literature-grounded** Jaccard cutoffs (cf. graph-comparison conventions):

- **Strong shared structure:** Jaccard ≥ 0.70 AND cross-dataset SHD < within-dataset
  noise floor of either dataset
- **Moderate shared structure:** Jaccard 0.40–0.70 AND cross-dataset SHD comparable
  to (within ±2σ of) the noise floor
- **Limited / dataset-specific:** Jaccard < 0.40 OR cross-dataset SHD substantially
  above the noise floor (>2σ)

These thresholds are **locked before any computation**. The empirical
Jaccard will be reported and the verdict applied per these cutoffs without
adjustment after the fact.

**Reasoning:** Pre-commitment defends against post-hoc rationalization.
0.70/0.40 are conventional in graph-comparison literature, independent of
our specific data.

---

## D19. Per-edge agreement diagnostic

**Decision:** For each edge in the union of all observed edges across both
datasets, compute its **bootstrap presence frequency in each dataset
separately** and report:

- Edges high-confidence in BOTH datasets
- Edges high-confidence in ONE dataset only
- Edges high-confidence in NEITHER (but observed in some bootstraps)

This decomposes Jaccard into more interpretable categories. Especially:
- "Shared structural backbone" = high-confidence in both
- "Dataset-specific structure" = high-confidence in one only

---

## D20. Outputs

- `results/phase3/phase3_design_decisions.md` — this document
- `results/phase3/phase3_analysis.md` — Phase 3 deliverable: Line 1 verdict and discussion
- `results/phase3/jaccard_and_shd.json` — primary metric values
- `results/phase3/all_pairs_shd.json` — D15-C diagnostic distribution
- `results/phase3/edge_agreement.json` — D19 per-edge agreement breakdown

---

## Hard pre-commitment

The verdict thresholds in D18 are **locked**. After computing the empirical
Jaccard and SHD, the verdict is read off these thresholds **without
adjustment**. If the result is awkward (e.g., Jaccard = 0.41 just barely
into "moderate"), we report it as such — moderate. We do not refine the
thresholds to make a sharper claim either direction.

If the literature thresholds turn out to be a poor fit for our data (e.g.,
Jaccard everywhere is 0.95+ or 0.05-), we'll comment on that as a
*finding*, not change the cutoffs.
