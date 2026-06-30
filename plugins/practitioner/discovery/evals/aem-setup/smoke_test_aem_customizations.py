#!/usr/bin/env python3
"""Create a random frescopa tag and default metadata-schema text field."""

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
    parser.add_argument("--namespace", default="frescopa")
    args = parser.parse_args()

    try:
        client = aem_admin_tools.AemAdminClient(
            args.author_url,
            aem_admin_tools.require_token(args.token_env),
            timeout=args.timeout,
        )
        result = aem_admin_tools.run_smoke_test(client, namespace=args.namespace)
    except (RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
