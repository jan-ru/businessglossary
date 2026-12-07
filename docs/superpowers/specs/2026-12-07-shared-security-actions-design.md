# Scorecard and gitleaks from shared actions: design

**Status:** approved in conversation on 2026-12-07; this file records it for review.

## Goal

businessglossary's `metrics.json` gains the two security figures that jan-ru/control-tower shows and that it now
reports as "not measured": the OpenSSF Scorecard result (`security.scorecard`) and the secrets count at the tag
(`security.secrets_found`). Pull requests are checked for secrets in their own commits.

The tools run from two shared actions in `jan-ru/.github` instead of a fourth copy of the steps. finance-tools,
cap-tools and my-svelte-app each run their own copy today (control-tower ADR-0009, ADR-0011); any repository can call
the shared actions in a few lines.

## Out of scope

- Moving finance-tools, cap-tools and my-svelte-app to the shared actions. Each is a later pull request in its own
  repository; their copies keep working meanwhile.
- Making the pull request secrets check required. businessglossary's `master` has no ruleset; adding one is a
  settings change for control-tower's `github-config` and the maintainer's decision.
- Adding repositories automatically. jan-ru is a personal account, so GitHub cannot impose a workflow on every
  repository; each one calls the actions itself.
- Scanning git history. As ADR-0011 decides, the release count covers the tree at the tag and the pull request check
  covers new commits. A one-time scan of businessglossary's history on 2026-12-07 (gitleaks 8.30.1) found nothing,
  and neither did a scan of the tree.

## Part 1: jan-ru/.github

### `actions/gitleaks/action.yml`

A composite action.

- **Install.** gitleaks 8.30.1, `linux_x64`, downloaded from the gitleaks release and checked with
  `sha256sum -c` against `551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb` (the value
  finance-tools pins today). Version and hash are changed together.
- **Inputs.**
  - `scan`: `tree` or `commits`. Anything else fails the step.
  - `path`: the directory to scan, default `.`. Its `.gitleaks.toml`, if there is one, is the configuration.
  - `base`, `head`: the pull request's base and head commits, for `commits`.
- **`scan: tree`.** `gitleaks dir --redact --no-banner --exit-code 0 --report-format json` over `path`, into a
  report in `$RUNNER_TEMP`. Its length, read with `jq`, is the output `count`. A finding is not a failure: a count
  above 0 prints a warning naming the number only. A scan that fails, or a report that is not a JSON list, fails
  the step, and `count` stays unset.
- **`scan: commits`.** Both commits must exist in the checkout (`git cat-file -e "$c^{commit}"`); otherwise the step
  fails, because gitleaks reports no leaks for a range git cannot resolve. Then
  `gitleaks git --redact --no-banner --log-opts="$BASE..$HEAD"` in `path`. Any finding fails the step.
- **Output stays redacted.** No report is uploaded and no value is printed.
- **Inputs reach the shell only through `env`**, never through `${{ }}` inside `run:`.

### `actions/scorecard/action.yml`

A composite action.

- **Install.** Scorecard 5.7.0, `linux_amd64`, checked against
  `3b08ec0a8681806c3e744ec9210742a502c7d66f06f25523b70f7128738235d3`.
- **Inputs.** `token`: the token Scorecard reads the repository with, normally `github.token`. `repository`: default
  `github.repository`.
- **Run.** `scorecard --repo=github.com/<repository> --format=json`, default mode, no checkout (ADR-0009).
- **Shape.** The jq program finance-tools uses today turns the raw result into ADR-0005's object: `version` and
  `score` as Scorecard reports them, and `checks`, holding each check whose score is an integer from 0 to 10. A check
  Scorecard could not decide (-1) is left out, and `checks` is left out when none was decided. An overall score that
  is not a number from 0 to 10, or a missing version, gives nothing.
- **Outputs.** `result`: the object as compact JSON, or empty when there is nothing. `file`: the path of a file holding
  it, set only when there is a result.
- **Permissions are the caller's.** The calling job grants `contents`, `actions`, `checks`, `issues`,
  `pull-requests`, `statuses` and `security-events`, each `read`, as finance-tools' job does. The action's
  description lists them, and so does ADR-0002.

### Tests and checks

- The jq program lives in its own file, `actions/scorecard/shape.jq`, which the action runs and the tests read.
- `tests/test_scorecard_shape.py`: pytest runs `jq -f shape.jq` against raw results. Cases: all checks decided; some
  -1 checks, which are left out; none decided, so `checks` is left out; an overall -1, which gives nothing; a missing
  version, which gives nothing; a fractional check score, which is left out.
