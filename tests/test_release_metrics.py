"""scripts/release_metrics.py: a release's measurements as control-tower's metrics.json (format v1)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parent.parent
# A copy of jan-ru/control-tower's schema/metrics.v1.schema.json, at its commit 13a92de.
SCHEMA = json.loads((Path(__file__).parent / "data" / "metrics.v1.schema.json").read_text(encoding="utf-8"))

_spec = importlib.util.spec_from_file_location("release_metrics", ROOT / "scripts" / "release_metrics.py")
assert _spec and _spec.loader
rm = importlib.util.module_from_spec(_spec)
sys.modules["release_metrics"] = rm
_spec.loader.exec_module(rm)

SHA = "0123456789abcdef0123456789abcdef01234567"
RUN = "https://github.com/jan-ru/businessglossary/actions/runs/1"
NOW = "2026-12-07T10:00:00+00:00"

JUNIT = """<?xml version="1.0" encoding="utf-8"?>
<testsuites name="pytest tests">
  <testsuite name="pytest" errors="{errors}" failures="{failures}" skipped="{skipped}" tests="{tests}" time="1.0"/>
</testsuites>
"""

TY_CLEAN = "All checks passed!\n"
TY_ERRORS = (
    "a.py:1:10: error[invalid-assignment] Object is not assignable\n"
    "a.py:3:1: warning[undefined-reveal] used without importing it\n"
    "b.py:7:2: error[unresolved-import] Cannot resolve import\n"
    "Found 3 diagnostics\n"
)


def _inputs(tmp_path: Path, *, tests=77, failures=0, errors=0, skipped=1, ruff=(), ty=TY_CLEAN) -> dict[str, Path]:
    junit = tmp_path / "junit.xml"
    junit.write_text(JUNIT.format(tests=tests, failures=failures, errors=errors, skipped=skipped), encoding="utf-8")
    cov = tmp_path / "coverage.json"
    cov.write_text(json.dumps({"totals": {"percent_covered": 93.456789}}), encoding="utf-8")
    ruff_out = tmp_path / "ruff.json"
    ruff_out.write_text(json.dumps([{"code": c} for c in ruff]), encoding="utf-8")
    ty_out = tmp_path / "ty.txt"
    ty_out.write_text(ty, encoding="utf-8")
    return {"junit": junit, "coverage": cov, "ruff": ruff_out, "ty": ty_out}


def _main(tmp_path: Path, files: dict[str, Path], gates: list[str], *extra: str) -> dict:
    out = tmp_path / "metrics.json"
    args = [
        "--repo", "jan-ru/businessglossary",
        "--ref", "refs/tags/v0.1.2",
        "--commit", SHA,
        "--run-url", RUN,
        "--measured-at", NOW,
        "--out", str(out),
    ]  # fmt: skip
    for name, path in files.items():
        args += [f"--{name}", str(path)]
    for gate in gates:
        args += ["--gate", gate]
    assert rm.main([*args, *extra]) == 0
    return json.loads(out.read_text(encoding="utf-8"))


GREEN = ["ruff check=0", "ruff format=0", "ty=0", "pytest=0"]


def test_a_clean_release(tmp_path):
    data = _main(tmp_path, _inputs(tmp_path), GREEN)
    jsonschema.validate(data, SCHEMA)
    assert data == {
        "schema_version": 1,
        "repo": "jan-ru/businessglossary",
        "commit": SHA,
        "ref": "refs/tags/v0.1.2",
        "measured_at": NOW,
        "source": {"run_url": RUN},
        "quality": {
            "coverage_pct": 93.5,
            "lint_errors": 0,
            "type_errors": 0,
            "tests": {"passed": 76, "failed": 0, "skipped": 1},
        },
        "gates": [
            {"name": "ruff check", "passed": True},
            {"name": "ruff format", "passed": True},
            {"name": "ty", "passed": True},
            {"name": "pytest", "passed": True},
        ],
    }


def test_failures_are_reported_not_hidden(tmp_path):
    files = _inputs(tmp_path, tests=10, failures=2, errors=1, skipped=0, ruff=("E501", "F401"), ty=TY_ERRORS)
    data = _main(tmp_path, files, ["ruff check=1", "ruff format=0", "ty=1", "pytest=1"])
    jsonschema.validate(data, SCHEMA)
    assert data["quality"] == {
        "coverage_pct": 93.5,
        "lint_errors": 2,
        "type_errors": 2,
        "tests": {"passed": 7, "failed": 3, "skipped": 0},
    }
    assert [g["passed"] for g in data["gates"]] == [False, True, False, False]


def test_what_was_not_measured_is_left_out(tmp_path):
    # pytest died before writing its reports: no tests, no coverage; the gate still says it failed.
    files = _inputs(tmp_path)
    del files["junit"], files["coverage"]
    data = _main(tmp_path, files, ["ruff check=0", "pytest=2"])
    jsonschema.validate(data, SCHEMA)
    assert data["quality"] == {"lint_errors": 0, "type_errors": 0}
    assert data["gates"][-1] == {"name": "pytest", "passed": False}


def test_nothing_measured_still_validates(tmp_path):
    data = _main(tmp_path, {}, [])
    jsonschema.validate(data, SCHEMA)
    assert "quality" not in data and "gates" not in data


def test_a_missing_report_file_counts_as_not_measured(tmp_path):
    data = _main(tmp_path, {"junit": tmp_path / "absent.xml"}, GREEN)
    assert "quality" not in data


def test_measured_at_defaults_to_now_in_utc(tmp_path):
    out = tmp_path / "m.json"
    rm.main(["--repo", "a/b", "--ref", "refs/tags/v1", "--commit", SHA, "--out", str(out)])
    data = json.loads(out.read_text(encoding="utf-8"))
    jsonschema.validate(data, SCHEMA)
    assert data["measured_at"].endswith("+00:00")
    assert "source" not in data


@pytest.mark.parametrize(
    "bad",
    [
        ["--commit", "abc"],
        ["--ref", "v0.1.2"],
        ["--repo", "businessglossary"],
        ["--gate", "pytest"],
        ["--gate", "pytest=x"],
    ],
)
def test_bad_arguments_are_refused(tmp_path, bad):
    base = {"--repo": "a/b", "--ref": "refs/tags/v1", "--commit": SHA, "--out": str(tmp_path / "m.json")}
    args = [x for k, v in base.items() if k not in bad for x in (k, v)]
    with pytest.raises(SystemExit) as exc:
        rm.main([*args, *bad])
    assert exc.value.code == 2
    assert not (tmp_path / "m.json").exists()


def test_an_unreadable_report_counts_as_not_measured(tmp_path, capsys):
    files = _inputs(tmp_path)
    files["junit"].write_text("<testsuite", encoding="utf-8")  # cut short
    files["coverage"].write_text("{}", encoding="utf-8")  # no totals
    files["ruff"].write_text("", encoding="utf-8")  # ruff crashed
    files["ty"].write_text("a.py:1:1: error[x] y\n", encoding="utf-8")  # no summary: ty stopped
    data = _main(tmp_path, files, GREEN)
    jsonschema.validate(data, SCHEMA)
    assert "quality" not in data
    assert capsys.readouterr().err.count("not measured") == 4
