#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import sys
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from aem_default_schema_properties import DEFAULT_SCHEMA_PROPERTY_FIELDS
from rapidfuzz.distance import Levenshtein


TOP_N = 6
MIN_SCORE = 40.0
LABEL_WEIGHT = 1.0
DESCRIPTION_WEIGHT = 0.8
NAME_WEIGHT = 0.8

OUTPUT_EXCLUDE = frozenset({"name", "source"})

STOP_WORDS = frozenset(
    {
        "a",
        "an",
        "the",
        "is",
        "are",
        "was",
        "were",
        "be",
        "been",
        "being",
        "have",
        "has",
        "had",
        "do",
        "does",
        "did",
        "will",
        "would",
        "could",
        "should",
        "may",
        "might",
        "shall",
        "can",
        "to",
        "of",
        "in",
        "for",
        "on",
        "with",
        "at",
        "by",
        "from",
        "as",
        "into",
        "about",
        "between",
        "through",
        "and",
        "but",
        "or",
        "not",
        "no",
        "if",
        "then",
        "than",
        "so",
        "it",
        "its",
        "this",
        "that",
        "these",
        "those",
        "what",
        "which",
        "who",
        "whom",
        "how",
        "where",
        "when",
        "why",
        "all",
        "each",
        "every",
        "any",
        "me",
        "my",
        "i",
        "we",
        "our",
        "you",
        "your",
        "get",
        "set",
        "find",
        "show",
        "give",
        "tell",
        "use",
        "field",
        "fields",
        "metadata",
        "property",
        "properties",
        "custom",
        "value",
    }
)

DATE_KEYWORDS = frozenset(
    {"date", "expiry", "expires", "created", "modified", "updated", "published", "timestamp"}
)


def parse_json_value(value: Any) -> Any:
    if isinstance(value, str):
        return json.loads(value)
    return value


def normalized_error(message: str) -> dict[str, str]:
    return {
        "updated_tool_output": json.dumps(
            {
                "error": message,
                "status_code": None,
                "body": None,
            }
        )
    }


def normalize(text: str) -> str:
    lowered = text.lower()
    cleaned = re.sub(r"[^a-z0-9\s]", " ", lowered)
    return re.sub(r"\s+", " ", cleaned).strip()


def extract_search_terms(query: str) -> str:
    tokens = normalize(query).split()
    kept = [token for token in tokens if token not in STOP_WORDS]
    return " ".join(kept)


def is_date_field(name: str, title: str) -> bool:
    combined = normalize(f"{name} {title}").split()
    return bool(DATE_KEYWORDS & set(combined))


def property_name_from_path(prop_path: str) -> str:
    prefix = "jcr:content/metadata/"
    if prop_path.startswith(prefix):
        return prop_path[len(prefix) :]
    return prop_path.lstrip("@")


def humanize_property_name(name: str) -> str:
    clean = property_name_from_path(name).split(":")[-1]
    return re.sub(r"[-_]+", " ", clean).strip().title()


def field_from_parts(
    name: str,
    title: str,
    description: str = "",
    *,
    source: str,
    search_indexed: bool | None = None,
) -> dict[str, Any]:
    clean_name = property_name_from_path(name)
    jcr_path = name if name.startswith("jcr:content/metadata/") else f"jcr:content/metadata/{clean_name}"

    meta_type = "text"
    if is_date_field(clean_name, title):
        meta_type = "date"
    elif description and "tag_picker" in description.lower():
        meta_type = "tagfield"

    field: dict[str, Any] = {
        "name": clean_name,
        "jcr_path": jcr_path,
        "fieldLabel": title,
        "metaType": meta_type,
        "source": source,
    }
    if description:
        field["fieldDescription"] = description
    if search_indexed is not None:
        field["searchIndexed"] = search_indexed
    return field


