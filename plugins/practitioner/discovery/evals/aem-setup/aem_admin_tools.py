#!/usr/bin/env python3
"""Admin helpers for creating AEM tags and metadata schema fields."""

from __future__ import annotations

import argparse
import ipaddress
import json
import os
import re
import secrets
import socket
import sys
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen


DEFAULT_TOKEN_ENV = "IMS_TOKEN"
DEFAULT_SCHEMA_PATH = "/conf/global/settings/dam/adminui-extension/metadataschema/default"
DEFAULT_SCHEMA_CONTAINER = f"{DEFAULT_SCHEMA_PATH}/items/tabs/items/default/items/col1/items"
DEFAULT_SCHEMA_SOURCE = "/libs/dam/content/schemaeditors/forms/default"
TEXTFIELD_RESOURCE_TYPE = (
    "granite/ui/components/coral/foundation/form/textfield"
)
DROPDOWN_RESOURCE_TYPE = (
    "dam/gui/coral/components/admin/schemaforms/formbuilder/formfields/v2/metadataselect"
)
DATEPICKER_RESOURCE_TYPE = "granite/ui/components/coral/foundation/form/datepicker"
TAGFIELD_RESOURCE_TYPE = "cq/gui/components/coral/common/form/tagfield"
SCHEMA_FIELD_RESOURCE_TYPE = "dam/gui/components/admin/schemafield"
CASCADE_ITEMS_RESOURCE_TYPE = "dam/gui/coral/components/admin/schemaforms/formbuilder/cascadeitems"
FIELD_TYPES = frozenset({"text", "dropdown", "date", "tagfield"})
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
PROPERTY_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*(?::[A-Za-z0-9_][A-Za-z0-9_.-]*)?$")
TAG_ROOT_PATH_RE = re.compile(r"^/content/cq:tags(?:/[A-Za-z0-9._-]+)*$")


@dataclass(frozen=True)
class FormPost:
    path: str
    data: dict[str, str]


@dataclass(frozen=True)
class DropdownOption:
    node_name: str
    value: str
    text: str


def validate_author_url(value: str, *, resolve_dns: bool = False) -> str:
    parsed = urlparse(value.strip())
    if parsed.scheme != "https":
        raise ValueError("AEM author URL must use https")
    if not parsed.hostname:
        raise ValueError("AEM author URL must include a host")
    if parsed.username or parsed.password:
        raise ValueError("AEM author URL must not include user info")
    if parsed.port not in (None, 443):
        raise ValueError("AEM author URL must use the default HTTPS port")
    if parsed.path not in ("", "/"):
        raise ValueError("AEM author URL must be the author origin, not a nested path")
    if parsed.query or parsed.fragment:
        raise ValueError("AEM author URL must not include a query or fragment")

    host = parsed.hostname.lower()
    _reject_private_host(host)
    if resolve_dns:
        _reject_private_dns(host)

    return f"https://{host}"


def _reject_private_host(host: str) -> None:
    if host == "localhost" or host.endswith(".localhost"):
        raise ValueError("AEM author URL host must not be localhost")
    try:
        address = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        return
    if not address.is_global:
        raise ValueError("AEM author URL host must resolve to a public address")


def _reject_private_dns(host: str) -> None:
    # Security-sensitive outbound requests are restricted to public hosts before use.
    try:
        infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError(f"Unable to resolve AEM author URL host: {host}") from exc

    for info in infos:
        address = ipaddress.ip_address(info[4][0])
        if not address.is_global:
            raise ValueError("AEM author URL host resolved to a non-public address")


def require_token(env_name: str) -> str:
    token = os.environ.get(env_name)
    if token is None or token.strip() == "":
        raise RuntimeError(f"Environment variable {env_name} is required")
    return token


def validate_name(value: str, label: str) -> str:
    clean = value.strip()
    if not NAME_RE.fullmatch(clean):
        raise ValueError(f"{label} must match {NAME_RE.pattern}")
    return clean


