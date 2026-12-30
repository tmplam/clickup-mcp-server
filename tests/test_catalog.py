import json
from pathlib import Path

import pytest

from clickup_mcp.catalog import Catalog, referenced_schemas, resolve_pointer
from clickup_mcp.request import build_request

CATALOG = Catalog()


def sample(schema, spec):
    if "$ref" in schema:
        return sample(resolve_pointer(spec, schema["$ref"]), spec)
    if "const" in schema:
        return schema["const"]
    if "enum" in schema:
        return schema["enum"][0]
    for union in ("anyOf", "oneOf"):
        if union in schema:
            return sample(schema[union][0], spec)
    if "allOf" in schema:
        return {k: v for part in schema["allOf"] for k, v in sample(part, spec).items()}
    kind = schema.get("type", "object" if "properties" in schema else "string")
    if isinstance(kind, list):
        kind = next((value for value in kind if value != "null"), "null")
    if kind == "object":
        return {
            name: sample(schema["properties"][name], spec) for name in schema.get("required", [])
        }
    if kind == "array":
        return [sample(schema.get("items", {}), spec)] * max(1, schema.get("minItems", 0))
    if kind in {"integer", "number"}:
        return max(1, schema.get("minimum", 0))
    if kind == "boolean":
        return True
    if kind == "null":
        return None
    if "pattern" in schema:
        return schema["example"]
    return "a" * max(8, schema.get("minLength", 0))


def operation_inputs(entry, spec):
    supplied = {"path": {}, "query": {}, "headers": {}}
    for parameter in entry["parameters"]:
        group = "headers" if parameter["in"] == "header" else parameter["in"]
        supplied[group][parameter["name"]] = sample(parameter.get("schema", {}), spec)
    content = entry["operation"].get("requestBody", {}).get("content", {})
    if not content:
        return supplied, []
    media = next(iter(content))
    supplied["body"] = sample(content[media].get("schema", {}), spec)
    if media == "multipart/form-data":
        supplied["body"].pop("attachment", None)
        return supplied, [("attachment", ("test.txt", b"hello", "text/plain"))]
    return supplied, []


@pytest.mark.parametrize("operation_id", list(CATALOG.operations))
def test_every_operation_constructs_a_valid_http_request(operation_id):
    import httpx

    entry = CATALOG.get(operation_id)
    spec = CATALOG.specs[entry["version"]]
    supplied, files = operation_inputs(entry, spec)
    request = build_request(entry, supplied, spec, files)
    prepared = httpx.Request(**request)
    assert prepared.url.host == "api.clickup.com"
    assert "{" not in str(prepared.url)
    assert prepared.method == entry["method"]
    assert len(json.dumps(CATALOG.inspect(operation_id))) < 2 * 1024 * 1024


def test_reference_inventory_and_packaged_catalog_match():
    root = Path(__file__).resolve().parents[1]
    report = json.loads((root / "specs/coverage.json").read_text())
    assert len(CATALOG.operations) == report["operations"] == report["reference_entries"] == 211
    for spec in CATALOG.specs.values():
        assert referenced_schemas(spec, spec)


def test_search_can_page_through_every_operation(catalog):
    ids = [
        o["operation_id"]
        for offset in range(0, 211, 50)
        for o in catalog.search("", offset, 50)["operations"]
    ]
    assert len(set(ids)) == 211
    assert any("Doc" in o["operation_id"] for o in catalog.search("Docs")["operations"])
