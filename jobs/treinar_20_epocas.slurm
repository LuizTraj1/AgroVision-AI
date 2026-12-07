#!/bin/bash

#SBATCH --job-name=agrovision_20ep
#SBATCH --partition=gpu-8-v100
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=03:00:00
#SBATCH --array=0-2%3
#SBATCH --output=logs/treinamento_20ep_%A_%a.log

set -euo pipefail

cd "$SLURM_SUBMIT_DIR"

export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export PYTHONUNBUFFERED=1

CODIGOS=(E1-20 E4-20 E5-20)

SCRIPTS=(
    src/treinar_baseline_38_classes_20_epocas.py
    src/treinar_augmentation_finetuning_38_classes_20_epocas.py
    src/treinar_identificacao_vegetal_20_epocas.py
)

INDICE="$SLURM_ARRAY_TASK_ID"

CODIGO="${CODIGOS[$INDICE]}"
SCRIPT="${SCRIPTS[$INDICE]}"

echo "=================================================="
echo "AGROVISION AI - EXPERIMENTO COMPLEMENTAR"
echo "=================================================="
echo "Experimento: $CODIGO"
echo "Job: $SLURM_JOB_ID"
echo "No: $(hostname)"
echo "Epocas: 20"
echo "Semente: 42"
echo "Inicio: $(date)"
echo "Python: $AGROVISION_PYTHON"
echo "Script: $SCRIPT"
echo "=================================================="

nvidia-smi || echo "AVISO: falha na consulta NVIDIA-SMI"

"$AGROVISION_PYTHON" -u "$SCRIPT" --seed 42

echo "=================================================="
echo "TREINAMENTO FINALIZADO"
echo "Experimento: $CODIGO"
echo "Fim: $(date)"
echo "=================================================="