def validate_property_name(value: str) -> str:
    clean = value.strip()
    if clean.startswith("./jcr:content/metadata/"):
        clean = clean.removeprefix("./jcr:content/metadata/")
    elif clean.startswith("jcr:content/metadata/"):
        clean = clean.removeprefix("jcr:content/metadata/")
    if not PROPERTY_RE.fullmatch(clean):
        raise ValueError("Metadata property must be a safe property name or namespace:name")
    return clean


def title_from_name(value: str) -> str:
    words = re.split(r"[-_.]+", value)
    return " ".join(word[:1].upper() + word[1:] for word in words if word)


def validate_field_type(value: str) -> str:
    clean = value.strip().lower()
    if clean not in FIELD_TYPES:
        raise ValueError(f"field type must be one of: {', '.join(sorted(FIELD_TYPES))}")
    return clean


def validate_tag_root_path(value: str) -> str:
    clean = value.strip().rstrip("/")
    if not TAG_ROOT_PATH_RE.fullmatch(clean):
        raise ValueError("tag root path must be /content/cq:tags or a child path below it")
    return clean


def parse_dropdown_option(value: str) -> DropdownOption:
    raw = value.strip()
    if not raw:
        raise ValueError("dropdown option must not be empty")
    option_value, separator, option_text = raw.partition("=")
    option_value = option_value.strip()
    option_text = option_text.strip() if separator else title_from_name(option_value)
    if not option_value or not option_text:
        raise ValueError("dropdown option must be VALUE or VALUE=Label")
    return DropdownOption(
        node_name=schema_field_node_name(option_value),
        value=option_value,
        text=option_text,
    )


def build_tag_plan(
    *,
    namespace: str,
    tag_path: str,
    tag_title: str,
    namespace_title: str | None = None,
) -> list[FormPost]:
    namespace_name = validate_name(namespace, "namespace")
    parts = [validate_name(part, "tag path segment") for part in tag_path.strip("/").split("/") if part]
    if not parts:
        raise ValueError("tag path must include at least one segment")
    title = tag_title.strip()
    if not title:
        raise ValueError("tag title is required")

    posts = [
        FormPost(
            path=f"/content/cq:tags/{namespace_name}",
            data={
                "jcr:primaryType": "cq:Tag",
                "jcr:title": (namespace_title or title_from_name(namespace_name)).strip(),
            },
        )
    ]
    current = f"/content/cq:tags/{namespace_name}"
    for index, part in enumerate(parts):
        current = f"{current}/{part}"
        posts.append(
            FormPost(
                path=current,
                data={
                    "jcr:primaryType": "cq:Tag",
                    "jcr:title": title if index == len(parts) - 1 else title_from_name(part),
                },
            )
        )
    return posts


def schema_field_node_name(label: str) -> str:
    normalized = re.sub(r"[^A-Za-z0-9_-]+", "-", label.strip().lower()).strip("-")
    if not normalized or ".." in label or "/" in label or "\\" in label:
        raise ValueError("field node name could not be derived safely")
    return normalized[:80]


def build_metadata_schema_field_payload(
    *,
    property_name: str,
    field_label: str,
    field_type: str = "text",
    description: str = "",
    placeholder: str = "",
    tag_root_path: str = "",
) -> dict[str, str]:
    clean_property = validate_property_name(property_name)
    clean_field_type = validate_field_type(field_type)
    clean_label = field_label.strip()
    if not clean_label:
        raise ValueError("field label is required")
    clean_tag_root_path = ""
    if clean_field_type == "tagfield":
        clean_tag_root_path = validate_tag_root_path(tag_root_path)

    payload = {
        "jcr:primaryType": "nt:unstructured",
        "sling:resourceType": SCHEMA_FIELD_RESOURCE_TYPE,
        "fieldLabel": clean_label,
        "name": f"./jcr:content/metadata/{clean_property}",
    }
    if clean_field_type == "text":
        payload["resourceType"] = TEXTFIELD_RESOURCE_TYPE
    elif clean_field_type == "dropdown":
        payload["resourceType"] = DROPDOWN_RESOURCE_TYPE
        payload["emptyText"] = placeholder.strip() or "Select Option"
        payload["ordered"] = "true"
    elif clean_field_type == "date":
        payload["resourceType"] = DATEPICKER_RESOURCE_TYPE
        payload["type"] = "datetime"
        payload["displayedFormat"] = "YYYY-MM-DD HH:mm"
    elif clean_field_type == "tagfield":
        payload["resourceType"] = TAGFIELD_RESOURCE_TYPE
        payload["rootPath"] = clean_tag_root_path
        payload["multiple"] = "true"
    if description.strip():
        payload["fieldDescription"] = description.strip()
    if clean_field_type == "tagfield":
        tag_picker_description = "Writable field of type tag_picker."
        if "tag_picker" not in payload.get("fieldDescription", "").lower():
            payload["fieldDescription"] = (
                f"{payload['fieldDescription']} {tag_picker_description}"
                if payload.get("fieldDescription")
                else tag_picker_description
            )
    if placeholder.strip() and clean_field_type == "text":
        payload["emptyText"] = placeholder.strip()
    return payload


