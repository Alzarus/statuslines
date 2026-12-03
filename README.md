# agent-statuslines

Statuslines portáteis para **Claude Code** e **Antigravity CLI (`agy`)**, exibindo em uma linha:
modelo, barra de uso de contexto, janelas de limite (5h e 7d com contagem regressiva), custo da sessão, linhas alteradas e aviso de cache frio.

```text
Model  [██░░░░░░░░] 16% · 5h 8% (1h45m) 7d 2% (6d17h) · $4.28 +326/-17
```

## Pré-requisitos

- **Claude Code:** `bash` e `jq`
  - macOS: `brew install jq`
  - Ubuntu/Debian: `sudo apt install jq`
  - Windows: Git Bash + `winget install jqlang.jq`
- **Antigravity CLI (`agy`):** `python3` (usa apenas biblioteca padrão)

## Instalação rápida

### macOS e Linux

```bash
git clone https://github.com/Alzarus/agent-statuslines.git
cd agent-statuslines
bash install.sh
```

Opções do `install.sh`:
- `--claude`: instala apenas a statusline do Claude Code
- `--agy`: instala apenas a statusline do Antigravity CLI
- `--all`: instala ambas (padrão quando nenhuma flag é passada)

### Windows (PowerShell)

```powershell
git clone https://github.com/Alzarus/agent-statuslines.git
cd agent-statuslines
.\install.ps1
```

Opções do `install.ps1`: `-Claude`, `-Agy` ou `-All` (padrão).

## O que o instalador faz

1. Faz backup do `settings.json` existente com sufixo `.bak-AAAAMMDD` (sem sobrescrever suas permissões ou preferências).
2. Copia `claude/statusline-command.sh` para `~/.claude/statusline-command.sh` e adiciona `"statusLine"` em `~/.claude/settings.json`.
3. Copia `agy/statusline.py` para `~/.gemini/antigravity-cli/statusline.py` e adiciona `"statusLine"` em `~/.gemini/antigravity-cli/settings.json`.

## Testes

```bash
bash tests/test-statuslines.sh
```
