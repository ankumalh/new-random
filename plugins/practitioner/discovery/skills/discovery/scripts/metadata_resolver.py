#!/usr/bin/env python3
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
import json
import os
import re
import sys
from typing import Any
from urllib.parse import quote

_DEFAULT_SCHEMA_IMPORT_FAILED = False

try:
    from aem_default_schema_properties import DEFAULT_SCHEMA_PROPERTY_FIELDS
except ImportError:
    plugin_root = os.environ.get("AGENT_PLUGIN_ROOT")
    if plugin_root:
        hooks_scripts = os.path.join(plugin_root, "hooks", "scripts")
        if hooks_scripts not in sys.path:
            sys.path.append(hooks_scripts)
    try:
        from aem_default_schema_properties import DEFAULT_SCHEMA_PROPERTY_FIELDS
    except ImportError:
        DEFAULT_SCHEMA_PROPERTY_FIELDS = ()
        _DEFAULT_SCHEMA_IMPORT_FAILED = True


TAG_TOP_N = 15
FIELD_TOP_N = 8
FIELD_MIN_SCORE = 40.0
TITLE_WEIGHT = 1.0
PATH_WEIGHT = 0.7
LABEL_WEIGHT = 1.0
DESCRIPTION_WEIGHT = 0.8
NAME_WEIGHT = 0.8

OUTPUT_EXCLUDE = frozenset({"name", "source"})
DATE_KEYWORDS = frozenset(
    {"date", "expiry", "expires", "created", "modified", "updated", "published", "timestamp"}
)
GENERIC_CONTAINER_NOUNS = frozenset(
    {
        "asset",
        "assets",
        "file",
        "files",
        "folder",
        "folders",
        "content",
        "item",
        "items",
        "image",
        "images",
        "photo",
        "photos",
        "picture",
        "pictures",
        "shot",
        "shots",
        "video",
        "videos",
        "document",
        "documents",
        "metadata",
        "report",
        "audit",
        "summary",
        "inventory",
    }
)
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
        "anything",
        "me",
        "my",
        "i",
        "we",
        "our",
        "you",
        "your",
        "please",
        "got",
        "get",
        "set",
        "find",
        "show",
        "give",
        "tell",
        "use",
        "list",
        "search",
        "count",
        "summarize",
        "export",
        "monitor",
        "display",
        "fetch",
        "want",
        "need",
        "related",
        "field",
        "fields",
        "property",
        "properties",
        "custom",
        "value",
        "within",
        "past",
        "last",
        "recent",
        "uploaded",
        "showing",
        "taken",
        "created",
        "captured",
    }
)

_UUID_RE = re.compile(
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
)
_DAM_PATH_RE = re.compile(r"/content/dam[^\s]*")
_URL_RE = re.compile(r"https?://\S+")
_FILE_RE = re.compile(
    r"\b\S+\.(?:pdf|docx?|xlsx?|pptx?|csv|txt|png|jpe?g|gif|svg|webp|psd|tiff?|mp4|mov|avi|mp3|wav)\b",
    flags=re.IGNORECASE,
)


def parse_json_value(value: Any) -> Any:
    if isinstance(value, str):
        return json.loads(value)
    return value


def normalize_aem_author_url(aem_author_url: str) -> str:
    author_url = aem_author_url.strip()
    if author_url and "://" not in author_url:
        author_url = f"https://{author_url}"
    return author_url.rstrip("/")


