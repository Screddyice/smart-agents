# Claude Code plugin

The repository is also a Claude Code plugin marketplace. The `smart-agents` plugin adds:

- the read-only `corpus` MCP server, exposing only `corpus_search`, started by `plugin/bin/smart-agents-mcp`
- the `operational-lessons` skill, which carries the [agent instructions](../examples/agent-instructions.md)

It adds no hooks, schedules, write tools or model downloads. The launcher uses `.venv/bin/smart-agents-mcp` when the checkout has one, otherwise `uv run --frozen --no-dev` against the checked-in lockfile. `bash` and `uv` must be on the host's `PATH`.

## Install

Install it at the account level, like any other plugin, so every session gets it regardless of repository:

1. In claude.ai, add `Screddyice/smart-agents` as a plugin marketplace on your account (or organization) and install `smart-agents` from it. Account plugins sync into every Claude Code session, cloud and local, signed in to that account.
2. On a workstation without account sync, install it at user scope instead:

```sh
claude plugin marketplace add Screddyice/smart-agents
claude plugin install smart-agents@smart-agents
```

For Codex, which takes the same MCP server and instructions without the plugin package, and for Cursor's own plugin, see [Codex and Cursor](codex-and-cursor.md).

Nothing is committed to consuming repositories. claude.ai must be able to read this repository through your GitHub connection.

## Configure the corpus endpoint

The MCP server reads its configuration from the session environment ([configuration](configuration.md)). A cloud container cannot reach a loopback API on another machine, so set one of:

- `CORPUS_GATEWAY_URL` to the authenticated JSON-RPC gateway, with its bearer token in `CORPUS_GATEWAY_TOKEN` (or the variable named by `CORPUS_GATEWAY_TOKEN_ENV`)
- `CORPUS_URL` to a private, authenticated read endpoint, with `CORPUS_READ_TOKEN` if it requires a bearer token

Use a [corpus-only token](configuration.md#use-a-corpus-only-token), not a broad gateway token. Keep it out of plain environment variables where the host offers a secret store.

In a Claude Code cloud environment:

1. Add a network secret for the gateway's host and path, with header `Authorization` and prefix `Bearer`, holding the corpus-only token.
2. Add two environment variables: `CORPUS_GATEWAY_URL=<gateway-url>` and `CORPUS_GATEWAY_TOKEN=proxy-injected`. The second is a placeholder: the proxy replaces the `Authorization` header on requests to that host, so the session never sees the token.
3. Repeat in each environment that should have the corpus. To change the token later, use the secret's replace action; you must enter the prefix again.
4. Pre-approve the tool. Cloud sessions start with no permission rules, and a plugin cannot ship its own, so the first `corpus_search` call waits for an approval nobody gives: an interactive session stalls on it and a headless run denies it. Add this line to the environment's setup script, pinned to a commit of this repository:

   ```sh
   curl -fsSL https://raw.githubusercontent.com/Screddyice/smart-agents/<commit>/scripts/cloud/allow-corpus-search.sh | bash
   ```

   It adds `mcp__plugin_smart-agents_corpus__corpus_search` to `permissions.allow` in the user `settings.json` Claude Code reads, keeps every other setting, and never fails the setup script.

On a workstation, keep the token in a private env file and set `CORPUS_GATEWAY_URL`, `CORPUS_GATEWAY_ENV_FILE` and `CORPUS_GATEWAY_TOKEN_ENV` where Claude Code's MCP servers inherit them, such as the `env` block of Claude Code's user `settings.json`. If `CLAUDE_CONFIG_DIR` is set, that folder's `settings.json` is the one Claude Code reads. If that `settings.json` is shared (for example a team config repo) or the app starts outside your shell, put the same three settings in the [per-user settings file](configuration.md#per-user-settings-file) instead; the plugin's server reads it when its environment has no endpoint.

Without an endpoint, the server still starts and lists `corpus_search`, and each call returns an error. An error is a dependency failure, not an empty result.

## Verify

`claude plugin validate .` checks the manifests. Plugin installation, tool listing and a successful authenticated call returning row IDs are separate evidence, as with any other host in the [coverage matrix](coverage.md).
