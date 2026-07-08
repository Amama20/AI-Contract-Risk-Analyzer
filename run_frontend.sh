#!/usr/bin/env bash
# Convenience script to run the Streamlit frontend locally (without Docker).
set -e
cd "$(dirname "$0")/frontend"

if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi
source .venv/bin/activate

pip install -r requirements.txt

export API_BASE_URL="${API_BASE_URL:-http://localhost:8000}"
streamlit run app.py
