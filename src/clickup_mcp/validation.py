"""Validate OpenAPI schemas while preserving local reference resolution."""

from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012


def normalize_schema(value):
    if isinstance(value, list):
        return [normalize_schema(item) for item in value]
    if not isinstance(value, dict):
        return value
    result = {key: normalize_schema(item) for key, item in value.items() if key != "nullable"}
    if isinstance(result.get("$ref"), str) and result["$ref"].startswith("#/"):
        result["$ref"] = "urn:clickup:spec" + result["$ref"]
    if value.get("nullable"):
        return {"anyOf": [result, {"type": "null"}]}
    return result


def validate(value, schema, spec, label):
    root = normalize_schema(spec)
    resource = Resource.from_contents(root, default_specification=DRAFT202012)
    registry = Registry().with_resource("urn:clickup:spec", resource)
    fragment = normalize_schema(schema)
    validator = Draft202012Validator(fragment, registry=registry)
    error = next(validator.iter_errors(value), None)
    if error:
        location = ".".join(str(part) for part in error.absolute_path)
        # Do not echo a submitted value: bodies can contain credentials.
        raise ValueError(f"Invalid {label}{'.' + location if location else ''}: {error.validator}")
