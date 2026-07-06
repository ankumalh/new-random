#!/usr/bin/env python3
"""
Deprecated Java import migration script.

Rewrites deprecated Java imports to their replacement packages based on a JSON
configuration file. Also applies associated code replacements (e.g., Logger.getLogger
→ LoggerFactory.getLogger) and adds extra imports when needed.

Usage:
    python3 migrate_deprecated_imports.py \
        --project-path /path/to/project \
        --config /path/to/deprecated-imports.json
"""

import argparse
import json
import os
import re
import sys
from datetime import date


def load_config(config_path: str) -> list:
    """Load the deprecated imports configuration."""
    with open(config_path, "r") as f:
        return json.load(f)


def filter_active_entries(config_entries: list) -> list:
    """Return only entries whose enforcement deadline has already passed.

    Entries with enforcement_status=already_enforced are always active.
    Entries with a deadline_iso are active only if that date <= today.
    Entries with neither field are always active.
    """
    today = date.today()
    active = []
    skipped = []

    for entry in config_entries:
        if entry.get("enforcement_status") == "already_enforced":
            active.append(entry)
        elif "deadline_iso" in entry:
            deadline = date.fromisoformat(entry["deadline_iso"])
            if deadline <= today:
                active.append(entry)
            else:
                skipped.append(entry)
        else:
            active.append(entry)

    if skipped:
        print(f"Skipping {len(skipped)} rule(s) whose deadline has not yet passed (today: {today}):")
        for e in skipped:
            print(f"  - {e['deprecated']} (deadline: {e['deadline_iso']})")
        print()

    return active


def should_exclude(line: str, entry: dict) -> bool:
    """Check if a line matches the exclude pattern (e.g., already migrated to v3)."""
    exclude = entry.get("exclude_pattern")
    if exclude and exclude in line:
        return True
    return False


def migrate_imports_in_file(file_path: str, config_entries: list) -> dict:
    """Migrate deprecated imports in a single Java file.

    Returns a dict with counts: {"replaced": N, "extra_added": N, "code_replaced": N}
    """
    with open(file_path, "r", encoding="utf-8") as f:
        original_text = f.read()

    updated_text = original_text
    stats = {"replaced": 0, "extra_added": 0, "code_replaced": 0}

    for entry in config_entries:
        deprecated = entry["deprecated"]
        replacement = entry["replacement"]

        # Find all import lines matching the deprecated pattern
        lines = updated_text.split("\n")
        new_lines = []
        imports_added = set()

        for line in lines:
            stripped = line.strip()

            # Check if this line is a deprecated import
            if stripped.startswith("import ") and deprecated in stripped and not should_exclude(stripped, entry):
                # Replace the deprecated package prefix with the new one
                new_line = line.replace(deprecated, replacement)
                new_lines.append(new_line)
                stats["replaced"] += 1

                old_import = stripped.rstrip(";").replace("import ", "").strip()
                new_import = old_import.replace(deprecated, replacement)
                print(f"  {file_path}: {old_import} → {new_import}")

                # Add extra imports if configured (e.g., LoggerFactory for log4j migration)
                extra_imports = entry.get("extra_imports", [])
                for extra in extra_imports:
                    if extra not in imports_added:
                        new_lines.append(f"import {extra};")
                        imports_added.add(extra)
                        stats["extra_added"] += 1
                        print(f"  {file_path}: + added import {extra}")
            else:
                new_lines.append(line)

        updated_text = "\n".join(new_lines)

        # Apply code replacements if configured (e.g., Logger.getLogger → LoggerFactory.getLogger)
        code_replacements = entry.get("code_replacements", [])
        for cr in code_replacements:
            find_str = cr["find"]
            replace_str = cr["replace"]
            if find_str in updated_text:
                count = updated_text.count(find_str)
                updated_text = updated_text.replace(find_str, replace_str)
                stats["code_replaced"] += count
                print(f"  {file_path}: code replacement '{find_str}' → '{replace_str}' ({count} occurrences)")

    # Remove duplicate imports that may have been introduced
    lines = updated_text.split("\n")
    seen_imports = set()
    deduped_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("import ") and stripped.endswith(";"):
            if stripped in seen_imports:
                continue
            seen_imports.add(stripped)
        deduped_lines.append(line)
    updated_text = "\n".join(deduped_lines)

    if updated_text != original_text:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(updated_text)
        return stats

    return {"replaced": 0, "extra_added": 0, "code_replaced": 0}


def main():
    parser = argparse.ArgumentParser(description="Migrate deprecated Java imports")
    parser.add_argument("--project-path", required=True, help="Path to the AEM project root")
    parser.add_argument("--config", required=True, help="Path to deprecated-imports.json")
    args = parser.parse_args()

    if not os.path.exists(args.project_path):
        print(f"ERROR: Project path not found: {args.project_path}")
        sys.exit(1)

    config_entries = load_config(args.config)
    config_entries = filter_active_entries(config_entries)
    print(f"Loaded {len(config_entries)} import migration rules (enforcement deadline passed).\n")

    total_files = 0
    total_replaced = 0
    total_extra = 0
    total_code = 0

    for root_dir, _, files in os.walk(args.project_path):
        # Skip target directories, node_modules, .git
        if any(skip in root_dir for skip in ["/target/", "/node_modules/", "/.git/"]):
            continue

        for file in files:
            if not file.endswith(".java"):
                continue

            file_path = os.path.join(root_dir, file)
            stats = migrate_imports_in_file(file_path, config_entries)

            if stats["replaced"] > 0 or stats["extra_added"] > 0 or stats["code_replaced"] > 0:
                total_files += 1
                total_replaced += stats["replaced"]
                total_extra += stats["extra_added"]
                total_code += stats["code_replaced"]

    print(f"\n=== Import Migration Summary ===")
    print(f"Files modified:      {total_files}")
    print(f"Imports replaced:    {total_replaced}")
    print(f"Extra imports added: {total_extra}")
    print(f"Code replacements:   {total_code}")

    if total_files == 0:
        print("No deprecated imports found.")


if __name__ == "__main__":
    main()
