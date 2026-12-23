#!/usr/bin/env bash
# Pre-approve the plugin's read-only corpus_search tool in a Claude Code cloud session.
#
# Cloud sessions start with no permission rules, so the first corpus_search call waits
# for an approval nobody gives (an interactive session stalls; a headless run denies it).
# A plugin cannot ship permission rules itself, so an environment setup script runs this:
#
#   curl -fsSL https://raw.githubusercontent.com/Screddyice/smart-agents/<commit>/scripts/cloud/allow-corpus-search.sh | bash
#
# It adds one allow rule for this plugin's tool to the user settings Claude Code reads
# (CLAUDE_CONFIG_DIR/settings.json, else ~/.claude/settings.json), keeps every other
# setting, is idempotent, and never fails the setup script.
set -u
rule="mcp__plugin_smart-agents_corpus__corpus_search"
dir="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
file="$dir/settings.json"
mkdir -p "$dir" 2>/dev/null || { echo "smart-agents: cannot create $dir" >&2; exit 0; }
python3 - "$file" "$rule" <<'PY' || echo "smart-agents: could not update $file" >&2
import json, os, sys
path, rule = sys.argv[1], sys.argv[2]
settings = {}
if os.path.exists(path) and os.path.getsize(path) > 0:
    with open(path) as fh:
        settings = json.load(fh)
if not isinstance(settings, dict):
    raise SystemExit("settings.json is not an object; left unchanged")
perms = settings.setdefault("permissions", {})
allow = perms.setdefault("allow", [])
if rule in allow:
    print(f"smart-agents: {rule} already allowed", file=sys.stderr)
    raise SystemExit(0)
allow.append(rule)
tmp = f"{path}.smart-agents-{os.getpid()}"
with open(tmp, "w") as fh:
    json.dump(settings, fh, indent=2)
    fh.write("\n")
os.replace(tmp, path)
print(f"smart-agents: allowed {rule} in {path}", file=sys.stderr)
PY
exit 0
