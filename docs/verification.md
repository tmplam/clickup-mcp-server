# Verification report

Verified on Windows with Python 3.12.10 and uv 0.13.7, December 29, 2026.

## Catalog coverage

The official public specifications contain 138 v2 operations and 73 v3 operations. All 211 reference entries in the captured ClickUp documentation index match the catalog after normalizing case and punctuation. The raw source files, capture timestamp, and hashes are under `specs/`.

`scripts/build_catalog.py` regenerates the bundled catalog and fails when reference entries are unmatched or operation IDs collide. Explicit parameter corrections follow the source descriptions' examples; downloaded raw specs remain unchanged.

This establishes coverage of the dated public API inventory. It does not establish that every endpoint succeeds on a personal token or the user's ClickUp plan.

## Automated verification

- `pytest`: 227 checks passed. Each catalog operation constructs an HTTP request from schema-derived inputs and exposes inspectable schema references.
- HTTP mock checks exercise authorization, URL encoding, redirects, ambiguous mutation failures, bounded 429 retries, multipart bytes, OAuth form encoding, nested validation, and large-response file persistence.
- A real subprocess MCP STDIO session initializes, lists all five tools, checks annotations, searches operations, and rejects a mutation through the read executor.
- `ruff check .` and `ruff format --check .` pass.
- `uv build --offline` produces the wheel and source distribution.
- An isolated wheel installation through `uv tool run` (the `uvx` equivalent) initialized MCP, listed all five tools, and successfully searched the bundled Docs catalog using Python 3.12. The first offline tool installation lacked cached wheels; installation with registry access succeeded.

The Windows sandbox blocked asyncio's internal loopback socket before async tests could start. The completed suite ran outside that sandbox. No browser was opened.

## Live verification still required

No ClickUp API credentials or tunnel credentials were present, and `tunnel-client` was not installed. No live ClickUp reads or mutations were made. ChatGPT and Codex configuration files were not changed.

Use disposable ClickUp data for these manual checks:

1. Supply the personal token and connect Codex using the README configuration. Confirm tool discovery and workspace/list/task lookup.
2. Create a temporary task, update it, and explicitly delete it. Check that writes use the appropriate execution tool and client approval behavior.
3. Create a temporary Doc/page, read it, and edit plain content. Review ClickUp's rich-format limitations before rewriting existing pages.
4. Upload a small local attachment and verify its bytes and name in ClickUp.
5. Exercise more than one page of results and confirm the next page/cursor can be supplied explicitly.
6. Configure and run Secure MCP Tunnel, associate the correct account, connect ChatGPT, then repeat discovery and a disposable task/Doc workflow.
7. Record plan-restricted or OAuth-only operations as not live-tested when the account lacks access. Their presence in the catalog is separate from runtime permissions.

If tunnel prerequisites fail, report the specific failure. This implementation has no public HTTPS fallback. Keep both API and tunnel credentials out of test output and screenshots.
