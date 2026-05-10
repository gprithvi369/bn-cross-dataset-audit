"""
Phase 4 ablation 5.3: continuous-feature classifier baseline.

Compares classifier F1 on:
  - Continuous (pre-discretization, _subsample.parquet) features
  - vs. existing discretized baselines (already computed in Step 3)

Quantifies the F1 lost specifically due to K=5 discretization, before any
BN-as-generator effect. Bounds how much of Phase 4 fidelity loss can be
attributed to discretization vs. BN structure.

Same protocol as Step 3 within-dataset baselines:
  - Random Forest + HistGradientBoosting (D23)
  - class_weight='balanced'
  - 80/20 train/test split, random_state=0
  - 10 seeds varying classifier random_state only

Inputs:
  - data/processed/<dataset>_subsample.parquet (continuous features)
  - results/phase4/classifier_results.json (existing discretized baselines)

Outputs:
  - results/phase4/ablations/53_continuous_baseline.json
  - results/phase4/ablations/53_continuous_baseline_log.md
"""

import json
import os
import sys
import time
import warnings
from datetime import datetime
from pathlib import Path

warnings.filterwarnings("ignore")
os.environ.setdefault("PYTHONWARNINGS", "ignore")

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.metrics import f1_score, roc_auc_score, accuracy_score
from sklearn.model_selection import train_test_split

ROOT = Path("/home/pg708/ml")
PROCESSED_DIR = ROOT / "data/processed"
PHASE4_DIR = ROOT / "results/phase4"
OUT_DIR = PHASE4_DIR / "ablations"

DATASETS = ["nf-unsw-nb15-v2", "nf-cse-cic-ids2018-v2"]
LABEL_COLS = ["Label", "Attack", "Attack_original"]
N_SEEDS = 10
TRAIN_TEST_SEED = 0  # SAME as Step 3 for fair comparison


def load_continuous_data(dataset):
    """Load continuous-feature subsample for one dataset.

    Returns (X, y) - features as float, labels as int8.
    """
    path = PROCESSED_DIR / f"{dataset}_subsample.parquet"
    df = pd.read_parquet(path)
    feature_cols = [c for c in df.columns if c not in LABEL_COLS]
    X = df[feature_cols].astype(float)  # all features as float64 for sklearn
    y = df["Label"].astype(np.int8)
    return X, y, feature_cols


def make_classifier(name, seed):
    if name == "RandomForest":
        return RandomForestClassifier(
            n_estimators=100,
            class_weight="balanced",
            random_state=seed,
            n_jobs=1,
        )
    elif name == "HistGradientBoosting":
        return HistGradientBoostingClassifier(
            class_weight="balanced",
            random_state=seed,
        )
    else:
        raise ValueError(name)


def evaluate(clf, X_test, y_test):
    y_pred = clf.predict(X_test)
    try:
        y_proba = clf.predict_proba(X_test)[:, 1]
        auc = float(roc_auc_score(y_test, y_proba))
    except Exception:
        auc = None
    return {
        "f1_binary": float(f1_score(y_test, y_pred, average="binary", zero_division=0)),
        "f1_macro": float(f1_score(y_test, y_pred, average="macro", zero_division=0)),
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "auc": auc,
    }


