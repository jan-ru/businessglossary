# Workspace: the package configuration, the Python pin, CI and the release workflow

- **Date:** 2026-12-09
- **Status:** in use. Python 3.14 is the floor since `e87b6e6`; CI tests 3.14 and 3.15. `.python-version` says
  3.15, so a local `uv run` and the release jobs, which set no Python version, use 3.15. Describes the code at
  `e87b6e6`
- **Decision records:** [Scorecard and gitleaks from shared actions](https://github.com/jan-ru/businessglossary/blob/89c93164ef78f2d9732c7946a819d8e9e5c01a99/docs/superpowers/specs/2026-12-07-shared-security-actions-design.md)
  (the `secrets` job, `.gitleaks.toml`, the `scorecard` job); the [release PDF design](https://github.com/jan-ru/businessglossary/blob/89c93164ef78f2d9732c7946a819d8e9e5c01a99/docs/superpowers/specs/2026-12-06-release-pdf-design.md)
  (the `pdf` extra and job). Outside this repository: jan-ru/control-tower ADR-0016 (the feature registry), ADR-0009
  (Scorecard), ADR-0011 (secrets); jan-ru/.github ADR-0002 (the shared actions)
- **Code:** [`pyproject.toml`](../../pyproject.toml), [`.python-version`](../../.python-version),
  [`uv.lock`](../../uv.lock), [`features.toml`](../../features.toml), [`.gitleaks.toml`](../../.gitleaks.toml),
  [`main.yml`](../../.github/workflows/main.yml), [`release-assets.yml`](../../.github/workflows/release-assets.yml),
  [`report.yml`](../../.github/workflows/report.yml), [`dependabot.yml`](../../.github/dependabot.yml)
- **Related:** [glossary](glossary.md), [exports](exports.md), [release PDF](release-pdf.md),
  [release metrics](release-metrics.md), [finance-tools import](finance-tools-import.md), [the site](ui.md)

## Goal

One uv-managed package that installs on Python 3.14 and later, whose every pull request is linted, type-checked,
tested and scanned for secrets, and whose every published release gets its PDF, metrics and SBOM attached.

## Decisions

- **uv and a committed lockfile.** CI and the release jobs install with `--locked` (`--frozen` for the SBOM), so they
  get exactly what `uv.lock` says.
- **Python 3.14 or later**: `requires-python = ">=3.14"`, ruff's `target-version = "py314"`, classifiers for 3.14 and
  3.15, and a CI matrix of both.
- **reportlab is optional** (`businessglossary[pdf]`); the dev group installs it so tests and ty see it.
- **Least privilege.** CI's token is read-only; the release workflow grants nothing by default and each job asks for
  what it needs. Inputs reach shells through `env`.
- **Shared actions pinned by full commit**: gitleaks and Scorecard from jan-ru/.github at `41584c33` (its tag
  2026.12.08); the feature check, jan-ru/control-tower's action, at `65c4bdb5` (its release 2026.12.18).
- **Every tracked file belongs to a feature** in `features.toml` (control-tower ADR-0016), and every spec statement
  cites tests that exist or says `untested`.

## The package (`pyproject.toml`)

`businessglossary` 0.1.13, Apache-2.0, built with hatchling. Runtime dependencies pydantic ≥2.14.4 and PyYAML ≥6.0.4;
the `pdf` extra adds reportlab ≥4. The dev group: the package's own `pdf` extra (for reportlab), deptry 0.25.1
(pinned, as in finance-tools), jsonschema, pytest ≥9.2, ruff ≥0.17, ty ≥1.2.0. pytest reads `tests/`; ruff's line
length is 120. The version is read at run time from the installed metadata ([glossary](glossary.md)).

## CI (`main.yml`)

On pushes to `main` and on every pull request, with `contents: read`:

- **`test`**, for Python 3.14 and 3.15: a full-history checkout with tags (the PDF tests read the release tags, and so does the stable-ids test, `tests/test_stable_ids.py`, so `fetch-tags: true` must stay),
  `uv sync --locked`, `ruff check`, `ruff format --check`, `ty check`, `deptry .`, `pytest`. deptry fails on a
  dependency that is declared but not imported, or imported but not declared; it scans the package and `scripts/`
  (its default excludes `tests/`) and has no exceptions configured, because its first run found nothing.
- **`ui`**, in `ui/`: Python 3.14 for the export, the Node line in `ui/.nvmrc` (26), Corepack's pnpm,
  `pnpm install --frozen-lockfile`, then `pnpm check`, which exports the glossary, type-checks, builds the site and
  tests it ([the site](ui.md)).
- **`features`**: control-tower's released action (its ADR-0038), pinned by commit, which runs its `features.py` on
  Python 3.14 with `--root .`; the statements marked `untested` are a ratchet held in `features.toml` (none today).
- **`secrets`**, pull requests only: the shared gitleaks action over the pull request's commits, base to head, with
  `.gitleaks.toml` (gitleaks' default rules, no allowlist).

## Releases (`release-assets.yml`)

On a published release, or by hand with a `tag` input; each job uploads its file with `gh release upload --clobber`:

- **`pdf`**: the default branch's code (with full history and tags) builds `businessglossary-<tag>.pdf` from the
  tag's data ([release PDF](release-pdf.md)).
- **`scorecard`** and **`metrics`**: [release metrics](release-metrics.md).
- **`sbom`**: from the tag's checkout, `uv export --frozen --format cyclonedx1.5 --no-dev --all-extras` writes
  `sbom.cdx.json` (runtime dependencies with the `pdf` extra; nothing is installed), checked to be a CycloneDX
  document before upload.

## Daily report (`report.yml`)

Every day at 05:17 UTC, or by hand, jan-ru/control-tower's shared workflow makes this repository's report on itself: a page
as the run's summary, and a file that goes to the app at `https://report.jrmuller.nl`, behind a login (control-tower
ADR-0050 to ADR-0052). It may read this repository, and uses no secret.

## Dependabot

Weekly, on Mondays, for GitHub Actions, for uv and for npm in `/ui`. Major bumps of `@types/node` are ignored: it
follows the Node line.

## Behaviour

`uv run pytest`. Each statement ends in the tests that prove it, written `path::test` from the repository root.

- The package needs Python 3.14 or later: `tests/test_workflows.py::test_the_package_needs_python_3_14_or_later`
- `import businessglossary` works without the `pdf` extra's reportlab: `tests/test_pdf_markup.py::test_core_import_does_not_load_reportlab`
- CI runs ruff, ruff format, ty, deptry and pytest on Python 3.14 and 3.15 with the locked dependencies: `tests/test_workflows.py::test_ci_runs_ruff_ruff_format_ty_deptry_and_pytest_on_python_3_14_and_3_15_with_the_locked_dependencies`
- CI checks, builds and tests the site on Node 26 with the locked dependencies: `tests/test_workflows.py::test_ci_checks_the_site_on_node_26_with_the_locked_dependencies`
- CI fails when a tracked file belongs to no feature or a spec cites a test that does not exist: `tests/test_workflows.py::test_ci_checks_that_every_file_belongs_to_a_feature_and_every_citation_exists`
- Every pull request's commits are scanned for secrets: `tests/test_workflows.py::test_every_pull_request_s_commits_are_scanned_for_secrets`
- A published release gets its PDF, `metrics.json` and `sbom.cdx.json` attached: `tests/test_workflows.py::test_a_published_release_gets_its_pdf_metrics_and_sbom_attached`
- The daily report comes from control-tower's shared workflow, pinned to a commit, daily and by hand, which may only read and ask for a signed token: `tests/test_workflows.py::test_the_daily_report_is_control_tower_s_shared_workflow_which_may_only_read`

## Known gaps (as found on 2026-12-09)

- **`.python-version` is 3.15, not the 3.14 floor.** Local runs and the release jobs (whose setup-uv steps set no
  Python version) use 3.15, so the floor is exercised only by CI's 3.14 leg. The test suite passed on 3.15 locally
  on 2026-12-09 (111 passed).
- **actionlint is not run.** The tests read the workflows as data; no test runs them.
- **The `secrets` check is not required**: the design leaves a ruleset to control-tower's `github-config`.
- **The PDF of an old tag is built with today's code**, so its look follows the default branch, not the tag
  ([release PDF](release-pdf.md)).

## Out of scope

- Publishing the package to an index; consumers install from a git tag (README, "Use from another project").
- The shared actions themselves (jan-ru/.github) and the feature check (jan-ru/control-tower).
