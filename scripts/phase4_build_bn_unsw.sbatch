#!/bin/bash
#SBATCH --job-name=p4_bn_unsw
#SBATCH --partition=main
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=4:00:00
#SBATCH --output=/home/pg708/ml/results/phase4/parametric_bns/build_unsw_stdout.log
#SBATCH --error=/home/pg708/ml/results/phase4/parametric_bns/build_unsw_stderr.log

# Phase 4 step 1: build parametric BN for NF-UNSW-NB15-v2
# Per D21 (consensus + majority vote orientation) and D22 (Laplace-smoothed ML CPDs)

mkdir -p /home/pg708/ml/results/phase4/parametric_bns

set +u
source ~/.bashrc
conda activate nids-bn
set -u
set -eo pipefail

export PYTHONWARNINGS="ignore::FutureWarning"

cd /home/pg708/ml
echo "[sbatch] starting on $(hostname) at $(date)"
echo "[sbatch] job=$SLURM_JOB_ID cpus=$SLURM_CPUS_PER_TASK"

python src/phase4_build_parametric_bn.py \
    --dataset nf-unsw-nb15-v2 \
    --out-dir /home/pg708/ml/results/phase4/parametric_bns \
    --hc-threshold 0.80

echo "[sbatch] done at $(date)"
