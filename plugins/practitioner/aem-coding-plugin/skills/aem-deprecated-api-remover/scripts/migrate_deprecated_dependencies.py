#!/usr/bin/env python3
"""
Deprecated Maven dependency migration script.

Updates, replaces, or removes deprecated dependencies in pom.xml files based on
a JSON configuration. Handles direct version strings and property-referenced versions.

Actions supported:
  - "remove": Removes the entire <dependency> block
  - "update_version": Bumps the version to a specified value
  - "replace": Changes groupId, artifactId, and/or version

Usage:
    python3 migrate_deprecated_dependencies.py \
        --project-path /path/to/project \
        --config /path/to/deprecated-dependencies.json
"""

import argparse
import json
import os
import re
import sys
import fnmatch
from datetime import date


def load_config(config_path: str) -> list:
    """Load the deprecated dependencies configuration."""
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
            m = e["match"]
            print(f"  - {m['groupId']}:{m['artifactId']} (deadline: {e['deadline_iso']})")
        print()

    return active


def matches_artifact(actual: str, pattern: str) -> bool:
    """Check if an artifact ID matches a pattern (supports * wildcard)."""
    if "*" in pattern:
        return fnmatch.fnmatch(actual, pattern)
    return actual == pattern


def remove_dependency_block(text: str, group_id: str, artifact_id: str) -> tuple:
    """Remove an entire <dependency> block matching groupId and artifactId.

    Returns (updated_text, count_removed).
    """
    # Match the full <dependency>...</dependency> block containing both groupId and artifactId
    pattern = (
        r"[ \t]*<dependency>\s*"
        r"<groupId>\s*" + re.escape(group_id) + r"\s*</groupId>\s*"
        r"<artifactId>\s*" + re.escape(artifact_id) + r"\s*</artifactId>"
        r".*?</dependency>\s*\n?"
    )
    updated, count = re.subn(pattern, "", text, flags=re.DOTALL)

    if count == 0:
        # Try reverse order (artifactId before groupId)
        pattern = (
            r"[ \t]*<dependency>\s*"
            r"<artifactId>\s*" + re.escape(artifact_id) + r"\s*</artifactId>\s*"
            r"<groupId>\s*" + re.escape(group_id) + r"\s*</groupId>"
            r".*?</dependency>\s*\n?"
        )
        updated, count = re.subn(pattern, "", text, flags=re.DOTALL)

    return updated, count


def update_version_in_dependency(text: str, group_id: str, artifact_id: str, new_version: str) -> tuple:
    """Update the version of a dependency. Handles both direct and property-referenced versions.

    Returns (updated_text, count_updated).
    """
    total_updates = 0

    # Find dependencies with direct version
    dep_pattern = (
        r"(<dependency>\s*"
        r"<groupId>\s*" + re.escape(group_id) + r"\s*</groupId>\s*"
        r"<artifactId>\s*" + re.escape(artifact_id) + r"\s*</artifactId>\s*"
        r"<version>\s*)(.*?)(\s*</version>)"
    )

    def version_replacer(match):
        nonlocal total_updates, text
        old_version = match.group(2).strip()

        # Property reference — update the property value instead
        if old_version.startswith("${") and old_version.endswith("}"):
            prop_name = old_version[2:-1]
            prop_pattern = rf"(<{prop_name}>)\s*(.*?)\s*(</{prop_name}>)"

            def prop_replacer(pm):
                nonlocal total_updates
                if pm.group(2).strip() != new_version:
                    total_updates += 1
                    print(f"    Updating property {prop_name}: {pm.group(2).strip()} → {new_version}")
                    return f"{pm.group(1)}{new_version}{pm.group(3)}"
                return pm.group(0)

            text = re.sub(prop_pattern, prop_replacer, text)
            return match.group(0)  # Don't change the ${} reference itself

        # Direct version string
        if old_version != new_version:
            total_updates += 1
            print(f"    Updating version: {old_version} → {new_version}")
            return f"{match.group(1)}{new_version}{match.group(3)}"
        return match.group(0)

    text, _ = re.subn(dep_pattern, version_replacer, text, flags=re.DOTALL)
    return text, total_updates


def replace_dependency(text: str, old_gid: str, old_aid: str, new_gid: str, new_aid: str, new_version: str) -> tuple:
    """Replace a dependency's groupId, artifactId, and version.

    Returns (updated_text, count_replaced).
    """
    count = 0

    # Replace groupId
    gid_pattern = (
        r"(<dependency>\s*<groupId>\s*)" + re.escape(old_gid) + r"(\s*</groupId>\s*"
        r"<artifactId>\s*" + re.escape(old_aid) + r"\s*</artifactId>)"
    )

    def gid_replacer(match):
        nonlocal count
        count += 1
        return f"{match.group(1)}{new_gid}{match.group(2)}"

    text = re.sub(gid_pattern, gid_replacer, text, flags=re.DOTALL)

    if count > 0:
        # Replace artifactId
        aid_pattern = (
            r"(<groupId>\s*" + re.escape(new_gid) + r"\s*</groupId>\s*"
            r"<artifactId>\s*)" + re.escape(old_aid) + r"(\s*</artifactId>)"
        )
        text = re.sub(aid_pattern, rf"\g<1>{new_aid}\2", text, flags=re.DOTALL)

        # Update version if present
        if new_version:
            text, _ = update_version_in_dependency(text, new_gid, new_aid, new_version)

    return text, count


