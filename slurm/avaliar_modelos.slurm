#!/bin/bash
#SBATCH --job-name=avaliacao38
#SBATCH --partition=gpu-8-v100
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=logs/avaliacao_%j.out
#SBATCH --error=logs/avaliacao_%j.err

set -e

cd "$HOME/PROJETO_DIAGNOSTICO_PLANTAS"

source /opt/npad/shared/conda/gpu/bin/activate /opt/npad/shared/conda/gpu

export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1

EXPERIMENTO="${1:?Informe o experimento}"
SEMENTE="${2:?Informe a semente}"

echo "Job ID: $SLURM_JOB_ID"
echo "Experimento: $EXPERIMENTO"
echo "Semente: $SEMENTE"
echo "No: $(hostname)"
echo "Inicio: $(date)"

nvidia-smi || echo "AVISO: nvidia-smi retornou um erro."

python -u src/avaliar_modelos.py \
    --experimento "$EXPERIMENTO" \
    --seed "$SEMENTE"

echo "Fim: $(date)"
