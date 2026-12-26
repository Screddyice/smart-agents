#!/usr/bin/env bash
# Codex cloud install script: corpus_search MCP server and operational-lessons skill.
#
# Configure these in the environment's settings first:
#   CORPUS_GATEWAY_URL    environment variable, the gateway's MCP URL
#   CORPUS_GATEWAY_TOKEN  network secret for the gateway's host, holding a corpus-only token.
#                         The task sees a placeholder; the proxy substitutes the real value.
# No token is written to disk by this script.
set -euo pipefail

dir="${SMART_AGENTS_DIR:-$HOME/smart-agents}"
if [ "${SMART_AGENTS_SKIP_GIT:-0}" != "1" ]; then
  if [ -d "$dir/.git" ]; then
    git -C "$dir" pull --ff-only
  else
    git clone --depth 1 https://github.com/Screddyice/smart-agents "$dir"
  fi
fi

# pip installs uv into ~/.local/bin when it runs as an ordinary user (Cursor and Codex cloud
# boxes do), and that folder is often not on PATH yet.
export PATH="$HOME/.local/bin:$PATH"
command -v uv >/dev/null 2>&1 || python3 -m pip install --quiet uv
(cd "$dir" && uv sync --frozen --no-dev --quiet)

mkdir -p "$HOME/.codex/skills"
ln -sfn "$dir/plugin/skills/operational-lessons" "$HOME/.codex/skills/operational-lessons"

config="$HOME/.codex/config.toml"
touch "$config"
if ! grep -q '^\[mcp_servers\.corpus\]' "$config"; then
  cat >> "$config" <<TOML

[mcp_servers.corpus]
command = "bash"
args = ["$dir/plugin/bin/smart-agents-mcp"]
env_vars = ["CORPUS_GATEWAY_URL", "CORPUS_GATEWAY_TOKEN"]
TOML
fi

echo "corpus MCP server registered; start a new task and call corpus_search to verify"