def build_metadata_schema_granite_data_payload(
    *,
    property_name: str,
    field_type: str = "text",
) -> dict[str, str]:
    clean_property = validate_property_name(property_name)
    clean_field_type = validate_field_type(field_type)
    payload = {
        "jcr:primaryType": "nt:unstructured",
        "requiredCascading": "default",
        "visibilityCascading": "default",
        "cq-msm-lockable": f"./metadata/{clean_property}",
    }
    if clean_field_type == "text":
        payload["metaType"] = "text"
    elif clean_field_type == "dropdown":
        payload["metaType"] = "dropdown"
        payload["choicesCascading"] = "default"
    elif clean_field_type == "date":
        payload["metaType"] = "datepicker"
        payload["typeHint"] = "Date"
    elif clean_field_type == "tagfield":
        payload["metaType"] = "tagfield"
    return payload


def build_dropdown_option_payload(option: DropdownOption) -> dict[str, str]:
    return {
        "jcr:primaryType": "nt:unstructured",
        "value": option.value,
        "text": option.text,
    }


class AemAdminClient:
    def __init__(self, author_url: str, token: str, *, timeout: int = 30) -> None:
        self.author_url = validate_author_url(author_url, resolve_dns=True)
        self.token = token
        self.timeout = timeout

    def post_form(self, path: str, data: dict[str, str]) -> dict[str, Any] | str:
        encoded = urlencode(data).encode("utf-8")
        request = self._request(path, method="POST", data=encoded)
        request.add_header("Content-Type", "application/x-www-form-urlencoded")
        return self._open(request)

    def get_json(self, path: str) -> dict[str, Any]:
        result = self._open(self._request(path, method="GET"))
        if not isinstance(result, dict):
            raise RuntimeError(f"AEM response for {path} was not a JSON object")
        return result

    def get_json_or_none(self, path: str) -> dict[str, Any] | None:
        json_path = path if path.endswith(".json") else f"{path}.json"
        try:
            return self.get_json(json_path)
        except RuntimeError as exc:
            if "HTTP 404" in str(exc):
                return None
            raise

    def delete_node(self, path: str) -> None:
        self.post_form(path, {":operation": "delete"})

    def copy_node(self, source_path: str, destination_path: str) -> None:
        self.post_form(
            source_path,
            {
                ":operation": "copy",
                ":dest": destination_path,
                ":replace": "false",
            },
        )

    def _request(self, path: str, *, method: str, data: bytes | None = None) -> Request:
        if not path.startswith("/"):
            raise ValueError("AEM request path must be absolute")
        request = Request(f"{self.author_url}{path}", data=data, method=method)
        request.add_header("Authorization", f"Bearer {self.token}")
        request.add_header("Accept", "application/json")
        return request

    def _open(self, request: Request) -> dict[str, Any] | str:
        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8", errors="replace")
                return _parse_response(raw)
        except HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"AEM request failed with HTTP {exc.code}: {_shorten(body)}"
            ) from exc
        except URLError as exc:
            raise RuntimeError(f"AEM request failed: {exc.reason}") from exc


