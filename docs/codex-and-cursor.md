# Codex and Cursor

Codex does not install a plugin package from this repository. Cursor can. Both still use the same two pieces the Claude Code plugin carries:

- the read-only `corpus` MCP server, started by `plugin/bin/smart-agents-mcp`, which exposes only `corpus_search`
- the [agent instructions](../examples/agent-instructions.md), which the `operational-lessons` skill also carries

For Claude Code, use the [plugin](claude-plugin.md). For Cursor, including Cursor Cloud, use the Cursor plugin below. For Codex, follow the MCP and skill steps in this document.

## Before you start

1. Clone or update a checkout of this repository. Use its absolute path below (`/path/to/smart-agents`). The Cursor plugin path does not need a local checkout: Cursor installs it from this repository.
2. Put `bash` on the host's `PATH`. The launcher uses the checkout's `.venv` when it has one, otherwise `uv run --frozen --no-dev` against the checked-in lockfile. If `uv` is missing, it tries `python3 -m pip install --user uv` or the official `uv` installer, and if those are not available it creates a hash-pinned venv under `XDG_CACHE_HOME` or `~/.cache/smart-agents` and `pip install`s the plugin from disk. Bootstrap logs go to stderr so MCP stdout stays clean JSON-RPC. That path is what Cursor Cloud VMs need when they only have Python.
3. Choose the corpus endpoint the host should read ([configuration](configuration.md)):
   - an authenticated JSON-RPC gateway: `CORPUS_GATEWAY_URL`, plus its bearer token, or
   - a private read endpoint: `CORPUS_URL`, plus `CORPUS_READ_TOKEN` if it needs one.
4. Get a gateway token that can only read the corpus ([use a corpus-only token](configuration.md#use-a-corpus-only-token)). Don't reuse a broad gateway token: every session that can reach the corpus tool could then call every other tool the token allows.

Keep the token out of the host's MCP config and out of this repository. On a workstation, put it in a private env file (mode 600) on its own line, `CORPUS_GATEWAY_TOKEN=<token>`, and point `CORPUS_GATEWAY_ENV_FILE` at that file. The server reads that line and never runs the file as shell code. If the token sits under another variable name in the file, set `CORPUS_GATEWAY_TOKEN_ENV` to that name. In Cursor, store the token in Plugins → Configure instead.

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

Install the `smart-agents` Cursor plugin at account scope (Private, for yourself), not per repository:

1. In Cursor, open Customize or the marketplace and add `smart-agents` from this repository (`Screddyice/smart-agents`).
2. Open Plugins → Configure for `smart-agents` and set `CORPUS_GATEWAY_TOKEN` and `CORPUS_GATEWAY_URL`. Cursor stores those plugin variables encrypted; they are not committed to the plugin or to a repo.
3. Keep the plugin enabled for your account so Cursor IDE and Cursor Cloud agents both load it.

The plugin ships `.cursor-plugin/plugin.json` (including the variables schema), an `mcp.json` that starts `${CURSOR_PLUGIN_ROOT}/plugin/bin/smart-agents-mcp`, and the `operational-lessons` skill. Hosted Cloud Agents install account and team plugins when they start.

User rules can still hold the text of `examples/agent-instructions.md` if you want that guidance even when the plugin is not loaded.

A local stdio fallback, if you are not using the plugin, remains `~/.cursor/mcp.json` (or `.cursor/mcp.json` in one project):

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

Check: Cursor's MCP or plugin settings show the plugin `corpus` server connected with `corpus_search` listed. From the CLI, `cursor-agent -p --approve-mcps` in a trusted directory can make the call.

## Cursor Cloud

Cursor Cloud agents don't read `~/.cursor/mcp.json`. They install account-scope plugins when a new agent starts.

1. Install `smart-agents` for yourself (Private / Add for Myself) as described above, and set `CORPUS_GATEWAY_TOKEN` and `CORPUS_GATEWAY_URL` in Plugins → Configure. Do not add a per-repo setup script or a per-repo MCP entry.
2. Start a new Cloud Agent and confirm the plugin `Corpus` MCP reaches a ready state.
3. Call `corpus_search` through that plugin tool and check that it returns lesson row IDs.

If a leftover account-level HTTP MCP server such as `corpus-cloud` is also present, disable or remove it only after the plugin path has returned row IDs, so a cloud agent never sees two corpus tools.

If the plugin cannot be installed or configured, the older HTTP fallback still works: add a custom HTTP MCP server on the account (not named `corpus`) with URL `<gateway-url>` and an `Authorization` header `Bearer <corpus-only token>`. Cursor stores that header encrypted and does not show it again. Calls go through Cursor's backend, so the token never enters the agent's VM.

## Verify

A connected Smart Agents app uses its own OAuth client. The local `corpus` server and its Cloud installation use the configured read endpoint or gateway credential. Check each connection independently. For a host with multiple Smart Agents apps, select the verified connection for the intended corpus. Never copy a token between the app and the Cloud install.

To test the installed Python adapter, run `smart-agents check-search` in its configured environment. This sends one fixed, non-sensitive task with a limit of one. It prints the route, status and a result flag. Exit code zero means a lesson with a row ID came back. An `empty` status means the search returned no matches. An `http_401` means the endpoint rejected authentication. Check that environment's published configuration and host binding before investigating the tool name. The command does not retry, fail over to another route or print the response.

For an app, use its own `corpus_search` with a non-sensitive task and a limit of one. Check for a row ID without quoting the result. No app check requires changing the Cloud installation. To verify ingestion, compare an approved observation with its publication receipt separately.

A listed tool proves only that the server started. Without a reachable endpoint and token, it still lists `corpus_search` and each call returns an error, which is a dependency failure, not an empty result. The evidence the [coverage matrix](coverage.md) asks for is a `corpus_search` call on that host that returns row IDs.
