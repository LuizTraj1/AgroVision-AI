#!/bin/bash

#SBATCH --job-name=agrovision_av20
#SBATCH --partition=gpu-8-v100
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --array=0-1%2
#SBATCH --output=logs/avaliacao_20ep_%A_%a.log

set -euo pipefail

cd "$SLURM_SUBMIT_DIR"

export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export PYTHONUNBUFFERED=1
export PYTHONPATH="$PWD/src:$PWD${PYTHONPATH:+:$PYTHONPATH}"

EXPERIMENTOS=(
    baseline
    augmentation_finetuning
)

EXPERIMENTO="${EXPERIMENTOS[$SLURM_ARRAY_TASK_ID]}"

SEMENTE=42

MODELO="results/experimentos_20_epocas/$EXPERIMENTO/seed_$SEMENTE"

test -f "$MODELO/melhor_modelo.pth"
test -f "$MODELO/configuracao.json"

for destino in \
    "results/predicoes_avaliacao_20_epocas/$EXPERIMENTO/seed_$SEMENTE" \
    "results/probabilidades_completas_20_epocas/$EXPERIMENTO/seed_$SEMENTE"
do
    if [ -e "$destino" ]; then
        echo "ERRO: Diretorio ja existente: $destino"
        exit 1
    fi
done

echo "=================================================="
echo "AGROVISION AI - AVALIACAO DE 20 EPOCAS"
echo "=================================================="
echo "Job: $SLURM_JOB_ID"
echo "Experimento: $EXPERIMENTO"
echo "Semente: $SEMENTE"
echo "Modelo: $MODELO"
echo "Inicio: $(date)"
echo "=================================================="

nvidia-smi || echo "AVISO: falha na consulta NVIDIA-SMI"

echo "===== AVALIACAO CONVENCIONAL ====="

"$AGROVISION_PYTHON" -u src/avaliar_modelos_20_epocas.py \
    --experimento "$EXPERIMENTO" \
    --seed "$SEMENTE"

echo "===== RECUPERACAO DAS PROBABILIDADES ====="

"$AGROVISION_PYTHON" -u src/avaliar_probabilidades_completas_20_epocas.py \
    --experimento "$EXPERIMENTO" \
    --seed "$SEMENTE"

echo "=================================================="
echo "AVALIACAO COMPLEMENTAR CONCLUIDA"
echo "Fim: $(date)"
echo "=================================================="
