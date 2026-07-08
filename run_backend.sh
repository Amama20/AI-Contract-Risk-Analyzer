#!/usr/bin/env bash
# Convenience script to run the FastAPI backend locally (without Docker).
set -e
cd "$(dirname "$0")/backend"

if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi
source .venv/bin/activate

pip install -r requirements.txt
python -m spacy download en_core_web_sm || true

if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "Created backend/.env from .env.example — edit it to add optional LLM API keys."
fi

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
