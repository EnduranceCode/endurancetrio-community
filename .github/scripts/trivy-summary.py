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
import os
import re
import sys

sarif_path, title = sys.argv[1], sys.argv[2]
lines = [f"### {title}", ""]
try:
    with open(sarif_path, encoding="utf-8") as handle:
        run = json.load(handle)["runs"][0]
except (OSError, ValueError, KeyError, IndexError):
    lines.append("No Trivy SARIF report was produced; the scan step failed before reporting.")
else:
    rules = {rule["id"]: rule for rule in run["tool"]["driver"].get("rules", [])}
    results = run.get("results", [])
    if not results:
        lines.append("No HIGH or CRITICAL findings.")
    else:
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
summary = "\n".join(lines) + "\n"
print(summary)
step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
if step_summary:
    with open(step_summary, "a", encoding="utf-8") as handle:
        handle.write(summary)
