# Development

For installation and everyday use, see the [README](../README.md). This guide covers local checks, package builds, and maintenance of the bundled API catalog.

## Local checks

Python 3.12 or newer and [uv](https://docs.astral.sh/uv/getting-started/installation/) are required. From the project root:

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest
uv build
```

Tests cover the catalog, schema references, request construction, validation, API error handling, uploads, mutation classification, retries, response files, and a real MCP STDIO session. They do not prove successful live execution of every endpoint. See the [verification report](verification.md) for recorded results and outstanding live checks.

## Run with uvx

From the source directory:

```sh
uvx --from . clickup-mcp
```

Or build and run a local wheel:

```sh
uv build
uvx --from ./dist/personal_clickup_mcp-0.1.0-py3-none-any.whl clickup-mcp
```

The filename reflects the current version in `pyproject.toml`; adjust it after version changes. Use absolute source/wheel paths in client configurations.

Git installation can use `uvx --from "git+<repository-url>@<full-commit>" clickup-mcp` after replacing both placeholders. Private repositories need working Git authentication. No PyPI publication is required or included; the project name there has not been reserved. Deployment and package publication are outside the current implementation.

## Update the bundled catalog

Download both specs from [ClickUp's OpenAPI guide](https://developer.clickup.com/docs/open-api-spec) to `specs/v2.json` and `specs/v3.json`. At the recorded capture, the v3 URL ended in `.yaml` but returned JSON. Download [the reference index](https://developer.clickup.com/llms.txt) to `specs/reference-index.txt`, then run:

```sh
uv run python scripts/build_catalog.py
uv run pytest
```

The build checks endpoint slugs against operation IDs, bundles schemas, and records source hashes in `specs/coverage.json`. Unmatched reference entries or duplicate IDs fail the build. Review schema and wire-format changes before release. Runtime use never downloads documentation.

The importer's explicit corrections follow examples in the upstream parameter descriptions: repeated bulk time-in-status IDs, JSON-encoded custom-field filters, and bracketed query names. Raw downloaded specs remain unchanged for auditing.

After an update, review the operation counts and capture date in the [usage guide](usage.md) and README, and record verification results separately from untested live behavior.
