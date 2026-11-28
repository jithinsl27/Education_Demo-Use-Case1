#!/usr/bin/env bash
# Education Demo Kit - setup for macOS / Linux
#   bash setup/setup.sh          # installs models for your RAM
#   bash setup/setup.sh --all    # also pulls the second model for the prompt battle
set -e
cd "$(dirname "$0")/.."

say() { printf "\n\033[1m%s\033[0m\n" "$1"; }

say "1/4 Checking Python"
PY=$(command -v python3 || command -v python || true)
if [ -z "$PY" ] || ! "$PY" -c 'import sys; sys.exit(sys.version_info < (3,10))'; then
  echo "Python 3.10+ is required: https://www.python.org/downloads/"; exit 1
fi
"$PY" --version

say "2/4 Checking Ollama"
if ! command -v ollama >/dev/null 2>&1; then
  if [ "$(uname)" = "Linux" ]; then
    read -r -p "Ollama not found. Install it now with the official script? [Y/n] " a
    if [ "${a:-Y}" != "n" ]; then curl -fsSL https://ollama.com/install.sh | sh; fi
  else
    echo "Install Ollama from https://ollama.com/download (or: brew install ollama), then re-run this script."; exit 1
  fi
fi
if ! curl -s -o /dev/null http://localhost:11434/api/version; then
  echo "Starting Ollama in the background..."
  (ollama serve >/dev/null 2>&1 &) ; sleep 3
fi
ollama --version

say "3/4 Downloading the offline model(s) for your RAM"
if [ "$(uname)" = "Darwin" ]; then RAM=$(( $(sysctl -n hw.memsize) / 1073741824 ));
else RAM=$(( $(awk '/MemTotal/ {print $2}' /proc/meminfo) / 1048576 )); fi
if [ "$RAM" -ge 15 ]; then MODELS="gemma3:4b llama3.2:3b"; else MODELS="gemma3:1b llama3.2:1b"; fi
echo "RAM: ${RAM} GB -> $MODELS"
FIRST=${MODELS%% *}
ollama pull "$FIRST"
if [ "$1" = "--all" ]; then ollama pull "${MODELS##* }"; else echo "(add --all to also pull ${MODELS##* })"; fi

say "4/4 Config"
if [ ! -f config.env ]; then cp config.example.env config.env; echo "Created config.env (add an ONLINE_API_KEY there for online mode)"; else echo "config.env already exists"; fi

"$PY" setup/check_setup.py || true
