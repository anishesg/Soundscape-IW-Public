#!/bin/bash

# Run Soundscape backend locally on port 8080
# - Kills any existing process on that port
# - Activates local venv if present
# - Starts the backend with verbose logging in the foreground

set -e

PORT=8080
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "============================================================"
echo "[run_local_backend] Starting local backend on port ${PORT}"
echo "Project root: ${PROJECT_ROOT}"
echo "============================================================"

echo "[run_local_backend] Checking for existing process on port ${PORT}..."
if lsof -ti tcp:${PORT} >/dev/null 2>&1; then
  PIDS=$(lsof -ti tcp:${PORT})
  echo "[run_local_backend] Found process(es) on port ${PORT}: ${PIDS}"
  echo "[run_local_backend] Killing..."
  kill -9 ${PIDS} || true
  sleep 1
else
  echo "[run_local_backend] No existing process on port ${PORT}"
fi

cd "${PROJECT_ROOT}"

if [ -d "venv" ]; then
  echo "[run_local_backend] Activating virtualenv at ${PROJECT_ROOT}/venv"
  # shellcheck disable=SC1091
  source "venv/bin/activate"
else
  echo "[run_local_backend] No venv directory found, using system Python"
fi

echo "[run_local_backend] Starting backend (verbose)..."
echo "[run_local_backend] Health:  http://localhost:${PORT}/health"
echo "[run_local_backend] Song:    http://localhost:${PORT}/song"
echo "============================================================"

cd backend
export PORT=${PORT}
python main.py


