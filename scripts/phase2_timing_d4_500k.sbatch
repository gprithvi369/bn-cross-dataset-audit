#!/bin/bash
#SBATCH --job-name=p2_d4_500k
#SBATCH --partition=p_za175_1
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=48:00:00
#SBATCH --output=/home/pg708/ml/results/phase2/test/d4_500k/stdout.log
#SBATCH --error=/home/pg708/ml/results/phase2/test/d4_500k/stderr.log

# Phase 2 timing experiment: PC-Stable at N=500K, depth=4. High failure risk.

mkdir -p /home/pg708/ml/results/phase2/test/d4_500k

set +u
source ~/.bashrc
conda activate nids-bn
set -u

set -eo pipefail

export PYTHONWARNINGS="ignore::FutureWarning"

cd /home/pg708/ml
echo "[sbatch] starting on $(hostname) at $(date)"
echo "[sbatch] job: $SLURM_JOB_ID, partition: $SLURM_JOB_PARTITION, cpus: $SLURM_CPUS_PER_TASK"

python src/phase2_time_one_fit.py \
    --n 500000 \
    --depth 4 \
    --dataset nf-unsw-nb15-v2 \
    --out /home/pg708/ml/results/phase2/test/d4_500k/result.json \
    --seed 42

echo "[sbatch] done at $(date)"
