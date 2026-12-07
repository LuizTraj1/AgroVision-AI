#!/bin/bash
#SBATCH --job-name=e4_final_av
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=02:00:00
#SBATCH --array=0-1%2
#SBATCH --output=logs/avaliacao_e4_final_%A_%a.log

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?Submeta a partir da raiz do projeto}"
AGROVISION_PYTHON="${AGROVISION_PYTHON:-python}"
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
MODELOS=(e4_final_controle50 e4_final_plateau50)
exec "$AGROVISION_PYTHON" -u -m src.avaliacao_final_e4 avaliar --run-id "${MODELOS[$SLURM_ARRAY_TASK_ID]}"
