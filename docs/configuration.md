# Configuration

| Variable | Purpose |
|---|---|
| `RDS_URL` or `LEARNING_CORPUS_RDS_URL` | Private Postgres connection string; legacy name does not require AWS |
| `CORPUS_URL` | Direct API base URL, loopback by default |
| `CORPUS_ADMIN_TOKEN` | Required bearer token for administrative writes and training export |
| `CORPUS_READ_TOKEN` | Optional bearer header to a read gateway |
| `CORPUS_GATEWAY_URL` | Optional existing JSON-RPC gateway URL for remote MCP routing |
| `CORPUS_GATEWAY_TOKEN_ENV` | Name of the environment variable holding gateway bearer token |
| `CORPUS_GATEWAY_ENV_FILE` | Explicit private env file fallback for that token; never sourced as shell code |
| `CORPUS_GATEWAY_TOOL` | Upstream gateway tool name, default `mcp.corpus.corpus_search` |
| `CORPUS_TIMEOUT_S` | Direct retrieval HTTP timeout, default 30 seconds |
| `SMART_AGENTS_CONFIG` | Per-user corpus settings file for the MCP server, default `${XDG_CONFIG_HOME:-~/.config}/smart-agents/config.env` (see below) |
| `OLLAMA_HOST` | Embedding service address; no generative model is started |
| `LEARNING_CORPUS_EMBED_MODEL` | Compatible embedding model, default `nomic-embed-text` |
| `LEARNING_CLASSIFIER_BACKEND` | Explicit `compatible`/`jev`; disabled by default |
| `SMART_AGENTS_CLASSIFIER_URL`, `SMART_AGENTS_CLASSIFIER_MODEL`, `SMART_AGENTS_CLASSIFIER_KEY` | Explicit tool-less chat-completions provider configuration |
| `SMART_AGENTS_JEV_BIN` | Installed typed JEV stdio adapter, default `~/.local/bin/jev-mcp` |
| `SMART_AGENTS_RESTRICTED_TERMS` | Comma-separated names that `corpus_judge` must never send to JEV. The tool refuses to run until this is set; use `none` if you have no such names. Also read from the per-user settings file |
| `SMART_AGENTS_CMEM_DB`, `SMART_AGENTS_MEDIA_GATE_LOG`, `SMART_AGENTS_MEDIA_UPLOAD_AT` | claude-mem database, decision log and JEV threshold for the [screenshot upload gate](media-gate.md) |
| `SMART_AGENTS_LABEL_BUDGET_USD` | Stop further labeling calls after the recorded budget is reached; provider hard spending limits remain authoritative |
| `CMEM_PRO_TOKEN`, `CMEM_MCP_URL` | Distilled memory source credentials and endpoint |
| `SMART_AGENTS_MIN_FREE_BYTES` | Minimum free space before local training, default 2 GiB |
| `SMART_AGENTS_STATE_DIR` | Private cursor/training state directory |
| `SMART_AGENTS_DATA_DIR` | Private dataset/evaluation root |
| `SMART_AGENTS_ORG`, `SMART_AGENTS_INSTANCE` | Explicit scope/provenance of new writes |
| `SMART_AGENTS_EXTRA_ORGS` | Comma-separated organization labels the API accepts besides `NEB`, `personal` and `cross`; any other label is saved as `cross` |
| `SMART_AGENTS_TRIPLES` | Private training triples file for scheduled weekly runs |
| `SMART_AGENTS_REVISION` | Exact deployed source revision reported in health/manifests |
| `RERANK_ENABLED` | `1` enables the cross-encoder; `0` selects MMR |
| `RERANK_MODEL` | Local stock or promoted model directory |
| `RERANK_MIN_SCORE` | Abstention threshold calibrated with the specific model |
| `RERANK_POOL`, `RERANK_THREADS`, `RERANK_BUDGET_S` | Candidate cap, CPU threads and scoring budget |
| `RERANK_DEDUPE_COS` | Similarity cutoff for duplicate suppression, default 0.90 |

Do not commit populated environment files. Empty path settings should be omitted rather than set to an empty string. The checked-in `.env.example` is for development only. Configure the same state path after a code move to retain ingestion cursors. Retain legacy organization/source vocabularies when using an existing constrained database; changing labels is a migration, not a path update.

## Per-user settings file

Some MCP hosts start the corpus server without an env block you can set: a Claude Code plugin whose `settings.json` is shared with a team, or a desktop app launched outside a login shell. When neither `CORPUS_GATEWAY_URL` nor `CORPUS_URL` is in the server's environment, `smart-agents-mcp` reads them from `${SMART_AGENTS_CONFIG:-${XDG_CONFIG_HOME:-~/.config}/smart-agents/config.env}`.

The file holds `KEY=VALUE` lines. It is parsed, never run as shell code, and only these keys are read from it: `CORPUS_GATEWAY_URL`, `CORPUS_GATEWAY_ENV_FILE`, `CORPUS_GATEWAY_TOKEN_ENV`, `CORPUS_GATEWAY_TOOL`, `CORPUS_URL` and `CORPUS_TIMEOUT_S`. Tokens are not read from it; keep the bearer token in the private file `CORPUS_GATEWAY_ENV_FILE` names. Settings already in the environment win, so a host's own env block still overrides the file.

```sh
mkdir -p ~/.config/smart-agents && chmod 700 ~/.config/smart-agents
cat > ~/.config/smart-agents/config.env <<'CONF'
CORPUS_GATEWAY_URL=<gateway-url>
CORPUS_GATEWAY_ENV_FILE=/absolute/path/to/corpus-gateway.env
CORPUS_GATEWAY_TOKEN_ENV=<token-variable-name>
CONF
chmod 600 ~/.config/smart-agents/config.env
```

One file then serves every host on the machine that starts this launcher: the Claude Code plugin, Codex, Cursor, Devin and others.

## Use a corpus-only token

Give agent hosts a gateway token that can only read the corpus. A session that holds a broad gateway token can call every tool that token allows, not just `corpus_search`, and cloud sessions often have shell access that reaches the gateway directly.

On a src-os gateway, mint an API key with the single scope `knowledge.read`, using the gateway's admin key-mint script rather than the console (the console offers only read-only or full access). The key's scopes cap every call, so tools that need another scope are refused with "Scope denied". `knowledge.read` also covers the knowledge-base search tool, which is the narrowest scope the gateway offers for corpus reads.

Check the key before you hand it out: a `tools/list` call with it should list only the corpus and knowledge tools, `corpus_search` should return row IDs, and a call to any other tool should be refused.

Store the key in a private env file under its own variable name, and point `CORPUS_GATEWAY_TOKEN_ENV` at that name. In cloud hosts, enter it only in the host's secret store.
