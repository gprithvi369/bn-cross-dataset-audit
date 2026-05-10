#!/bin/bash
#SBATCH --job-name=p4_train
#SBATCH --partition=main
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=24:00:00
#SBATCH --output=/home/pg708/ml/results/phase4/training_stdout.log
#SBATCH --error=/home/pg708/ml/results/phase4/training_stderr.log

# Phase 4 step 3: 160 classifier trainings via joblib parallel on 8 CPUs
# D23: RF + GBM, class_weight=balanced
# D26 + D27: 4 scenarios per dataset/classifier
# D29: 10 seeds per scenario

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

python src/phase4_train_classifiers.py

echo "[sbatch] done at $(date)"
