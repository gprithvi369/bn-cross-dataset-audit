#!/bin/bash
#SBATCH --job-name=p4_abl_56
#SBATCH --partition=main
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=24:30:00
#SBATCH --output=/home/pg708/ml/results/phase4/ablations/56_stdout.log
#SBATCH --error=/home/pg708/ml/results/phase4/ablations/56_stderr.log

mkdir -p /home/pg708/ml/results/phase4/ablations

set +u
source ~/.bashrc
conda activate nids-bn
set -u
set -eo pipefail

cd /home/pg708/ml
echo "[sbatch] starting on $(hostname) at $(date)"
echo "[sbatch] job=$SLURM_JOB_ID cpus=$SLURM_CPUS_PER_TASK"

python src/phase4_ablation_56_determinism.py

echo "[sbatch] done at $(date)"
