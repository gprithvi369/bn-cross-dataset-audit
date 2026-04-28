# Project Brief

Short, defensible reference document for the project's framing, methodology, and scope.
Drafted post-audit (commit `b1298bc`) and post-Phase-1-design-decisions (commit `3950c7b`).
Intended as a working document for internal use and as feedstock for the report's
methodology and introduction sections.

---

## 1. Core Research Question

*Is there a stable underlying dependency structure in network intrusion data that
is shared across independently-collected benchmark datasets, and can that structure
be used both to generate realistic synthetic traffic and to diagnose whether
classifiers rely on real signal or dataset-specific shortcuts?*

This single question motivates three lines of evidence (the *triangulated audit* approach):

- **Line 1:** Bayesian-network structure stability across datasets.
- **Line 2:** Generative fidelity transfer test (synthetic-as-test-of-understanding).
- **Line 3:** Distribution-faithful counterfactual probing of classifier behavior.

---

## 2. Why Bayesian Networks

Bayesian Networks were chosen because they are the only model class that
simultaneously offers all four properties this project requires:

1. **Joint distribution modeling** — `p(features, label)` rather than just `p(label | features)`. "Understanding the data" in this prof's framing requires modeling the joint, not the conditional.
2. **Explicit dependency structure** — the learned DAG *is* the answer to "what features influence what other features," which the prompt asks directly.
3. **Generative sampling** — once fit, we can sample synthetic flows. This engages the prof's "synthetic data as a test of understanding" criterion.
4. **Latent variable support** — structural-EM-style methods let us posit hidden causes, addressing the prof's "what latent features might be present" question.

**Alternatives considered and rejected:**
- *Variational Autoencoders* — provide #1 and #3 but obscure #2 (the latent space is not interpretable as feature dependencies).
- *Gaussian Mixture Models* — provide #1 and #3 but no #2.
- *Causal discovery (FCI, GES)* — would address #2 strongly but require assumptions about confounding (faithfulness, sufficiency, no hidden confounders) that are difficult to defend in network traffic data.

---

## 3. Feature Groupings

After dropping the 4 identifier columns (D4 in `phase1_design_decisions.md`) we
have **38 features** organized into **11 semantic groups**.
Groups are defined by *what aspect of network behavior* they measure, not by
column-name proximity.

| # | Group | Features (count) | Reasoning |
|---|---|---|---|
| 1 | **Volume** | `IN_BYTES`, `OUT_BYTES`, `IN_PKTS`, `OUT_PKTS` (4) | Direct measure of traffic exchanged. Affected by DoS/DDoS, exfiltration, scanning. |
| 2 | **Duration & timing** | `FLOW_DURATION_MILLISECONDS`, `DURATION_IN`, `DURATION_OUT` (3) | Captures pacing of flow. Some attacks have characteristic durations. |
| 3 | **TCP flags** | `TCP_FLAGS`, `CLIENT_TCP_FLAGS`, `SERVER_TCP_FLAGS` (3) | Cumulative flag patterns. Textbook indicators of SYN floods, RST attacks, etc. |
| 4 | **TTL** | `MIN_TTL`, `MAX_TTL` (2) | Routing depth signal. Sometimes used in OS / route fingerprinting. |
| 5 | **Packet size characterization** | `LONGEST_FLOW_PKT`, `SHORTEST_FLOW_PKT`, `MIN_IP_PKT_LEN`, `MAX_IP_PKT_LEN`, `NUM_PKTS_UP_TO_128_BYTES`, `NUM_PKTS_128_TO_256_BYTES`, `NUM_PKTS_256_TO_512_BYTES`, `NUM_PKTS_512_TO_1024_BYTES`, `NUM_PKTS_1024_TO_1514_BYTES` (9) | Combined: extreme statistics + size histogram. Together they answer "what's the packet-size profile of this flow?" — one behavioral question, one group. |
| 6 | **Throughput** | `SRC_TO_DST_SECOND_BYTES`, `DST_TO_SRC_SECOND_BYTES`, `SRC_TO_DST_AVG_THROUGHPUT`, `DST_TO_SRC_AVG_THROUGHPUT` (4) | Bytes-per-second. Note: redundant by construction with Volume × Duration; BN structure learning should detect this dependency. |
| 7 | **Retransmissions** | `RETRANSMITTED_IN_BYTES`, `RETRANSMITTED_IN_PKTS`, `RETRANSMITTED_OUT_BYTES`, `RETRANSMITTED_OUT_PKTS` (4) | TCP retransmits per direction. Reveals network quality; some DoS variants leave patterns here. |
| 8 | **TCP windowing** | `TCP_WIN_MAX_IN`, `TCP_WIN_MAX_OUT` (2) | Max TCP window per direction. Reveals OS / connection-quality fingerprint. Distinct from TTL mechanistically. |
| 9 | **Protocol** | `PROTOCOL`, `L7_PROTO` (2) | L3 + L7 protocol identifiers. High-cardinality categorical. |
| 10 | **ICMP-specific** | `ICMP_TYPE`, `ICMP_IPV4_TYPE` (2) | Mostly zero for non-ICMP flows. See protocol-conditioning note below. |
| 11 | **DNS-specific** | `DNS_QUERY_ID`, `DNS_QUERY_TYPE`, `DNS_TTL_ANSWER` (3) | Mostly zero for non-DNS flows. See protocol-conditioning note below. |
| ~~12~~ | ~~**FTP-specific**~~ | _Initially included; removed by D7 (see `phase1_design_decisions.md`) because `FTP_COMMAND_RET_CODE` is constant zero in NF-CSE-CIC-IDS2018-v2 — no FTP traffic captured. Effective group count is 11._ | — |