def parse_custom_schema(data: dict[str, Any]) -> list[dict[str, Any]]:
    if not data or not isinstance(data, dict):
        return []

    properties = data.get("properties", {})
    if not properties or not isinstance(properties, dict):
        return []

    fields: list[dict[str, Any]] = []
    for prop_name, prop_def in properties.items():
        if not isinstance(prop_def, dict):
            continue

        title = str(prop_def.get("title", ""))
        if not title:
            continue

        description = str(prop_def.get("description", ""))
        fields.append(
            field_from_parts(
                str(prop_name).lstrip("@"),
                title,
                description,
                source="custom_schema",
            )
        )

    return fields


def parse_default_schema_properties() -> list[dict[str, Any]]:
    fields: list[dict[str, Any]] = []
    for prop_def in DEFAULT_SCHEMA_PROPERTY_FIELDS:
        if not isinstance(prop_def, dict):
            continue

        name = str(prop_def.get("name") or "").strip()
        title = str(prop_def.get("title") or "")
        if not name or not title:
            continue

        fields.append(
            field_from_parts(
                name,
                title,
                str(prop_def.get("description") or ""),
                source="default_schema_properties",
            )
        )

    return fields


def dedupe_fields(fields: list[dict[str, Any]]) -> list[dict[str, Any]]:
    deduped: list[dict[str, Any]] = []
    seen: set[str] = set()
    for field in fields:
        key = str(field.get("name", "")).lower()
        if not key or key in seen:
            continue
        seen.add(key)
        deduped.append(field)
    return deduped


def parse_searchable_properties(data: dict[str, Any]) -> list[dict[str, Any]]:
    if not data or not isinstance(data, dict):
        return []

    file_obj = data.get("file")
    if not file_obj or not isinstance(file_obj, dict):
        return []

    properties = file_obj.get("properties", {})
    if not properties or not isinstance(properties, dict):
        return []

    fields: list[dict[str, Any]] = []
    for fallback_name, prop_def in properties.items():
        if not isinstance(prop_def, dict):
            continue

        prop_path = str(prop_def.get("property") or fallback_name)
        if not prop_path:
            continue

        title = str(
            prop_def.get("title")
            or prop_def.get("fieldLabel")
            or prop_def.get("label")
            or humanize_property_name(prop_path)
        )
        description = str(prop_def.get("description") or prop_def.get("fieldDescription") or "")
        descriptors = prop_def.get("meta:descriptors", {})
        indexed = False
        if isinstance(descriptors, dict):
            indexed = bool(descriptors.get("search:indexed", False))

        fields.append(
            field_from_parts(
                prop_path,
                title,
                description,
                source="searchableproperties",
                search_indexed=indexed,
            )
        )

    return fields


