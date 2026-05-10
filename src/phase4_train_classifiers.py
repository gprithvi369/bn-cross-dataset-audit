"""
Phase 4 step 3: Train classifiers for Line 2 fidelity (D26) and cross-dataset
transfer (D27) experiments.

Per locked design decisions (results/phase4/phase4_design_decisions.md):
  D23 - Random Forest AND HistGradientBoosting, default-tuned, class_weight='balanced'
  D24 - Discretized features only (apples-to-apples with BN representation)
  D26 - Within-dataset fidelity: real-X self-test + real-X -> synth-X
  D27 - Cross-dataset transfer:  real-X -> real-Y + real-X -> synth-Y
  D29 - 10 seeds per classifier-scenario for mean +/- std reporting

Total work: 2 datasets * 2 classifiers * 4 scenarios * 10 seeds = 160 trainings.
Parallelized via joblib across 8 cores.

For each training:
  - Train on the source data (80%, fixed seed-0 split for the train/test partition)
  - Vary classifier random_state across 10 seeds (to get classifier variance)
  - Test on the target data (full set or 20% test partition if same dataset)
  - Record F1-binary, AUC, accuracy, and class-wise scores

Inputs:
  - results/phase4/parametric_bns/<dataset>_bn.pkl (used implicitly via synth data)
  - results/phase4/synthetic_data/<dataset>_synthetic.parquet
  - data/processed/<dataset>_discretized.parquet  (real source)

Outputs:
  - results/phase4/classifier_results.json (all 160 results, structured)
  - results/phase4/training_log.md (human-readable summary)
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
from sklearn.metrics import f1_score, roc_auc_score, accuracy_score, classification_report
from sklearn.model_selection import train_test_split

ROOT = Path("/home/pg708/ml")
PROCESSED_DIR = ROOT / "data/processed"
SYNTH_DIR = ROOT / "results/phase4/synthetic_data"
OUT_DIR = ROOT / "results/phase4"

DATASETS = ["nf-unsw-nb15-v2", "nf-cse-cic-ids2018-v2"]
LABEL_COLS = ["Label", "Attack", "Attack_original"]
N_SEEDS = 10
TRAIN_TEST_SEED = 0  # fixed split seed (D29: train/test split is consistent across classifier seeds)


def load_data(dataset):
    """Load real and synthetic discretized data for one dataset.
    Returns (real_df, synth_df) with columns = features + Label."""
    real_path = PROCESSED_DIR / f"{dataset}_discretized.parquet"
    synth_path = SYNTH_DIR / f"{dataset}_synthetic.parquet"
    real = pd.read_parquet(real_path)
    synth = pd.read_parquet(synth_path)
    feature_cols = [c for c in real.columns if c not in LABEL_COLS]
    # Restrict synthetic to same column set, in same order
    real_X = real[feature_cols].astype(np.int8)
    real_y = real["Label"].astype(np.int8)
    synth_X = synth[feature_cols].astype(np.int8)
    synth_y = synth["Label"].astype(np.int8)
    return real_X, real_y, synth_X, synth_y


def make_classifier(name, seed):
    """Return a fresh classifier instance with given random_state."""
    if name == "RandomForest":
        return RandomForestClassifier(
            n_estimators=100,
            class_weight="balanced",
            random_state=seed,
            n_jobs=1,  # don't double-parallelize (joblib handles outer parallelism)
        )
    elif name == "HistGradientBoosting":
        return HistGradientBoostingClassifier(
            class_weight="balanced",
            random_state=seed,
        )
    else:
        raise ValueError(f"Unknown classifier: {name}")


def evaluate(clf, X_test, y_test):
    """Return metric dict."""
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


def run_one_scenario(scenario_id, source_dataset, target_dataset, source_kind, target_kind,
                     classifier_name, seed):
    """Run ONE training:seed combination.

    source_dataset, target_dataset : 'nf-unsw-nb15-v2' or 'nf-cse-cic-ids2018-v2'
    source_kind, target_kind : 'real' or 'synth'
    classifier_name : 'RandomForest' or 'HistGradientBoosting'
    seed : int random_state for the classifier

    Returns dict with config + metrics + timing.
    """
    t0 = time.time()
    # Load source for training
    src_real_X, src_real_y, src_synth_X, src_synth_y = load_data(source_dataset)
    # Pick source data
    if source_kind == "real":
        Xs_full, ys_full = src_real_X, src_real_y
    else:
        Xs_full, ys_full = src_synth_X, src_synth_y

    # Use 80% of source for training (fixed split seed)
    Xs_train, _, ys_train, _ = train_test_split(
        Xs_full, ys_full, test_size=0.20, random_state=TRAIN_TEST_SEED,
        stratify=ys_full
    )

    # Load target for testing
    if target_dataset == source_dataset:
        # Same dataset - test on the held-out 20%
        if target_kind == "real":
            tgt_full_X, tgt_full_y = src_real_X, src_real_y
        else:
            tgt_full_X, tgt_full_y = src_synth_X, src_synth_y
        _, Xt_test, _, yt_test = train_test_split(
            tgt_full_X, tgt_full_y, test_size=0.20, random_state=TRAIN_TEST_SEED,
            stratify=tgt_full_y
        )
    else:
        # Cross-dataset - load target dataset
        tgt_real_X, tgt_real_y, tgt_synth_X, tgt_synth_y = load_data(target_dataset)
        if target_kind == "real":
            Xt_test, yt_test = tgt_real_X, tgt_real_y
        else:
            Xt_test, yt_test = tgt_synth_X, tgt_synth_y

    # Train and evaluate
    clf = make_classifier(classifier_name, seed)
    clf.fit(Xs_train, ys_train)
    metrics = evaluate(clf, Xt_test, yt_test)

    elapsed = time.time() - t0
    return {
        "scenario_id": scenario_id,
        "source_dataset": source_dataset,
        "target_dataset": target_dataset,
        "source_kind": source_kind,
        "target_kind": target_kind,
        "classifier": classifier_name,
        "seed": seed,
        "metrics": metrics,
        "n_train": len(Xs_train),
        "n_test": len(Xt_test),
        "fit_seconds": elapsed,
    }


def build_scenarios():
    """Generate all 160 (scenario_id, ...) tuples for parallel execution."""
    scenarios = []
    sid = 0
    for source_dataset in DATASETS:
        for target_dataset in DATASETS:
            for source_kind in ["real"]:  # source is always real (D26, D27)
                for target_kind in ["real", "synth"]:
                    # Skip nonsensical combos: real-X -> synth-X is fidelity (D26),
                    # real-X -> real-X is self-test, real-X -> real-Y is cross-real (D27),
                    # real-X -> synth-Y is cross-synthetic (D27).
                    # All 4 combos kept (X==Y or X!=Y).
                    for classifier_name in ["RandomForest", "HistGradientBoosting"]:
                        for seed in range(N_SEEDS):
                            scenarios.append({
                                "scenario_id": sid,
                                "source_dataset": source_dataset,
                                "target_dataset": target_dataset,
                                "source_kind": source_kind,
                                "target_kind": target_kind,
                                "classifier_name": classifier_name,
                                "seed": seed,
                            })
                            sid += 1
    return scenarios


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print(f"[plan] generating scenario list", file=sys.stderr)
    scenarios = build_scenarios()
    print(f"[plan] {len(scenarios)} total trainings to run", file=sys.stderr)

    # Configurable n_jobs via env var (defaults to 8, matches sbatch CPUs)
    n_jobs = int(os.environ.get("PHASE4_N_JOBS", "8"))
    print(f"[plan] using n_jobs={n_jobs} (joblib parallel)", file=sys.stderr)

    t0 = time.time()
    print(f"[run] starting at {datetime.utcnow().isoformat()}Z", file=sys.stderr)
    results = Parallel(n_jobs=n_jobs, verbose=10)(
        delayed(run_one_scenario)(
            s["scenario_id"], s["source_dataset"], s["target_dataset"],
            s["source_kind"], s["target_kind"],
            s["classifier_name"], s["seed"]
        )
        for s in scenarios
    )
    elapsed = time.time() - t0
    print(f"[done] {len(results)} trainings in {elapsed:.1f}s ({elapsed/60:.1f} min)",
          file=sys.stderr)

    # Save results
    results_path = OUT_DIR / "classifier_results.json"
    with open(results_path, "w") as f:
        json.dump({
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "total_scenarios": len(results),
            "n_seeds": N_SEEDS,
            "results": results,
        }, f, indent=2)
    print(f"[written] {results_path}", file=sys.stderr)

    # Summary log
    log_lines = [
        f"# Phase 4 Step 3 — Classifier Training Log",
        "",
        f"Generated {datetime.utcnow().isoformat()}Z by `src/phase4_train_classifiers.py`.",
        "",
        f"## Configuration",
        f"- Total trainings: {len(results)}",
        f"- Seeds per scenario: {N_SEEDS}",
        f"- Classifiers (D23): RandomForest, HistGradientBoosting",
        f"- class_weight: 'balanced' for both",
        f"- Train/test split (D29): 80/20 fixed at random_state={TRAIN_TEST_SEED}",
        f"- Total elapsed: {elapsed:.1f}s ({elapsed/60:.1f} min)",
        f"- Mean per-training: {elapsed/len(results):.1f}s",
        "",
        f"## Aggregate metrics (mean across {N_SEEDS} seeds)",
        "",
    ]

    # Group by (source, target, source_kind, target_kind, classifier)
    from collections import defaultdict
    grouped = defaultdict(list)
    for r in results:
        key = (r["source_dataset"], r["target_dataset"], r["source_kind"],
               r["target_kind"], r["classifier"])
        grouped[key].append(r["metrics"])

    log_lines.append(f"| Source | Target | Src Kind | Tgt Kind | Classifier | F1 (mean ± std) | AUC (mean ± std) | Accuracy |")
    log_lines.append(f"|---|---|---|---|---|---|---|---|")
    for key in sorted(grouped.keys()):
        src, tgt, sk, tk, clf = key
        runs = grouped[key]
        f1s = [r["f1_binary"] for r in runs]
        aucs = [r["auc"] for r in runs if r["auc"] is not None]
        accs = [r["accuracy"] for r in runs]
        f1_mean = np.mean(f1s); f1_std = np.std(f1s)
        auc_mean = np.mean(aucs) if aucs else float('nan')
        auc_std = np.std(aucs) if aucs else float('nan')
        acc_mean = np.mean(accs)
        log_lines.append(
            f"| {src} | {tgt} | {sk} | {tk} | {clf} | "
            f"{f1_mean:.4f} ± {f1_std:.4f} | "
            f"{auc_mean:.4f} ± {auc_std:.4f} | "
            f"{acc_mean:.4f} |"
        )

    log_path = OUT_DIR / "training_log.md"
    log_path.write_text("\n".join(log_lines))
    print(f"[written] {log_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
