#!/bin/bash
#SBATCH --job-name=p2_boot_unsw
#SBATCH --partition=p_za175_1
#SBATCH --array=1-50
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=48:00:00
#SBATCH --output=/home/pg708/ml/results/phase2/bootstrap/nf-unsw-nb15-v2/logs/task_%a_stdout.log
#SBATCH --error=/home/pg708/ml/results/phase2/bootstrap/nf-unsw-nb15-v2/logs/task_%a_stderr.log

# Phase 2 production bootstrap — NF-UNSW-NB15-v2
# 50 array tasks, each fits one PC-Stable BN on one bootstrap resample.

mkdir -p /home/pg708/ml/results/phase2/bootstrap/nf-unsw-nb15-v2/logs

set +u
source ~/.bashrc
conda activate nids-bn
set -u
set -eo pipefail

export PYTHONWARNINGS="ignore::FutureWarning"

cd /home/pg708/ml
echo "[sbatch] task=$SLURM_ARRAY_TASK_ID on $(hostname) at $(date)"
echo "[sbatch] job=$SLURM_JOB_ID array=$SLURM_ARRAY_JOB_ID cpus=$SLURM_CPUS_PER_TASK"

python src/phase2_fit_one_bootstrap.py \
    --dataset nf-unsw-nb15-v2 \
    --seed $SLURM_ARRAY_TASK_ID \
    --out-dir /home/pg708/ml/results/phase2/bootstrap/nf-unsw-nb15-v2 \
    --n 500000 \
    --depth 3 \
    --alpha 0.01

echo "[sbatch] done at $(date)"
