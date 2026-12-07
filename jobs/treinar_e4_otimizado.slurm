#!/bin/bash
#SBATCH --job-name=agrovision_e4_opt
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=06:00:00
#SBATCH --output=logs/e4_otimizado_%j.out
#SBATCH --error=logs/e4_otimizado_%j.err

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?Submeta a partir da raiz do projeto}"
AGROVISION_PYTHON="${AGROVISION_PYTHON:-python}"
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export PYTHONUNBUFFERED=1

exec "$AGROVISION_PYTHON" -m src.treinar_e4_otimizado "$@"
