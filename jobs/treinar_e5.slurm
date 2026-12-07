#!/bin/bash

#SBATCH --job-name=agrovision_e5
#SBATCH --partition=gpu-8-v100
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --array=0-2%1
#SBATCH --output=logs/e5_%A_%a.log

set -euo pipefail

cd "$SLURM_SUBMIT_DIR"

export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export PYTHONUNBUFFERED=1

SEMENTES=(42 123 2026)

SEMENTE="${SEMENTES[$SLURM_ARRAY_TASK_ID]}"

echo "=================================================="
echo "AGROVISION AI - EXPERIMENTO E5"
echo "IDENTIFICACAO VEGETAL"
echo "=================================================="
echo "Job: $SLURM_JOB_ID"
echo "No: $(hostname)"
echo "Semente: $SEMENTE"
echo "Inicio: $(date)"
echo "Python: $E5_PYTHON"
echo "=================================================="

nvidia-smi || echo "AVISO: falha na consulta NVIDIA-SMI"

"$E5_PYTHON" -u src/treinar_identificacao_vegetal.py \
    --seed "$SEMENTE"

echo "=================================================="
echo "TREINAMENTO E5 FINALIZADO"
echo "Semente: $SEMENTE"
echo "Fim: $(date)"
echo "=================================================="