**Protocol-conditioning note:** groups 10–11 (ICMP, DNS) consist of features that are non-zero only for flows of the matching protocol — i.e., these features are *structurally conditional* on `L7_PROTO`. Rather than stratifying analysis by protocol family upfront, we let the BN structure learning *discover* this dependency: edges from `L7_PROTO` (or `PROTOCOL`) to features in groups 10–11 should appear strongly. Such edges serve as a sanity check on the structure-learning procedure (we know they should exist). If structure learning becomes unstable due to these features, fallback is to stratify by protocol family in Phase 2.

---

## 4. Discretization Plan

Per-feature representation choices, applied to the 500K stratified subsample
of each dataset (D1 in `phase1_design_decisions.md`).

**Procedure:**
1. **Compute skewness for every numeric feature** on the subsample. Report skewness distribution to `phase1_preprocessing_log.md`.
2. **Choose representation by rule:**
   - `skew < 1` → keep continuous (Gaussian-friendly for conditional Gaussian BN)
   - `1 ≤ skew < 5` → apply `log1p` transform, then keep continuous
   - `skew ≥ 5` **OR** feature is `>50% zeros` → discretize via equal-frequency binning at `K=5`
   - Categorical features (`PROTOCOL`, `L7_PROTO`) → kept as discrete categorical, no transform
3. **Document each feature's chosen representation** in `phase1_preprocessing_log.md` with the chosen rule and the underlying skewness/zero-fraction statistic.
4. **Robustness check (mandatory):** for the 5 most-influential features in Line 1's results (highest bootstrap edge confidence), re-run on the *alternative* representation. If cross-dataset edge agreement for those features changes by **>10 percentage points** between representations, flag the result as "discretization-sensitive" in the report.

**Rationale for the specific thresholds:**
- The skewness cuts (1, 5) are standard rules of thumb in statistics for "moderately" vs. "heavily" skewed.
- The `K=5` bins is conservative — fewer bins reduce sample-size requirements per cell in BN structure learning.
- The 10pp robustness threshold matches the stability-classification thresholds in Artifact 1's pre-commitments.

---

## 5. Scope Fallback Plan

The locked execution plan has 8 phases. Phase 0 is complete. If midway
through, time pressure threatens the report deadline, we collapse the project
in this pre-defined order:

**Tier 1 (must finish):** Phase 0 (done), Phase 1, Phase 2 (noise calibration), Phase 3 (Line 1), Phase 6 (synthesis), Phase 8 (report). Minimum viable project: cross-dataset BN structure stability finding on NF-UNSW-NB15-v2 + NF-CSE-CIC-IDS2018-v2, with honest acknowledgment of unrun lines. Still answers the central question via one line of evidence.

**Tier 2 (target):** Tier 1 + Phase 4 (Line 2: generative transfer) + Phase 5 (Line 3: counterfactual probing). The full triangulated project as designed in Artifact 1.

**Tier 3 (stretch):** Tier 2 + Phase 7 (validation on CIC-IDS2017 already on disk). Reframed: this is **cross-extractor robustness** — does our finding survive when the underlying feature pipeline changes from NetFlow (nProbe) to CICFlowMeter? Strong robustness story for the report.

**Decision point:** at the end of Phase 3, we audit time remaining vs. work remaining. If we are at <60% of the original time estimate's pace, drop to Tier 1 explicitly. The decision is logged in the report's methodology section as honest scope management.

---

## Status

This brief is a working document. Sections 1, 2, and 5 stable. Sections 3 and 4 will likely receive small updates after Phase 1 implementation produces the actual skewness/zero-fraction statistics for each feature.
