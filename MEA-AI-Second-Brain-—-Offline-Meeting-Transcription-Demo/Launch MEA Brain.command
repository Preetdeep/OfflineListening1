#!/bin/bash
# Double-click this file to launch MEA AI Second Brain
# If macOS blocks it: right-click → Open → Open anyway (one-time only)

DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

# Load shell environment (picks up HF_TOKEN, homebrew, etc.)
[ -f ~/.zshrc ] && source ~/.zshrc 2>/dev/null
[ -f ~/.bashrc ] && source ~/.bashrc 2>/dev/null

# Check Ollama is running
if ! curl -s http://localhost:11434 > /dev/null 2>&1; then
    echo "Starting Ollama..."
    open -a Ollama
    sleep 3
fi

# Activate venv and launch UI
source .venv/bin/activate
echo ""
echo "  MEA AI Second Brain"
echo "  Opening at http://localhost:7860"
echo "  Press Ctrl+C to stop."
echo ""
python3 mea_ui.py
