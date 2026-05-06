#!/bin/bash
#SBATCH --job-name=p2_boot_cic_r2
#SBATCH --partition=main
#SBATCH --array=13,14,15
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=48:00:00
#SBATCH --output=/home/pg708/ml/results/phase2/bootstrap/nf-cse-cic-ids2018-v2/logs/task_%a_stdout.log
#SBATCH --error=/home/pg708/ml/results/phase2/bootstrap/nf-cse-cic-ids2018-v2/logs/task_%a_stderr.log

# Phase 2 bootstrap CIC retry #2: 3 seeds preempted on previous retry (13, 14, 15)

mkdir -p /home/pg708/ml/results/phase2/bootstrap/nf-cse-cic-ids2018-v2/logs

set +u
source ~/.bashrc
conda activate nids-bn
set -u
set -eo pipefail

export PYTHONWARNINGS="ignore::FutureWarning"

cd /home/pg708/ml
echo "[sbatch] task=$SLURM_ARRAY_TASK_ID on $(hostname) at $(date)"

python src/phase2_fit_one_bootstrap.py \
    --dataset nf-cse-cic-ids2018-v2 \
    --seed $SLURM_ARRAY_TASK_ID \
    --out-dir /home/pg708/ml/results/phase2/bootstrap/nf-cse-cic-ids2018-v2 \
    --n 500000 \
    --depth 3 \
    --alpha 0.01

echo "[sbatch] done at $(date)"
