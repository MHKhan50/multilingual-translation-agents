#!/bin/bash
# Double-click this file on a Mac (or run: bash start.command). The first time it sets things up, which takes a
# minute or two; after that it opens straight away. Keep the window open while you use the page.
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is needed: install it from https://www.python.org/downloads/ and double-click this file again."
  read -r -p "Press Enter to close." _; exit 1
fi
[ -d .venv ] || { echo "First start: setting up..."; python3 -m venv .venv || exit 1; }
. .venv/bin/activate
if ! command -v ollama >/dev/null 2>&1; then
  echo "This tool uses a local AI model through Ollama (free): install it from https://ollama.com, then run"
  echo "  ollama pull qwen2.5:7b && ollama pull llama3.1:8b"
  echo "The page still opens, but answers that need the model will say the model is not available."
fi
pip install -q --disable-pip-version-check -r requirements.txt || { read -r -p "Setup failed. Press Enter to close." _; exit 1; }
streamlit run app.py
