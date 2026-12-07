# Scorecard and gitleaks from shared actions: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Two shared composite actions in `jan-ru/.github` (`actions/gitleaks`, `actions/scorecard`), and
businessglossary using them. This adds `security.scorecard` and `security.secrets_found` to its `metrics.json`, and
a pull request check for secrets.

**Architecture:** The actions install pinned, hash-checked binaries and wrap the same commands finance-tools runs
today. businessglossary calls them, pinned to a full commit SHA of `jan-ru/.github`. Its stdlib-only
`scripts/release_metrics.py` gains two options that write the `security` object.

**Tech Stack:** GitHub Actions composite actions, bash, jq, pytest (both repositories); Python 3.13+ standard
library; uv, ruff and ty in businessglossary.

**Spec:** `docs/superpowers/specs/2026-12-07-shared-security-actions-design.md`

## Global Constraints

- gitleaks **8.30.1**, `linux_x64`, SHA-256 `551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb`.
- Scorecard **5.7.0**, `linux_amd64`, SHA-256 `3b08ec0a8681806c3e744ec9210742a502c7d66f06f25523b70f7128738235d3`.
- Output stays redacted: `--redact` on every gitleaks call. No report is uploaded, and no secret value is printed.
- Action inputs reach shell scripts only through `env:`, never as `${{ }}` inside `run:`.
- Callers pin `jan-ru/.github/actions/<name>@<full 40-character SHA>`.
- A figure that was not measured is left out of `metrics.json`, never written as 0 (control-tower ADR-0003).
- businessglossary: ruff (line length 120), `ruff format`, ty, pytest; `scripts/release_metrics.py` stays standard
  library only.
- `jan-ru/.github` is changed in a separate clone at
  `/private/tmp/claude-501/s/137782835182/scratchpad/dotgithub`, on branch `feat/shared-security-actions`. Its PRs
  are squash-merged.
- businessglossary work is on branch `feat/security-measures` (it already holds the spec).
- Nothing is pushed, and no PR is opened or merged, without the user's go-ahead. Tasks 3 and 5 end at a checkpoint
  for this.

## Rulings on the spec

- **actionlint doesn't check `action.yml` files**, only workflows. The spec expected actionlint to cover both
  actions. Instead, Task 2 runs the gitleaks action's scan script, read from `action.yml`, against a stand-in
  `gitleaks`, the way `tests/test_release_workflow.py` runs `release.yml`'s scripts against a stand-in `gh`.
  Scorecard's only logic is `shape.jq`, which Task 1 tests.

## Files

`jan-ru/.github`:

| File | What it does |
|---|---|
| `actions/scorecard/action.yml` | Installs Scorecard, runs it, and shapes the result with `shape.jq` |
| `actions/scorecard/shape.jq` | Turns raw Scorecard JSON into ADR-0005's object |
| `actions/gitleaks/action.yml` | Installs gitleaks; `scan: tree` counts findings, `scan: commits` fails on any |
| `tests/test_scorecard_shape.py` | `shape.jq` against raw results |
| `tests/test_gitleaks_action.py` | The gitleaks scan script against a stand-in `gitleaks` |
| `tests/fake_gitleaks/gitleaks` | The stand-in |
| `docs/adr/0002-shared-security-actions.md`, `docs/adr/README.md` | ADR-0002 and its row in the index |

businessglossary:

| File | What it does |
|---|---|
| `scripts/release_metrics.py` | `--scorecard FILE`, `--secrets-found N` → `security` |
| `tests/test_release_metrics.py` | The new cases |
| `.gitleaks.toml` | Default rules, no allowlists |
| `.github/workflows/main.yml` | A `secrets` job on pull requests |
| `.github/workflows/release-assets.yml` | A `scorecard` job; the tree scan and the two options in `metrics` |
| `README.md` | Release assets section |

---

### Task 1: `actions/scorecard` and its jq (jan-ru/.github)

**Files:**
- Create: `actions/scorecard/shape.jq`, `actions/scorecard/action.yml`, `tests/test_scorecard_shape.py`

**Interfaces:**
- Produces: the action `jan-ru/.github/actions/scorecard`. Inputs are `token` (required) and `repository` (default
  `${{ github.repository }}`). Outputs:
  - `result`: compact JSON, or empty;
  - `file`: the path of `scorecard.json`, set only when there is a result.

- [ ] **Step 1: Set up the clone and branch**

```bash
cd /private/tmp/claude-501/s/137782835182/scratchpad/dotgithub
git checkout -q main && git pull -q --ff-only && git checkout -b feat/shared-security-actions
python3 -m venv .venv && .venv/bin/pip install -q -r tests/requirements.txt
```

`.venv` must not be committed. If `.gitignore` doesn't already list it, add `.venv/` there.

- [ ] **Step 2: Write the failing test** `tests/test_scorecard_shape.py`