def _parse_response(raw: str) -> dict[str, Any] | str:
    if not raw.strip():
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def _shorten(value: str, limit: int = 400) -> str:
    clean = re.sub(r"\s+", " ", value).strip()
    return clean[:limit]


def create_tag(
    client: AemAdminClient,
    *,
    namespace: str,
    tag_path: str,
    tag_title: str,
    namespace_title: str | None = None,
) -> dict[str, Any]:
    posts = build_tag_plan(
        namespace=namespace,
        tag_path=tag_path,
        tag_title=tag_title,
        namespace_title=namespace_title,
    )
    for post in posts:
        client.post_form(post.path, post.data)
    final_path = posts[-1].path
    return {"tagPath": final_path, "tagId": _tag_id(final_path), "title": tag_title}


def _tag_id(path: str) -> str:
    clean = path.removeprefix("/content/cq:tags/")
    namespace, _, remainder = clean.partition("/")
    return f"{namespace}:{remainder}" if remainder else namespace


def add_metadata_schema_field(
    client: AemAdminClient,
    *,
    property_name: str,
    field_label: str,
    field_type: str = "text",
    dropdown_options: list[DropdownOption] | None = None,
    description: str = "",
    placeholder: str = "",
    tag_root_path: str = "",
    container_path: str = DEFAULT_SCHEMA_CONTAINER,
    node_name: str | None = None,
    materialize_default: bool = True,
    source_schema_path: str = DEFAULT_SCHEMA_SOURCE,
) -> dict[str, Any]:
    clean_field_type = validate_field_type(field_type)
    clean_dropdown_options = dropdown_options or []
    if clean_field_type == "dropdown" and not clean_dropdown_options:
        raise ValueError("dropdown fields require at least one --option VALUE=Label")
    if clean_field_type != "dropdown" and clean_dropdown_options:
        raise ValueError("dropdown options are only valid with --field-type dropdown")

    clean_node_name = validate_name(node_name, "field node name") if node_name else schema_field_node_name(field_label)
    if not container_path.startswith("/"):
        raise ValueError("schema container path must be absolute")
    resolved_container_path = container_path.rstrip("/")
    if client.get_json_or_none(resolved_container_path) is None:
        discovered = None
        if container_path == DEFAULT_SCHEMA_CONTAINER:
            discovered = discover_schema_field_container_path(client, DEFAULT_SCHEMA_PATH)
        if discovered is not None:
            resolved_container_path = discovered
        elif materialize_default and container_path == DEFAULT_SCHEMA_CONTAINER:
            materialize_default_schema_overlay(
                client,
                source_schema_path=source_schema_path,
                destination_schema_path=DEFAULT_SCHEMA_PATH,
            )
            discovered = discover_schema_field_container_path(client, DEFAULT_SCHEMA_PATH)
            if discovered is not None:
                resolved_container_path = discovered
        else:
            discovered = None

        if discovered is None and client.get_json_or_none(resolved_container_path) is None:
            raise ValueError(
                f"Schema container path does not exist: {container_path}. "
                "Refusing to create a partial metadata schema overlay."
            )
    field_path = f"{resolved_container_path}/{clean_node_name}"
    payload = build_metadata_schema_field_payload(
        property_name=property_name,
        field_label=field_label,
        field_type=clean_field_type,
        description=description,
        placeholder=placeholder,
        tag_root_path=tag_root_path,
    )
    client.post_form(field_path, payload)
    client.post_form(
        f"{field_path}/granite:data",
        build_metadata_schema_granite_data_payload(
            property_name=property_name,
            field_type=clean_field_type,
        ),
    )
    if clean_field_type == "dropdown":
        client.post_form(
            f"{field_path}/cascadeitems",
            {
                "jcr:primaryType": "nt:unstructured",
                "sling:resourceType": CASCADE_ITEMS_RESOURCE_TYPE,
            },
        )
        client.post_form(f"{field_path}/items", {"jcr:primaryType": "nt:unstructured"})
        for option in clean_dropdown_options:
            client.post_form(
                f"{field_path}/items/{option.node_name}",
                build_dropdown_option_payload(option),
            )

    return {
        "fieldPath": field_path,
        "property": payload["name"],
        "fieldLabel": field_label,
        "fieldType": clean_field_type,
    }


