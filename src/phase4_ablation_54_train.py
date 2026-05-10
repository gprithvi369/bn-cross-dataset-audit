"""
Phase 4 ablation 5.4 — within-fidelity classifier trainings only.

Tests how much BN fidelity changes when the parent cap is relaxed (D32).
Compares to the production cap=5 baselines from Step 3.

For each (dataset, classifier) pair:
  - Train on 80% real-X, test on synth-X (from the *ablation* BN)
  - 10 seeds varying classifier random_state (D29)
  - Record F1, AUC, accuracy
  - Compare to the cap=5 production baselines

Inputs:
  --synth-dir : where the ablation synthetic data lives
                (results/phase4/ablations/54_cap7/synthetic_data/)
  --out-dir   : where to write results (results/phase4/ablations/54_cap7/)
  --label     : ablation label (e.g. 'cap7') for output naming

Outputs:
  - <out-dir>/within_fidelity_results.json
  - <out-dir>/within_fidelity_log.md (with comparison table to cap=5 production)
"""

import argparse
import json
import os
import sys
import time
import warnings
from collections import defaultdict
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
DATASETS = ["nf-unsw-nb15-v2", "nf-cse-cic-ids2018-v2"]
LABEL_COLS = ["Label", "Attack", "Attack_original"]
N_SEEDS = 10
TRAIN_TEST_SEED = 0


def load_data(dataset, synth_dir):
    real = pd.read_parquet(PROCESSED_DIR / f"{dataset}_discretized.parquet")
    synth = pd.read_parquet(Path(synth_dir) / f"{dataset}_synthetic.parquet")
    feat = [c for c in real.columns if c not in LABEL_COLS]
    return (
        real[feat].astype(np.int8), real["Label"].astype(np.int8),
        synth[feat].astype(np.int8), synth["Label"].astype(np.int8),
    )


def make_classifier(name, seed):
    if name == "RandomForest":
        return RandomForestClassifier(n_estimators=100, class_weight="balanced",
                                       random_state=seed, n_jobs=1)
    return HistGradientBoostingClassifier(class_weight="balanced", random_state=seed)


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