```python
"""actions/scorecard/shape.jq: Scorecard's raw JSON as ADR-0005's object (jan-ru/control-tower).

Run with the jq on PATH, as the action runs it: `jq -c -f shape.jq`.
"""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHAPE = ROOT / "actions" / "scorecard" / "shape.jq"


def shape(raw: dict) -> dict | None:
    out = subprocess.run(
        ["jq", "-c", "-f", str(SHAPE)], input=json.dumps(raw), capture_output=True, text=True, check=True
    ).stdout
    return json.loads(out) if out.strip() else None


def raw(score=6.8, version="v5.7.0", checks=(("Binary-Artifacts", 10), ("SAST", 0))) -> dict:
    return {
        "date": "2026-12-07T10:00:00Z",
        "repo": {"name": "github.com/jan-ru/demo", "commit": "a" * 40},
        "scorecard": {"version": version, "commit": "b" * 40},
        "score": score,
        "checks": [{"name": n, "score": s, "reason": "r", "details": None} for n, s in checks],
    }


def test_every_check_decided():
    assert shape(raw()) == {"version": "v5.7.0", "score": 6.8, "checks": {"Binary-Artifacts": 10, "SAST": 0}}


def test_an_undecided_check_is_left_out():
    result = shape(raw(checks=(("Binary-Artifacts", 10), ("Fuzzing", -1))))
    assert result == {"version": "v5.7.0", "score": 6.8, "checks": {"Binary-Artifacts": 10}}


def test_no_check_decided_leaves_checks_out():
    assert shape(raw(checks=(("Fuzzing", -1),))) == {"version": "v5.7.0", "score": 6.8}


def test_a_fractional_check_score_is_left_out():
    assert shape(raw(checks=(("SAST", 7.5), ("CI-Tests", 10))))["checks"] == {"CI-Tests": 10}


def test_an_overall_minus_one_gives_nothing():
    assert shape(raw(score=-1)) is None


def test_a_missing_version_gives_nothing():
    assert shape(raw(version="")) is None
    bare = raw()
    del bare["scorecard"]
    assert shape(bare) is None
```

- [ ] **Step 3: Run it, and see it fail**

Run: `.venv/bin/python -m pytest -q tests/test_scorecard_shape.py`
Expected: FAIL. jq can't open `actions/scorecard/shape.jq`, so `subprocess.CalledProcessError` is raised.

- [ ] **Step 4: Write `actions/scorecard/shape.jq`**

```jq
# Scorecard's raw JSON (--format=json) as jan-ru/control-tower ADR-0005's object: version and score as
# Scorecard reports them, and each decided check (an integer 0 to 10; -1 is undecided and left out).
# An overall score outside 0..10, or no version, gives nothing.
if (.score | type) == "number" and .score >= 0 and .score <= 10
   and (.scorecard.version | type) == "string" and (.scorecard.version | length) > 0
then {version: .scorecard.version, score: .score}
     + ([.checks[]? | select((.score | type) == "number" and .score >= 0 and .score <= 10 and .score == (.score | floor))
         | {key: .name, value: .score}]
        | if length > 0 then {checks: from_entries} else {} end)
else empty end
```

- [ ] **Step 5: Run the test, and see it pass**

Run: `.venv/bin/python -m pytest -q tests/test_scorecard_shape.py`
Expected: 6 passed.

- [ ] **Step 6: Write `actions/scorecard/action.yml`**

```yaml
name: OpenSSF Scorecard
description: >-
  Runs the pinned OpenSSF Scorecard command-line tool, checked against its SHA-256, against a repository through the
  API (no checkout), and gives its result in jan-ru/control-tower ADR-0005's shape (ADR-0002 here; control-tower
  ADR-0009). The calling job grants contents, actions, checks, issues, pull-requests, statuses and security-events,
  each read. To move to a new version, change both values together: the hash is of the release's linux_amd64 archive.
inputs:
  token:
    description: The token Scorecard reads the repository with, normally github.token.
    required: true
  repository:
    description: The repository, as owner/name.
    default: ${{ github.repository }}
outputs:
  result:
    description: The result as compact JSON, or empty when Scorecard decided nothing.
    value: ${{ steps.shape.outputs.result }}
  file:
    description: The path of a file holding the result; set only when there is one.
    value: ${{ steps.shape.outputs.file }}
runs:
  using: composite
  steps:
    - name: Install Scorecard
      shell: bash
      env:
        SCORECARD_VERSION: "5.7.0"
        SCORECARD_SHA256: 3b08ec0a8681806c3e744ec9210742a502c7d66f06f25523b70f7128738235d3
      run: |
        set -euo pipefail
        archive="scorecard_${SCORECARD_VERSION}_linux_amd64.tar.gz"
        curl -fsSL --max-time 120 -o "$RUNNER_TEMP/$archive" \
          "https://github.com/ossf/scorecard/releases/download/v${SCORECARD_VERSION}/$archive"
        echo "$SCORECARD_SHA256  $RUNNER_TEMP/$archive" | sha256sum -c -
        mkdir -p "$RUNNER_TEMP/scorecard-bin"
        tar -xzf "$RUNNER_TEMP/$archive" -C "$RUNNER_TEMP/scorecard-bin" scorecard
    - name: Run Scorecard
      id: shape
      shell: bash
      env:
        GITHUB_AUTH_TOKEN: ${{ inputs.token }}
        REPOSITORY: ${{ inputs.repository }}
        SHAPE: ${{ github.action_path }}/shape.jq
      run: |
        set -euo pipefail
        "$RUNNER_TEMP/scorecard-bin/scorecard" --repo="github.com/$REPOSITORY" --format=json > "$RUNNER_TEMP/scorecard.raw.json"
        mkdir -p "$RUNNER_TEMP/scorecard"
        jq -c -f "$SHAPE" "$RUNNER_TEMP/scorecard.raw.json" > "$RUNNER_TEMP/scorecard/scorecard.json"
        if [ -s "$RUNNER_TEMP/scorecard/scorecard.json" ]; then
          echo "result=$(cat "$RUNNER_TEMP/scorecard/scorecard.json")" >> "$GITHUB_OUTPUT"
          echo "file=$RUNNER_TEMP/scorecard/scorecard.json" >> "$GITHUB_OUTPUT"
        else
          echo "No Scorecard result: Scorecard decided no check" >> "$GITHUB_STEP_SUMMARY"
        fi
```

