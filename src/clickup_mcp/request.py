"""Translate validated catalog operations into HTTP requests."""

import json
from urllib.parse import quote

from .catalog import resolve_pointer
from .validation import validate


def scalar(value):
    if isinstance(value, (dict, list, bool)) or value is None:
        return json.dumps(value, separators=(",", ":"))
    return str(value)


def query_values(name, value, parameter):
    name = parameter.get("x-wire-name", name)
    if parameter.get("x-wire-format") == "json":
        return [(name, value if isinstance(value, str) else scalar(value))]
    if not isinstance(value, list):
        return [(name, scalar(value))]
    if parameter.get("explode", True):
        return [(name, scalar(item)) for item in value]
    separator = {"spaceDelimited": " ", "pipeDelimited": "|"}.get(parameter.get("style"), ",")
    return [(name, separator.join(scalar(item) for item in value))]


def parameters(entry, supplied, spec):
    groups = {"path": {}, "query": {}, "headers": {}}
    declared = {"path": {}, "query": {}, "headers": {}}
    for parameter in entry["parameters"]:
        group = "headers" if parameter["in"] == "header" else parameter["in"]
        declared[group][parameter["name"]] = parameter
    for group, definitions in declared.items():
        values = supplied.get(group) or {}
        if set(values) - definitions.keys():
            raise ValueError(f"Unknown {group} parameter; inspect the operation.")
        groups[group] = validate_parameters(values, definitions, spec, group)
    return groups, declared


def validate_parameters(values, definitions, spec, group):
    result = dict(values)
    for name, parameter in definitions.items():
        schema = parameter.get("schema", {})
        if name not in result and group == "headers" and "const" in schema:
            result[name] = schema["const"]
        if name not in result:
            if parameter.get("required"):
                raise ValueError(f"Missing {group} parameter: {name}")
            continue
        validate(result[name], schema, spec, f"{group}.{name}")
    return result


def request_body(entry, supplied, spec, file_values):
    definition = entry["operation"].get("requestBody", {})
    content = definition.get("content", {})
    body = supplied.get("body")
    if not content:
        if body is not None or file_values:
            raise ValueError("This operation does not accept a request body.")
        return {}
    media = supplied.get("content_type") or next(iter(content))
    if media not in content:
        raise ValueError("Unsupported content_type; inspect the operation.")
    if body is None and not file_values:
        if definition.get("required"):
            raise ValueError("This operation requires a body or files.")
        return {}
    return encode_body(body, file_values, media, content[media].get("schema", {}), spec)


def multipart_validation(body, file_values, schema, spec):
    while "$ref" in schema:
        schema = resolve_pointer(spec, schema["$ref"])
    combined = dict(body)
    if not any(name == "attachment" for name, _ in file_values):
        raise ValueError("Provide an attachment file using files.")
    allowed = schema.get("properties", {})
    for name, _ in file_values:
        if name not in allowed:
            raise ValueError("Unknown multipart file field; inspect the operation.")
        property_schema = schema.get("properties", {}).get(name, {})
        combined[name] = [] if property_schema.get("type") == "array" else "uploaded-file"
    validate(combined, schema, spec, "body")


def encode_body(body, file_values, media, schema, spec):
    if media == "multipart/form-data":
        fields = body or {}
        multipart_validation(fields, file_values, schema, spec)
        fields = {name: scalar(value) for name, value in fields.items()}
        return {"data": fields, "files": file_values}
    if file_values:
        raise ValueError("Files require multipart/form-data.")
    validate(body, schema, spec, "body")
    if media == "application/json":
        return {"json": body}
    if media == "application/x-www-form-urlencoded":
        return {"content": form_encode(body), "headers": {"Content-Type": media}}
    raise ValueError("The catalog contains an unsupported request media type.")


def form_encode(body):
    from urllib.parse import urlencode

    return urlencode([(name, scalar(value)) for name, value in body.items()]).encode()


def request_headers(groups, body, file_values):
    headers = {name: scalar(value) for name, value in groups["headers"].items()}
    if any(name.lower() in {"authorization", "host", "cookie"} for name in headers):
        raise ValueError("Authentication and routing headers cannot be overridden.")
    headers.update(body.pop("headers", {}))
    if file_values:
        headers = {k: v for k, v in headers.items() if k.lower() != "content-type"}
    return headers


def substitute_path(path, values):
    for name, value in values.items():
        if scalar(value) in {".", ".."}:
            raise ValueError("Path parameters cannot be dot segments.")
        path = path.replace("{" + name + "}", quote(scalar(value), safe=""))
    return path


def build_request(entry, supplied, spec, file_values):
    groups, declared = parameters(entry, supplied, spec)
    path = substitute_path(entry["path"], groups["path"])
    query = [
        pair
        for name, value in groups["query"].items()
        for pair in query_values(name, value, declared["query"][name])
    ]
    body = request_body(entry, supplied, spec, file_values)
    headers = request_headers(groups, body, file_values)
    base = spec["servers"][0]["url"]
    if base not in {"https://api.clickup.com/api", "https://api.clickup.com"}:
        raise ValueError("Unapproved API destination.")
    return {
        "method": entry["method"],
        "url": base + path,
        "params": query,
        "headers": headers,
        **body,
    }
