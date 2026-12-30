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

The [GitHub Actions workflow](../.github/workflows/release.yml) lints, tests, builds, and smoke-tests the wheel and source distribution on pull requests to `main`, pushes to `main`, and `v*` tag pushes. On pushes to `main`, Release Please also creates or updates a release PR. Merging that PR creates a GitHub release and tag, then builds and publishes that tagged version in the same workflow run. Manual tag pushes remain supported. Both paths check that the tag matches the version in `pyproject.toml` before publishing.

Publishing uses [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/) with a separate publish job. No PyPI API token or ClickUp credentials are needed in GitHub secrets. The setup follows the [uv GitHub Actions guide](https://docs.astral.sh/uv/guides/integration/github/#publishing-to-pypi).

### One-time setup

1. In the GitHub repository's **Settings → Actions → General → Workflow permissions**, enable **Allow GitHub Actions to create and approve pull requests**. The workflow grants write permissions only to the Release Please job; it does not approve or merge PRs.
2. In **Settings → Environments**, create an environment named `pypi`.
3. Sign in to PyPI and open [account publishing settings](https://pypi.org/manage/account/publishing/). For the first release, add a pending GitHub publisher with these exact values:

   | Field | Value |
   | --- | --- |
   | PyPI project name | `local-clickup-mcp` |
   | GitHub owner | `tmplam` |
   | Repository name | `clickup-mcp-server` |
   | Workflow filename | `release.yml` |
   | Environment name | `pypi` |

   If you already own the PyPI project, add the trusted publisher in that project's publishing settings instead. A pending publisher does not reserve the package name; the first successful publication creates the project. See [PyPI's first-release guide](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).

### Release a version

Use [Conventional Commit](https://www.conventionalcommits.org/en/v1.0.0/) messages for changes merged into `main`. When squash-merging, use a conventional PR title as the squash commit message:

| Commit example | Version change |
| --- | --- |
| `fix: handle empty task descriptions` | Patch, such as `0.1.0` → `0.1.1` |
| `feat: support a new operation` | Minor, such as `0.1.0` → `0.2.0` |
| `feat!: change execution arguments` | Major, such as `0.1.0` → `1.0.0` |

The configuration uses these rules even before version 1.0. Commits such as `chore:`, `ci:`, and `docs:` alone do not normally create a new release.

1. Push or merge your changes into `main` on GitHub.
2. Release Please opens or updates a release PR with the next version, `CHANGELOG.md`, the manifest, and the matching package version in `uv.lock`.
3. Review and merge that PR when ready to release. Keep its generated title and release metadata.
4. The next workflow run creates the GitHub release and `v<version>` tag, checks out that tag, runs the checks, and publishes to PyPI.

No manual version bump or tag is needed for this flow. The [Release Please configuration](../release-please-config.json) uses the Python strategy and updates only this project's entry in `uv.lock`. The [manifest](../.release-please-manifest.json) starts at the current `0.1.0` version; it records release state, not proof of an existing PyPI publication.

The workflow uses the built-in `GITHUB_TOKEN`. GitHub does not automatically start other workflows for PRs or tags created by that token, so publishing uses Release Please's outputs within the same run. The release job always completes on PR/tag runs, with its action step skipped, so the dependent build still runs. See [Release Please's credentials documentation](https://github.com/googleapis/release-please-action#github-credentials).

Release PRs created by this token do not automatically get PR checks. If you require checks before merging those PRs, configure Release Please with a GitHub App token or personal access token as described in the linked documentation. The release commit is always tested before PyPI publication.

### Manual release fallback

For a manual release, set the desired version in `pyproject.toml` and `.release-please-manifest.json`, run `uv lock`, and complete the local checks above. Commit the changes, then push the commit and matching tag:

```sh
git push github main
git tag -a v0.1.0 -m "Release v0.1.0"
git push github v0.1.0
```

Replace `0.1.0` with the version being released. Review the run in GitHub Actions; successful local checks alone do not verify publishing credentials or PyPI name availability.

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
