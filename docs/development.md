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
uvx --from ./dist/local_clickup_mcp-0.1.0-py3-none-any.whl clickup-mcp
```

The filename reflects the current version in `pyproject.toml`; adjust it after version changes. Use absolute source/wheel paths in client configurations.

Git installation can use `uvx --from "git+<repository-url>@<full-commit>" clickup-mcp` after replacing both placeholders. Private repositories need working Git authentication.

## Publish to PyPI

The [GitHub Actions workflow](../.github/workflows/release.yml) lints, tests, builds, and smoke-tests the wheel and source distribution on pull requests to `main`, pushes to `main`, and `v*` tag pushes. Only tag pushes publish to PyPI, after checking that the tag matches the version in `pyproject.toml`.

Publishing uses [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/) with a separate publish job. No PyPI API token or ClickUp credentials are needed in GitHub secrets. The setup follows the [uv GitHub Actions guide](https://docs.astral.sh/uv/guides/integration/github/#publishing-to-pypi).

### One-time setup

1. In the GitHub repository's **Settings → Environments**, create an environment named `pypi`.
2. Sign in to PyPI and open [account publishing settings](https://pypi.org/manage/account/publishing/). For the first release, add a pending GitHub publisher with these exact values:

   | Field | Value |
   | --- | --- |
   | PyPI project name | `local-clickup-mcp` |
   | GitHub owner | `tmplam` |
   | Repository name | `clickup-mcp-server` |
   | Workflow filename | `release.yml` |
   | Environment name | `pypi` |

   If you already own the PyPI project, add the trusted publisher in that project's publishing settings instead. A pending publisher does not reserve the package name; the first successful publication creates the project. See [PyPI's first-release guide](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).

### Release a version

Set the desired version in `pyproject.toml`, run `uv lock`, and complete the local checks above. Commit the release changes, then push the commit and matching tag to GitHub:

```sh
git push github main
git tag -a v0.1.0 -m "Release v0.1.0"
git push github v0.1.0
```

Use the new version in both tag commands for subsequent releases. The workflow publishes the built artifacts from the tagged commit. Review the run in GitHub Actions; successful local checks alone do not verify publishing credentials or PyPI name availability.

After the first successful publication, users can run the server without cloning:

```sh
uvx --from local-clickup-mcp clickup-mcp
```

For a fixed release, use `uvx --from local-clickup-mcp==0.1.0 clickup-mcp`. Users still supply their own `CLICKUP_API_TOKEN` in the server environment.

## Update the bundled catalog

Download both specs from [ClickUp's OpenAPI guide](https://developer.clickup.com/docs/open-api-spec) to `specs/v2.json` and `specs/v3.json`. At the recorded capture, the v3 URL ended in `.yaml` but returned JSON. Download [the reference index](https://developer.clickup.com/llms.txt) to `specs/reference-index.txt`, then run:

```sh
uv run python scripts/build_catalog.py
uv run pytest
```

The build checks endpoint slugs against operation IDs, bundles schemas, and records source hashes in `specs/coverage.json`. Unmatched reference entries or duplicate IDs fail the build. Review schema and wire-format changes before release. Runtime use never downloads documentation.

The importer's explicit corrections follow examples in the upstream parameter descriptions: repeated bulk time-in-status IDs, JSON-encoded custom-field filters, and bracketed query names. Raw downloaded specs remain unchanged for auditing.

After an update, review the operation counts and capture date in the [usage guide](usage.md) and README, and record verification results separately from untested live behavior.
