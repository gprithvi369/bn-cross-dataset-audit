#!/bin/bash
#SBATCH --job-name=p2_boot_cic_r
#SBATCH --partition=main
#SBATCH --array=2,10-15,22-29,38-43,45,47,48,50
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=48:00:00
#SBATCH --output=/home/pg708/ml/results/phase2/bootstrap/nf-cse-cic-ids2018-v2/logs/task_%a_stdout.log
#SBATCH --error=/home/pg708/ml/results/phase2/bootstrap/nf-cse-cic-ids2018-v2/logs/task_%a_stderr.log

# Phase 2 bootstrap — CIC retry for 25 tasks that failed/preempted in initial run.
# Failed tasks: 2, 10-15, 22-29, 45, 47, 48, 50 (transient filesystem issue)
# Preempted tasks: 38-43 (main partition priority preemption)

mkdir -p /home/pg708/ml/results/phase2/bootstrap/nf-cse-cic-ids2018-v2/logs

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
    --dataset nf-cse-cic-ids2018-v2 \
    --seed $SLURM_ARRAY_TASK_ID \
    --out-dir /home/pg708/ml/results/phase2/bootstrap/nf-cse-cic-ids2018-v2 \
    --n 500000 \
    --depth 3 \
    --alpha 0.01

echo "[sbatch] done at $(date)"
