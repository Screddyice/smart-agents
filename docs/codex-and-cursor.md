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
4. Get a gateway token that can only read the corpus ([use a corpus-only token](configuration.md#use-a-corpus-only-token)). Don't reuse a broad gateway token: every session that can reach the corpus tool could then call every other tool the token allows.

Keep the token out of the host's MCP config. Put it in a private env file (mode 600) on its own line, `CORPUS_GATEWAY_TOKEN=<token>`, and point `CORPUS_GATEWAY_ENV_FILE` at that file. The server reads that line and never runs the file as shell code. If the token sits under another variable name in the file, set `CORPUS_GATEWAY_TOKEN_ENV` to that name.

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
  --env CORPUS_GATEWAY_TOKEN_ENV=<token-variable-name> \
  -- bash /path/to/smart-agents/plugin/bin/smart-agents-mcp
```

Leave out `CORPUS_GATEWAY_TOKEN_ENV` when the file's line is named `CORPUS_GATEWAY_TOKEN`. For a direct read endpoint, replace the `--env` flags with `--env CORPUS_URL=<url>` (and the read token, if required).

Install the skill so Codex loads the instructions:

```sh
ln -s /path/to/smart-agents/plugin/skills/operational-lessons ~/.codex/skills/operational-lessons
```

A host without skill support can take the text of `examples/agent-instructions.md` in its `AGENTS.md` instead.

Check: `codex mcp get corpus` shows the launcher path, and a new Codex session lists `corpus_search` under `/mcp`.

## Codex cloud

Codex cloud tasks don't read your workstation's `~/.codex`. Set the server up in the environment instead:

1. In the environment's settings, add a network secret for the gateway's host (HTTPS on port 443) holding the corpus-only token, under the name `CORPUS_GATEWAY_TOKEN`. Programs in the task see only a placeholder, and the proxy swaps in the real value on requests to that host.
2. Set `CORPUS_GATEWAY_URL` as an environment variable.
3. Use [`examples/codex-cloud-install.sh`](../examples/codex-cloud-install.sh) as the install script, or add its steps to the existing one. It installs this repository, links the skill, and registers the `corpus` server in the container's `~/.codex/config.toml`, passing `CORPUS_GATEWAY_URL` and `CORPUS_GATEWAY_TOKEN` through to it.
4. Publish the environment, then start a new task and ask it to call `corpus_search`.

## Cursor

Add the server to `~/.cursor/mcp.json` for every workspace, or to `.cursor/mcp.json` in one project. The Cursor IDE and the `cursor-agent` CLI both read this file. Replace an older `corpus` entry if there is one:

```json
{
  "mcpServers": {
    "corpus": {
      "type": "stdio",
      "command": "bash",
      "args": ["/path/to/smart-agents/plugin/bin/smart-agents-mcp"],
      "env": {
        "CORPUS_GATEWAY_URL": "<gateway-url>",
        "CORPUS_GATEWAY_ENV_FILE": "/absolute/path/to/corpus-gateway.env",
        "CORPUS_GATEWAY_TOKEN_ENV": "<token-variable-name>"
      }
    }
  }
}
```

Add the instructions: paste the text of `examples/agent-instructions.md` into a User Rule in Cursor's settings (Rules, then New), or into a project rule under `.cursor/rules/`. Only `.mdc` files in a rules folder load as rules.

Check: Cursor's MCP settings show `corpus` connected with `corpus_search` listed. From the CLI, `cursor-agent -p --approve-mcps` in a trusted directory can make the call.

## Cursor Cloud

Cursor Cloud agents don't read `~/.cursor/mcp.json`. They use the MCP servers configured on your Cursor account. When the gateway is itself an MCP endpoint, add it as an HTTP server rather than running the launcher in the VM:

1. Add a custom MCP server on your account (Customize, MCPs, or the dashboard's Create, then Custom MCP). Give it a name other than `corpus`, such as `corpus-cloud`, so it doesn't clash with a local stdio entry.
2. Transport HTTP, URL `<gateway-url>`, and one header: `Authorization` with value `Bearer <corpus-only token>`.
3. Turn it on in the MCP list of a new cloud agent.

Cursor stores the header encrypted and doesn't show it again. Calls go through Cursor's backend, so the token never enters the agent's VM. The agent sees the gateway's own tool names, such as `mcp.corpus.corpus_search`. A corpus-only token limits that list to the corpus tools.

If the gateway isn't an MCP endpoint, use a stdio server instead: command `uvx`, arguments `--from git+https://github.com/Screddyice/smart-agents smart-agents-mcp`, and the corpus settings in its `env`. Stdio servers run inside the VM, so the agent can read their environment.

## Verify

A listed tool proves only that the server started. Without a reachable endpoint and token, it still lists `corpus_search` and each call returns an error, which is a dependency failure, not an empty result. The evidence the [coverage matrix](coverage.md) asks for is a `corpus_search` call on that host that returns row IDs.
