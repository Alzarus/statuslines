#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "1. Verificando sintaxe..."
bash -n "$ROOT_DIR/claude/statusline-command.sh"
bash -n "$ROOT_DIR/install.sh"
python3 -m py_compile "$ROOT_DIR/agy/statusline.py"

FUTURE_EPOCH=$(( $(date +%s) + 3700 ))
CLAUDE_JSON=$(cat <<EOF
{
  "model": { "display_name": "TestModel" },
  "context_window": { "used_percentage": 42.3 },
  "rate_limits": {
    "five_hour": { "used_percentage": 15, "resets_at": $FUTURE_EPOCH },
    "seven_day": { "used_percentage": 5, "resets_at": $FUTURE_EPOCH }
  },
  "cost": { "total_cost_usd": 1.25, "total_lines_added": 12, "total_lines_removed": 3 }
}
EOF
)

echo "2. Testando claude/statusline-command.sh..."
if command -v jq >/dev/null 2>&1; then
  CLAUDE_OUT="$(printf '%s' "$CLAUDE_JSON" | bash "$ROOT_DIR/claude/statusline-command.sh")"
  case "$CLAUDE_OUT" in
    *"TestModel"*42%*"5h 15%"*"\$1.25"*)
      echo "   OK: $CLAUDE_OUT"
      ;;
    *)
      echo "   ERRO: saida inesperada: $CLAUDE_OUT" >&2
      exit 1
      ;;
  esac
else
  echo "   PULADO: jq nao instalado neste ambiente"
fi

echo "3. Testando agy/statusline.py..."
TMP_HOME="$(mktemp -d)"
trap 'rm -rf "$TMP_HOME"' EXIT
mkdir -p "$TMP_HOME/.gemini/antigravity-cli"

AGY_JSON=$(cat <<EOF
{
  "model": { "display_name": "TestModel" },
  "context_window": { "used_percentage": 42.3 },
  "quota": {
    "5h": { "used_percentage": 15, "reset_in_seconds": 3700 },
    "7d": { "used_percentage": 5, "reset_in_seconds": 86400 }
  },
  "cost": { "total_usd": 1.25 }
}
EOF
)

AGY_OUT="$(printf '%s' "$AGY_JSON" | HOME="$TMP_HOME" python3 "$ROOT_DIR/agy/statusline.py")"
case "$AGY_OUT" in
  *"TestModel"*42%*"5h 15%"*"\$1.25"*)
    echo "   OK: $AGY_OUT"
    ;;
  *)
    echo "   ERRO: saida inesperada: $AGY_OUT" >&2
    exit 1
    ;;
esac

echo "Todos os testes passaram."
