# Codex and Cursor

Codex and Cursor do not install the Claude Code plugin package. They get the same two pieces it carries:

- the read-only `corpus` MCP server, started by `plugin/bin/smart-agents-mcp`, which exposes only `corpus_search`
- the [agent instructions](../examples/agent-instructions.md), which the `operational-lessons` skill also carries

For Claude Code, use the [plugin](claude-plugin.md) instead.

## Before you start

1. Clone or update a checkout of this repository. Use its absolute path below (`/path/to/smart-agents`).
2. Put `bash` and `uv` on the host's `PATH`. The launcher uses the checkout's `.venv` when it has one, otherwise `uv run --frozen --no-dev` against the checked-in lockfile.
3. Choose the corpus endpoint the host should read ([configuration](configuration.md)):
   - an authenticated JSON-RPC gateway: `CORPUS_GATEWAY_URL`, plus its bearer token, or
   - a private read endpoint: `CORPUS_URL`, plus `CORPUS_READ_TOKEN` if it needs one.

Keep the gateway token out of the host's MCP config. Put it in a private env file (mode 600) holding one line, `CORPUS_GATEWAY_TOKEN=<token>`, and point `CORPUS_GATEWAY_ENV_FILE` at that file. The server reads that line and never runs the file as shell code. If the token sits under another variable name in the file, set `CORPUS_GATEWAY_TOKEN_ENV` to that name.

An MCP host may pass only some of its own environment to the servers it starts, so put every corpus setting in the server's own `env` block rather than relying on the shell.

## Codex

Register the server. Remove an older entry named `corpus` first if `codex mcp list` shows one:

```sh
codex mcp remove corpus
```

```sh
codex mcp add corpus \
  --env CORPUS_GATEWAY_URL=<gateway-url> \
  --env CORPUS_GATEWAY_ENV_FILE=/absolute/path/to/corpus-gateway.env \
  -- bash /path/to/smart-agents/plugin/bin/smart-agents-mcp
```

For a direct read endpoint, replace the two `--env` flags with `--env CORPUS_URL=<url>` (and the read token, if required).

Install the skill so Codex loads the instructions:

```sh
ln -s /path/to/smart-agents/plugin/skills/operational-lessons ~/.codex/skills/operational-lessons
```

A host without skill support can take the text of `examples/agent-instructions.md` in its `AGENTS.md` instead.

Check: `codex mcp get corpus` shows the launcher path, and a new Codex session lists `corpus_search` under `/mcp`.

## Cursor

Add the server to `~/.cursor/mcp.json` for every workspace, or to `.cursor/mcp.json` in one project. Replace an older `corpus` entry if there is one:

```json
{
  "mcpServers": {
    "corpus": {
      "type": "stdio",
      "command": "bash",
      "args": ["/path/to/smart-agents/plugin/bin/smart-agents-mcp"],
      "env": {
        "CORPUS_GATEWAY_URL": "<gateway-url>",
        "CORPUS_GATEWAY_ENV_FILE": "/absolute/path/to/corpus-gateway.env"
      }
    }
  }
}
```

Add the instructions: paste the text of `examples/agent-instructions.md` into a User Rule in Cursor's settings, or into a project rule under `.cursor/rules/`.

Check: Cursor's MCP settings show `corpus` connected with `corpus_search` listed.

## Verify

A listed tool proves only that the server started. Without a reachable endpoint and token, it still lists `corpus_search` and each call returns an error, which is a dependency failure, not an empty result. The evidence the [coverage matrix](coverage.md) asks for is a `corpus_search` call on that host that returns row IDs.
