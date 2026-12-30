# Personal ClickUp MCP server

Run ClickUp's public API locally through MCP. The bundled catalog contains **211 operations** (138 v2 and 73 v3), reconciled with the official endpoint index on December 29, 2026. Five tools let an AI search operations, inspect their schemas, and execute reads, writes, or destructive requests.

Direct API access replaces the hosted MCP quota. ClickUp's API rate limits, account permissions, and paid-plan restrictions still apply.

## Run with uv

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then use PowerShell:

```powershell
uv sync --locked
$env:CLICKUP_API_TOKEN = 'your-personal-token'
uv run --locked clickup-mcp
```

Python 3.12 or newer is required. The server waits for MCP traffic on STDIO; it has no interactive prompt. Stop it with Ctrl+C. Logs go to stderr.

Keep secrets in the launching environment or a client's secure configuration. `.env` is ignored by Git but is **not loaded automatically**. Never commit credentials or place them in command arguments.

## Run with uvx

```powershell
# From the source directory:
uvx --from . clickup-mcp

# Or install a versioned local wheel:
uv build
uvx --from ./dist/personal_clickup_mcp-0.1.0-py3-none-any.whl clickup-mcp
```

Use absolute source/wheel paths in client configurations. Git installation can use `uvx --from "git+<repository-url>@<full-commit>" clickup-mcp` after replacing both placeholders. Private repositories need working Git authentication. No PyPI publication is required or included; the project name there has not been reserved.

## Codex configuration

Add this MCP entry to your Codex configuration, adjusting the path:

```toml
[mcp_servers.clickup_local]
command = "uv"
args = ["--directory", "C:/Projects/personal/mcp-servers/clickup-mcp-server", "run", "--locked", "clickup-mcp"]
env_vars = ["CLICKUP_API_TOKEN", "CLICKUP_DOWNLOAD_DIR"]
```

Codex must inherit the token from its launching environment. Restart Codex after changing that environment. Ensure `uv` is on the application's PATH, or use its absolute executable path. `CLICKUP_DOWNLOAD_DIR` is optional. See [Codex MCP configuration](https://developers.openai.com/codex/mcp).

## ChatGPT through Secure MCP Tunnel

The user confirmed their Plus account offers **Add custom MCP server**. Account availability still applies. Follow [OpenAI's tunnel setup guide](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels) to obtain the current `tunnel-client` binary, a `tunnel_id`, and a Platform runtime API key. Platform tunnel permissions and ChatGPT custom MCP permissions are separate. Associate the tunnel with the intended personal organization and ChatGPT context.

```powershell
$env:CLICKUP_API_TOKEN = 'your-clickup-token'
$env:CONTROL_PLANE_API_KEY = 'your-platform-runtime-key'
tunnel-client init --sample sample_mcp_stdio_local --profile clickup-local --tunnel-id '<your-tunnel-id>' --mcp-command 'uv --directory C:/Projects/personal/mcp-servers/clickup-mcp-server run --locked clickup-mcp'
tunnel-client doctor --profile clickup-local --explain
tunnel-client run --profile clickup-local
```

Check `tunnel-client help quickstart` for your installed release's syntax. The tunnel must inherit the ClickUp token for its child server.

In ChatGPT, choose Plugins → **+** → **Add custom MCP server** → **Tunnel**. Select the tunnel or supply its ID, follow authentication prompts, and review the tools. Keep your machine and tunnel process running. Refresh the connection after tool schema changes. No public HTTP listener is implemented.

**Live tunnel setup is unverified:** the binary and credentials were absent during development. Commands do not prove that account association or the Windows binary works. If prerequisites are unavailable, report that blocker; substituting a public endpoint requires a separate design choice.

## Tool workflow

1. `search_operations(query="create task")` finds IDs and execution categories. Use `offset` and `limit` (1–50) to page results; an empty query lists the catalog.
2. `inspect_operation(operation_id="v2.CreateTask")` returns parameters, body formats, referenced schemas, responses, and authentication requirements.
3. Call the matching `execute_read`, `execute_write`, or `execute_destructive` tool.

Example execution arguments, replacing the List ID:

```json
{
  "operation_id": "v2.CreateTask",
  "path": {"list_id": 123},
  "body": {"name": "Implement settings page", "description": "Acceptance criteria..."}
}
```

Execution accepts `path`, `query`, `headers`, `body`, `content_type`, and `files`. Types follow the inspected schemas: some v2 IDs are numbers, while v3 commonly uses strings. Only declared parameters are accepted; routing and authentication headers cannot be overridden.

Pagination is explicit. Supply an endpoint's page/cursor/limit fields and read the returned pagination information. One execution produces one API response. An explicit HTTP 429 can be retried twice if `Retry-After` is at most five seconds. Other errors and timeouts are not automatically retried. Check ClickUp after an ambiguous write failure before repeating it.

### Uploads and large results

Multipart operations accept file descriptors:

```json
{"field": "attachment", "path": "C:/work/specification.pdf"}
```

Alternatively supply `field`, `base64`, and `filename`, with optional `content_type`. Paths refer to the **server machine**. ChatGPT attachment paths are not automatically accessible. Upload calls must also fit the client/tunnel payload limits.

Transfers are bounded at 50 MiB per call. JSON responses up to 2 MiB are inline. Larger JSON and binary responses are saved under `CLICKUP_DOWNLOAD_DIR` (default: `downloads` relative to the server working directory), with generated filenames and explicit local paths. Results are never silently truncated. These paths are not downloadable ChatGPT attachments. Keep downloads private because API data may be sensitive.

### Boundaries

- Coverage means all endpoints in the dated public specifications and index, including their request formats. It does not include private APIs or every UI feature.
- Account permissions still apply. Personal tokens do not grant paid features or OAuth app credentials. The OAuth token endpoint accepts explicit app credentials without forwarding the personal token.
- Reads cannot dispatch mutations. Write and destructive tools have conservative destructive annotations because updates can overwrite content; clients control approval prompts.
- [ClickUp Docs formatting limitations](https://developer.clickup.com/docs/docsimportexportlimitations) remain. Markdown replacement can lose unsupported formatting and embeds.
- Webhook management endpoints are covered; a webhook event receiver is a separate service.
- No database, background synchronization, public endpoint, multi-user accounts, deployment, or package publication is included.

## Development

```powershell
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest
uv build
```

Tests cover the catalog, schema references, request construction, validation, API error handling, uploads, mutation classification, retries, response files, and a real MCP STDIO session. They do not prove successful live execution of every endpoint. See [verification report](docs/verification.md).

### Update the bundled catalog

Download both specs from [ClickUp's OpenAPI guide](https://developer.clickup.com/docs/open-api-spec) to `specs/v2.json` and `specs/v3.json`. The v3 URL ends in `.yaml` but currently returns JSON. Download [the reference index](https://developer.clickup.com/llms.txt) to `specs/reference-index.txt`, then run:

```powershell
uv run python scripts/build_catalog.py
uv run pytest
```

The build checks endpoint slugs against operation IDs, bundles schemas, and records source hashes in `specs/coverage.json`. Unmatched reference entries or duplicate IDs fail the build. Review schema and wire-format changes before release. Runtime use never downloads documentation.

The importer's explicit corrections follow examples in the upstream parameter descriptions: repeated bulk time-in-status IDs, JSON-encoded custom-field filters, and bracketed query names. Raw downloaded specs remain unchanged for auditing.
