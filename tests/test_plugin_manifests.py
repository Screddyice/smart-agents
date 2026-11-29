import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_cursor_plugin_manifest_declares_variables_and_skills():
    manifest = json.loads((ROOT / '.cursor-plugin' / 'plugin.json').read_text())
    assert manifest['name'] == 'smart-agents'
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
    launcher = ROOT / 'plugin' / 'bin' / 'smart-agents-mcp'
    assert launcher.is_file()
    text = launcher.read_text()
    assert 'uv run --project' in text
    assert 'pip install' in text


def test_claude_plugin_manifest_stays_in_place():
    manifest = json.loads((ROOT / '.claude-plugin' / 'plugin.json').read_text())
    assert manifest['name'] == 'smart-agents'
    assert manifest['mcpServers']['corpus']['args'] == ['${CLAUDE_PLUGIN_ROOT}/plugin/bin/smart-agents-mcp']
