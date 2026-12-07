#!/bin/bash

#SBATCH --job-name=agrovision_avaliar_e5
#SBATCH --partition=gpu-8-v100
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --array=0-2%1
#SBATCH --output=logs/avaliacao_e5_%A_%a.log

set -euo pipefail

cd "$SLURM_SUBMIT_DIR"

export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export PYTHONUNBUFFERED=1

SEMENTES=(42 123 2026)

SEMENTE="${SEMENTES[$SLURM_ARRAY_TASK_ID]}"

echo "========================================"
echo "AGROVISION AI - AVALIACAO E5"
echo "Semente: $SEMENTE"
echo "Node: $(hostname)"
echo "========================================"

"$E5_PYTHON" -u -m src.avaliar_identificacao_vegetal \
    --seed "$SEMENTE" \
    --device cuda
