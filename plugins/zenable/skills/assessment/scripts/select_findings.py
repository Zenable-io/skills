# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Keep only the `zenable check` findings attributed to selected requirements.

For an assessment of one requirement, or a subset. The full report stays
untouched next to the output, so what was left out can always be audited.

Usage:
    uv run --script select_findings.py \\
        --report <workspace/evidence/findings/zenable-check.json> \\
        --requirement <requirement-id> [--requirement <requirement-id> ...] \\
        --out <workspace/evidence/findings/zenable-check.selected.json>

A requirement ID may be the family ID (stable across versions) or the ID of one
version. Each finding names both in ``influenced_by_requirements``.

The output says how many findings each selected requirement has, zeros
included. Zero means "nothing was reported", NOT "this requirement passed": the
report does not say which requirements were evaluated against which file. Checks
that were skipped or errored are carried into ``incomplete`` for that reason. A
file's own status cannot show this: it reads PASS even when a check errored.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ATTRIBUTION = "influenced_by_requirements"
# Any other check status means that check reached no verdict on the file.
COMPLETED_STATUSES = {"pass", "fail", "warning"}


class ReportError(ValueError):
    """The report is not the JSON document `zenable check` writes."""


def select(report: dict, requirement_ids: list[str], source: str) -> dict:
    """Return the findings attributed to any of ``requirement_ids``."""
    if not isinstance(report, dict) or not isinstance(report.get("files"), list):
        raise ReportError("no `files` list; is this `zenable check --format json` output?")

    selected = list(dict.fromkeys(requirement_ids))
    counts = dict.fromkeys(selected, 0)
    kept: list[dict] = []
    unfinished: list[dict] = []
    total = unattributed = 0

    for file in report["files"]:
        for check in file.get("checks") or []:
            status = str(check.get("status", ""))
            if status.lower() not in COMPLETED_STATUSES:
                unfinished.append(
                    {
                        "path": file.get("path", ""),
                        "check": check.get("name", ""),
                        "status": status,
                    }
                )
            for finding in check.get("findings") or []:
                total += 1
                attribution = finding.get(ATTRIBUTION) or {}
                if not attribution:
                    unattributed += 1
                    continue
                ids = {*attribution.keys(), *attribution.values()}
                matched = [rid for rid in selected if rid in ids]
                if not matched:
                    continue
                for rid in matched:
                    counts[rid] += 1
                kept.append(
                    {
                        "path": file.get("path", ""),
                        "check": check.get("name", ""),
                        "requirementIds": matched,
                        **finding,
                    }
                )

    return {
        "source": source,
        "requirements": selected,
        "summary": {
            "findings_in_report": total,
            "findings_selected": len(kept),
            "findings_other_requirements": total - len(kept) - unattributed,
            "findings_without_requirement": unattributed,
            "by_requirement": counts,
        },
        "incomplete": {
            "unfinished_checks": unfinished,
            "skipped_checks": report.get("skipped_checks") or [],
            "errors": report.get("errors") or [],
        },
        "findings": kept,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--requirement", required=True, action="append", dest="requirements")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)

    if any(not rid.strip() for rid in args.requirements):
        parser.error("--requirement must not be empty")
    if args.out.resolve() == args.report.resolve():
        parser.error("--out must not overwrite --report")

    try:
        report = json.loads(args.report.read_text())
        payload = select(report, args.requirements, args.report.name)
    except (OSError, ValueError) as error:
        print(f"ERROR: {args.report}: {error}", file=sys.stderr)
        return 1

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2) + "\n")
    summary = payload["summary"]
    print(f"{summary['findings_selected']} of {summary['findings_in_report']} findings selected -> {args.out}")
    for rid, count in summary["by_requirement"].items():
        print(f"  {rid}: {count}")
    gaps = {name: len(items) for name, items in payload["incomplete"].items() if items}
    if gaps:
        print(f"WARN: the check did not finish everywhere, see `incomplete`: {gaps}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