- [ ] **Step 7: Check that `action.yml` parses, then commit**

Run: `.venv/bin/python -c "import yaml; a=yaml.safe_load(open('actions/scorecard/action.yml')); print(a['runs']['using'], [s['name'] for s in a['runs']['steps']])"`
Expected: `composite ['Install Scorecard', 'Run Scorecard']`

```bash
git add actions/scorecard tests/test_scorecard_shape.py .gitignore
git commit -m "feat: the shared Scorecard action (ADR-0002)"
```

---

### Task 2: `actions/gitleaks` (jan-ru/.github)

**Files:**
- Create: `actions/gitleaks/action.yml`, `tests/fake_gitleaks/gitleaks` (executable), `tests/test_gitleaks_action.py`

**Interfaces:**
- Produces: the action `jan-ru/.github/actions/gitleaks`. Inputs:
  - `scan` (required): `tree` or `commits`;
  - `path`, default `.`;
  - `base` and `head`, default empty.

  Output: `count`, set by `scan: tree`, and only when the scan succeeded.

- [ ] **Step 1: Write the stand-in** `tests/fake_gitleaks/gitleaks` (and `chmod +x` it)

```bash
#!/usr/bin/env bash
# A stand-in for gitleaks, for tests/test_gitleaks_action.py. It appends its arguments, one JSON list per call, to
# $FAKE_GITLEAKS_LOG, writes $FAKE_GITLEAKS_REPORT (when set) to the file after --report-path, and exits with
# $FAKE_GITLEAKS_EXIT (default 0).
python3 -c 'import json, sys; print(json.dumps(sys.argv[1:]))' "$@" >> "$FAKE_GITLEAKS_LOG"
while [ $# -gt 0 ]; do
  if [ "$1" = "--report-path" ] && [ -n "${FAKE_GITLEAKS_REPORT+x}" ]; then
    printf '%s' "$FAKE_GITLEAKS_REPORT" > "$2"
  fi
  shift
done
exit "${FAKE_GITLEAKS_EXIT:-0}"
```

- [ ] **Step 2: Write the failing test** `tests/test_gitleaks_action.py`

