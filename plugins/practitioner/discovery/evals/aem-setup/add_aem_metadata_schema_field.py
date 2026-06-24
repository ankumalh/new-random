#!/usr/bin/env python3
"""Add a custom field to an AEM Assets metadata schema form."""

from __future__ import annotations

import argparse
import json
import sys

import aem_admin_tools


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--author-url", required=True)
    parser.add_argument("--token-env", default=aem_admin_tools.DEFAULT_TOKEN_ENV)
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("--property", required=True, help="Metadata property, such as frescopa:campaignId")
    parser.add_argument("--label", required=True)
    parser.add_argument("--field-type", choices=sorted(aem_admin_tools.FIELD_TYPES), default="text")
    parser.add_argument(
        "--option",
        action="append",
        default=[],
        help="Dropdown option as VALUE=Label. Repeat for multiple options.",
    )
    parser.add_argument("--description", default="")
    parser.add_argument("--placeholder", default="")
    parser.add_argument("--tag-root-path", default="")
    parser.add_argument("--container-path", default=aem_admin_tools.DEFAULT_SCHEMA_CONTAINER)
    parser.add_argument("--node-name")
    parser.add_argument("--source-schema-path", default=aem_admin_tools.DEFAULT_SCHEMA_SOURCE)
    args = parser.parse_args()

    try:
        client = aem_admin_tools.AemAdminClient(
            args.author_url,
            aem_admin_tools.require_token(args.token_env),
            timeout=args.timeout,
        )
        result = aem_admin_tools.add_metadata_schema_field(
            client,
            property_name=args.property,
            field_label=args.label,
            field_type=args.field_type,
            dropdown_options=[
                aem_admin_tools.parse_dropdown_option(option)
                for option in args.option
            ],
            description=args.description,
            placeholder=args.placeholder,
            tag_root_path=args.tag_root_path,
            container_path=args.container_path,
            node_name=args.node_name,
            materialize_default=True,
            source_schema_path=args.source_schema_path,
        )
    except (RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
