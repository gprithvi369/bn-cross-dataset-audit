#!/bin/bash
#SBATCH --job-name=p4_abl_53
#SBATCH --partition=main
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=21:00:00
#SBATCH --output=/home/pg708/ml/results/phase4/ablations/53_stdout.log
#SBATCH --error=/home/pg708/ml/results/phase4/ablations/53_stderr.log

mkdir -p /home/pg708/ml/results/phase4/ablations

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

python src/phase4_ablation_53_continuous.py

echo "[sbatch] done at $(date)"