```python
"""actions/gitleaks: the scan step, run as written in action.yml, against a stand-in gitleaks.

The install step is not run: tests/fake_gitleaks/gitleaks comes first on PATH. Each test checks
what the step passes to gitleaks, what it writes to GITHUB_OUTPUT, and when it fails.
"""

import json
import os
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
ACTION = ROOT / "actions" / "gitleaks" / "action.yml"
FAKE = ROOT / "tests" / "fake_gitleaks"


def scan_script() -> str:
    steps = yaml.safe_load(ACTION.read_text())["runs"]["steps"]
    return next(s["run"] for s in steps if s.get("id") == "scan")


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    r = tmp_path / "repo"
    r.mkdir()
    git(r, "init", "-q")
    for n in (1, 2):
        (r / f"f{n}.txt").write_text(str(n))
        git(r, "add", ".")
        git(r, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", f"c{n}")
    return r


class Run:
    def __init__(self, tmp_path: Path, cwd: Path, report: str | None = None, exit_code: int = 0, **env: str):
        self.log = tmp_path / "gitleaks.log"
        self.out = tmp_path / "github_output"
        self.out.write_text("")
        full = {
            **os.environ,
            "PATH": f"{FAKE}{os.pathsep}{os.environ['PATH']}",
            "RUNNER_TEMP": str(tmp_path),
            "GITHUB_OUTPUT": str(self.out),
            "FAKE_GITLEAKS_LOG": str(self.log),
            "FAKE_GITLEAKS_EXIT": str(exit_code),
            "BASE": "",
            "HEAD": "",
            **env,
        }
        if report is not None:
            full["FAKE_GITLEAKS_REPORT"] = report
        self.proc = subprocess.run(["bash", "-c", scan_script()], cwd=cwd, env=full, capture_output=True, text=True)

    @property
    def calls(self) -> list[list[str]]:
        return [json.loads(line) for line in self.log.read_text().splitlines()] if self.log.exists() else []

    @property
    def outputs(self) -> dict[str, str]:
        return dict(line.split("=", 1) for line in self.out.read_text().splitlines() if line)


def test_tree_counts_the_findings(tmp_path, repo):
    r = Run(tmp_path, repo, report='[{"RuleID": "a"}, {"RuleID": "b"}]', SCAN="tree")
    assert r.proc.returncode == 0, r.proc.stderr
    assert r.outputs == {"count": "2"}
    assert "::warning::gitleaks found 2 secrets" in r.proc.stdout
    (call,) = r.calls
    assert call[:2] == ["dir", "--redact"] and call[-1] == "."


def test_tree_with_nothing_found_is_zero(tmp_path, repo):
    r = Run(tmp_path, repo, report="[]", SCAN="tree")
    assert r.proc.returncode == 0
    assert r.outputs == {"count": "0"}
    assert "::warning::" not in r.proc.stdout


@pytest.mark.parametrize(("report", "exit_code"), [("[]", 2), ('{"not": "a list"}', 0), (None, 0)])
def test_tree_fails_and_sets_no_count_when_the_scan_fails(tmp_path, repo, report, exit_code):
    r = Run(tmp_path, repo, report=report, exit_code=exit_code, SCAN="tree")
    assert r.proc.returncode != 0
    assert "count" not in r.outputs


def test_commits_scans_exactly_the_range(tmp_path, repo):
    base, head = git(repo, "rev-parse", "HEAD~1"), git(repo, "rev-parse", "HEAD")
    r = Run(tmp_path, repo, SCAN="commits", BASE=base, HEAD=head)
    assert r.proc.returncode == 0, r.proc.stderr
    assert r.calls == [["git", "--redact", "--no-banner", f"--log-opts={base}..{head}", "."]]


def test_commits_fails_on_a_finding(tmp_path, repo):
    base, head = git(repo, "rev-parse", "HEAD~1"), git(repo, "rev-parse", "HEAD")
    r = Run(tmp_path, repo, exit_code=1, SCAN="commits", BASE=base, HEAD=head)
    assert r.proc.returncode != 0


@pytest.mark.parametrize("missing", ["base", "head"])
def test_commits_refuses_a_commit_not_in_the_checkout(tmp_path, repo, missing):
    real = git(repo, "rev-parse", "HEAD")
    env = {"BASE": real, "HEAD": real, missing.upper(): "f" * 40}
    r = Run(tmp_path, repo, SCAN="commits", **env)
    assert r.proc.returncode != 0
    assert "is not in the checkout" in r.proc.stdout
    assert r.calls == []


def test_commits_needs_both_ends(tmp_path, repo):
    r = Run(tmp_path, repo, SCAN="commits", BASE="", HEAD=git(repo, "rev-parse", "HEAD"))
    assert r.proc.returncode != 0
    assert r.calls == []


def test_an_unknown_scan_is_refused(tmp_path, repo):
    r = Run(tmp_path, repo, SCAN="history")
    assert r.proc.returncode != 0
    assert "scan must be tree or commits" in r.proc.stdout
    assert r.calls == []
```

- [ ] **Step 3: Run it, and see it fail**

Run: `.venv/bin/python -m pytest -q tests/test_gitleaks_action.py`
Expected: FAIL with `FileNotFoundError` for `actions/gitleaks/action.yml`.

- [ ] **Step 4: Write `actions/gitleaks/action.yml`**