def run_one(scenario_id, dataset, classifier_name, seed):
    t0 = time.time()
    X, y, _ = load_continuous_data(dataset)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=TRAIN_TEST_SEED, stratify=y
    )
    clf = make_classifier(classifier_name, seed)
    clf.fit(X_train, y_train)
    metrics = evaluate(clf, X_test, y_test)
    elapsed = time.time() - t0
    return {
        "scenario_id": scenario_id,
        "dataset": dataset,
        "classifier": classifier_name,
        "seed": seed,
        "metrics": metrics,
        "n_train": len(X_train),
        "n_test": len(X_test),
        "fit_seconds": elapsed,
    }


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Build scenarios: 2 datasets x 2 classifiers x 10 seeds = 40
    scenarios = []
    sid = 0
    for dataset in DATASETS:
        for classifier_name in ["RandomForest", "HistGradientBoosting"]:
            for seed in range(N_SEEDS):
                scenarios.append({
                    "scenario_id": sid,
                    "dataset": dataset,
                    "classifier_name": classifier_name,
                    "seed": seed,
                })
                sid += 1
    print(f"[plan] {len(scenarios)} continuous-feature classifier trainings", file=sys.stderr)

    n_jobs = int(os.environ.get("PHASE4_N_JOBS", "8"))
    print(f"[plan] using n_jobs={n_jobs}", file=sys.stderr)

    t0 = time.time()
    print(f"[run] starting at {datetime.utcnow().isoformat()}Z", file=sys.stderr)
    results = Parallel(n_jobs=n_jobs, verbose=10)(
        delayed(run_one)(
            s["scenario_id"], s["dataset"], s["classifier_name"], s["seed"]
        )
        for s in scenarios
    )
    elapsed = time.time() - t0
    print(f"[done] {len(results)} trainings in {elapsed:.1f}s ({elapsed/60:.1f} min)",
          file=sys.stderr)

    # Aggregate continuous results
    from collections import defaultdict
    grouped_cont = defaultdict(list)
    for r in results:
        key = (r["dataset"], r["classifier"])
        grouped_cont[key].append(r["metrics"])

    # Load discretized baselines (Step 3 results) for comparison
    print(f"[compare] loading discretized baselines", file=sys.stderr)
    with open(PHASE4_DIR / "classifier_results.json") as f:
        step3 = json.load(f)
    grouped_disc = defaultdict(list)
    for r in step3["results"]:
        # filter: source == target, real -> real (self-test)
        if r["source_dataset"] == r["target_dataset"] and \
           r["source_kind"] == "real" and r["target_kind"] == "real":
            key = (r["source_dataset"], r["classifier"])
            grouped_disc[key].append(r["metrics"])

    # Compare
    comparison = []
    for key in sorted(grouped_cont.keys()):
        ds, clf = key
        cont_runs = grouped_cont[key]
        disc_runs = grouped_disc.get(key, [])
        if not disc_runs:
            print(f"[warn] no discretized baseline for {key}", file=sys.stderr)
            continue
        cont_f1 = np.mean([r["f1_binary"] for r in cont_runs])
        cont_f1_std = np.std([r["f1_binary"] for r in cont_runs])
        cont_auc = np.mean([r["auc"] for r in cont_runs if r["auc"] is not None])
        cont_acc = np.mean([r["accuracy"] for r in cont_runs])
        disc_f1 = np.mean([r["f1_binary"] for r in disc_runs])
        disc_f1_std = np.std([r["f1_binary"] for r in disc_runs])
        disc_auc = np.mean([r["auc"] for r in disc_runs if r["auc"] is not None])
        disc_acc = np.mean([r["accuracy"] for r in disc_runs])
        comparison.append({
            "dataset": ds,
            "classifier": clf,
            "continuous": {
                "f1_mean": cont_f1, "f1_std": cont_f1_std,
                "auc_mean": cont_auc, "accuracy_mean": cont_acc,
            },
            "discretized": {
                "f1_mean": disc_f1, "f1_std": disc_f1_std,
                "auc_mean": disc_auc, "accuracy_mean": disc_acc,
            },
            "discretization_loss_pp_f1": (cont_f1 - disc_f1) * 100,
            "discretization_loss_pp_auc": (cont_auc - disc_auc) * 100,
        })

    # Save full results
    out = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "n_seeds": N_SEEDS,
        "raw_results": results,
        "comparison": comparison,
    }
    out_json = OUT_DIR / "53_continuous_baseline.json"
    with open(out_json, "w") as f:
        json.dump(out, f, indent=2)
    print(f"[written] {out_json}", file=sys.stderr)

    # Markdown log
    lines = [
        "# Phase 4 Ablation 5.3 — Continuous-Feature Classifier Baseline",
        "",
        f"Generated {datetime.utcnow().isoformat()}Z by `src/phase4_ablation_53_continuous.py`.",
        "",
        "## Method",
        "",
        f"Train RandomForest + HistGradientBoosting on the **continuous (pre-discretization)** features",
        f"for each dataset, using the SAME protocol as Step 3 self-test:",
        f"",
        f"- 80/20 train/test split, `random_state={TRAIN_TEST_SEED}`",
        f"- `class_weight='balanced'`",
        f"- {N_SEEDS} seeds varying classifier `random_state`",
        "",
        f"Compare F1 mean to the existing discretized self-test results from",
        f"`results/phase4/classifier_results.json`.",
        "",
        "## Results",
        "",
        f"| Dataset | Classifier | Continuous F1 (mean ± std) | Discretized F1 | Discretization loss |",
        f"|---|---|---|---|---|",
    ]
    for c in comparison:
        lines.append(
            f"| {c['dataset']} | {c['classifier']} | "
            f"{c['continuous']['f1_mean']:.4f} ± {c['continuous']['f1_std']:.4f} | "
            f"{c['discretized']['f1_mean']:.4f} ± {c['discretized']['f1_std']:.4f} | "
            f"{c['discretization_loss_pp_f1']:+.2f} pp |"
        )
    lines.append("")
    lines.append("### AUC comparison")
    lines.append("")
    lines.append("| Dataset | Classifier | Continuous AUC | Discretized AUC | AUC loss |")
    lines.append("|---|---|---|---|---|")
    for c in comparison:
        lines.append(
            f"| {c['dataset']} | {c['classifier']} | "
            f"{c['continuous']['auc_mean']:.4f} | "
            f"{c['discretized']['auc_mean']:.4f} | "
            f"{c['discretization_loss_pp_auc']:+.2f} pp |"
        )
    lines.append("")
    lines.append(f"## Compute")
    lines.append(f"- {len(results)} trainings in {elapsed:.1f}s ({elapsed/60:.1f} min)")
    lines.append(f"- Mean per-training: {elapsed/len(results):.1f}s")

    out_md = OUT_DIR / "53_continuous_baseline_log.md"
    out_md.write_text("\n".join(lines))
    print(f"[written] {out_md}", file=sys.stderr)
    print(f"\n[done] ablation 5.3", file=sys.stderr)


if __name__ == "__main__":
    main()
