#
# Copyright (c) 2025-2026 Ricardo do Canto
#
# This file is part of the EnduranceTrio Tracker project.
#
# Licensed under the Functional Software License (FSL), Version 1.1, ALv2 Future License
# (the "License");
#
# You may not use this file except in compliance with the License. You may obtain a copy
# of the License at https://fsl.software/
#
# THE SOFTWARE IS PROVIDED "AS IS" AND WITHOUT WARRANTIES OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING WITHOUT LIMITATION WARRANTIES OF FITNESS FOR A PARTICULAR
# PURPOSE, MERCHANTABILITY, TITLE OR NON-INFRINGEMENT.
#
# IN NO EVENT WILL WE HAVE ANY LIABILITY TO YOU ARISING OUT OF OR RELATED TO THE
# SOFTWARE, INCLUDING INDIRECT, SPECIAL, INCIDENTAL OR CONSEQUENTIAL DAMAGES,
# EVEN IF WE HAVE BEEN INFORMED OF THEIR POSSIBILITY IN ADVANCE.
#

import json
import re
import sys
from pathlib import Path

SCAN_FILES = {
    "fs": ("trivy-fs.sarif", "Trivy filesystem and configuration"),
    "image": ("trivy-image.sarif", "Trivy Docker image"),
}


def resolve_scan(argv):
    """Return the SARIF path and title for the scan key passed on the command line."""
    scan = argv[1] if len(argv) == 2 else ""
    if scan == "fs":
        sarif_name, title = SCAN_FILES["fs"]
    elif scan == "image":
        sarif_name, title = SCAN_FILES["image"]
    else:
        raise SystemExit("usage: trivy-summary.py fs|image")
    root = Path(__file__).resolve().parents[2]
    return root / sarif_name, title


def render_report(sarif_path, title):
    lines = [f"### {title}", ""]
    try:
        with open(sarif_path, encoding="utf-8") as handle:
            run = json.load(handle)["runs"][0]
    except (OSError, ValueError, KeyError, IndexError):
        lines.append("No Trivy SARIF report was produced; the scan step failed before reporting.")
        return "\n".join(lines) + "\n"
    rules = {rule["id"]: rule for rule in run["tool"]["driver"].get("rules", [])}
    results = run.get("results", [])
    if not results:
        lines.append("No HIGH or CRITICAL findings.")
        return "\n".join(lines) + "\n"
    lines += ["| Severity | Rule | Location | Finding |", "|---|---|---|---|"]
    for result in results:
        text = result["message"]["text"]
        match = re.search(r"Severity: (\w+)", text)
        severity = match.group(1) if match else result.get("level", "")
        rule_id = result.get("ruleId", "")
        rule = rules.get(rule_id, {})
        finding = rule.get("shortDescription", {}).get("text", rule.get("name", rule_id))
        physical = result["locations"][0]["physicalLocation"]
        location = physical["artifactLocation"]["uri"]
        start_line = physical.get("region", {}).get("startLine")
        if start_line:
            location = f"{location}:{start_line}"
        cells = [severity, rule_id, location, finding]
        lines.append("| " + " | ".join(cell.replace("|", "\\|") for cell in cells) + " |")
    return "\n".join(lines) + "\n"


def main():
    sarif_path, title = resolve_scan(sys.argv)
    print(render_report(sarif_path, title), end="")


if __name__ == "__main__":
    main()
