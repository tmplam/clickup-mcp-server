# Usage guide

For installation and client configuration, start with the [README](../README.md).

## Discover and execute operations

1. `search_operations(query="create task")` finds operation IDs and execution categories. Use `offset` and `limit` (1–50) to page results; an empty query lists the catalog.
2. `inspect_operation(operation_id="v2.CreateTask")` returns parameters, body formats, referenced schemas, responses, and authentication requirements.
3. Call the matching `execute_read`, `execute_write`, or `execute_destructive` tool.

Example arguments for `execute_write`, replacing the List ID:

```json
{
  "operation_id": "v2.CreateTask",
  "path": {"list_id": 123},
  "body": {"name": "Review release notes", "description": "Check the changes before release."}
}
```

Execution accepts `path`, `query`, `headers`, `body`, `content_type`, and `files`. Types follow the inspected schemas: some v2 IDs are numbers, while v3 commonly uses strings. Only declared parameters are accepted; routing and authentication headers cannot be overridden.

## Pagination and retries

Pagination is explicit. Supply an endpoint's page/cursor/limit fields and read the returned pagination information. One execution produces one API response.

An explicit HTTP 429 can be retried twice if `Retry-After` is at most five seconds. Other errors and timeouts are not automatically retried. Check ClickUp after an ambiguous write failure before repeating it.

## Uploads and large results

Multipart operations accept file descriptors in the `files` array:

```json
{
  "files": [
    {"field": "attachment", "path": "/absolute/path/to/specification.pdf"}
  ]
}
```

Use the field name from the inspected operation. Alternatively, supply `field`, `base64`, and `filename`, with optional `content_type`. Paths refer to the **server machine**. ChatGPT attachment paths are not automatically accessible. Upload calls must also fit the client/tunnel payload limits.

Uploads are limited to 50 MiB total per call, and responses are limited to 50 MiB. JSON responses up to 2 MiB are inline. Larger JSON and non-JSON responses are saved under `CLICKUP_DOWNLOAD_DIR` (default: `downloads` relative to the server working directory), with generated filenames and explicit local paths. Results are never silently truncated.

These paths are not downloadable ChatGPT attachments. Keep downloads private because API data may be sensitive.

## Coverage and limitations

- The bundled catalog contains 211 operations (138 v2 and 73 v3), reconciled with the captured official endpoint index on December 29, 2026. Coverage means the endpoints in those dated public specifications and index, including their request formats. It does not include private APIs or every UI feature. See the [verification report](verification.md).
- Account permissions still apply. Personal tokens do not grant paid features or OAuth app credentials. The OAuth token endpoint accepts explicit app credentials without forwarding the personal token.
- Reads cannot dispatch mutations. Write and destructive tools have conservative destructive annotations because updates can overwrite content; clients control approval prompts.
- [ClickUp Docs formatting limitations](https://developer.clickup.com/docs/docsimportexportlimitations) remain. Markdown replacement can lose unsupported formatting and embeds.
- Webhook management endpoints are covered; a webhook event receiver is a separate service.
- The server uses STDIO. No database, background synchronization, public HTTP endpoint, or multi-user account management is included.
