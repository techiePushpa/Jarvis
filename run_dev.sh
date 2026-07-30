#!/usr/bin/env bash
# Local dev startup: runs backend + frontend without Docker.
# Requires: ollama serve (in another terminal), and the model pulled:
#   ollama pull llama3.1
set -e

if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created .env from .env.example — edit it if needed."
fi

pip install -r requirements.txt --quiet

uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!

streamlit run frontend/streamlit_app.py &
FRONTEND_PID=$!

trap "kill $BACKEND_PID $FRONTEND_PID" EXIT
wait
