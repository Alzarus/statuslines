#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TODAY="$(date +%Y%m%d)"

INSTALL_CLAUDE=false
INSTALL_AGY=false

if [ $# -eq 0 ]; then
  INSTALL_CLAUDE=true
  INSTALL_AGY=true
else
  for arg in "$@"; do
    case "$arg" in
      --claude) INSTALL_CLAUDE=true ;;
      --agy)    INSTALL_AGY=true ;;
      --all)    INSTALL_CLAUDE=true; INSTALL_AGY=true ;;
      -h|--help)
        echo "Uso: bash install.sh [--claude] [--agy] [--all]"
        exit 0
        ;;
      *)
        echo "Opcao desconhecida: $arg" >&2
        exit 1
        ;;
    esac
  done
fi

merge_statusline_json() {
  local settings_file="$1"
  local statusline_json="$2"

  if [ -f "$settings_file" ]; then
    cp "$settings_file" "${settings_file}.bak-${TODAY}"
  else
    printf '{}\n' > "$settings_file"
  fi

  if command -v python3 >/dev/null 2>&1; then
    python3 - "$settings_file" "$statusline_json" <<'PY'
import json
import sys

path, raw = sys.argv[1], sys.argv[2]
with open(path, "r", encoding="utf-8") as f:
    data = json.load(f)
data["statusLine"] = json.loads(raw)
with open(path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)
    f.write("\n")
PY
  elif command -v jq >/dev/null 2>&1; then
    local tmp
    tmp="$(mktemp)"
    jq --argjson sl "$statusline_json" '.statusLine = $sl' "$settings_file" > "$tmp"
    mv "$tmp" "$settings_file"
  else
    echo "Erro: precisa de python3 ou jq para atualizar $settings_file" >&2
    exit 1
  fi
}

if [ "$INSTALL_CLAUDE" = true ]; then
  if ! command -v jq >/dev/null 2>&1; then
    echo "Aviso: 'jq' nao encontrado. Instale com 'brew install jq' (macOS) ou 'sudo apt install jq' (Linux)." >&2
  fi
  mkdir -p "$HOME/.claude"
  cp "$SCRIPT_DIR/claude/statusline-command.sh" "$HOME/.claude/statusline-command.sh"
  chmod +x "$HOME/.claude/statusline-command.sh"
  merge_statusline_json "$HOME/.claude/settings.json" '{"type":"command","command":"bash ~/.claude/statusline-command.sh"}'
  echo "OK: statusline do Claude Code instalada em $HOME/.claude/statusline-command.sh"
fi

if [ "$INSTALL_AGY" = true ]; then
  if ! command -v python3 >/dev/null 2>&1; then
    echo "Aviso: 'python3' nao encontrado. A statusline do Antigravity CLI requer Python 3." >&2
  fi
  mkdir -p "$HOME/.gemini/antigravity-cli"
  cp "$SCRIPT_DIR/agy/statusline.py" "$HOME/.gemini/antigravity-cli/statusline.py"
  chmod +x "$HOME/.gemini/antigravity-cli/statusline.py"
  merge_statusline_json "$HOME/.gemini/antigravity-cli/settings.json" '{"type":"command","command":"python3 ~/.gemini/antigravity-cli/statusline.py","enabled":true}'
  echo "OK: statusline do Antigravity CLI instalada em $HOME/.gemini/antigravity-cli/statusline.py"
fi