def run_one(scenario_id, dataset, classifier_name, seed, synth_dir):
    """Within-fidelity scenario: train on real-X (80%), test on synth-X."""
    t0 = time.time()
    rX, ry, sX, sy = load_data(dataset, synth_dir)
    Xs_train, _, ys_train, _ = train_test_split(rX, ry, test_size=0.20,
                                                  random_state=TRAIN_TEST_SEED, stratify=ry)
    # Test on synthetic 20% holdout (matches Step 3 protocol exactly)
    _, Xt_test, _, yt_test = train_test_split(sX, sy, test_size=0.20,
                                                random_state=TRAIN_TEST_SEED, stratify=sy)
    clf = make_classifier(classifier_name, seed)
    clf.fit(Xs_train, ys_train)
    metrics = evaluate(clf, Xt_test, yt_test)
    return {
        "scenario_id": scenario_id, "dataset": dataset,
        "classifier": classifier_name, "seed": seed,
        "metrics": metrics, "fit_seconds": time.time() - t0,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--synth-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--label", required=True, help="e.g. 'cap7'")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    scenarios = []
    sid = 0
    for ds in DATASETS:
        for clf in ["RandomForest", "HistGradientBoosting"]:
            for seed in range(N_SEEDS):
                scenarios.append({"scenario_id": sid, "dataset": ds,
                                   "classifier_name": clf, "seed": seed})
                sid += 1
    print(f"[plan] {len(scenarios)} within-fidelity trainings (label={args.label})", file=sys.stderr)

    n_jobs = int(os.environ.get("PHASE4_N_JOBS", "8"))
    t0 = time.time()
    results = Parallel(n_jobs=n_jobs, verbose=10)(
        delayed(run_one)(s["scenario_id"], s["dataset"], s["classifier_name"],
                          s["seed"], args.synth_dir)
        for s in scenarios
    )
    elapsed = time.time() - t0
    print(f"[done] {len(results)} trainings in {elapsed:.1f}s", file=sys.stderr)

    # Aggregate
    grouped = defaultdict(list)
    for r in results:
        grouped[(r["dataset"], r["classifier"])].append(r["metrics"])

    # Load production (cap=5) baselines for comparison
    print(f"[compare] loading cap=5 production within-fidelity baselines", file=sys.stderr)
    with open(PHASE4_DIR / "classifier_results.json") as f:
        prod = json.load(f)
    prod_grouped = defaultdict(list)
    for r in prod["results"]:
        if (r["source_dataset"] == r["target_dataset"]
            and r["source_kind"] == "real" and r["target_kind"] == "synth"):
            prod_grouped[(r["source_dataset"], r["classifier"])].append(r["metrics"])

    # Real-self baselines (for the "drop from real" calculation)
    real_self = defaultdict(list)
    for r in prod["results"]:
        if (r["source_dataset"] == r["target_dataset"]
            and r["source_kind"] == "real" and r["target_kind"] == "real"):
            real_self[(r["source_dataset"], r["classifier"])].append(r["metrics"])

    # Build comparison
    comparison = []
    for key in sorted(grouped.keys()):
        ds, clf = key
        abl_runs = grouped[key]
        prod_runs = prod_grouped.get(key, [])
        real_runs = real_self.get(key, [])

        abl_f1 = np.mean([r["f1_binary"] for r in abl_runs])
        abl_f1_std = np.std([r["f1_binary"] for r in abl_runs])
        prod_f1 = np.mean([r["f1_binary"] for r in prod_runs]) if prod_runs else float('nan')
        real_f1 = np.mean([r["f1_binary"] for r in real_runs]) if real_runs else float('nan')

        comparison.append({
            "dataset": ds, "classifier": clf,
            "ablation_label": args.label,
            "real_self_f1": real_f1,
            "production_synth_f1": prod_f1,
            "ablation_synth_f1": abl_f1,
            "ablation_synth_f1_std": abl_f1_std,
            "f1_drop_production_pp": (real_f1 - prod_f1) * 100,
            "f1_drop_ablation_pp": (real_f1 - abl_f1) * 100,
            "f1_recovery_pp": (abl_f1 - prod_f1) * 100,
        })

    out = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "ablation_label": args.label,
        "n_seeds": N_SEEDS,
        "synth_dir": args.synth_dir,
        "raw_results": results,
        "comparison": comparison,
    }
    out_json = out_dir / "within_fidelity_results.json"
    with open(out_json, "w") as f:
        json.dump(out, f, indent=2)
    print(f"[written] {out_json}", file=sys.stderr)

    lines = [
        f"# Phase 4 Ablation 5.4 — Within-Fidelity Comparison ({args.label})",
        "",
        f"Generated {datetime.utcnow().isoformat()}Z by `src/phase4_ablation_54_train.py`.",
        "",
        "## Comparison: production (cap=5) vs ablation",
        "",
        f"| Dataset | Classifier | Real-self F1 | Cap=5 synth F1 | {args.label} synth F1 | Drop@cap=5 | Drop@{args.label} | Recovery |",
        f"|---|---|---|---|---|---|---|---|",
    ]
    for c in comparison:
        lines.append(
            f"| {c['dataset']} | {c['classifier']} | "
            f"{c['real_self_f1']:.4f} | {c['production_synth_f1']:.4f} | "
            f"{c['ablation_synth_f1']:.4f} ± {c['ablation_synth_f1_std']:.4f} | "
            f"{c['f1_drop_production_pp']:+.2f} pp | "
            f"{c['f1_drop_ablation_pp']:+.2f} pp | "
            f"{c['f1_recovery_pp']:+.2f} pp |"
        )
    lines.append("")
    lines.append(f"**Recovery = ablation_synth_f1 - production_synth_f1**.")
    lines.append(f"Positive = relaxing the cap helped fidelity. Negative = relaxing made it worse.")
    lines.append("")
    lines.append(f"## Compute")
    lines.append(f"- {len(results)} trainings in {elapsed:.1f}s ({elapsed/60:.1f} min)")

    out_md = out_dir / "within_fidelity_log.md"
    out_md.write_text("\n".join(lines))
    print(f"[written] {out_md}", file=sys.stderr)
    print(f"[done] ablation training", file=sys.stderr)


if __name__ == "__main__":
    main()