```yaml
name: gitleaks
description: >-
  Scans for secrets with the pinned gitleaks, checked against its SHA-256 (ADR-0002 here; jan-ru/control-tower
  ADR-0011). scan tree counts the findings in a directory and never fails on one; scan commits fails on any finding in
  the commits base..head. Redacted; no report is kept. The scanned directory's .gitleaks.toml, if any, is the
  configuration. To move to a new version, change both values together: the hash is the linux_x64 line of the
  release's gitleaks_<version>_checksums.txt.
inputs:
  scan:
    description: tree or commits.
    required: true
  path:
    description: The directory to scan.
    default: "."
  base:
    description: For scan commits, the pull request's base commit.
    default: ""
  head:
    description: For scan commits, the pull request's head commit.
    default: ""
outputs:
  count:
    description: For scan tree, the number of findings. Unset when the scan failed.
    value: ${{ steps.scan.outputs.count }}
runs:
  using: composite
  steps:
    - name: Install gitleaks
      shell: bash
      env:
        GITLEAKS_VERSION: "8.30.1"
        GITLEAKS_SHA256: 551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
      run: |
        set -euo pipefail
        archive="gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz"
        curl -fsSL --max-time 120 -o "$RUNNER_TEMP/$archive" \
          "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/$archive"
        echo "$GITLEAKS_SHA256  $RUNNER_TEMP/$archive" | sha256sum -c -
        mkdir -p "$RUNNER_TEMP/gitleaks-bin"
        tar -xzf "$RUNNER_TEMP/$archive" -C "$RUNNER_TEMP/gitleaks-bin" gitleaks
        echo "$RUNNER_TEMP/gitleaks-bin" >> "$GITHUB_PATH"
    - name: Scan
      id: scan
      shell: bash
      working-directory: ${{ inputs.path }}
      env:
        SCAN: ${{ inputs.scan }}
        BASE: ${{ inputs.base }}
        HEAD: ${{ inputs.head }}
      run: |
        set -euo pipefail
        case "$SCAN" in
          tree)
            report="$RUNNER_TEMP/gitleaks-tree.json"
            rm -f "$report"
            gitleaks dir --redact --no-banner --exit-code 0 --report-format json --report-path "$report" .
            count=$(jq -e 'if type == "array" then length else error("not a list") end' "$report")
            echo "count=$count" >> "$GITHUB_OUTPUT"
            if [ "$count" -gt 0 ]; then echo "::warning::gitleaks found $count secrets"; fi
            ;;
          commits)
            for c in "$BASE" "$HEAD"; do
              [ -n "$c" ] || { echo "::error::scan commits needs both base and head"; exit 1; }
              # gitleaks reports no leaks for a range git cannot resolve, so both ends must be here first
              git cat-file -e "$c^{commit}" 2>/dev/null || { echo "::error::Commit $c is not in the checkout"; exit 1; }
            done
            gitleaks git --redact --no-banner --log-opts="$BASE..$HEAD" .
            ;;
          *)
            echo "::error::scan must be tree or commits, not '$SCAN'"
            exit 1
            ;;
        esac
```

- [ ] **Step 5: Run the tests, and see them pass**

Run: `.venv/bin/python -m pytest -q tests`
Expected: every test passes, the release workflow's existing ones included.

- [ ] **Step 6: Commit**

```bash
chmod +x tests/fake_gitleaks/gitleaks
git add actions/gitleaks tests/fake_gitleaks tests/test_gitleaks_action.py
git commit -m "feat: the shared gitleaks action (ADR-0002)"
```

---

### Task 3: ADR-0002, then the jan-ru/.github PR (checkpoint)

**Files:**
- Create: `docs/adr/0002-shared-security-actions.md`
- Modify: `docs/adr/README.md` (one new table row)

- [ ] **Step 1: Write `docs/adr/0002-shared-security-actions.md`**

```markdown
---
status: Accepted
date: 2026-12-07
decision-makers: Jan-Ru Muller (sole maintainer)
---
# ADR-0002: Scorecard and gitleaks run from shared actions in this repository

- **Accepted:** 2026-12-07.
- **Applies to:** every repository of `jan-ru` that publishes a `metrics.json` for jan-ru/control-tower.
- **Component:** `actions/scorecard` and `actions/gitleaks` in this repository, and the jobs that call them.
- **Changes** one rule of jan-ru/control-tower's ADR-0009 and ADR-0011: "each repository runs its own copy". Everything
  else they decide stays.

## Context

control-tower's ADR-0009 (Scorecard) and ADR-0011 (gitleaks) have each repository run the tool itself: a pinned
release checked against its SHA-256, the same commands, the same output. finance-tools, cap-tools and my-svelte-app
each hold a copy of those steps. ADR-0011 kept copies because the steps were short, and said a shared version could
replace them if they drifted.

businessglossary is the fourth repository to need them. Four copies means four places to bump a version and hash,
and four chances for the commands to drift apart. jan-ru is a personal account, so GitHub cannot add a workflow to
every repository on its own: each repository has to call something. A few lines that call one shared definition cost
no more than a copy.

## Decision

1. **Two composite actions, here:** `actions/scorecard` and `actions/gitleaks`. They install the pinned release,
   check it against its SHA-256, and run the commands ADR-0009 and ADR-0011 decide:
   - Scorecard in default mode, with no checkout. Its result is shaped by `shape.jq` into ADR-0005's object and
     given as the outputs `result` and `file`.
   - gitleaks with `scan: tree`, which counts the findings in a directory and returns them as the output `count`. It
     never fails on a finding.
   - gitleaks with `scan: commits`, which checks a pull request's own commits. It first checks that both are in the
     checkout, and fails on any finding.
   - Both modes are redacted, and no report is kept.
2. **Callers pin a full commit SHA**, `jan-ru/.github/actions/<name>@<sha>`. A change here reaches a repository only
   when that repository moves its pin.
3. **Versions change here, once.** A new version and its hash are one pull request in this repository. Callers then
   move their pins.
4. **Composite actions, not a reusable workflow.** The pull request check has to run inside each repository's own
   required check (ADR-0011), which a reusable workflow, being a separate job, cannot. An action is a step, so it can.
5. **What stays in each repository:**
   - its `.gitleaks.toml`;
   - the job that calls each action, with the permissions Scorecard needs (`contents`, `actions`, `checks`,
     `issues`, `pull-requests`, `statuses`, `security-events`, each `read`);
   - writing the results into its `metrics.json`.

## Consequences

- businessglossary is the first caller. finance-tools, cap-tools and my-svelte-app move over one pull request each,
  when convenient. Until then their copies and the shared actions run the same versions and give the same results.
- The actions' logic is tested here: `shape.jq` against raw Scorecard results, and the gitleaks scan step against a
  stand-in `gitleaks`. actionlint checks workflows, not `action.yml` files, so it doesn't cover them.
- A repository that is not listed in control-tower can use the actions too, for the pull request check alone.
```

