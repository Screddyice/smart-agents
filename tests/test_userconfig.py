import os

from smart_agents import userconfig


def _clear(monkeypatch):
    for name in userconfig.ALLOWED + ('SMART_AGENTS_CONFIG', 'XDG_CONFIG_HOME'):
        monkeypatch.delenv(name, raising=False)


def test_loads_only_allowed_pointer_keys(tmp_path, monkeypatch):
    _clear(monkeypatch)
    config = tmp_path / 'config.env'
    config.write_text(
        '# comment\n'
        'CORPUS_GATEWAY_URL=https://gateway.example.test/api/mcp\n'
        'export CORPUS_GATEWAY_TOKEN_ENV=SYNTHETIC_TOKEN_NAME\n'
        'CORPUS_GATEWAY_ENV_FILE="~/private/gateway.env"\n'
        'CORPUS_GATEWAY_TOKEN=must-not-load\n'
        'PATH=/must/not/load\n'
        'BROKEN LINE\n'
    )
    monkeypatch.setenv('SMART_AGENTS_CONFIG', str(config))
    applied = userconfig.load()
    assert set(applied) == {'CORPUS_GATEWAY_URL', 'CORPUS_GATEWAY_TOKEN_ENV', 'CORPUS_GATEWAY_ENV_FILE'}
    assert os.environ['CORPUS_GATEWAY_URL'] == 'https://gateway.example.test/api/mcp'
    assert os.environ['CORPUS_GATEWAY_ENV_FILE'] == os.path.expanduser('~/private/gateway.env')
    assert 'CORPUS_GATEWAY_TOKEN' not in os.environ
    assert os.environ['PATH'] != '/must/not/load'


def test_environment_wins_over_file(tmp_path, monkeypatch):
    _clear(monkeypatch)
    config = tmp_path / 'config.env'
    config.write_text('CORPUS_GATEWAY_URL=https://file.example.test\nCORPUS_TIMEOUT_S=9\n')
    monkeypatch.setenv('SMART_AGENTS_CONFIG', str(config))
    monkeypatch.setenv('CORPUS_URL', 'http://127.0.0.1:8210')
    assert userconfig.load() == []
    assert 'CORPUS_GATEWAY_URL' not in os.environ


def test_default_path_uses_xdg_config_home(tmp_path, monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path))
    assert userconfig.config_path() == tmp_path / 'smart-agents' / 'config.env'
    assert userconfig.load() == []
    (tmp_path / 'smart-agents').mkdir()
    (tmp_path / 'smart-agents' / 'config.env').write_text('CORPUS_URL=http://corpus.example.test\n')
    assert userconfig.load() == ['CORPUS_URL']
