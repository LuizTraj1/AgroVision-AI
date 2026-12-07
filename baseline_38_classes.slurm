#!/bin/bash

#SBATCH --job-name=baseline38
#SBATCH --partition=gpu-8-v100
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=06:00:00
#SBATCH --output=logs/baseline38_%j.out
#SBATCH --error=logs/baseline38_%j.err

set -e

# =====================================================
# DIRETORIO DO PROJETO
# =====================================================

cd "$HOME/PROJETO_DIAGNOSTICO_PLANTAS"

# =====================================================
# AMBIENTE CONDA
# =====================================================

source /opt/npad/shared/conda/gpu/bin/activate /opt/npad/shared/conda/gpu

# Limitar threads de processamento
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1

# =====================================================
# INFORMACOES DA EXECUCAO
# =====================================================

echo "============================================"
echo "TREINAMENTO BASELINE - 38 CLASSES"
echo "============================================"

echo "Job ID: $SLURM_JOB_ID"
echo "No computacional: $(hostname)"
echo "Inicio: $(date)"
echo "Python: $(which python)"

nvidia-smi || echo "AVISO: nvidia-smi retornou um erro."


# =====================================================
# EXECUTAR TREINAMENTO
# =====================================================

python -u src/treinar_baseline_38_classes.py --seed "${1:-42}"

# =====================================================
# FINALIZACAO
# =====================================================

echo "============================================"
echo "TREINAMENTO FINALIZADO"
echo "Fim: $(date)"
echo "============================================"