#!/bin/bash

#SBATCH --job-name=agrovision_e5_av20
#SBATCH --partition=gpu-8-v100
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --output=logs/avaliacao_e5_20ep_%j.log

set -euo pipefail

cd "$SLURM_SUBMIT_DIR"

export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export PYTHONUNBUFFERED=1

MODELO="results/experimentos_20_epocas/identificacao_vegetal/seed_42"

test -f "$MODELO/melhor_modelo.pth"
test -f "$MODELO/configuracao.json"
test -f "$MODELO/resumo.json"

echo "=================================================="
echo "AGROVISION AI - AVALIACAO E5-20"
echo "=================================================="
echo "Job: $SLURM_JOB_ID"
echo "No: $(hostname)"
echo "Modelo: $MODELO"
echo "Semente: 42"
echo "Inicio: $(date)"
echo "=================================================="

nvidia-smi || echo "AVISO: falha na consulta NVIDIA-SMI"

"$AGROVISION_PYTHON" -u \
    -m src.avaliar_identificacao_vegetal_20_epocas \
    --seed 42 \
    --device cuda

echo "=================================================="
echo "AVALIACAO E5-20 CONCLUIDA"
echo "Fim: $(date)"
echo "=================================================="
