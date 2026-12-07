#!/bin/bash

#SBATCH --job-name=augfinetuning38
#SBATCH --partition=gpu-8-v100
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=06:00:00
#SBATCH --output=logs/augfinetuning38_%j.out
#SBATCH --error=logs/augfinetuning38_%j.err

set -e

cd "$HOME/PROJETO_DIAGNOSTICO_PLANTAS"

source /opt/npad/shared/conda/gpu/bin/activate /opt/npad/shared/conda/gpu

export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1

echo "============================================"
echo "EXPERIMENTO 4 - AUGMENTATION + FINE-TUNING"
echo "============================================"
echo "Job ID: $SLURM_JOB_ID"
echo "No computacional: $(hostname)"
echo "Inicio: $(date)"
echo "Python: $(which python)"

nvidia-smi || echo "AVISO: nvidia-smi retornou um erro."

python -u src/treinar_augmentation_finetuning_38_classes.py --seed "${1:-42}"

echo "============================================"
echo "TREINAMENTO FINALIZADO"
echo "Fim: $(date)"
echo "============================================"