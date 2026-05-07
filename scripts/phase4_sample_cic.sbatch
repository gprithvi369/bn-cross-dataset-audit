#!/bin/bash
#SBATCH --job-name=p4_samp_cic
#SBATCH --partition=main
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=4:00:00
#SBATCH --output=/home/pg708/ml/results/phase4/synthetic_data/sample_cic_stdout.log
#SBATCH --error=/home/pg708/ml/results/phase4/synthetic_data/sample_cic_stderr.log

mkdir -p /home/pg708/ml/results/phase4/synthetic_data

set +u
source ~/.bashrc
conda activate nids-bn
set -u
set -eo pipefail

export PYTHONWARNINGS="ignore::FutureWarning"

cd /home/pg708/ml
echo "[sbatch] starting on $(hostname) at $(date)"
echo "[sbatch] job=$SLURM_JOB_ID cpus=$SLURM_CPUS_PER_TASK"

python src/phase4_sample_synthetic.py \
    --dataset nf-cse-cic-ids2018-v2 \
    --bn-dir /home/pg708/ml/results/phase4/parametric_bns \
    --out-dir /home/pg708/ml/results/phase4/synthetic_data \
    --n 500000 \
    --seed 42

echo "[sbatch] done at $(date)"
