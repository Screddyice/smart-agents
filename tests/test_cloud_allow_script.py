import json
import os
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "cloud" / "allow-corpus-search.sh"
RULE = "mcp__plugin_smart-agents_corpus__corpus_search"


def run(home, **env):
    full = {"PATH": os.environ["PATH"], "HOME": str(home), **env}
    return subprocess.run(["bash", str(SCRIPT)], env=full, capture_output=True, text=True, check=False)


def test_creates_settings_with_rule(tmp_path):
    proc = run(tmp_path)
    assert proc.returncode == 0
    data = json.loads((tmp_path / ".claude" / "settings.json").read_text())
    assert data["permissions"]["allow"] == [RULE]


def test_keeps_other_settings_and_is_idempotent(tmp_path):
    settings = tmp_path / ".claude" / "settings.json"
    settings.parent.mkdir()
    settings.write_text(json.dumps({"hooks": {"Stop": [{"hooks": []}]}, "permissions": {"allow": ["Bash(ls)"], "deny": ["Bash(rm)"]}}))
    run(tmp_path)
    run(tmp_path)
    data = json.loads(settings.read_text())
    assert data["hooks"] == {"Stop": [{"hooks": []}]}
    assert data["permissions"]["allow"] == ["Bash(ls)", RULE]
    assert data["permissions"]["deny"] == ["Bash(rm)"]


def test_honours_claude_config_dir(tmp_path):
    cfg = tmp_path / "cfg"
    run(tmp_path, CLAUDE_CONFIG_DIR=str(cfg))
    assert RULE in json.loads((cfg / "settings.json").read_text())["permissions"]["allow"]
    assert not (tmp_path / ".claude").exists()


def test_never_fails_on_bad_settings(tmp_path):
    settings = tmp_path / ".claude" / "settings.json"
    settings.parent.mkdir()
    settings.write_text("[1, 2]")
    proc = run(tmp_path)
    assert proc.returncode == 0
    assert settings.read_text() == "[1, 2]"
