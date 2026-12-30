"""STDIO MCP entry point used by Codex and Secure MCP Tunnel."""

import logging
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from .catalog import Catalog
from .client import ClickUpClient

catalog = Catalog()
mcp = FastMCP(
    "ClickUp Public API",
    instructions=(
        "Search operations, inspect their schemas, then call the matching execution tool. "
        "Use explicit API page/cursor parameters; results are one API response, not all pages. "
        "Files are local to the server machine. Write and destructive operations change ClickUp data."
    ),
)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def search_operations(query: str = "", offset: int = 0, limit: int = 20) -> dict:
    """Search all documented ClickUp v2/v3 operations by words, tags, path, or operation ID."""
    return catalog.search(query, offset, limit)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def inspect_operation(operation_id: str) -> dict:
    """Get input schemas, referenced definitions, responses, security, and execution category."""
    return catalog.inspect(operation_id)


async def execute(operation_id, category, path, query, body, headers, content_type, files):
    inputs = {
        "path": path,
        "query": query,
        "body": body,
        "headers": headers,
        "content_type": content_type,
        "files": files,
    }
    try:
        return await ClickUpClient(catalog).execute(operation_id, category, inputs)
    except (OSError, ValueError) as error:
        # ValueError messages are deliberately independent of submitted secrets.
        if isinstance(error, OSError):
            raise ValueError(
                "Local file access failed; check the supplied path and permissions."
            ) from None
        raise
    except Exception:
        raise ValueError(
            "Request failed; outcome may be unknown. Check ClickUp before retrying writes."
        ) from None


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False))
async def execute_read(
    operation_id: str,
    path: dict[str, Any] | None = None,
    query: dict[str, Any] | None = None,
    body: Any = None,
    headers: dict[str, str] | None = None,
    content_type: str | None = None,
    files: list[dict[str, str]] | None = None,
) -> dict:
    """Execute a read operation. Use inspect_operation first; pass pagination in query."""
    return await execute(operation_id, "read", path, query, body, headers, content_type, files)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True))
async def execute_write(
    operation_id: str,
    path: dict[str, Any] | None = None,
    query: dict[str, Any] | None = None,
    body: Any = None,
    headers: dict[str, str] | None = None,
    content_type: str | None = None,
    files: list[dict[str, str]] | None = None,
) -> dict:
    """Create or update ClickUp data. Changes may overwrite content; inspect the operation first."""
    return await execute(operation_id, "write", path, query, body, headers, content_type, files)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True))
async def execute_destructive(
    operation_id: str,
    path: dict[str, Any] | None = None,
    query: dict[str, Any] | None = None,
    body: Any = None,
    headers: dict[str, str] | None = None,
    content_type: str | None = None,
    files: list[dict[str, str]] | None = None,
) -> dict:
    """Delete, remove, or revoke ClickUp resources. Inspect and confirm the intended target first."""
    return await execute(
        operation_id, "destructive", path, query, body, headers, content_type, files
    )


def main():
    logging.basicConfig(level=logging.WARNING)
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
