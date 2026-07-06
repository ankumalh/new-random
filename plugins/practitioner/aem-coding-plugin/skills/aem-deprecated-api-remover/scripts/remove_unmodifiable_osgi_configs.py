#!/usr/bin/env python3
"""
Unmodifiable OSGi configuration removal script.

Scans for OSGi configuration files whose PIDs are unmodifiable in AEM as a Cloud Service.
These configs have no effect and should be removed from the repository.

Supports file formats:
  - .cfg.json (Sling OSGi Config JSON)
  - .cfg (Apache Felix Config Admin)
  - .config (Apache Felix Config Admin)
  - .xml (Sling OSGi Config XML — checks for matching PID in filename or content)

The script identifies files by two methods:
  1. Filename-based: The file is named after the PID (e.g., org.apache.sling.commons.log.LogManager.cfg.json)
  2. Content-based: The file contains a reference to the PID

Usage:
    python3 remove_unmodifiable_osgi_configs.py \
        --project-path /path/to/project \
        --config /path/to/unmodifiable-osgi-configs.json
"""

import argparse
import json
import os
import sys


OSGI_EXTENSIONS = (".cfg.json", ".cfg", ".config", ".xml")


def load_config(config_path: str) -> list:
    """Load the unmodifiable OSGi configs list."""
    with open(config_path, "r") as f:
        return json.load(f)


def get_osgi_config_dirs(project_path: str) -> list:
    """Find directories likely to contain OSGi configurations."""
    config_dirs = []
    for root_dir, dirs, _ in os.walk(project_path):
        if any(skip in root_dir for skip in ["/target/", "/node_modules/", "/.git/"]):
            continue
        # OSGi configs live under config/, config.*, ui.config/, etc.
        dir_name = os.path.basename(root_dir)
        if dir_name.startswith("config") or "osgiconfig" in dir_name.lower():
            config_dirs.append(root_dir)
    return config_dirs


def file_matches_pid(file_path: str, pid: str) -> bool:
    """Check if a file matches a PID by filename or content."""
    filename = os.path.basename(file_path)

    # Filename-based match: org.apache.sling.commons.log.LogManager.cfg.json
    # Also handles factory configs: org.apache.sling.commons.log.LogManager-mylogger.cfg.json
    if filename.startswith(pid) or filename.startswith(pid + "-"):
        return True

    # Content-based match: check if the file references the PID
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        if pid in content:
            return True
    except (IOError, OSError):
        pass

    return False


def scan_and_remove(project_path: str, config_entries: list, dry_run: bool = False) -> dict:
    """Scan for and remove unmodifiable OSGi config files.

    Returns dict with counts and details.
    """
    results = {"removed": [], "skipped": []}

    for root_dir, _, files in os.walk(project_path):
        if any(skip in root_dir for skip in ["/target/", "/node_modules/", "/.git/"]):
            continue

        for file in files:
            file_path = os.path.join(root_dir, file)

            # Check if this is an OSGi config file
            is_osgi = any(file.endswith(ext) for ext in OSGI_EXTENSIONS)
            if not is_osgi:
                continue

            # Check against each unmodifiable PID
            for entry in config_entries:
                pid = entry["pid"]

                if file_matches_pid(file_path, pid):
                    relative_path = os.path.relpath(file_path, project_path)
                    status = entry.get("status", "unknown")
                    notes = entry.get("notes", "")

                    print(f"  FOUND: {relative_path}")
                    print(f"    PID: {pid}")
                    print(f"    Status: {status}")
                    print(f"    Notes: {notes}")

                    if dry_run:
                        print(f"    Action: Would remove (dry run)")
                        results["skipped"].append({"path": relative_path, "pid": pid, "reason": "dry_run"})
                    else:
                        try:
                            os.remove(file_path)
                            print(f"    Action: REMOVED")
                            results["removed"].append({"path": relative_path, "pid": pid})
                        except OSError as e:
                            print(f"    Action: FAILED to remove — {e}")
                            results["skipped"].append({"path": relative_path, "pid": pid, "reason": str(e)})

                    break  # File matched one PID, no need to check others

    return results


def main():
    parser = argparse.ArgumentParser(description="Remove unmodifiable OSGi configurations")
    parser.add_argument("--project-path", required=True, help="Path to the AEM project root")
    parser.add_argument("--config", required=True, help="Path to unmodifiable-osgi-configs.json")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be removed without deleting")
    args = parser.parse_args()

    if not os.path.exists(args.project_path):
        print(f"ERROR: Project path not found: {args.project_path}")
        sys.exit(1)

    config_entries = load_config(args.config)
    print(f"Loaded {len(config_entries)} unmodifiable OSGi PID rules.")
    if args.dry_run:
        print("DRY RUN — no files will be deleted.\n")
    else:
        print()

    results = scan_and_remove(args.project_path, config_entries, dry_run=args.dry_run)

    print(f"\n=== OSGi Config Removal Summary ===")
    print(f"Files removed:  {len(results['removed'])}")
    print(f"Files skipped:  {len(results['skipped'])}")

    if len(results["removed"]) == 0 and len(results["skipped"]) == 0:
        print("No unmodifiable OSGi configurations found.")

    for item in results["removed"]:
        print(f"  - Removed: {item['path']} (PID: {item['pid']})")

    for item in results["skipped"]:
        print(f"  - Skipped: {item['path']} (PID: {item['pid']}, reason: {item['reason']})")


if __name__ == "__main__":
    main()
