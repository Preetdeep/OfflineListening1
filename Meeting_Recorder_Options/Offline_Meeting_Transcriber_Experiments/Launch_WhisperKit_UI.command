#!/bin/zsh
cd "$(dirname "$0")"

PYTHON="./.ui-venv/bin/python3"

echo "----------------------------------------------------"
echo "WhisperKit AI Meeting Brain"
echo "----------------------------------------------------"

"$PYTHON" whisperkit_ui.py

if [ $? -ne 0 ]; then
    echo ""
    echo "Launch failed. Check the error above."
    echo ""
    read -k 1 -s "?Press any key to close..."
fi
