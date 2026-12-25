"""Per-user corpus settings for MCP hosts that cannot pass an env block.

Some hosts start the corpus server without letting the user set its
environment (a Claude Code plugin whose settings file is shared, a desktop
app launched outside a login shell). They can still find the endpoint in a
private file owned by the user:

    ${SMART_AGENTS_CONFIG:-${XDG_CONFIG_HOME:-~/.config}/smart-agents/config.env}

The file holds KEY=VALUE lines. It is parsed, never executed, and only the
non-secret pointer settings below are read from it. The bearer token stays
in the file named by CORPUS_GATEWAY_ENV_FILE (or in the environment), so this
file never needs a credential. Values already set in the environment win.
"""
import os
from pathlib import Path
import shlex

ALLOWED = (
    'CORPUS_GATEWAY_URL',
    'CORPUS_GATEWAY_ENV_FILE',
    'CORPUS_GATEWAY_TOKEN_ENV',
    'CORPUS_GATEWAY_TOOL',
    'CORPUS_URL',
    'CORPUS_TIMEOUT_S',
    'SMART_AGENTS_RESTRICTED_TERMS',
)


def config_path():
    explicit = os.environ.get('SMART_AGENTS_CONFIG')
    if explicit:
        return Path(explicit).expanduser()
    base = os.environ.get('XDG_CONFIG_HOME') or str(Path.home() / '.config')
    return Path(base).expanduser() / 'smart-agents' / 'config.env'


def parse(text):
    values = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        name, sep, raw = line.removeprefix('export ').partition('=')
        name = name.strip()
        if not sep or name not in ALLOWED:
            continue
        try:
            parts = shlex.split(raw, comments=True)
        except ValueError:
            continue
        if len(parts) == 1 and parts[0]:
            values[name] = parts[0]
    return values


def load():
    """Fill unset corpus settings from the user config file. Returns the keys applied."""
    if os.environ.get('CORPUS_GATEWAY_URL') or os.environ.get('CORPUS_URL'):
        return []
    path = config_path()
    try:
        text = path.read_text()
    except OSError:
        return []
    applied = []
    for name, value in parse(text).items():
        if name.endswith('_FILE'):
            value = str(Path(value).expanduser())
        if not os.environ.get(name):
            os.environ[name] = value
            applied.append(name)
    return applied