- [ ] **Step 2: Add the row to `docs/adr/README.md`**, after ADR-0001's row:

```markdown
| ADR-0002 | Scorecard and gitleaks run from shared actions in this repository | Accepted | [0002-shared-security-actions.md](0002-shared-security-actions.md) |
```

- [ ] **Step 3: Run the tests once more, then commit**

Run: `.venv/bin/python -m pytest -q tests`
Expected: everything passes.

```bash
git add docs/adr/0002-shared-security-actions.md docs/adr/README.md
git commit -m "docs(adr): ADR-0002, Scorecard and gitleaks from shared actions"
```

- [ ] **Step 4: Checkpoint.** Ask the user before pushing. Then push, open a PR against `main` and wait for its
  `tests` and `actionlint` checks. The PR body ends with the Claude Code attribution line. Merge only when the user
  says so, as a squash merge with `--match-head-commit`. Record the merge commit's full SHA:

```bash
gh api repos/jan-ru/.github/commits/main --jq .sha
```

Tasks 5's workflows pin this SHA.

---

### Task 4: `--scorecard` and `--secrets-found` (businessglossary)

Independent of Tasks 1–3; it can be done before them.

**Files:**
- Modify: `scripts/release_metrics.py`, `tests/test_release_metrics.py`

**Interfaces:**
- Consumes: the Scorecard action's `scorecard.json` (ADR-0005 object), and gitleaks' `count` output, which may be empty.
- Produces: `release_metrics.py --scorecard FILE --secrets-found N`. `metrics()` gains
  `scorecard_report: str | None = None` and `secrets_found: int | None = None`, and writes
  `security: {"scorecard": ..., "secrets_found": ...}` with only the fields it has.

- [ ] **Step 1: Write the failing tests**, appended to `tests/test_release_metrics.py`

```python
SCORECARD = {"version": "v5.7.0", "score": 5.5, "checks": {"Binary-Artifacts": 10, "SAST": 0}}


def _security(tmp_path, *extra: str) -> dict:
    data = _main(tmp_path, _inputs(tmp_path), GREEN, *extra)
    jsonschema.validate(data, SCHEMA)
    return data


def test_scorecard_and_secrets(tmp_path):
    card = tmp_path / "scorecard.json"
    card.write_text(json.dumps(SCORECARD), encoding="utf-8")
    data = _security(tmp_path, "--scorecard", str(card), "--secrets-found", "0")
    assert data["security"] == {"scorecard": SCORECARD, "secrets_found": 0}


def test_scorecard_only(tmp_path):
    card = tmp_path / "scorecard.json"
    card.write_text(json.dumps({"version": "v5.7.0", "score": 4}), encoding="utf-8")
    assert _security(tmp_path, "--scorecard", str(card))["security"] == {"scorecard": {"version": "v5.7.0", "score": 4}}


def test_secrets_only(tmp_path):
    assert _security(tmp_path, "--secrets-found", "3")["security"] == {"secrets_found": 3}


def test_no_security_field_without_either(tmp_path):
    assert "security" not in _security(tmp_path)


def test_an_empty_secrets_count_is_not_measured(tmp_path):
    # the workflow passes the scan's output, which is empty when the scan failed
    assert "security" not in _security(tmp_path, "--secrets-found", "")


@pytest.mark.parametrize(
    "card",
    [
        {"score": 5.5},
        {"version": "", "score": 5.5},
        {"version": "v5.7.0", "score": 11},
        {"version": "v5.7.0", "score": True},
        {"version": "v5.7.0", "score": 5, "checks": {"SAST": 7.5}},
        {"version": "v5.7.0", "score": 5, "checks": {"SAST": 11}},
        {"version": "v5.7.0", "score": 5, "checks": {"not a check name": 1}},
        {"version": "v5.7.0", "score": 5, "checks": {}},
        [1, 2],
    ],
)
def test_a_malformed_scorecard_is_not_measured(tmp_path, capsys, card):
    path = tmp_path / "scorecard.json"
    path.write_text(json.dumps(card), encoding="utf-8")
    assert "security" not in _security(tmp_path, "--scorecard", str(path))
    assert "scorecard not measured" in capsys.readouterr().err


def test_a_missing_scorecard_file_is_not_measured(tmp_path):
    assert "security" not in _security(tmp_path, "--scorecard", str(tmp_path / "absent.json"))


@pytest.mark.parametrize("count", ["-1", "x", "1.5"])
def test_a_bad_secrets_count_is_refused(tmp_path, count):
    base = ["--repo", "a/b", "--ref", "refs/tags/v1", "--commit", SHA, "--out", str(tmp_path / "m.json")]
    with pytest.raises(SystemExit) as exc:
        rm.main([*base, "--secrets-found", count])
    assert exc.value.code == 2
    assert not (tmp_path / "m.json").exists()
```

