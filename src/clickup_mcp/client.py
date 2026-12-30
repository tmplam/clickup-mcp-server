"""Execute one catalog operation without ambiguous mutation retries."""

import asyncio
import os

import httpx

from .request import build_request
from .transfers import MAX_TRANSFER, load_files, response_result


class ClickUpClient:
    def __init__(self, catalog, token=None, transport=None):
        self.catalog = catalog
        self.token = token if token is not None else os.environ.get("CLICKUP_API_TOKEN", "")
        self.transport = transport

    async def execute(self, operation_id, category, supplied):
        entry = self.catalog.get(operation_id)
        if self.catalog.category(entry) != category:
            raise ValueError("Use the execution tool matching the operation's category.")
        spec = self.catalog.specs[entry["version"]]
        request = build_request(entry, supplied, spec, load_files(supplied.get("files") or []))
        security = entry["operation"].get("security", spec.get("security", []))
        if security:
            if not self.token:
                raise ValueError("Set CLICKUP_API_TOKEN in the server environment.")
            request["headers"]["Authorization"] = self.token
        async with httpx.AsyncClient(
            timeout=30, follow_redirects=False, transport=self.transport
        ) as client:
            return await self.send(client, request)

    async def send(self, client, request):
        for attempt in range(3):
            async with client.stream(**request) as response:
                if response.status_code == 429 and attempt < 2:
                    delay = retry_delay(response)
                    if delay is not None:
                        await asyncio.sleep(delay)
                        continue
                content = await read_response(response)
                content_type = response.headers.get("content-type", "")
                if "json" in content_type or content_type.startswith("text/"):
                    content = redact(content, self.token)
                return response_result(response, content)
        raise RuntimeError("Retry loop ended without a response.")


def retry_delay(response):
    try:
        delay = float(response.headers.get("retry-after", ""))
        return delay if 0 <= delay <= 5 else None
    except ValueError:
        return None


async def read_response(response):
    content = bytearray()
    async for chunk in response.aiter_bytes():
        content.extend(chunk)
        if len(content) > MAX_TRANSFER:
            raise ValueError("Response exceeded 50 MiB; request a smaller page or transfer.")
    return bytes(content)


def redact(content, token):
    return content.replace(token.encode(), b"[REDACTED]") if token else content
