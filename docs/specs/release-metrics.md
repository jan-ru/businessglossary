# Release metrics: measure the code at a release tag and attach it as control-tower's metrics.json

- **Date:** 2026-12-09
- **Status:** implemented; the `metrics` job of `release-assets.yml` attaches `metrics.json` to every release, and
  jan-ru/control-tower collects it. Describes the code at `e87b6e6`
- **Decision records:** [Scorecard and gitleaks from shared actions](https://github.com/jan-ru/businessglossary/blob/89c93164ef78f2d9732c7946a819d8e9e5c01a99/docs/superpowers/specs/2026-12-07-shared-security-actions-design.md)
  and its [plan](https://github.com/jan-ru/businessglossary/blob/89c93164ef78f2d9732c7946a819d8e9e5c01a99/docs/superpowers/plans/2026-12-07-shared-security-actions.md), for the `security` fields only; the base
  script has no design record here. The format is control-tower's metrics v1 (its ADR-0003, ADR-0005 for Scorecard,
  ADR-0009 and ADR-0011 for Scorecard and secrets); jan-ru/.github ADR-0002 for the shared actions
- **Code:** [`scripts/release_metrics.py`](../../scripts/release_metrics.py), the `scorecard` and `metrics` jobs in
  [`release-assets.yml`](../../.github/workflows/release-assets.yml), the schema copy
  [`tests/data/metrics.v1.schema.json`](../../tests/data/metrics.v1.schema.json)
- **Related:** [workspace](workspace.md) (CI's gates, which the metrics re-run), [release PDF](release-pdf.md) (the
  other release asset)

## Goal

Each release reports, in one file control-tower can read, how the code at the tag measured: coverage, tests, lint and
type errors, whether each CI gate passed, the OpenSSF Scorecard result and the number of secrets in the tracked
files.

## Decisions

- **Not measured is left out, never 0.** A report that is not given, not there, or cannot be read leaves its field
  out (with a warning on stderr for an unreadable one); 0 means measured and zero.
- **The gates run to the end.** A failing check is reported in `metrics.json`, not allowed to stop the job.
- **Standard library only**, so the script, taken from the default branch, runs against any tag without the tag's
  dependencies.
- **Scorecard and gitleaks come from pinned shared actions** in jan-ru/.github, and a failure of either leaves its
  figure out rather than stopping the metrics.

## The workflow

On a published release, or by hand with a `tag` input:

1. **`scorecard`**: no checkout; the shared Scorecard action with the token's read scopes. A result is uploaded as
   the workflow artifact `scorecard`.
2. **`metrics`** (after `scorecard`, unless cancelled): checks out the default branch for the script and the tag, with
   its tags, into `release/`. The shared gitleaks action counts secrets in the tree at the tag (`continue-on-error`).
   It downloads the Scorecard artifact if there is one. Then, in `release/`, `uv sync --locked` and, with `set +e`,
   `ruff check` (JSON), `ruff format --check`, `ty check` (concise), `deptry .` when the tag's lockfile has deptry,
   and pytest with coverage of `businessglossary` and a JUnit report, each exit code kept as a gate. A tag from before
   deptry was added has no `deptry` gate (not measured) rather than a failed one. The script writes `metrics.json`,
   which is printed and uploaded with `gh release upload --clobber`.

## The script

`release_metrics.py --repo OWNER/NAME --ref refs/(heads|tags)/... --commit SHA40 --out FILE [...]` writes:

- `schema_version` 1, `repo`, `commit`, `ref`, `measured_at` (`--measured-at`, or now in UTC to the second);
- `source.run_url` when `--run-url` is given;
- `quality`: `coverage_pct` (coverage.py JSON's `percent_covered`, rounded to one decimal), `lint_errors` (the length
  of ruff's JSON list), `type_errors` (ty lines matching `file:line:col: error[`; warnings are not counted; refused
  without ty's closing summary line), `tests` (passed, failed and skipped summed over the JUnit suites; an error
  counts as failed);
- `security`: `scorecard`, when the object has a non-empty `version`, a number `score` from 0 to 10, no other keys,
  and, if present, non-empty `checks` whose names are in Scorecard's form (`Binary-Artifacts`) and whose scores are
  integers from 0 to 10; `secrets_found`, from `--secrets-found` (empty means not measured);
- `gates`: one `{name, passed}` per `--gate NAME=EXIT`, passed when the exit code is 0.

`quality`, `security` and `gates` are written only when they hold something. A bad `--repo`, `--ref`, `--commit`,
`--gate` or `--secrets-found` is an argument error (exit 2) and no file is written.

## Behaviour

`uv run pytest`. Each statement ends in the tests that prove it, written `path::test` from the repository root.

- A clean release gives every field, valid against the copied v1 schema, with coverage rounded to one decimal and
  skipped tests counted apart: `tests/test_release_metrics.py::test_a_clean_release`
- Failures are counted and failing gates reported: errors count as failed tests, ty warnings are not type errors: `tests/test_release_metrics.py::test_failures_are_reported_not_hidden`
- A report that is not given or whose file is missing is left out, and the gates are still written: `tests/test_release_metrics.py::test_what_was_not_measured_is_left_out`, `tests/test_release_metrics.py::test_a_missing_report_file_counts_as_not_measured`
- With nothing measured the file still validates and has no `quality` or `gates`: `tests/test_release_metrics.py::test_nothing_measured_still_validates`
- An unreadable report of each kind (cut-short JUnit, coverage without totals, empty ruff output, ty without its
  summary) is left out with a warning: `tests/test_release_metrics.py::test_an_unreadable_report_counts_as_not_measured`
- `measured_at` defaults to now in UTC, and `source` is left out without a run URL: `tests/test_release_metrics.py::test_measured_at_defaults_to_now_in_utc`
- A bad commit, ref, repository or gate is refused with exit 2 and no file: `tests/test_release_metrics.py::test_bad_arguments_are_refused`
- A Scorecard result and a secrets count are written under `security`, together or alone, and `security` is left out
  without either: `tests/test_release_metrics.py::test_scorecard_and_secrets`, `tests/test_release_metrics.py::test_scorecard_only`, `tests/test_release_metrics.py::test_secrets_only`, `tests/test_release_metrics.py::test_no_security_field_without_either`
- An empty secrets count is not measured; a negative, non-numeric or fractional one is refused with exit 2: `tests/test_release_metrics.py::test_an_empty_secrets_count_is_not_measured`, `tests/test_release_metrics.py::test_a_bad_secrets_count_is_refused`
- A malformed or non-JSON Scorecard file is left out with a warning, and a missing one is left out: `tests/test_release_metrics.py::test_a_malformed_scorecard_is_not_measured`, `tests/test_release_metrics.py::test_a_missing_scorecard_file_is_not_measured`, `tests/test_release_metrics.py::test_a_scorecard_file_that_is_not_json_is_not_measured`
- The workflow keeps running after a failed gate, a failed Scorecard run or a failed secrets scan: `tests/test_workflows.py::test_the_metrics_job_keeps_running_after_a_failed_gate_scorecard_run_or_secrets_scan`
- deptry is a gate only for a tag whose lockfile has it; an older tag leaves the gate out: `tests/test_workflows.py::test_the_metrics_job_reports_deptry_as_a_gate_only_for_a_tag_that_has_it`

## Known gaps (as found on 2026-12-09)

- **A tag whose lockfile does not sync gets no metrics at all.** `uv sync --locked` runs before `set +e`, so its
  failure ends the step and nothing is uploaded, where the other failures are reported as gates.
- **The schema is a copy** (of control-tower's at commit `13a92de`); a change to control-tower's schema is not seen
  here until the copy is updated.
- **Coverage measures `businessglossary` only**, not `scripts/`.
- **The workflow is not tested**; only the script is.

## Out of scope

- Collecting and comparing the metrics across repositories (jan-ru/control-tower).
- The SBOM, also attached by `release-assets.yml` ([workspace](workspace.md)).
- Scanning git history for secrets (control-tower ADR-0011 covers the tree at the tag and pull request commits).
