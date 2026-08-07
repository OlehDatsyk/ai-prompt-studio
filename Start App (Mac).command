#!/usr/bin/env bash
# =========================================================
# AI Prompt Studio - macOS / Linux Startup Script
# Creates a virtual environment (if missing), installs
# dependencies, verifies environment variables, and
# launches the application.
# =========================================================
set -e
cd "$(dirname "$0")"

echo ""
echo "=== AI Prompt Studio (Was made by Oleh Datsyk) ==="
echo ""

# --- Check Python is installed ---
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] python3 was not found on your PATH."
    echo "Please install Python 3.11+ from https://python.org and try again."
    exit 1
fi

# --- Create virtual environment if it doesn't exist ---
if [ ! -d "venv" ]; then
    echo "[1/4] Creating virtual environment..."
    python3 -m venv venv
else
    echo "[1/4] Virtual environment already exists, skipping creation."
fi

# --- Activate virtual environment ---
source venv/bin/activate

# --- Install dependencies ---
echo "[2/4] Installing dependencies..."
python3 -m pip install --upgrade pip > /dev/null
pip install -r requirements.txt

# --- Verify .env file exists ---
echo "[3/4] Checking environment variables..."
if [ ! -f ".env" ]; then
    echo "No .env file found - creating one from .env.example."
    cp .env.example .env
    echo ""
    echo "[ACTION NEEDED] Open the new .env file and add your API keys,"
    echo "then re-run this script."
    exit 0
fi

# --- Launch the application ---
echo "[4/4] Starting AI Prompt Studio at http://localhost:3005 ..."
echo "Press CTRL+C to stop the server."
echo ""
uvicorn app:app --host 0.0.0.0 --port 3005 --reload