- actionlint checks workflows, not `action.yml` files, so it doesn't cover the actions; the gitleaks scan step is tested
  instead by running it, read from `action.yml`, against a stand-in `gitleaks` (see the plan's "Rulings on the spec").

### ADR-0002: Scorecard and gitleaks run from shared actions

Records that the two tools run from `jan-ru/.github/actions/{scorecard,gitleaks}`, pinned by the caller to a full
commit SHA. It replaces "each repository runs its own copy" in control-tower ADR-0009 and ADR-0011, and keeps
everything else they decide: the tools, their versions and hashes, the modes, the redaction and the output shape.
Callers move over one pull request at a time; until then a copy and the shared action give the same result.
Version bumps happen once, here.

## Part 2: businessglossary

Merged after Part 1, pinned to the commit that merged it.

### `.gitleaks.toml`

```toml
# gitleaks configuration (jan-ru/control-tower ADR-0011). The pull request check in main.yml and the release count
# in release-assets.yml both read it. Every allowlist says why its matches are not secrets; a change here is a change
# to a check and goes through review like one. A single line can instead carry `gitleaks:allow` in a comment.
[extend]
useDefault = true
```

### CI: `main.yml`

A job `secrets`, on `pull_request` only:

- `contents: read`;
- a checkout with `fetch-depth: 0`, so both commits are present;
- `jan-ru/.github/actions/gitleaks@<sha>` with `scan: commits`, `base` and `head` taken from the pull request
  event.

### Release: `release-assets.yml`

- **`scorecard` job (new).** No checkout. It has the read permissions listed above and calls
  `jan-ru/.github/actions/scorecard@<sha>`, passing `github.token`. When there is a result, it is uploaded as the
  workflow artifact `scorecard`.
- **`metrics` job.**
  - `needs: scorecard`, with `if: ${{ !cancelled() }}`, so a failed Scorecard run doesn't stop the metrics.
  - Straight after checking out the tag into `release/`, before `uv sync`, it calls
    `jan-ru/.github/actions/gitleaks@<sha>` with `scan: tree` and `path: release`. That step has
    `continue-on-error: true`, so a failed scan leaves the count out instead of stopping the metrics.
  - It downloads the `scorecard` artifact if there is one, then passes `--scorecard` and `--secrets-found` to the
    script when it has them.

### `scripts/release_metrics.py`

- `--scorecard FILE`: the action's object. It is checked against ADR-0005's shape:
  - `version` is a non-empty string;
  - `score` is a number from 0 to 10;
  - `checks`, if present, maps names in Scorecard's form (`Binary-Artifacts`) to integers from 0 to 10.

  If it is valid, it becomes `security.scorecard`. A missing file, or one that fails these checks, is left out with
  a warning, as the other reports are.
- `--secrets-found N`: a count of 0 or more. It becomes `security.secrets_found`. An empty value is ignored, because
  the workflow passes it when the scan step gave no count. A value that is not a whole number of 0 or more is
  refused, like the other bad arguments.
- `security` is written only when it holds at least one field.

### Tests

New cases in `tests/test_release_metrics.py`, each validated against the copied v1 schema:
- with both fields;
- with Scorecard only, and with secrets only;
- a malformed Scorecard object;
- an empty `--secrets-found`;
- a negative or non-numeric count, which is refused.

### README

The "Release assets" section says `metrics.json` also holds the Scorecard result and the secrets count, and that pull
requests are checked for secrets.

## Order and rollout

1. A pull request to `jan-ru/.github` with the two actions, their tests and ADR-0002. It is merged with a squash
   merge, as that repository does.
2. A pull request to businessglossary, pinned to the commit from step 1.
3. Run `release-assets.yml` for v0.1.3. The collector never replaces a measurement it has stored, so this reaches the
   report only if it runs before the collection that first stores v0.1.3 (the daily one is at 06:30 UTC). Otherwise
   the next release carries the fields.
4. Run the collection and check businessglossary's Scorecard and Secrets rows.

## Risks

- **Scorecard needs wider read access than the other jobs.** Its job has no checkout and runs no code from the
  repository; only the pinned, hash-checked binary sees the token.
- **A shared action changes all its callers at once.** Callers pin a full SHA, so a change in `jan-ru/.github`
  reaches a repository only when that repository updates its pin.
- **Scorecard results are as of the run, not the tag** (ADR-0009). This is unchanged.