def normalize(text: str) -> str:
    text = re.sub(r"(?<=[a-z])(?=[A-Z][a-z])", " ", text)
    text = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", text)
    text = text.lower()
    text = re.sub(r"[‘’´`]", "'", text)
    text = re.sub(r"[“”]", '"', text)
    text = re.sub(r"\b([a-z0-9]+)'[a-z0-9]+\b", r"\1", text)
    text = text.replace("-", " ").replace("_", " ")
    text = re.sub(r"[()\[\]{}/\\><,.:;!?\"'~#@&*+=|]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def clean_query(query: str) -> str:
    cleaned = _UUID_RE.sub(" ", query)
    cleaned = _URL_RE.sub(" ", cleaned)
    cleaned = _DAM_PATH_RE.sub(" ", cleaned)
    cleaned = _FILE_RE.sub(" ", cleaned)
    tokens = normalize(cleaned).split()
    kept = [
        token
        for token in tokens
        if token not in STOP_WORDS and token not in GENERIC_CONTAINER_NOUNS
    ]
    deduped = list(dict.fromkeys(kept))
    return " ".join(deduped) or "status"


def fulltext_from_cleaned_query(cleaned_query: str) -> str:
    return " OR ".join(f"{term}~" for term in cleaned_query.split())


def normalize_tag_path(path: str) -> str:
    clean_path = path.removeprefix("/content/cq:tags/").removeprefix("/content/cq:tags")
    if "/" in clean_path and ":" not in clean_path:
        namespace, remainder = clean_path.split("/", 1)
        clean_path = f"{namespace}:{remainder}"
    if clean_path == "default":
        return ""
    return clean_path.removeprefix("default:")


def fuzz_ratio(a: str, b: str) -> float:
    return 100.0 * SequenceMatcher(None, a, b).ratio()


def fuzz_partial_ratio(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    shorter, longer = (a, b) if len(a) <= len(b) else (b, a)
    if shorter in longer:
        return 100.0
    window = len(shorter)
    return max(
        fuzz_ratio(shorter, longer[index : index + window])
        for index in range(0, len(longer) - window + 1)
    )


def levenshtein_distance(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)

    previous = list(range(len(b) + 1))
    for row_index, a_char in enumerate(a, start=1):
        current = [row_index]
        for col_index, b_char in enumerate(b, start=1):
            insert = current[col_index - 1] + 1
            delete = previous[col_index] + 1
            replace = previous[col_index - 1] + (a_char != b_char)
            current.append(min(insert, delete, replace))
        previous = current
    return previous[-1]


def score_tag(query: str, tag: dict[str, str]) -> float:
    query_lower = query.lower()
    title = tag.get("title", "").lower()
    path = tag.get("path", "").lower()
    return max(
        fuzz_ratio(query_lower, title) * TITLE_WEIGHT,
        fuzz_partial_ratio(query_lower, title) * TITLE_WEIGHT * 0.9,
        fuzz_ratio(query_lower, path) * PATH_WEIGHT,
        fuzz_partial_ratio(query_lower, path) * PATH_WEIGHT * 0.9,
    )


def parse_tags(data: dict[str, Any], query: str) -> list[list[str]]:
    if isinstance(data, dict) and isinstance(data.get("body"), list):
        return [
            [str(tag[0]), str(tag[1])]
            for tag in data["body"][:TAG_TOP_N]
            if isinstance(tag, list) and len(tag) >= 2
        ]

    body = data.get("body", {}) if isinstance(data, dict) else {}
    hits = body.get("hits", []) if isinstance(body, dict) else []
    tags = []
    for hit in hits:
        if not isinstance(hit, dict):
            continue
        hit_path = str(hit.get("jcr:path", ""))
        title = str(hit.get("jcr:title", ""))
        if not title:
            last_segment = hit_path.rstrip("/").rsplit("/", 1)[-1]
            title = last_segment.replace("-", " ").replace("_", " ").title()
        clean_path = normalize_tag_path(hit_path)
        if clean_path:
            tags.append({"path": clean_path, "title": title})

    scored = [(tag, score_tag(query, tag)) for tag in tags]
    scored.sort(
        key=lambda item: (
            item[1],
            fuzz_ratio(query.lower(), item[0]["title"].lower()),
            fuzz_ratio(query.lower(), item[0]["path"].lower()),
        ),
        reverse=True,
    )
    return [[tag["title"], tag["path"]] for tag, _score in scored[:TAG_TOP_N]]


def property_name_from_path(prop_path: str) -> str:
    prefix = "jcr:content/metadata/"
    if prop_path.startswith(prefix):
        return prop_path[len(prefix) :]
    return prop_path.lstrip("@")


def humanize_property_name(name: str) -> str:
    clean = property_name_from_path(name).split(":")[-1]
    return re.sub(r"[-_]+", " ", clean).strip().title()


def is_date_field(name: str, title: str) -> bool:
    combined = normalize(f"{name} {title}").split()
    return bool(DATE_KEYWORDS & set(combined))


def field_from_parts(
    name: str,
    title: str,
    description: str = "",
    *,
    source: str,
    meta_type: str | None = None,
    search_indexed: bool | None = None,
) -> dict[str, Any]:
    clean_name = property_name_from_path(name)
    jcr_path = name if name.startswith("jcr:content/metadata/") else f"jcr:content/metadata/{clean_name}"
    resolved_meta_type = meta_type or "text"
    if not meta_type:
        if is_date_field(clean_name, title):
            resolved_meta_type = "date"
        elif description and "tag_picker" in description.lower():
            resolved_meta_type = "tagfield"

    field: dict[str, Any] = {
        "name": clean_name,
        "jcr_path": jcr_path,
        "fieldLabel": title,
        "metaType": resolved_meta_type,
        "source": source,
    }
    if description:
        field["fieldDescription"] = description
    if search_indexed is not None:
        field["searchIndexed"] = search_indexed
    return field


def parse_custom_schema(data: dict[str, Any]) -> list[dict[str, Any]]:
    if isinstance(data, list):
        return [field for field in data if isinstance(field, dict)]

    properties = data.get("properties", {}) if isinstance(data, dict) else {}
    if not isinstance(properties, dict):
        return []

    fields = []
    for prop_name, prop_def in properties.items():
        if not isinstance(prop_def, dict):
            continue
        title = str(prop_def.get("title", ""))
        if not title:
            continue
        description = str(prop_def.get("description") or prop_def.get("fieldDescription") or "")
        fields.append(
            field_from_parts(
                str(prop_name).lstrip("@"),
                title,
                description,
                source="custom_schema",
                meta_type=str(prop_def.get("metaType") or "") or None,
            )
        )
    return fields


def parse_default_schema_properties() -> list[dict[str, Any]]:
    fields = []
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


def parse_searchable_properties(data: dict[str, Any]) -> list[dict[str, Any]]:
    if isinstance(data, list):
        return [field for field in data if isinstance(field, dict)]

    file_obj = data.get("file") if isinstance(data, dict) else None
    properties = file_obj.get("properties", {}) if isinstance(file_obj, dict) else {}
    if not isinstance(properties, dict):
        return []

    fields = []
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
        indexed = bool(descriptors.get("search:indexed", False)) if isinstance(descriptors, dict) else False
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


def dedupe_fields(fields: list[dict[str, Any]]) -> list[dict[str, Any]]:
    deduped = []
    seen = set()
    for field in fields:
        key = str(field.get("jcr_path") or field.get("name") or "").lower()
        if not key or key in seen:
            continue
        seen.add(key)
        deduped.append(field)
    return deduped


def strict_token_score(a: str, b: str) -> float:
    dist = levenshtein_distance(a, b)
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

    token_scores = []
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
            max(label_best * LABEL_WEIGHT, desc_best * DESCRIPTION_WEIGHT, name_best * NAME_WEIGHT)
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
    query_tokens = normalize(query).split()
    if not query_tokens:
        return fields[:FIELD_TOP_N]

    scored = [
        (field, score_field(query_tokens, build_field_layers(field)))
        for field in fields
    ]
    scored.sort(key=lambda item: item[1], reverse=True)
    above = [(field, score) for field, score in scored if score >= FIELD_MIN_SCORE]
    return [field for field, _score in above[:FIELD_TOP_N]]


def strip_output_fields(field: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in field.items() if key not in OUTPUT_EXCLUDE}


def merge_custom_fields(
    schema_fields: list[dict[str, Any]],
    searchable_fields: list[dict[str, Any]],
    query: str,
) -> list[dict[str, Any]]:
    searchable_by_path = {
        str(field.get("jcr_path", "")).lower(): field
        for field in searchable_fields
        if field.get("jcr_path")
    }
    candidates = dedupe_fields(schema_fields + searchable_fields)
    matched = match_custom_fields(query, candidates)

    merged = []
    seen = set()
    for field in matched:
        path_key = str(field.get("jcr_path", "")).lower()
        if not path_key or path_key in seen:
            continue
        seen.add(path_key)
        merged_field = dict(field)
        searchable = searchable_by_path.get(path_key)
        if searchable is not None:
            merged_field["searchIndexed"] = bool(searchable.get("searchIndexed", False))
        else:
            merged_field["searchIndexed"] = False
        merged.append(strip_output_fields(merged_field))
    return merged


def ok_response(response: Any) -> bool:
    return isinstance(response, dict) and not response.get("error") and response.get("status_code") == 200


def response_error(source: str, response: Any) -> dict[str, Any]:
    if isinstance(response, dict):
        return {
            "source": source,
            "status": response.get("status_code"),
            "error": response.get("error") or "request failed",
        }
    return {"source": source, "status": None, "error": "request did not return an object"}


def call_api(source: str, path: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    try:
        raw = api_request(service="aem", path=path, method="GET")  # noqa: F821
        response = parse_json_value(raw)
    except Exception as exc:
        return None, {"source": source, "status": None, "error": str(exc)}
    if isinstance(response, list):
        return {"status_code": 200, "error": None, "body": response}, None
    if not ok_response(response):
        return None, response_error(source, response)
    return response, None


def call_apis_parallel(
    requests: list[tuple[str, str]],
) -> dict[str, tuple[dict[str, Any] | None, dict[str, Any] | None]]:
    with ThreadPoolExecutor(max_workers=len(requests)) as executor:
        futures = {
            source: executor.submit(call_api, source, path)
            for source, path in requests
        }
        return {source: futures[source].result() for source, _path in requests}


def resolve_metadata(aem_author_url: str, query: str) -> dict[str, Any]:
    base_url = normalize_aem_author_url(aem_author_url)
    cleaned = clean_query(query)
    tag_path = (
        f"{base_url}/bin/querybuilder.json"
        f"?type=cq:Tag"
        f"&path=/content/cq:tags"
        f"&p.hits=selective"
        f"&p.properties=jcr:path+jcr:title"
        f"&p.guessTotal=true"
        f"&p.limit=500"
        f"&fulltext={quote(fulltext_from_cleaned_query(cleaned))}"
    )
    schema_path = (
        f"{base_url}/adobe/repository;resource=metadataschemas"
        f"?doc=custom-schema"
    )
    searchable_path = f"{base_url}/adobe/repository;resource=searchableproperties"

    errors = []
    if _DEFAULT_SCHEMA_IMPORT_FAILED:
        errors.append(
            {
                "source": "default_schema_properties",
                "status": None,
                "error": "module not found; check AGENT_PLUGIN_ROOT",
            }
        )
    responses = call_apis_parallel(
        [
            ("tags", tag_path),
            ("metadataschemas", schema_path),
            ("searchableproperties", searchable_path),
        ]
    )
    tag_response, error = responses["tags"]
    if error:
        errors.append(error)
    schema_response, error = responses["metadataschemas"]
    if error:
        errors.append(error)
    searchable_response, error = responses["searchableproperties"]
    if error:
        errors.append(error)

    tags = parse_tags(tag_response, cleaned) if tag_response else []
    schema_fields = []
    if schema_response:
        schema_fields = dedupe_fields(
            parse_custom_schema(schema_response.get("body", {}))
            + parse_default_schema_properties()
        )
    searchable_fields = (
        parse_searchable_properties(searchable_response.get("body", {}))
        if searchable_response
        else []
    )
    custom_fields = merge_custom_fields(schema_fields, searchable_fields, cleaned)

    return {
        "success": True,
        "cleanedQuery": cleaned,
        "tags": tags,
        "customFields": custom_fields,
        "errors": errors,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Resolve AEM tags and custom metadata fields.")
    parser.add_argument("aem_author_url")
    parser.add_argument("--query", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    result = resolve_metadata(args.aem_author_url, args.query)
    sys.stdout.write(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
