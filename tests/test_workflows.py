"""The CI and release workflows and the package's Python floor, read as data."""

import json
import tomllib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"


def workflow(name: str) -> dict:
    data = yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))
    data["on"] = data.pop(True, data.get("on"))  # YAML 1.1 reads the key `on` as true
    return data


def runs(job: dict) -> list[str]:
    return [step["run"] for step in job["steps"] if "run" in step]


def test_the_package_needs_python_3_14_or_later():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["requires-python"] == ">=3.14"


def test_ci_runs_ruff_ruff_format_ty_deptry_and_pytest_on_python_3_14_and_3_15_with_the_locked_dependencies():
    ci = workflow("main.yml")
    assert set(ci["on"]) == {"push", "pull_request"}
    test = ci["jobs"]["test"]
    assert test["strategy"]["matrix"]["python-version"] == ["3.14", "3.15"]
    assert runs(test) == [
        "uv sync --locked",
        "uv run ruff check",
        "uv run ruff format --check",
        "uv run ty check",
        "uv run deptry .",
        "uv run pytest",
    ]


def test_ci_checks_the_site_on_node_26_with_the_locked_dependencies():
    ui = workflow("main.yml")["jobs"]["ui"]
    assert ui["defaults"]["run"]["working-directory"] == "ui"
    node = next(s for s in ui["steps"] if s.get("uses", "").startswith("actions/setup-node@"))
    assert node["with"] == {"node-version-file": "ui/.nvmrc"}
    assert (ROOT / "ui" / ".nvmrc").read_text(encoding="utf-8").strip() == "26"
    assert runs(ui) == [
        "npm install --global --ignore-scripts corepack@0.37.0",
        "corepack enable",
        "pnpm install --frozen-lockfile",
        "pnpm check",
    ]
    check = json.loads((ROOT / "ui" / "package.json").read_text(encoding="utf-8"))["scripts"]["check"]
    assert check.index("svelte-check") < check.index("vite build") < check.index("vitest run")


def test_ci_checks_that_every_file_belongs_to_a_feature_and_every_citation_exists():
    features = workflow("main.yml")["jobs"]["features"]
    checker = next(s for s in features["steps"] if s.get("uses", "").startswith("jan-ru/control-tower@"))
    assert len(checker["uses"].split("@")[1]) == 40  # control-tower's released action, pinned to a commit
    assert runs(features) == []  # the action runs the check; nothing else does
    assert "if" not in features  # on every push and pull request


def test_every_pull_request_s_commits_are_scanned_for_secrets():
    secrets = workflow("main.yml")["jobs"]["secrets"]
    assert secrets["if"] == "github.event_name == 'pull_request'"
    assert secrets["steps"][0]["with"]["fetch-depth"] == 0
    scan = next(s for s in secrets["steps"] if s.get("uses", "").startswith("jan-ru/.github/actions/gitleaks@"))
    assert scan["with"] == {
        "scan": "commits",
        "base": "${{ github.event.pull_request.base.sha }}",
        "head": "${{ github.event.pull_request.head.sha }}",
    }
    assert "continue-on-error" not in scan  # a finding fails the check


def test_a_published_release_gets_its_pdf_metrics_and_sbom_attached():
    assets = workflow("release-assets.yml")
    assert assets["on"]["release"] == {"types": ["published"]}
    uploads = {
        name: [r for r in runs(job) if r.startswith("gh release upload")] for name, job in assets["jobs"].items()
    }
    assert uploads == {
        "pdf": ['gh release upload "$TAG" "businessglossary-$TAG.pdf" --clobber'],
        "scorecard": [],
        "metrics": ['gh release upload "$TAG" metrics.json --clobber'],
        "sbom": ['gh release upload "$TAG" sbom.cdx.json --clobber'],
    }


def test_the_metrics_job_keeps_running_after_a_failed_gate_scorecard_run_or_secrets_scan():
    metrics = workflow("release-assets.yml")["jobs"]["metrics"]
    assert metrics["needs"] == "scorecard"
    assert metrics["if"] == "${{ !cancelled() }}"  # runs when the scorecard job failed
    steps = {s.get("id") or s.get("name") or s.get("uses"): s for s in metrics["steps"]}
    assert steps["secrets"]["continue-on-error"] is True
    assert steps["Fetch the Scorecard result, if there is one"]["continue-on-error"] is True
    measure = steps["Measure the code at the tag"]["run"]
    gates_start, gates_end = measure.index("set +e"), measure.index("set -e")
    for gate in ("ruff_check=$?", "ruff_format=$?", "ty=$?", "pytest=$?"):
        assert gates_start < measure.index(gate) < gates_end, gate
    for gate in ('"ruff check=$ruff_check"', '"ruff format=$ruff_format"', '"ty=$ty"', '"pytest=$pytest"'):
        assert f"--gate {gate}" in measure


def test_the_metrics_job_reports_deptry_as_a_gate_only_for_a_tag_that_has_it():
    metrics = workflow("release-assets.yml")["jobs"]["metrics"]
    measure = next(s for s in metrics["steps"] if s.get("name") == "Measure the code at the tag")["run"]
    gates_start, gates_end = measure.index("set +e"), measure.index("set -e")
    # A tag from before deptry was added has no deptry in its lockfile: the gate is left out, not failed.
    check = measure.index("if uv run --no-sync deptry --version")
    assert (
        gates_start < check < measure.index('uv run --no-sync deptry .; deptry_gate=(--gate "deptry=$?")') < gates_end
    )
    assert '"${deptry_gate[@]}"' in measure


def test_the_daily_report_is_control_tower_s_shared_workflow_which_may_only_read():
    report = workflow("report.yml")
    assert set(report["on"]) == {"schedule", "workflow_dispatch"}
    assert report["permissions"] == {"actions": "read", "contents": "read", "id-token": "write", "issues": "read"}
    assert list(report["jobs"]) == ["report"]
    assert set(report["jobs"]["report"]) == {"uses"}  # no secret, no input and no right of its own
    called, commit = report["jobs"]["report"]["uses"].split("@")
    assert called == "jan-ru/control-tower/.github/workflows/repository-report.yml"
    assert len(commit) == 40
