#!/usr/bin/env python3
"""Create or update an AEM tag with a required title."""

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
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--namespace-title")
    parser.add_argument("--tag", required=True, help="Tag path below namespace, such as products/coffee")
    parser.add_argument("--title", required=True, help="Required jcr:title for the leaf tag")
    args = parser.parse_args()

    try:
        client = aem_admin_tools.AemAdminClient(
            args.author_url,
            aem_admin_tools.require_token(args.token_env),
            timeout=args.timeout,
        )
        result = aem_admin_tools.create_tag(
            client,
            namespace=args.namespace,
            namespace_title=args.namespace_title,
            tag_path=args.tag,
            tag_title=args.title,
        )
    except (RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
