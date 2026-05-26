#!/usr/bin/env python3
"""Generate a standalone OpenAPI spec for POST /adobe/assets/search."""

from __future__ import annotations

import argparse
import copy
import sys
from pathlib import Path
from typing import Any

import yaml


DEFAULT_SOURCE = "assets-author-api-schema-0.0.126-3s-experimental-local.yaml"
DEFAULT_OUTPUT = "assets_search_post.yaml"
DEFAULT_SOURCE_PATH = "/search"
DEFAULT_OUTPUT_PATH = "/adobe/assets/search"
DEFAULT_SERVER_PATH = "/adobe/assets"


class ReadableDumper(yaml.SafeDumper):
    pass


def represent_string(dumper: yaml.Dumper, value: str) -> yaml.nodes.ScalarNode:
    style = "|" if "\n" in value else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


ReadableDumper.add_representer(str, represent_string)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Extract POST /adobe/assets/search from the full AEM Assets Author "
            "OpenAPI spec and include every referenced component definition."
        )
    )
    parser.add_argument(
        "--source",
        default=DEFAULT_SOURCE,
        help=f"Source OpenAPI YAML file. Defaults to {DEFAULT_SOURCE!r}.",
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT,
        help=f"Generated standalone YAML file. Defaults to {DEFAULT_OUTPUT!r}.",
    )
    parser.add_argument(
        "--source-path",
        default=DEFAULT_SOURCE_PATH,
        help=f"Path to extract from the source spec. Defaults to {DEFAULT_SOURCE_PATH!r}.",
    )
    parser.add_argument(
        "--output-path",
        default=DEFAULT_OUTPUT_PATH,
        help=f"Path to write in the generated spec. Defaults to {DEFAULT_OUTPUT_PATH!r}.",
    )
    parser.add_argument(
        "--method",
        default="post",
        help="HTTP method to extract. Defaults to 'post'.",
    )
    parser.add_argument(
        "--server-path",
        default=DEFAULT_SERVER_PATH,
        help=(
            "Path suffix to strip from source server URLs when output-path includes "
            f"that prefix. Defaults to {DEFAULT_SERVER_PATH!r}."
        ),
    )
    return parser.parse_args()


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path} did not contain a YAML object")
    return data


def write_yaml(path: Path, data: dict[str, Any]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        yaml.dump(
            data,
            handle,
            Dumper=ReadableDumper,
            sort_keys=False,
            allow_unicode=False,
            width=120,
        )


def pointer_parts(ref: str) -> list[str]:
    if not ref.startswith("#/"):
        raise ValueError(f"Only local OpenAPI refs are supported, got {ref!r}")
    return [part.replace("~1", "/").replace("~0", "~") for part in ref[2:].split("/")]


def get_pointer(document: dict[str, Any], ref: str) -> Any:
    current: Any = document
    for part in pointer_parts(ref):
        if not isinstance(current, dict) or part not in current:
            raise KeyError(f"Missing referenced definition {ref!r}")
        current = current[part]
    return current


def set_path(document: dict[str, Any], parts: list[str], value: Any) -> None:
    current = document
    for part in parts[:-1]:
        next_value = current.setdefault(part, {})
        if not isinstance(next_value, dict):
            raise ValueError(f"Cannot create nested path below non-object key {part!r}")
        current = next_value
    current[parts[-1]] = value


def collect_refs(node: Any) -> list[str]:
    refs: list[str] = []

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            ref = value.get("$ref")
            if isinstance(ref, str):
                refs.append(ref)
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(node)
    return refs


def referenced_security_names(operation: dict[str, Any], source: dict[str, Any]) -> list[str]:
    names: list[str] = []
    seen: set[str] = set()
    security_sets = operation.get("security")
    if security_sets is None:
        security_sets = source.get("security", [])
    for security_entry in security_sets or []:
        if not isinstance(security_entry, dict):
            continue
        for name in security_entry:
            if name not in seen:
                seen.add(name)
                names.append(name)
    return names


def add_security_schemes(
    output: dict[str, Any], source: dict[str, Any], operation: dict[str, Any]
) -> None:
    source_schemes = source.get("components", {}).get("securitySchemes", {})
    for name in referenced_security_names(operation, source):
        if name not in source_schemes:
            raise KeyError(f"Operation references missing security scheme {name!r}")
        output.setdefault("components", {}).setdefault("securitySchemes", {})[name] = copy.deepcopy(
            source_schemes[name]
        )


def strip_server_path(server: dict[str, Any], server_path: str) -> dict[str, Any]:
    result = copy.deepcopy(server)
    url = result.get("url")
    if isinstance(url, str) and server_path and url.rstrip("/").endswith(server_path):
        result["url"] = url.rstrip("/")[: -len(server_path)]
    return result


def matching_tags(source: dict[str, Any], operation: dict[str, Any]) -> list[dict[str, Any]]:
    operation_tags = operation.get("tags", [])
    if not operation_tags:
        return []
    wanted = {tag for tag in operation_tags if isinstance(tag, str)}
    return [
        copy.deepcopy(tag)
        for tag in source.get("tags", [])
        if isinstance(tag, dict) and tag.get("name") in wanted
    ]


def add_ref_closure(output: dict[str, Any], source: dict[str, Any]) -> None:
    queue = collect_refs(output)
    seen: set[str] = set()

    while queue:
        ref = queue.pop(0)
        if ref in seen:
            continue
        seen.add(ref)

        parts = pointer_parts(ref)
        if not parts or parts[0] != "components":
            raise ValueError(f"Unsupported non-component ref {ref!r}")

        definition = copy.deepcopy(get_pointer(source, ref))
        set_path(output, parts, definition)
        queue.extend(collect_refs(definition))


def build_spec(
    source: dict[str, Any],
    source_path: str,
    method: str,
    output_path: str,
    server_path: str,
) -> dict[str, Any]:
    method = method.lower()
    paths = source.get("paths", {})
    if source_path not in paths:
        raise KeyError(f"Source path {source_path!r} not found")
    if method not in paths[source_path]:
        raise KeyError(f"Method {method!r} not found for path {source_path!r}")

    operation = copy.deepcopy(paths[source_path][method])
    operation.pop("servers", None)

    source_servers = paths[source_path][method].get("servers") or source.get("servers", [])
    output: dict[str, Any] = {
        "openapi": source.get("openapi", "3.0.3"),
        "info": {
            "title": "AEM Assets Search API",
            "description": (
                "Standalone extract for POST /adobe/assets/search generated from "
                f"{source.get('info', {}).get('title', 'the source OpenAPI spec')}."
            ),
            "version": source.get("info", {}).get("version", "unknown"),
        },
        "servers": [strip_server_path(server, server_path) for server in source_servers],
        "paths": {
            output_path: {
                method: operation,
            }
        },
    }

    tags = matching_tags(source, operation)
    if tags:
        output["tags"] = tags

    add_security_schemes(output, source, operation)
    add_ref_closure(output, source)
    return output


def main() -> int:
    args = parse_args()
    base_dir = Path(__file__).resolve().parent
    source_path = Path(args.source)
    output_path = Path(args.output)
    if not source_path.is_absolute():
        source_path = base_dir / source_path
    if not output_path.is_absolute():
        output_path = base_dir / output_path

    source = load_yaml(source_path)
    output = build_spec(
        source,
        source_path=args.source_path,
        method=args.method,
        output_path=args.output_path,
        server_path=args.server_path,
    )
    write_yaml(output_path, output)
    print(f"Wrote {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
