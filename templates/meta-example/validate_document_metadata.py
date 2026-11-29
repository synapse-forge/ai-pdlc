"""Read-only checks for the AI_PDLC metadata component, not document bodies."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

try:
    from jsonschema import Draft202012Validator, FormatChecker
    from ruamel.yaml import YAML
    from ruamel.yaml.error import YAMLError
    from ruamel.yaml.tokens import DirectiveToken
except ImportError:
    print(
        "Install validation.runtime.packages from document_metadata.contract.yaml "
        "in an isolated Python environment.",
        file=sys.stderr,
    )
    raise SystemExit(2)


SCHEMA_PATH = Path(__file__).resolve().with_name("document_metadata.schema.json")


def _parser() -> YAML:
    parser = YAML(typ="safe", pure=True)
    parser.version = (1, 2)
    parser.allow_duplicate_keys = False
    return parser


def _check_json_values(value: Any) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if not isinstance(key, str):
                raise ValueError("Mapping keys must be strings.")
            _check_json_values(child)
    elif isinstance(value, list):
        for child in value:
            _check_json_values(child)
    elif value is None or isinstance(value, (str, bool, int)):
        return
    elif isinstance(value, float) and math.isfinite(value):
        return
    else:
        raise ValueError("Only JSON-compatible values are supported; quote dates and versions.")


def parse_yaml(text: str) -> Any:
    for token in _parser().scan(text):
        if isinstance(token, DirectiveToken):
            if token.name != "YAML" or token.value != (1, 2):
                raise ValueError("Only a YAML 1.2 directive is supported.")
    return _parser().load(text)


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"Non-finite JSON number: {value}")


def parse_json(text: str) -> Any:
    value = json.loads(text, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
    _check_json_values(value)
    return value


def extract_metadata(path: Path) -> Any:
    text = path.read_text(encoding="utf-8-sig")
    suffix = path.suffix.lower()
    if suffix == ".md":
        lines = text.splitlines()
        if not lines or lines[0] != "---":
            raise ValueError("Markdown must start with a --- front matter delimiter.")
        end = next((i for i in range(1, len(lines)) if lines[i] == "---"), None)
        if end is None:
            raise ValueError("Markdown front matter is not closed by a --- delimiter.")
        return parse_yaml("\n".join(lines[1:end]))
    if suffix in (".yaml", ".yml"):
        document = parse_yaml(text)
        if not isinstance(document, dict) or next(iter(document), None) != "meta":
            raise ValueError("YAML must be a mapping whose first top-level key is meta.")
    elif suffix == ".json":
        document = parse_json(text)
    else:
        raise ValueError("Supported extensions are .yaml, .yml, .json, and .md.")
    if not isinstance(document, dict) or "meta" not in document:
        raise ValueError("A top-level meta object is required.")
    return document["meta"]


def load_schema() -> dict[str, Any]:
    schema = parse_json(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


def _pointer(parts: Any) -> str:
    return "".join("/" + str(part).replace("~", "~0").replace("/", "~1") for part in parts)


def metadata_errors(metadata: Any, schema: dict[str, Any]) -> list[dict[str, str]]:
    _check_json_values(metadata)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(metadata), key=lambda error: (_pointer(error.absolute_path), error.message))
    return [
        {
            "code": "META_SCHEMA",
            "location": _pointer(error.absolute_path),
            "message": error.message,
        }
        for error in errors
    ]


def validate_paths(paths: list[Path], schema: dict[str, Any]) -> dict[str, Any]:
    results = []
    identities: dict[tuple[str, str], int] = {}
    for path in paths:
        result = {"file": str(path), "valid": False, "errors": []}
        try:
            metadata = extract_metadata(path)
            result["errors"] = metadata_errors(metadata, schema)
            if not result["errors"]:
                identity = (metadata["product"], metadata["artifact"])
                if identity in identities:
                    first = results[identities[identity]]
                    message = f"Duplicate product/artifact identity: {identity[0]}/{identity[1]}"
                    error = {"code": "META_DUPLICATE_ARTIFACT", "location": "/artifact", "message": message}
                    first["errors"].append(dict(error))
                    first["valid"] = False
                    result["errors"].append(error)
                else:
                    identities[identity] = len(results)
        except (OSError, UnicodeError, ValueError, TypeError, YAMLError, RecursionError) as error:
            result["errors"] = [{"code": "META_INPUT", "location": "", "message": str(error)}]
        result["valid"] = not result["errors"]
        results.append(result)
    return {
        "scope": "document_metadata",
        "schema": schema["$id"],
        "template_resolution": "not_performed",
        "body_validation": "not_performed",
        "approval_validation": "not_performed",
        "locations_relative_to": "extracted_metadata",
        "valid": all(result["valid"] for result in results),
        "checked_files": len(results),
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path, help="Explicit files to check; directories are not traversed.")
    args = parser.parse_args(argv)
    try:
        schema = load_schema()
    except Exception as error:
        print(json.dumps({"scope": "document_metadata", "setup_error": str(error)}, ensure_ascii=False))
        return 2
    report = validate_paths(args.files, schema)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
