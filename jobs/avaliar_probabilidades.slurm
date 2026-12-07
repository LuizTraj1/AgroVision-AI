#!/bin/bash

#SBATCH --job-name=agrovision_probs
#SBATCH --partition=gpu-8-v100
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --array=0-11%1
#SBATCH --output=logs/probabilidades_%A_%a.log

set -euo pipefail

cd "$SLURM_SUBMIT_DIR"

export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export PYTHONUNBUFFERED=1

EXPERIMENTOS=(
    baseline
    augmentation
    finetuning
    augmentation_finetuning
)

SEMENTES=(42 123 2026)

INDICE_EXP=$((SLURM_ARRAY_TASK_ID / 3))
INDICE_SEED=$((SLURM_ARRAY_TASK_ID % 3))

EXPERIMENTO="${EXPERIMENTOS[$INDICE_EXP]}"
SEMENTE="${SEMENTES[$INDICE_SEED]}"

echo "========================================"
echo "AGROVISION AI - PROBABILIDADES COMPLETAS"
echo "Experimento: $EXPERIMENTO"
echo "Semente: $SEMENTE"
echo "Node: $(hostname)"
echo "========================================"

"$E5_PYTHON" -u -m src.avaliar_probabilidades_completas \
    --experimento "$EXPERIMENTO" \
    --seed "$SEMENTE"

