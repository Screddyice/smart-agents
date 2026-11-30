import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / 'plugin' / 'bin' / 'smart-agents-mcp'


def test_cursor_plugin_manifest_declares_variables_and_skills():
    manifest = json.loads((ROOT / '.cursor-plugin' / 'plugin.json').read_text())
    assert manifest['name'] == 'smart-agents'
    assert manifest['version'] == '0.2.2'
    assert manifest['skills'] == './plugin/skills/'
    variables = manifest['variables']
    assert variables['type'] == 'object'
    assert 'CORPUS_GATEWAY_TOKEN' in variables['properties']
    assert 'CORPUS_GATEWAY_URL' in variables['properties']
    assert 'CORPUS_GATEWAY_TOKEN' in variables['required']
    assert 'CORPUS_GATEWAY_URL' in variables['required']
    assert (ROOT / 'plugin' / 'skills' / 'operational-lessons' / 'SKILL.md').is_file()


def test_cursor_mcp_json_uses_plugin_root_and_variable_placeholders():
    config = json.loads((ROOT / 'mcp.json').read_text())
    server = config['mcpServers']['corpus']
    assert server['command'] == 'bash'
    assert server['args'] == ['${CURSOR_PLUGIN_ROOT}/plugin/bin/smart-agents-mcp']
    assert server['env']['CORPUS_GATEWAY_TOKEN'] == '${CORPUS_GATEWAY_TOKEN}'
    assert server['env']['CORPUS_GATEWAY_URL'] == '${CORPUS_GATEWAY_URL}'
    assert LAUNCHER.is_file()
    text = LAUNCHER.read_text()
    assert 'run --project' in text and '--frozen --no-dev --quiet' in text
    assert 'pip install' in text
    assert '${HOME}/.local/bin' in text
    assert '${HOME}/.cargo/bin' in text
    assert 'XDG_CACHE_HOME' in text
    assert 'bootstrap.hash' in text
    assert 'python3 -m venv' in text
    assert 'stdout must stay clean' in text.lower()


def test_claude_plugin_manifest_stays_in_place():
    manifest = json.loads((ROOT / '.claude-plugin' / 'plugin.json').read_text())
    assert manifest['name'] == 'smart-agents'
    assert manifest['version'] == '0.2.2'
    assert manifest['mcpServers']['corpus']['args'] == ['${CLAUDE_PLUGIN_ROOT}/plugin/bin/smart-agents-mcp']


def test_launcher_is_valid_bash_and_executable():
    assert LAUNCHER.stat().st_mode & stat.S_IXUSR
    subprocess.run(['bash', '-n', str(LAUNCHER)], check=True)


def _plugin_hash(root: Path) -> str:
    digest = hashlib.sha256()
    for path in (root / 'pyproject.toml', root / 'uv.lock'):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def test_launcher_uses_hash_pinned_cache_without_uv(tmp_path):
    # Copy only the files the launcher hashes, plus the launcher itself, so a
    # checkout .venv or a real uv on PATH cannot short-circuit the cache path.
    tree = tmp_path / 'plugin-tree'
    launch_dir = tree / 'plugin' / 'bin'
    launch_dir.mkdir(parents=True)
    shutil.copy2(LAUNCHER, launch_dir / 'smart-agents-mcp')
    shutil.copy2(ROOT / 'pyproject.toml', tree / 'pyproject.toml')
    shutil.copy2(ROOT / 'uv.lock', tree / 'uv.lock')
    copied = launch_dir / 'smart-agents-mcp'
    copied.chmod(LAUNCHER.stat().st_mode)

    cache = tmp_path / 'cache'
    venv_bin = cache / 'venv' / 'bin'
    venv_bin.mkdir(parents=True)
    stub = venv_bin / 'smart-agents-mcp'
    stub.write_text('#!/usr/bin/env bash\nprintf cached\n\n')
    stub.chmod(0o755)
    (cache / 'bootstrap.hash').write_text(_plugin_hash(tree) + '\n')

    env = os.environ.copy()
    env['PATH'] = f"/usr/bin:/bin:{str(Path(sys.executable).parent)}"
    env['HOME'] = str(tmp_path / 'home')
    env['XDG_CACHE_HOME'] = str(tmp_path / 'xdg')
    env['SMART_AGENTS_CACHE_DIR'] = str(cache)
    env['SMART_AGENTS_SKIP_UV_BOOTSTRAP'] = '1'
    result = subprocess.run(
        ['bash', str(copied)],
        env=env,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == 'cached'
    assert 'token' not in result.stdout.lower()
    assert 'token' not in result.stderr.lower()
