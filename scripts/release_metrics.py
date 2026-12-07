"""A release's measurements as the metrics.json that jan-ru/control-tower collects (its format v1).

The release workflow runs the repository's own checks on the code at the tag and hands their
reports to this script::

    python scripts/release_metrics.py --repo jan-ru/businessglossary --ref refs/tags/v0.1.2 \\
        --commit <sha> --run-url <url> --junit junit.xml --coverage coverage.json \\
        --ruff ruff.json --ty ty.txt --gate "ruff check=0" --gate pytest=1 --out metrics.json

- ``--junit``: pytest's ``--junitxml`` report, for the passed, failed and skipped tests.
- ``--coverage``: coverage.py's JSON report (``--cov-report=json``), for the line coverage.
- ``--ruff``: ``ruff check --output-format json``, for the lint errors.
- ``--ty``: ``ty check --output-format concise``, for the type errors.
- ``--gate NAME=EXIT``: one of the repository's gates and its exit code; 0 passed.

A report that is not given, or not there, was not measured, and its fields are left out: the
format reads a missing field as not measured and 0 as measured and zero. Standard library only,
so it runs at any tag without that tag's dependencies.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path

REPO = re.compile(r"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$")
REF = re.compile(r"^refs/(heads|tags)/.+$")
COMMIT = re.compile(r"^[0-9a-f]{40}$")
GATE = re.compile(r"^(?P<name>.+)=(?P<code>-?[0-9]+)$")
TY_ERROR = re.compile(r"^\S.*:\d+:\d+: error\[")
TY_DONE = re.compile(r"^(All checks passed!|Found \d+ diagnostics?)$", re.MULTILINE)


class Unreadable(ValueError):
    """A report that is there but cannot be read: counted as not measured."""


def _read(path: Path | None) -> str | None:
    if path is None or not path.is_file():
        return None
    return path.read_text(encoding="utf-8")


def tests(junit: str) -> dict[str, int]:
    """Passed, failed and skipped, summed over the report's test suites. An error counts as failed."""
    root = ET.fromstring(junit)
    suites = [root] if root.tag == "testsuite" else root.iter("testsuite")
    total = failed = skipped = 0
    for suite in suites:
        total += int(suite.get("tests", 0))
        failed += int(suite.get("failures", 0)) + int(suite.get("errors", 0))
        skipped += int(suite.get("skipped", 0))
    return {"passed": total - failed - skipped, "failed": failed, "skipped": skipped}


def coverage(report: str) -> float:
    return round(float(json.loads(report)["totals"]["percent_covered"]), 1)


def lint_errors(report: str) -> int:
    found = json.loads(report)
    if not isinstance(found, list):
        raise Unreadable("ruff's JSON report is not a list")
    return len(found)


def type_errors(report: str) -> int:
    if not TY_DONE.search(report):  # ty stopped before its summary: no count to trust
        raise Unreadable("ty's output has no summary line")
    return sum(1 for line in report.splitlines() if TY_ERROR.match(line))


def metrics(
    *,
    repo: str,
    ref: str,
    commit: str,
    measured_at: str,
    run_url: str | None = None,
    junit: str | None = None,
    coverage_report: str | None = None,
    ruff_report: str | None = None,
    ty_report: str | None = None,
    gates: list[tuple[str, int]] | None = None,
) -> dict:
    data: dict = {"schema_version": 1, "repo": repo, "commit": commit, "ref": ref, "measured_at": measured_at}
    if run_url:
        data["source"] = {"run_url": run_url}
    quality: dict = {}
    for key, read, report in (
        ("coverage_pct", coverage, coverage_report),
        ("lint_errors", lint_errors, ruff_report),
        ("type_errors", type_errors, ty_report),
        ("tests", tests, junit),
    ):
        if report is None:
            continue
        try:
            quality[key] = read(report)
        except (ValueError, KeyError, TypeError, ET.ParseError) as e:  # Unreadable is a ValueError
            print(f"warning: {key} not measured: {e}", file=sys.stderr)
    if quality:
        data["quality"] = quality
    if gates:
        data["gates"] = [{"name": name, "passed": code == 0} for name, code in gates]
    return data


def _pattern(regex: re.Pattern[str], what: str):
    def check(value: str) -> str:
        if not regex.match(value):
            raise argparse.ArgumentTypeError(f"not a valid {what}: {value!r}")
        return value

    return check


def _gate(value: str) -> tuple[str, int]:
    m = GATE.match(value)
    if not m:
        raise argparse.ArgumentTypeError(f"a gate is NAME=EXIT_CODE, not {value!r}")
    return m["name"], int(m["code"])


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Write a release's metrics.json (control-tower format v1).")
    p.add_argument("--repo", required=True, type=_pattern(REPO, "owner/name"))
    p.add_argument("--ref", required=True, type=_pattern(REF, "refs/heads/... or refs/tags/... ref"))
    p.add_argument("--commit", required=True, type=_pattern(COMMIT, "full commit SHA"))
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--run-url")
    p.add_argument("--measured-at", help="RFC 3339; defaults to now, in UTC")
    p.add_argument("--junit", type=Path)
    p.add_argument("--coverage", type=Path)
    p.add_argument("--ruff", type=Path)
    p.add_argument("--ty", type=Path)
    p.add_argument("--gate", type=_gate, action="append", default=[])
    a = p.parse_args(argv)

    data = metrics(
        repo=a.repo,
        ref=a.ref,
        commit=a.commit,
        measured_at=a.measured_at or datetime.now(UTC).isoformat(timespec="seconds"),
        run_url=a.run_url,
        junit=_read(a.junit),
        coverage_report=_read(a.coverage),
        ruff_report=_read(a.ruff),
        ty_report=_read(a.ty),
        gates=a.gate,
    )
    a.out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
