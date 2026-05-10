#!/bin/bash
#SBATCH --job-name=p4_abl_54
#SBATCH --partition=main
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=24:00:00
#SBATCH --output=/home/pg708/ml/results/phase4/ablations/54_cap7/sbatch_stdout.log
#SBATCH --error=/home/pg708/ml/results/phase4/ablations/54_cap7/sbatch_stderr.log

# Phase 4 ablation 5.4: cap=7 vs cap=5 fidelity comparison.
# Steps:
#  1. Build BN with cap=7 for both datasets
#  2. Sample 500K synthetic from each
#  3. Train within-fidelity classifiers
#  4. Compare to cap=5 production baselines

# Output structure:
#  results/phase4/ablations/54_cap7/parametric_bns/
#  results/phase4/ablations/54_cap7/synthetic_data/
#  results/phase4/ablations/54_cap7/within_fidelity_results.json
#  results/phase4/ablations/54_cap7/within_fidelity_log.md

ABL_DIR=/home/pg708/ml/results/phase4/ablations/54_cap7
mkdir -p $ABL_DIR/parametric_bns
mkdir -p $ABL_DIR/synthetic_data

set +u
source ~/.bashrc
conda activate nids-bn
set -u
set -eo pipefail

export PYTHONWARNINGS="ignore"
export PHASE4_N_JOBS=8

cd /home/pg708/ml
echo "[sbatch] starting on $(hostname) at $(date)"
echo "[sbatch] job=$SLURM_JOB_ID cpus=$SLURM_CPUS_PER_TASK"

# Step 1: build cap=7 BNs
for DS in nf-unsw-nb15-v2 nf-cse-cic-ids2018-v2; do
    echo ""
    echo "=== [1] Building cap=7 BN for $DS ==="
    python src/phase4_build_parametric_bn.py \
        --dataset $DS \
        --out-dir $ABL_DIR/parametric_bns \
        --hc-threshold 0.80 \
        --max-parents 7 \
        --label-parents 5
done

# Step 2: sample synth data from cap=7 BNs
for DS in nf-unsw-nb15-v2 nf-cse-cic-ids2018-v2; do
    echo ""
    echo "=== [2] Sampling synth from cap=7 BN for $DS ==="
    python src/phase4_sample_synthetic.py \
        --dataset $DS \
        --bn-dir $ABL_DIR/parametric_bns \
        --out-dir $ABL_DIR/synthetic_data \
        --n 500000 \
        --seed 42
done

# Step 3: train within-fidelity classifiers
echo ""
echo "=== [3] Training within-fidelity classifiers ==="
python src/phase4_ablation_54_train.py \
    --synth-dir $ABL_DIR/synthetic_data \
    --out-dir $ABL_DIR \
    --label cap7

echo ""
echo "[sbatch] done at $(date)"
