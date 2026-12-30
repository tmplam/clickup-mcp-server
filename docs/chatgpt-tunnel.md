# ChatGPT through Secure MCP Tunnel

This setup connects ChatGPT to the local STDIO server through Secure MCP Tunnel. It requires access to ChatGPT's custom MCP server feature, a `tunnel-client` binary, a `tunnel_id`, and a Platform runtime API key.

**Live tunnel setup has not been verified.** The binary and credentials were unavailable during development. These instructions do not establish account availability, account association, or Windows binary compatibility.

## Set up the tunnel

Install the server using the [README](../README.md), then follow [OpenAI's tunnel setup guide](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels) to obtain the tunnel prerequisites. Platform tunnel permissions and ChatGPT custom MCP permissions are separate. Associate the tunnel with the intended organization and ChatGPT context.

The following PowerShell example uses a local source checkout. Replace the project path and credential placeholders:

```powershell
$env:CLICKUP_API_TOKEN = 'your-clickup-token'
$env:CONTROL_PLANE_API_KEY = 'your-platform-runtime-key'
tunnel-client init --sample sample_mcp_stdio_local --profile clickup-local --tunnel-id '<your-tunnel-id>' --mcp-command 'uv --directory C:/path/to/clickup-mcp-server run --locked clickup-mcp'
tunnel-client doctor --profile clickup-local --explain
tunnel-client run --profile clickup-local
```

Check `tunnel-client help quickstart` for your installed release's syntax. The tunnel must inherit the ClickUp token for its child server. Keep both credentials out of committed configuration and logs.

## Connect ChatGPT

In ChatGPT, open **Plugins → + → Add custom MCP server → Tunnel** when available. Select the tunnel or supply its ID, follow authentication prompts, and review the tools.

Keep your machine and tunnel process running. Refresh the connection after tool schema changes. File uploads and saved responses remain local to the server machine; see the [usage guide](usage.md).

If prerequisites are unavailable, this connection method cannot be completed. The server has no public HTTP listener or HTTPS fallback. Use the [manual verification checklist](verification.md#live-verification-still-required) to validate your setup with disposable ClickUp data.