- [ ] **Step 2: Run them, and see them fail**

Run: `uv run pytest -q tests/test_release_metrics.py`
Expected: the new tests fail with argparse's `unrecognized arguments: --scorecard` or `--secrets-found` (SystemExit 2). The 12 existing tests still pass.

- [ ] **Step 3: Implement in `scripts/release_metrics.py`**

Add to the module docstring's option list:

```text
- ``--scorecard``: the shared Scorecard action's result, in control-tower ADR-0005's shape.
- ``--secrets-found``: the shared gitleaks action's count at the tag; empty means not measured.
```

Next to the other patterns:

```python
CHECK_NAME = re.compile(r"^[A-Z][A-Za-z]*(-[A-Z][A-Za-z]*)*$")
```

After `type_errors()`:

```python
def _number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def scorecard(report: str) -> dict:
    """The Scorecard object as control-tower's schema takes it; Unreadable otherwise."""
    card = json.loads(report)
    if not isinstance(card, dict) or set(card) - {"version", "score", "checks"}:
        raise Unreadable("not a Scorecard object")
    if not isinstance(card.get("version"), str) or not card["version"]:
        raise Unreadable("no Scorecard version")
    if not _number(card.get("score")) or not 0 <= card["score"] <= 10:
        raise Unreadable("no Scorecard score from 0 to 10")
    if "checks" in card:
        checks = card["checks"]
        if not isinstance(checks, dict) or not checks:
            raise Unreadable("Scorecard checks are not a non-empty object")
        for name, score in checks.items():
            if (
                not CHECK_NAME.match(name)
                or not isinstance(score, int)
                or isinstance(score, bool)
                or not 0 <= score <= 10
            ):
                raise Unreadable(f"Scorecard check {name!r} is not an integer from 0 to 10")
    return card
```

In `metrics()`, add the parameters `scorecard_report: str | None = None` and `secrets_found: int | None = None`, and
after the `quality` block:

```python
    security: dict = {}
    if scorecard_report is not None:
        try:
            security["scorecard"] = scorecard(scorecard_report)
        except ValueError as e:  # Unreadable and json's errors are ValueErrors
            print(f"warning: scorecard not measured: {e}", file=sys.stderr)
    if secrets_found is not None:
        security["secrets_found"] = secrets_found
    if security:
        data["security"] = security
```

Next to `_gate()`:

```python
def _count(value: str) -> int | None:
    """A count of 0 or more; empty is None (not measured)."""
    if value == "":
        return None
    if not value.isdigit():
        raise argparse.ArgumentTypeError(f"a count is a whole number of 0 or more, not {value!r}")
    return int(value)
```

In `main()`:

```python
    p.add_argument("--scorecard", type=Path)
    p.add_argument("--secrets-found", type=_count)
```

and pass `scorecard_report=_read(a.scorecard)` and `secrets_found=a.secrets_found` to `metrics()`.

- [ ] **Step 4: Run all the checks, and see them pass**

Run: `uv run pytest -q && uv run ruff check && uv run ruff format --check && uv run ty check`
Expected: every test passes, including all the new ones, and ruff and ty are clean. If `ruff format` reflows a line,
run `uv run ruff format` and check the result.

- [ ] **Step 5: Commit**

```bash
git add scripts/release_metrics.py tests/test_release_metrics.py
git commit -m "Metrics: the Scorecard result and the secrets count"
```

---

### Task 5: businessglossary calls the shared actions (checkpoint)

Needs Task 3's merge commit SHA (written `SHA` below, all 40 characters) and Task 4.

**Files:**
- Create: `.gitleaks.toml`
- Modify: `.github/workflows/main.yml`, `.github/workflows/release-assets.yml`, `README.md`

- [ ] **Step 1: Write `.gitleaks.toml`**

```toml
# gitleaks configuration (jan-ru/control-tower ADR-0011, jan-ru/.github ADR-0002). The pull request check in main.yml
# and the release count in release-assets.yml both read it. Every allowlist says why its matches are not secrets; a
# change here is a change to a check and goes through review like one. A single line can instead carry
# `gitleaks:allow` in a comment.
[extend]
useDefault = true
```

Check: `gitleaks dir --redact --no-banner .` reports "no leaks found". The tree was clean on 2026-12-07.

- [ ] **Step 2: Add the `secrets` job to `.github/workflows/main.yml`**, after `test`:

