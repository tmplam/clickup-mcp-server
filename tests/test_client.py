import base64
import json

import httpx
import pytest

from clickup_mcp.client import ClickUpClient
from clickup_mcp.validation import validate


async def test_task_request_encoding_and_authorization(catalog):
    def handler(request):
        assert request.url.path == "/api/v2/task/a/b"
        assert b"a%2Fb" in request.url.raw_path
        assert request.url.params["custom_task_ids"] == "true"
        assert request.headers["Authorization"] == "pk_example_secret"
        return httpx.Response(200, json={"id": "a/b"})

    client = ClickUpClient(catalog, "pk_example_secret", httpx.MockTransport(handler))
    result = await client.execute(
        "v2.GetTask",
        "read",
        {"path": {"task_id": "a/b"}, "query": {"custom_task_ids": True, "team_id": 123}},
    )
    assert result["data"] == {"id": "a/b"}


async def test_no_credential_forwarding_to_redirect(catalog):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(302, headers={"location": "https://example.com"})

    client = ClickUpClient(catalog, "pk_test", httpx.MockTransport(handler))
    assert (await client.execute("v2.GetAuthorizedUser", "read", {}))["status"] == 302
    assert len(requests) == 1


async def test_mutations_are_not_retried_after_connection_failure(catalog):
    calls = []

    def handler(request):
        calls.append(request)
        raise httpx.ReadTimeout("ambiguous")

    client = ClickUpClient(catalog, "pk_test", httpx.MockTransport(handler))
    with pytest.raises(httpx.ReadTimeout):
        await client.execute("v2.UpdateTask", "write", {"path": {"task_id": "abc"}, "body": {}})
    assert len(calls) == 1


async def test_rate_limit_retry_is_bounded(catalog):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(429, headers={"retry-after": "0"}, json={"err": "rate limit"})

    client = ClickUpClient(catalog, "pk_test", httpx.MockTransport(handler))
    assert (await client.execute("v2.GetAuthorizedUser", "read", {}))["status"] == 429
    assert len(calls) == 3


async def test_wrong_execution_class_rejected_before_http(catalog):
    client = ClickUpClient(catalog, "pk_test")
    with pytest.raises(ValueError, match="matching"):
        await client.execute("v2.DeleteTask", "read", {})


async def test_upload_bytes_are_multipart(catalog):
    def handler(request):
        assert "multipart/form-data; boundary=" in request.headers["content-type"]
        assert b'filename="hello.txt"' in request.content
        assert b"hello world" in request.content
        return httpx.Response(200, json={"id": "file"})

    client = ClickUpClient(catalog, "pk_test", httpx.MockTransport(handler))
    result = await client.execute(
        "v2.CreateTaskAttachment",
        "write",
        {
            "path": {"task_id": "abc"},
            "files": [
                {
                    "field": "attachment",
                    "filename": "hello.txt",
                    "base64": base64.b64encode(b"hello world").decode(),
                }
            ],
        },
    )
    assert result["data"]["id"] == "file"


def test_invalid_nested_schema_does_not_echo_secret(catalog):
    spec = catalog.specs["v3"]
    schema = {"type": "object", "properties": {"limit": {"type": "integer"}}}
    with pytest.raises(ValueError, match="Invalid body.limit: type") as error:
        validate({"limit": "SUPER_SECRET"}, schema, spec, "body")
    assert "SUPER_SECRET" not in str(error.value)


async def test_oauth_form_body_and_no_personal_auth_header(catalog):
    def handler(request):
        assert "Authorization" not in request.headers
        assert request.content == b"client_id=id&client_secret=secret&code=code"
        return httpx.Response(200, json={"access_token": "new_token"})

    client = ClickUpClient(catalog, "pk_test", httpx.MockTransport(handler))
    result = await client.execute(
        "v2.GetAccessToken",
        "write",
        {
            "content_type": "application/x-www-form-urlencoded",
            "body": {"client_id": "id", "client_secret": "secret", "code": "code"},
        },
    )
    assert result["data"]["access_token"] == "new_token"


async def test_large_response_saved_without_truncation(catalog, tmp_path, monkeypatch):
    from pathlib import Path

    monkeypatch.setenv("CLICKUP_DOWNLOAD_DIR", str(tmp_path))
    payload = {"large": "x" * (2 * 1024 * 1024)}
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json=payload))
    result = await ClickUpClient(catalog, "pk_test", transport).execute(
        "v2.GetAuthorizedUser", "read", {}
    )
    assert json.loads(Path(result["local_file"]).read_bytes()) == payload


async def test_binary_response_is_preserved_exactly(catalog, tmp_path, monkeypatch):
    from pathlib import Path

    monkeypatch.setenv("CLICKUP_DOWNLOAD_DIR", str(tmp_path))
    content = b"\x00binary pk_example_token content\xff"
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200, content=content, headers={"content-type": "application/octet-stream"}
        )
    )
    result = await ClickUpClient(catalog, "pk_example_token", transport).execute(
        "v2.GetAuthorizedUser", "read", {}
    )
    assert Path(result["local_file"]).read_bytes() == content


async def test_api_error_redacts_token_without_retrying(catalog):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(401, json={"err": "Invalid pk_example_token"})

    client = ClickUpClient(catalog, "pk_example_token", httpx.MockTransport(handler))
    result = await client.execute("v2.GetAuthorizedUser", "read", {})
    assert result["status"] == 401
    assert "pk_example_token" not in json.dumps(result)
    assert len(requests) == 1


def test_upstream_query_corrections(catalog):
    from clickup_mcp.request import build_request

    entry = catalog.get("v2.GetTasks")
    filters = [{"field_id": "abc", "operator": "=", "value": "123"}]
    result = build_request(
        entry,
        {
            "path": {"list_id": 123},
            "query": {"statuses": ["open", "done"], "custom_fields": filters},
        },
        catalog.specs["v2"],
        [],
    )
    pairs = result["params"]
    assert ("statuses[]", "open") in pairs
    assert ("statuses[]", "done") in pairs
    assert json.loads(dict(pairs)["custom_fields"]) == filters


def test_dot_segments_and_unknown_headers_are_rejected(catalog):
    from clickup_mcp.request import build_request

    entry = catalog.get("v2.GetTask")
    with pytest.raises(ValueError, match="dot segments"):
        build_request(entry, {"path": {"task_id": ".."}}, catalog.specs["v2"], [])
    with pytest.raises(ValueError, match="Unknown headers"):
        build_request(
            entry,
            {"path": {"task_id": "abc"}, "headers": {"Authorization": "other-token"}},
            catalog.specs["v2"],
            [],
        )
