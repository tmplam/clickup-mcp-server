"""Bundle dated official specs and reconcile their operation IDs with the docs index."""

import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METHODS = {"get", "post", "put", "patch", "delete", "head", "options"}


def normalize(value):
    return re.sub(r"[^a-z0-9]", "", value.lower().removesuffix(".md"))


def operations(spec, version):
    for path, item in spec["paths"].items():
        for method, operation in item.items():
            if method in METHODS:
                yield {
                    "id": f"{version}.{operation['operationId']}",
                    "version": version,
                    "method": method.upper(),
                    "path": path,
                    "operation": operation,
                    "parameters": item.get("parameters", []) + operation.get("parameters", []),
                }


def build():
    specs = {v: json.loads((ROOT / f"specs/{v}.json").read_text("utf-8-sig")) for v in ("v2", "v3")}
    entries = [entry for v, spec in specs.items() for entry in operations(spec, v)]
    apply_corrections(entries)
    index = (ROOT / "specs/reference-index.txt").read_text("utf-8-sig")
    slugs = re.findall(r"https://developer.clickup.com/reference/([^\s)]+)", index)
    known = {normalize(e["operation"]["operationId"]) for e in entries}
    missing = sorted(slug for slug in slugs if normalize(slug) not in known)
    if missing or len({e["id"] for e in entries}) != len(entries):
        raise ValueError(f"Unmatched reference entries or duplicate operation IDs: {missing}")
    return specs, entries, slugs


def apply_corrections(entries):
    """Apply wire-format corrections supported by the spec's own descriptions."""
    for entry in entries:
        for parameter in entry["parameters"]:
            if entry["id"] == "v2.GetBulkTasks'TimeinStatus" and parameter["name"] == "task_ids":
                parameter["schema"] = {
                    "oneOf": [
                        {"type": "string"},
                        {"type": "array", "items": {"type": "string"}, "maxItems": 100},
                    ]
                }
            if parameter["name"] == "custom_fields" and entry["version"] == "v2":
                parameter["schema"] = {
                    "oneOf": [{"type": "string"}, {"type": "array", "items": {"type": "object"}}]
                }
                parameter["x-wire-format"] = "json"
            name = parameter["name"]
            if parameter.get("in") == "query" and f"{name}[]=" in parameter.get("description", ""):
                parameter["x-wire-name"] = name + "[]"


def main():
    specs, entries, slugs = build()
    target = ROOT / "src/clickup_mcp/data"
    target.mkdir(parents=True, exist_ok=True)
    payload = {"specs": specs, "operations": entries}
    (target / "catalog.json").write_text(json.dumps(payload, separators=(",", ":")), "utf-8")
    report = {
        "captured_at": datetime.now(UTC).isoformat(),
        "operations": len(entries),
        "reference_entries": len(slugs),
        "unmatched_reference_entries": [],
        "sha256": {
            v: hashlib.sha256((ROOT / f"specs/{v}.json").read_bytes()).hexdigest() for v in specs
        },
    }
    (ROOT / "specs/coverage.json").write_text(json.dumps(report, indent=2) + "\n", "utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
