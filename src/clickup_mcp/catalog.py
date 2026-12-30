"""Catalog lookup and bounded discovery over bundled public operations."""

import json
import re
from importlib.resources import files


class Catalog:
    def __init__(self):
        data = json.loads(files("clickup_mcp").joinpath("data/catalog.json").read_text("utf-8"))
        self.specs = data["specs"]
        self.operations = {entry["id"]: entry for entry in data["operations"]}

    def get(self, operation_id):
        if operation_id not in self.operations:
            raise ValueError("Unknown operation_id; use search_operations first.")
        return self.operations[operation_id]

    def search(self, query, offset=0, limit=20):
        if offset < 0 or not 1 <= limit <= 50:
            raise ValueError("offset must be nonnegative and limit must be 1..50.")
        words = re.findall(r"[a-z0-9]+", query.lower())
        ranked = []
        for entry in self.operations.values():
            text = json.dumps(self.summary(entry)).lower()
            score = sum(word in text for word in words)
            if not words or score:
                ranked.append((score, entry))
        ranked.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
        return {
            "total": len(ranked),
            "offset": offset,
            "operations": [self.summary(e) for _, e in ranked[offset : offset + limit]],
        }

    @staticmethod
    def category(entry):
        if entry["method"] in {"GET", "HEAD", "OPTIONS"}:
            return "read"
        name = entry["operation"]["operationId"].lower()
        if entry["method"] == "DELETE" or name.startswith(("remove", "delete", "revoke")):
            return "destructive"
        return "write"

    def summary(self, entry):
        operation = entry["operation"]
        return {
            "operation_id": entry["id"],
            "summary": operation.get("summary", ""),
            "tags": operation.get("tags", []),
            "method": entry["method"],
            "path": entry["path"],
            "category": self.category(entry),
        }

    def inspect(self, operation_id):
        entry = self.get(operation_id)
        spec = self.specs[entry["version"]]
        details = {**self.summary(entry), **entry["operation"], "parameters": entry["parameters"]}
        details["security"] = entry["operation"].get("security", spec.get("security", []))
        details["referenced_schemas"] = referenced_schemas(details, spec)
        details["execution_inputs"] = {
            "path": "Named path parameters",
            "query": "Named query parameters; arrays repeat keys",
            "body": "JSON object or form fields",
            "content_type": "Choose a documented body format",
            "files": "Multipart files: field, path OR base64, filename, content_type",
            "headers": "Only headers declared by this operation; Authorization is configured locally",
        }
        return details


def resolve_pointer(spec, ref):
    if not ref.startswith("#/"):
        raise ValueError("Only bundled local schema references are supported.")
    result = spec
    for segment in ref[2:].split("/"):
        key = segment.replace("~1", "/").replace("~0", "~")
        result = result[int(key)] if isinstance(result, list) else result[key]
    return result


def referenced_schemas(value, spec):
    found = {}
    pending = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            ref = item.get("$ref")
            if ref and ref not in found:
                found[ref] = resolve_pointer(spec, ref)
                pending.append(found[ref])
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
    return found