def add_dependency_to_pom(text: str, group_id: str, artifact_id: str, version: str) -> str:
    """Add a new dependency inside the first <dependencies> block."""
    new_dep = (
        f"\n        <dependency>\n"
        f"            <groupId>{group_id}</groupId>\n"
        f"            <artifactId>{artifact_id}</artifactId>\n"
        f"            <version>{version}</version>\n"
        f"        </dependency>"
    )

    # Check if dependency already exists
    if f"<artifactId>{artifact_id}</artifactId>" in text:
        return text

    # Add before the first </dependencies>
    text = text.replace("</dependencies>", f"{new_dep}\n    </dependencies>", 1)
    return text


def process_pom(pom_path: str, config_entries: list) -> dict:
    """Process a single pom.xml file.

    Returns dict with counts per action type.
    """
    with open(pom_path, "r", encoding="utf-8") as f:
        original_text = f.read()

    text = original_text
    stats = {"removed": 0, "updated": 0, "replaced": 0, "added": 0}

    for entry in config_entries:
        match = entry["match"]
        group_id = match["groupId"]
        artifact_id = match["artifactId"]
        action = entry["action"]

        # Check if this pom even references the artifact
        if artifact_id == "*":
            if group_id not in text:
                continue
        else:
            if artifact_id not in text:
                continue

        print(f"  {pom_path}: Processing {group_id}:{artifact_id} (action: {action})")

        if action == "remove":
            if artifact_id == "*":
                # Wildcard: find all artifactIds under this groupId
                aid_pattern = rf"<groupId>\s*{re.escape(group_id)}\s*</groupId>\s*<artifactId>\s*(.*?)\s*</artifactId>"
                aids_found = re.findall(aid_pattern, text, flags=re.DOTALL)
                for aid in aids_found:
                    text, count = remove_dependency_block(text, group_id, aid)
                    stats["removed"] += count
                    if count > 0:
                        print(f"    Removed {group_id}:{aid}")
            else:
                text, count = remove_dependency_block(text, group_id, artifact_id)
                stats["removed"] += count
                if count > 0:
                    print(f"    Removed {group_id}:{artifact_id}")

        elif action == "update_version":
            new_version = entry["new_version"]
            text, count = update_version_in_dependency(text, group_id, artifact_id, new_version)
            stats["updated"] += count

        elif action == "replace":
            new_gid = entry.get("new_groupId", group_id)
            new_aid = entry.get("new_artifactId", artifact_id)
            new_ver = entry.get("new_version", "")
            text, count = replace_dependency(text, group_id, artifact_id, new_gid, new_aid, new_ver)
            stats["replaced"] += count
            if count > 0:
                print(f"    Replaced with {new_gid}:{new_aid}:{new_ver}")

            # Add extra dependencies if configured
            for extra_dep in entry.get("add_dependencies", []):
                text = add_dependency_to_pom(text, extra_dep["groupId"], extra_dep["artifactId"], extra_dep["version"])
                stats["added"] += 1
                print(f"    Added dependency {extra_dep['groupId']}:{extra_dep['artifactId']}:{extra_dep['version']}")

    if text != original_text:
        with open(pom_path, "w", encoding="utf-8") as f:
            f.write(text)

    return stats


def main():
    parser = argparse.ArgumentParser(description="Migrate deprecated Maven dependencies")
    parser.add_argument("--project-path", required=True, help="Path to the AEM project root")
    parser.add_argument("--config", required=True, help="Path to deprecated-dependencies.json")
    args = parser.parse_args()

    if not os.path.exists(os.path.join(args.project_path, "pom.xml")):
        print(f"ERROR: pom.xml not found at {args.project_path}")
        sys.exit(1)

    config_entries = load_config(args.config)
    config_entries = filter_active_entries(config_entries)
    print(f"Loaded {len(config_entries)} dependency migration rules (enforcement deadline passed).\n")

    total_files = 0
    total_stats = {"removed": 0, "updated": 0, "replaced": 0, "added": 0}

    for root_dir, _, files in os.walk(args.project_path):
        if any(skip in root_dir for skip in ["/target/", "/node_modules/", "/.git/"]):
            continue

        for file in files:
            if file != "pom.xml":
                continue

            pom_path = os.path.join(root_dir, file)
            stats = process_pom(pom_path, config_entries)

            if any(v > 0 for v in stats.values()):
                total_files += 1
                for k in total_stats:
                    total_stats[k] += stats[k]

    print(f"\n=== Dependency Migration Summary ===")
    print(f"POM files modified:       {total_files}")
    print(f"Dependencies removed:     {total_stats['removed']}")
    print(f"Versions updated:         {total_stats['updated']}")
    print(f"Dependencies replaced:    {total_stats['replaced']}")
    print(f"Dependencies added:       {total_stats['added']}")

    if total_files == 0:
        print("No deprecated dependencies found in pom.xml files.")


if __name__ == "__main__":
    main()