def discover_schema_field_container_path(
    client: AemAdminClient,
    schema_path: str = DEFAULT_SCHEMA_PATH,
) -> str | None:
    schema = client.get_json_or_none(f"{schema_path}.infinity.json")
    if not isinstance(schema, dict):
        return None

    relative = find_first_field_container(schema)
    if relative is None:
        return None
    return f"{schema_path.rstrip('/')}/{relative}"


def find_first_field_container(schema: dict[str, Any]) -> str | None:
    tabs = _get_child(schema, ["items", "tabs", "items"])
    if not isinstance(tabs, dict):
        return None

    for tab_name, tab in tabs.items():
        columns = _get_child(tab, ["items"])
        if not isinstance(columns, dict):
            continue
        for column_name, column in columns.items():
            field_items = _get_child(column, ["items"])
            if isinstance(field_items, dict):
                return f"items/tabs/items/{tab_name}/items/{column_name}/items"
    return None


def _get_child(node: Any, parts: list[str]) -> Any:
    current = node
    for part in parts:
        if not isinstance(current, dict):
            return None
        current = current.get(part)
    return current


def materialize_default_schema_overlay(
    client: AemAdminClient,
    *,
    source_schema_path: str = DEFAULT_SCHEMA_SOURCE,
    destination_schema_path: str = DEFAULT_SCHEMA_PATH,
) -> dict[str, str]:
    if not source_schema_path.startswith("/") or not destination_schema_path.startswith("/"):
        raise ValueError("schema source and destination paths must be absolute")
    if client.get_json_or_none(destination_schema_path) is not None:
        raise ValueError(
            f"Destination schema already exists: {destination_schema_path}. "
            "Refusing to overwrite an existing schema overlay."
        )
    if client.get_json_or_none(f"{source_schema_path}.infinity.json") is None:
        raise ValueError(f"Source schema does not exist or is not readable: {source_schema_path}")

    client.copy_node(source_schema_path, destination_schema_path)
    return {"sourcePath": source_schema_path, "destinationPath": destination_schema_path}


def collect_field_labels(node: Any) -> list[str]:
    labels: list[str] = []
    if isinstance(node, dict):
        label = node.get("fieldLabel")
        if isinstance(label, str) and label.strip():
            labels.append(label.strip())
        for value in node.values():
            labels.extend(collect_field_labels(value))
    elif isinstance(node, list):
        for value in node:
            labels.extend(collect_field_labels(value))
    return labels


def restore_generated_default_schema_overlay(
    client: AemAdminClient,
    *,
    schema_path: str = DEFAULT_SCHEMA_PATH,
    expected_label_prefix: str = "Frescopa Agent Test",
) -> dict[str, Any]:
    if not schema_path.startswith("/"):
        raise ValueError("schema path must be absolute")

    overlay = client.get_json_or_none(f"{schema_path}.infinity.json")
    if overlay is None:
        return {"deletedPath": None, "reason": "schema overlay does not exist"}

    labels = collect_field_labels(overlay)
    if not labels:
        raise ValueError("Refusing to delete schema overlay because no field labels were found")

    unexpected = [label for label in labels if not label.startswith(expected_label_prefix)]
    if unexpected:
        raise ValueError(
            "Refusing to delete schema overlay because it contains non-generated fields: "
            + ", ".join(sorted(unexpected)[:5])
        )

    client.delete_node(schema_path)
    return {"deletedPath": schema_path, "removedFieldLabels": labels}


