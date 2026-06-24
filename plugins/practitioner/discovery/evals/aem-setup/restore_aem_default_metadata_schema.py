#!/usr/bin/env python3
"""Remove the generated partial default metadata-schema overlay if safe."""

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
    parser.add_argument("--schema-path", default=aem_admin_tools.DEFAULT_SCHEMA_PATH)
    parser.add_argument("--expected-label-prefix", default="Frescopa Agent Test")
    args = parser.parse_args()

    try:
        client = aem_admin_tools.AemAdminClient(
            args.author_url,
            aem_admin_tools.require_token(args.token_env),
            timeout=args.timeout,
        )
        result = aem_admin_tools.restore_generated_default_schema_overlay(
            client,
            schema_path=args.schema_path,
            expected_label_prefix=args.expected_label_prefix,
        )
    except (RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