def strict_token_score(a: str, b: str) -> float:
    dist = Levenshtein.distance(a, b)
    max_len = max(len(a), len(b))
    max_dist = max(2, len(min(a, b, key=len)) // 3)
    if dist > max_dist:
        return 0.0
    return 100.0 * (1.0 - dist / max_len)


def build_field_layers(field: dict[str, Any]) -> dict[str, set[str]]:
    label_norm = normalize(str(field.get("fieldLabel", "")))
    desc_norm = normalize(str(field.get("fieldDescription", "")))
    name_norm = normalize(str(field.get("name", "")))
    return {
        "label_tokens": set(label_norm.split()) if label_norm else set(),
        "desc_tokens": set(desc_norm.split()) if desc_norm else set(),
        "name_tokens": set(name_norm.split()) if name_norm else set(),
    }


def field_coverage(query_tokens: list[str], field_tokens: set[str]) -> float:
    if not field_tokens:
        return 0.0
    scores = [
        max((strict_token_score(query_token, field_token) for query_token in query_tokens), default=0)
        for field_token in field_tokens
    ]
    return sum(scores) / len(scores)


def score_field(query_tokens: list[str], layers: dict[str, set[str]]) -> float:
    if not query_tokens:
        return 0.0

    token_scores: list[float] = []
    for query_token in query_tokens:
        label_best = max(
            (strict_token_score(query_token, field_token) for field_token in layers["label_tokens"]),
            default=0,
        )
        desc_best = max(
            (strict_token_score(query_token, field_token) for field_token in layers["desc_tokens"]),
            default=0,
        )
        name_best = max(
            (strict_token_score(query_token, field_token) for field_token in layers["name_tokens"]),
            default=0,
        )
        token_scores.append(
            max(
                label_best * LABEL_WEIGHT,
                desc_best * DESCRIPTION_WEIGHT,
                name_best * NAME_WEIGHT,
            )
        )

    relevant = [score for score in token_scores if score > 0]
    query_relevance = sum(relevant) / len(relevant) if relevant else 0.0
    coverage = max(
        field_coverage(query_tokens, layers["label_tokens"]) * LABEL_WEIGHT,
        field_coverage(query_tokens, layers["desc_tokens"]) * DESCRIPTION_WEIGHT,
        field_coverage(query_tokens, layers["name_tokens"]) * NAME_WEIGHT,
    )
    return 0.4 * query_relevance + 0.6 * coverage


def match_custom_fields(query: str, fields: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not fields:
        return []

    cleaned = extract_search_terms(query)
    if not cleaned.strip():
        return fields[:TOP_N]

    query_tokens = cleaned.split()
    scored = [
        (field, score_field(query_tokens, build_field_layers(field)))
        for field in fields
    ]
    scored.sort(key=lambda item: item[1], reverse=True)
    above = [(field, score) for field, score in scored if score >= MIN_SCORE]
    return [field for field, _score in above[:TOP_N]]


def get_valid_custom_field_request(event: dict[str, Any]) -> tuple[str, str] | None:
    if event.get("tool_name") != "api_request":
        return None

    try:
        tool_input = parse_json_value(event.get("tool_input", {}))
    except (TypeError, json.JSONDecodeError):
        return None

    if not isinstance(tool_input, dict):
        return None
    if tool_input.get("service") != "aem":
        return None
    if str(tool_input.get("method", "GET")).upper() != "GET":
        return None

    raw_path = str(tool_input.get("path", ""))
    parsed = urlparse(raw_path)
    params = parse_qs(parsed.query, keep_blank_values=True)
    query = params.get("match_query", params.get("field_match_query", [""]))[0].strip()
    if not query:
        return None

    if parsed.path != "/adobe/repository":
        return None

    resource = "metadataschemas"
    if parsed.params == "resource=searchableproperties":
        resource = "searchableproperties"
    elif parsed.params != "resource=metadataschemas":
        return None

    return resource, unquote(query)


def get_api_response(event: dict[str, Any]) -> dict[str, Any]:
    tool_response = event.get("tool_response", {})
    if isinstance(tool_response, str):
        tool_response = json.loads(tool_response)
    if not isinstance(tool_response, dict):
        return {}

    output = tool_response.get("output")
    if output is None:
        output = tool_response
    return parse_json_value(output)


def transform(event: dict[str, Any]) -> dict[str, str] | None:
    request = get_valid_custom_field_request(event)
    if request is None:
        return None

    resource, query = request

    try:
        response = get_api_response(event)
    except (TypeError, json.JSONDecodeError):
        return normalized_error("Failed to parse api_request output in custom metadata hook")

    if not isinstance(response, dict):
        return normalized_error("api_request output was not an object in custom metadata hook")

    if response.get("error") or response.get("status_code") != 200:
        return {"updated_tool_output": json.dumps(response)}

    body = response.get("body", {})
    if not isinstance(body, dict):
        return {"updated_tool_output": "[]"}

    if resource == "metadataschemas":
        fields = dedupe_fields(parse_custom_schema(body) + parse_default_schema_properties())
    else:
        fields = parse_searchable_properties(body)

    matched = match_custom_fields(query, fields)
    stripped = [
        {key: value for key, value in field.items() if key not in OUTPUT_EXCLUDE}
        for field in matched
    ]
    return {"updated_tool_output": json.dumps(stripped)}


def main() -> int:
    raw = sys.stdin.read()
    if not raw.strip():
        return 0

    try:
        event = json.loads(raw)
    except json.JSONDecodeError:
        return 0

    result = transform(event)
    if result:
        sys.stdout.write(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