```yaml
  # No secrets in a pull request's own commits (jan-ru/control-tower ADR-0011), with the shared action
  # (jan-ru/.github ADR-0002) and .gitleaks.toml. Pull requests only: a push to master carries commits
  # that were checked here.
  secrets:
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0 # both of the pull request's ends
          persist-credentials: false
      - uses: jan-ru/.github/actions/gitleaks@SHA
        with:
          scan: commits
          base: ${{ github.event.pull_request.base.sha }}
          head: ${{ github.event.pull_request.head.sha }}
```

- [ ] **Step 3: Change `.github/workflows/release-assets.yml`**

Add a `scorecard` job, before `metrics`:

```yaml
  # OpenSSF Scorecard of the repository as it is during this run (jan-ru/control-tower ADR-0009), with the
  # shared action (jan-ru/.github ADR-0002). No checkout: only the pinned binary sees the token's read scopes.
  scorecard:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    permissions:
      contents: read
      actions: read
      checks: read
      issues: read
      pull-requests: read
      statuses: read
      security-events: read
    steps:
      - id: scorecard
        uses: jan-ru/.github/actions/scorecard@SHA
        with:
          token: ${{ github.token }}
      - if: steps.scorecard.outputs.file != ''
        uses: actions/upload-artifact@v7
        with:
          name: scorecard
          path: ${{ steps.scorecard.outputs.file }}
          if-no-files-found: error
          overwrite: true # a re-run uploads the same name again
```

In the `metrics` job:
- Under `runs-on`, add `needs: scorecard` and `if: ${{ !cancelled() }}`, so the job runs even when Scorecard fails.
- Straight after the checkout of the tag into `release/`, and before `setup-uv`, add the tree scan. It must run
  before anything writes into `release/` (ADR-0011).
- Then download the Scorecard result.

```yaml
      # The secrets in the files tracked at the tag (ADR-0011), before anything writes into release/.
      # A failed scan leaves the count out; it never stops the metrics.
      - id: secrets
        continue-on-error: true
        uses: jan-ru/.github/actions/gitleaks@SHA
        with:
          scan: tree
          path: release
      - name: Fetch the Scorecard result, if there is one
        continue-on-error: true
        uses: actions/download-artifact@v8
        with:
          name: scorecard
          path: scorecard
```

In the "Measure the code at the tag" step, add `SECRETS_FOUND: ${{ steps.secrets.outputs.count }}` to its `env:`.
Then add two arguments to the `release_metrics.py` call. The step runs in `release/`, so the artifact is at
`../scorecard/scorecard.json`.

```bash
            --scorecard ../scorecard/scorecard.json --secrets-found "$SECRETS_FOUND" \
```

Put it on its own line, before `--out ../metrics.json`, keeping the backslash continuations intact. A missing
`scorecard.json` is read as "not measured" (`_read` returns None), and an empty `SECRETS_FOUND` as well.

- [ ] **Step 4: README.** In "Release assets", extend the `metrics.json` bullet so it reads:

```markdown
- `metrics.json`: the code at the tag, measured. It holds line coverage, the test counts, lint and type errors, and
  whether each of CI's checks passed. It also holds the OpenSSF Scorecard result and the number of secrets gitleaks
  finds in the files at the tag. It is written in [jan-ru/control-tower](https://github.com/jan-ru/control-tower)'s
  metrics format v1, and control-tower collects it into its cross-repository report. `scripts/release_metrics.py`
  writes it.
```

After the bullet list, add:

```markdown
Scorecard and gitleaks run from shared actions in [jan-ru/.github](https://github.com/jan-ru/.github) (its ADR-0002).
Every pull request is also checked for secrets in its own commits, with `.gitleaks.toml`.
```

- [ ] **Step 5: Check**

```bash
uv run python -c "import yaml; [yaml.safe_load(open(f)) for f in ('.github/workflows/main.yml', '.github/workflows/release-assets.yml')]; print('ok')"
grep -c "jan-ru/.github/actions/.*@SHA" .github/workflows/*.yml   # 0: every pin is the real SHA
grep -n "jan-ru/.github/actions" .github/workflows/*.yml          # 3 uses, all with the same 40-character SHA
uv run pytest -q && uv run ruff check && uv run ruff format --check && uv run ty check
```

Expected: `ok`; `0`; three lines with the same SHA; all green.

- [ ] **Step 6: Commit**

```bash
git add .gitleaks.toml .github/workflows/main.yml .github/workflows/release-assets.yml README.md
git commit -m "Releases: Scorecard and the secrets count, from jan-ru/.github's shared actions"
```

- [ ] **Step 7: Checkpoint.** Ask the user before pushing. Then:
  1. Push and open a PR against `master`. The PR's own `secrets` check is the first real run of `scan: commits`, and
     it should pass.
  2. Merge only when the user says so, as a merge commit with `--match-head-commit`.
  3. With the user's go-ahead, run `gh workflow run release-assets.yml -f tag=v0.1.3`.
  4. Check that the release's `metrics.json` has `security.scorecard` and `security.secrets_found: 0`, and that it
     validates against `tests/data/metrics.v1.schema.json`.
  5. Run the control-tower collection, and check businessglossary's Scorecard and Secrets rows. They update only if
     no collection has stored v0.1.3 yet.
