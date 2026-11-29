# Claude Code plugin

The repository is also a Claude Code plugin marketplace. The `smart-agents` plugin adds:

- the read-only `corpus` MCP server, exposing only `corpus_search`, started by `plugin/bin/smart-agents-mcp`
- the `operational-lessons` skill, which carries the [agent instructions](../examples/agent-instructions.md)

It adds no hooks, schedules, write tools or model downloads. The launcher uses `.venv/bin/smart-agents-mcp` when the checkout has one, otherwise `uv run --frozen --no-dev` against the checked-in lockfile. `uv` must be on the host's `PATH`.

## Install

On a workstation:

```sh
claude plugin marketplace add Screddyice/smart-agents
claude plugin install smart-agents@smart-agents
```

For cloud sessions, commit this to the `.claude/settings.json` of each repository whose sessions should have the tool (this repository already has it):

```json
{
  "extraKnownMarketplaces": {
    "smart-agents": {"source": {"source": "github", "repo": "Screddyice/smart-agents"}}
  },
  "enabledPlugins": {"smart-agents@smart-agents": true}
}
```

The session must be able to read this repository through GitHub.

## Configure the corpus endpoint

The MCP server reads its configuration from the session environment ([configuration](configuration.md)). A cloud container cannot reach a loopback API on another machine, so set one of:

- `CORPUS_GATEWAY_URL` to the authenticated JSON-RPC gateway, with its bearer token in `CORPUS_GATEWAY_TOKEN` (or the variable named by `CORPUS_GATEWAY_TOKEN_ENV`)
- `CORPUS_URL` to a private, authenticated read endpoint, with `CORPUS_READ_TOKEN` if it requires a bearer token

Keep tokens out of plain environment variables where the host offers a secret store. In a Claude Code cloud environment, save the token as a network secret for the endpoint's host and set the token variable to a placeholder; the proxy replaces it.

Without an endpoint, the server still starts and lists `corpus_search`, and each call returns an error. An error is a dependency failure, not an empty result.

## Verify

`claude plugin validate .` checks the manifests. Plugin installation, tool listing and a successful authenticated call returning row IDs are separate evidence, as with any other host in the [coverage matrix](coverage.md).