def run_smoke_test(client: AemAdminClient, *, namespace: str) -> dict[str, Any]:
    suffix = secrets.token_hex(4)
    tag_name = f"agent-test-{suffix}"
    tag = create_tag(
        client,
        namespace=namespace,
        tag_path=tag_name,
        tag_title=f"Frescopa Agent Test {suffix}",
        namespace_title="Frescopa",
    )
    field = add_metadata_schema_field(
        client,
        property_name=f"frescopa:agentTest{suffix}",
        field_label=f"Frescopa Agent Test {suffix}",
        description="Created by the AEM admin tooling smoke test.",
        node_name=f"frescopa-agent-test-{suffix}",
    )
    return {"tag": tag, "metadataSchemaField": field}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--author-url", required=True, help="AEM author URL, for example https://author.example.com")
    parser.add_argument("--token-env", default=DEFAULT_TOKEN_ENV, help=f"Environment variable containing the IMS token. Defaults to {DEFAULT_TOKEN_ENV}.")
    parser.add_argument("--timeout", type=int, default=30, help="HTTP timeout in seconds.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    tag_parser = subparsers.add_parser("create-tag", help="Create or update an AEM tag")
    tag_parser.add_argument("--namespace", required=True)
    tag_parser.add_argument("--namespace-title")
    tag_parser.add_argument("--tag", required=True, help="Tag path below the namespace, such as products/coffee")
    tag_parser.add_argument("--title", required=True, help="Required jcr:title for the leaf tag")

    field_parser = subparsers.add_parser("add-schema-field", help="Add a field to an AEM metadata schema")
    field_parser.add_argument("--property", required=True, help="Metadata property, such as frescopa:campaignId")
    field_parser.add_argument("--label", required=True)
    field_parser.add_argument("--field-type", choices=sorted(FIELD_TYPES), default="text")
    field_parser.add_argument(
        "--option",
        action="append",
        default=[],
        help="Dropdown option as VALUE=Label. Repeat for multiple options.",
    )
    field_parser.add_argument("--description", default="")
    field_parser.add_argument("--placeholder", default="")
    field_parser.add_argument("--tag-root-path", default="")
    field_parser.add_argument("--container-path", default=DEFAULT_SCHEMA_CONTAINER)
    field_parser.add_argument("--node-name")
    field_parser.add_argument("--source-schema-path", default=DEFAULT_SCHEMA_SOURCE)

    smoke_parser = subparsers.add_parser("smoke-test", help="Create a random frescopa tag and default-schema field")
    smoke_parser.add_argument("--namespace", default="frescopa")

    restore_parser = subparsers.add_parser(
        "restore-generated-default-schema",
        help="Delete the generated partial default-schema overlay if it only contains smoke-test fields",
    )
    restore_parser.add_argument(
        "--schema-path",
        default=DEFAULT_SCHEMA_PATH,
        help=f"Schema overlay path to inspect and delete. Defaults to {DEFAULT_SCHEMA_PATH}.",
    )
    restore_parser.add_argument(
        "--expected-label-prefix",
        default="Frescopa Agent Test",
        help="Only delete when every field label starts with this prefix.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        token = require_token(args.token_env)
        client = AemAdminClient(args.author_url, token, timeout=args.timeout)
        if args.command == "create-tag":
            result = create_tag(
                client,
                namespace=args.namespace,
                namespace_title=args.namespace_title,
                tag_path=args.tag,
                tag_title=args.title,
            )
        elif args.command == "add-schema-field":
            result = add_metadata_schema_field(
                client,
                property_name=args.property,
                field_label=args.label,
                field_type=args.field_type,
                dropdown_options=[parse_dropdown_option(option) for option in args.option],
                description=args.description,
                placeholder=args.placeholder,
                tag_root_path=args.tag_root_path,
                container_path=args.container_path,
                node_name=args.node_name,
                materialize_default=True,
                source_schema_path=args.source_schema_path,
            )
        elif args.command == "smoke-test":
            result = run_smoke_test(client, namespace=args.namespace)
        elif args.command == "restore-generated-default-schema":
            result = restore_generated_default_schema_overlay(
                client,
                schema_path=args.schema_path,
                expected_label_prefix=args.expected_label_prefix,
            )
        else:
            parser.error(f"Unsupported command {args.command}")
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except (RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
