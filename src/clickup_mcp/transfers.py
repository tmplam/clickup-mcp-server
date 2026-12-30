"""Explicit uploads and bounded response handling."""

import base64
import json
import os
from pathlib import Path
from uuid import uuid4

MAX_RESPONSE = 2 * 1024 * 1024
MAX_TRANSFER = 50 * 1024 * 1024


def load_files(descriptors):
    result = []
    total = 0
    for descriptor in descriptors:
        if bool(descriptor.get("path")) == (descriptor.get("base64") is not None):
            raise ValueError("Each file requires either path or base64.")
        data, filename = read_file(descriptor)
        total += len(data)
        if total > MAX_TRANSFER:
            raise ValueError("Uploads exceed the 50 MiB per-call limit.")
        result.append(
            (
                descriptor["field"],
                (
                    descriptor.get("filename", filename),
                    data,
                    descriptor.get("content_type", "application/octet-stream"),
                ),
            )
        )
    return result


def read_file(descriptor):
    if descriptor.get("path"):
        path = Path(descriptor["path"]).expanduser()
        if path.stat().st_size > MAX_TRANSFER:
            raise ValueError("File exceeds the 50 MiB per-call limit.")
        return path.read_bytes(), path.name
    encoded = descriptor["base64"]
    if len(encoded) > MAX_TRANSFER * 4 // 3 + 4:
        raise ValueError("Encoded file exceeds the upload limit.")
    return base64.b64decode(encoded, validate=True), "upload.bin"


def save_response(content, content_type):
    directory = Path(os.environ.get("CLICKUP_DOWNLOAD_DIR", "downloads")).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{uuid4().hex}.response"
    path.write_bytes(content)
    return {
        "local_file": str(path),
        "bytes": len(content),
        "content_type": content_type,
        "note": "File is on the MCP server machine; not a ChatGPT attachment.",
    }


def response_result(response, content):
    content_type = response.headers.get("content-type", "application/octet-stream")
    result = {
        "status": response.status_code,
        "rate_limit": {
            key: value
            for key, value in response.headers.items()
            if key.startswith("x-ratelimit") or key == "retry-after"
        },
    }
    if not content:
        return result
    if len(content) > MAX_RESPONSE or "json" not in content_type:
        return {**result, **save_response(content, content_type)}
    try:
        return {**result, "data": json.loads(content)}
    except (ValueError, UnicodeDecodeError):
        return {**result, **save_response(content, content_type)}
