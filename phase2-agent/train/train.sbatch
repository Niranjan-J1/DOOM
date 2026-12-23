#!/bin/bash
# Bucket 2.9: PPO training job. Usage (from phase2-agent/train):
#   sbatch train.sbatch <run-name> [extra ppo.py args, e.g. --total-tics 2000000]
# Same <run-name> again = resume from its checkpoint (D-002).
#SBATCH --job-name=doom-ppo
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=10
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --signal=B:USR1@180
#SBATCH --output=/mnt/wato-drive2/niran12/nspire-doom/runs/slurm-%j.out

set -euo pipefail
RUN_NAME=${1:?usage: sbatch train.sbatch <run-name> [ppo args]}
shift
source ~/nspire-doom/.venv/bin/activate
cd ~/nspire-doom/repo/phase2-agent/train
echo "job $SLURM_JOB_ID on $(hostname) | run $RUN_NAME | $(date)"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true
exec python -u ppo.py --run-dir /mnt/wato-drive2/niran12/nspire-doom/runs/"$RUN_NAME" "$@"
