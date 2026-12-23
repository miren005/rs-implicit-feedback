#!/usr/bin/env bash
# Build the project's Linux environment inside WSL2 (Ubuntu 24.04) and check that TensorFlow sees the GPU.
#
# Run once, from the Ubuntu terminal:
#   bash /mnt/c/Users/miren/OneDrive/Desktop/Miren/Masters/temp/Repo/rs-implicit-feedback/scripts/setup_wsl.sh
#
# Safe to run again: each step skips what is already done.
# Settings (environment variables, all optional):
#   VENV        where the venv lives      (default ~/.venvs/rsif, on the Linux disk: much faster than /mnt/c)
#   TF_VERSION  TensorFlow version to pin (default: the newest pip offers; the version installed is written to the lock file)
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="${VENV:-$HOME/.venvs/rsif}"
TF_VERSION="${TF_VERSION:-}"
LOCK="$REPO/requirements-wsl.lock.txt"

step() { printf '\n== %s\n' "$*"; }

step "1/7 Checking this is WSL2"
if ! grep -qi microsoft /proc/version; then
  echo "This does not look like WSL. Run it from the Ubuntu terminal."; exit 1
fi
echo "ok: $(uname -r)"

step "2/7 Checking the GPU is visible (Windows NVIDIA driver, shared into WSL)"
if command -v nvidia-smi >/dev/null || [ -x /usr/lib/wsl/lib/nvidia-smi ]; then
  "$(command -v nvidia-smi || echo /usr/lib/wsl/lib/nvidia-smi)" --query-gpu=name,driver_version,memory.total --format=csv
else
  echo "nvidia-smi not found. Update the NVIDIA driver on Windows (not inside Ubuntu), then retry."; exit 1
fi

step "3/7 Installing Python tools (asks for your Ubuntu password)"
sudo apt-get update -qq
sudo apt-get install -y -qq python3 python3-venv python3-pip
python3 --version

step "4/7 Creating the venv at $VENV"
if [ ! -x "$VENV/bin/python" ]; then
  mkdir -p "$(dirname "$VENV")"
  python3 -m venv "$VENV"
fi
# shellcheck disable=SC1091
source "$VENV/bin/activate"
python -m pip install -q --upgrade pip

step "5/7 Installing project packages (requirements.txt) and TensorFlow with CUDA"
python -m pip install -q -r "$REPO/requirements.txt"
python -m pip install -q "tensorflow[and-cuda]${TF_VERSION:+==$TF_VERSION}"
if ! python -m pip check; then
  echo "pip reports a version conflict (often numpy vs TensorFlow). Nothing is pinned yet;"
  echo "rerun with a TensorFlow version that accepts numpy 1.26, e.g. TF_VERSION=<version> bash $0"
  exit 1
fi
python -m pip freeze > "$LOCK"
echo "exact versions written to $(basename "$LOCK")"

step "6/7 Checking TensorFlow runs on the GPU"
python "$REPO/scripts/check_gpu.py"

step "7/7 Running the project tests"
(cd "$REPO" && python -m pytest -q)

printf '\nDone. To use this environment in a new Ubuntu terminal:\n  source %s/bin/activate\n  cd %s\n' "$VENV" "$REPO"
