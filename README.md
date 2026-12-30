# Local ClickUp MCP

Connect your AI assistant to ClickUp through the [Model Context Protocol (MCP)](https://modelcontextprotocol.io/). Search, create, and update tasks, work with Docs, and access other ClickUp resources using your own API token.

The server runs on your machine and calls ClickUp's public API directly. Its bundled catalog includes **211 operations** across API v2 and v3. ClickUp's API rate limits, account permissions, and plan restrictions still apply.

## Requirements

- Python 3.12 or newer.
- [uv](https://docs.astral.sh/uv/getting-started/installation/) to install and run the server.
- A ClickUp personal API token.
- An MCP client that supports local STDIO servers, such as Codex. For ChatGPT, see the [Secure MCP Tunnel guide](docs/chatgpt-tunnel.md).

## Quick start

After the first PyPI release, you can run the server without cloning:

```sh
uvx --from local-clickup-mcp clickup-mcp
```

Supply `CLICKUP_API_TOKEN` as described below. Until that release is published, use the source setup in the following steps. For MCP clients, the published package uses command `uvx` with arguments `["--from", "local-clickup-mcp==0.1.0", "clickup-mcp"]` instead of a local project path.

### 1. Download and install

Clone this repository or download and extract its ZIP, then open a terminal in the project folder:

```sh
uv sync --locked
```

### 2. Set your ClickUp token

In PowerShell:

```powershell
$env:CLICKUP_API_TOKEN = 'your-clickup-token'
```

On macOS or Linux:

```sh
export CLICKUP_API_TOKEN='your-clickup-token'
```

These commands set the token for the current terminal session. Launch your MCP client from that environment, or supply the token through your client's secure configuration. `.env` files are **not loaded automatically**. Keep your token out of committed files and command arguments.

### 3. Connect your MCP client

Configure your client to launch the server with the following command, replacing `/absolute/path/to/clickup-mcp-server` with your local project path:

```sh
uv --directory /absolute/path/to/clickup-mcp-server run --locked clickup-mcp
```

For clients that use an `mcpServers` JSON configuration:

```json
{
  "mcpServers": {
    "clickup": {
      "command": "uv",
      "args": [
        "--directory",
        "/absolute/path/to/clickup-mcp-server",
        "run",
        "--locked",
        "clickup-mcp"
      ]
    }
  }
}
```

The server process must receive `CLICKUP_API_TOKEN`. Environment configuration varies by client; a desktop application opened separately may not inherit variables from your terminal. On Windows, use a path such as `C:/path/to/clickup-mcp-server`.

For **Codex**, add this entry to your Codex configuration:

```toml
[mcp_servers.clickup_local]
command = "uv"
args = ["--directory", "/absolute/path/to/clickup-mcp-server", "run", "--locked", "clickup-mcp"]
env_vars = ["CLICKUP_API_TOKEN", "CLICKUP_DOWNLOAD_DIR"]
```

`CLICKUP_DOWNLOAD_DIR` is optional. Restart Codex after changing its launching environment. Ensure `uv` is on the application's `PATH`, or use its absolute executable path.

The client starts the server when needed. To check that it starts manually, run `uv run --locked clickup-mcp` from the project folder. It waits silently for MCP requests; there is no interactive prompt. Stop it with Ctrl+C.

## Using the server

Once connected, try asking your assistant:

- "Show me my ClickUp workspaces and lists."
- "Find the tasks in this list."
- "Create a task called 'Review release notes' in this list."
- "Show me the pages in this ClickUp Doc."

Provide the relevant workspace, List, task, or Doc when needed. Creating, updating, and deleting resources changes your ClickUp data; review the assistant's proposed actions and your client's approval settings.

The assistant uses five tools:

| Tool | Purpose |
| --- | --- |
| `search_operations` | Find available API operations. |
| `inspect_operation` | Read an operation's parameters and schemas. |
| `execute_read` | Retrieve ClickUp data. |
| `execute_write` | Create or update ClickUp data. |
| `execute_destructive` | Delete, remove, or revoke resources. |

The usual workflow is **search → inspect → execute**. Each execution returns one API response; additional pages require explicit page or cursor parameters. See the [usage guide](docs/usage.md) for tool arguments, uploads, downloads, and API limitations.

## Configuration

| Environment variable | Required | Purpose |
| --- | --- | --- |
| `CLICKUP_API_TOKEN` | Yes, for authenticated ClickUp operations | Your ClickUp personal API token. |
| `CLICKUP_DOWNLOAD_DIR` | No | Folder for large or non-JSON responses. Defaults to `downloads` under the server's working directory. |

Uploaded files must be accessible on the machine running the server. Responses larger than 2 MiB and non-JSON responses are saved locally; returned file paths are not ChatGPT attachments. Uploads and responses have a 50 MiB limit per call. Keep downloaded ClickUp data private.

## Troubleshooting

- **The server waits without showing a prompt:** this is normal for a STDIO MCP server. Connect through your MCP client. Logs go to stderr.
- **`uv` cannot be found:** install it and restart your client, or configure its absolute executable path.
- **The token is missing:** check that the server inherits `CLICKUP_API_TOKEN`. Setting it in a separate terminal or a `.env` file alone is not enough.
- **ClickUp rejects an operation:** check the API response, token permissions, and your ClickUp plan. Being listed in the catalog does not guarantee access.
- **A write fails or times out:** check ClickUp before repeating it; the change may already have succeeded.
- **An upload path cannot be found:** use a path on the server machine. ChatGPT attachments are not automatically available there.

## Further documentation

- [Detailed usage and limitations](docs/usage.md)
- [ChatGPT through Secure MCP Tunnel](docs/chatgpt-tunnel.md) — requires tunnel access and credentials; live setup has not been verified.
- [Development and catalog maintenance](docs/development.md)
- [Verification report and manual test checklist](docs/verification.md)

## License

[MIT](LICENSE).
