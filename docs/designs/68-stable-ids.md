# Design: released concept ids never disappear (#68)

- **Issue:** jan-ru/businessglossary#68, from finance-tools ADR-141 section 5 (and ADR-128 sections 4 and 5).
- **Class:** Architectural. Working document: removed by the build PR before it merges.
- **Status:** approved 2026-12-17.

## Why

finance-tools links Python classes, C4 elements, dbt YAML and a generated where-used view to concept ids
(its `concept_links` check). A released id is an interface: when a release drops or renames one, every link
to it breaks at the next pin bump. ADR-128 section 4 already rules that a released id is never renamed or
removed; nothing here checks it. No id has been removed in any release so far (v0.1.0 to v0.1.7).

## Decision

### 1. The rule is pure and lives in `validate`

- `validate(schemes, released=frozenset())` takes an optional set of released ids.
- It reports one problem per released id that no concept in any scheme has, ids sorted:
  `released id 'x' is missing: keep it and mark it deprecated`.
- Ids are global, so a concept that moved to another scheme is present.
- These problems follow the duplicate-id problems, before the per-concept ones.
- The default empty set leaves `validate` exactly as it is: the command line and every caller are unchanged.
- Shape: one set difference over the `ids` set `validate` already builds, mapped to messages. No state.

### 2. Git is read at the edge, by a test

- `tests/test_stable_ids.py` reads the highest `v*` tag with the existing `businessglossary.pdf.history`
  (`tags`, `release`), collects its concept ids and asserts that `validate` of the packaged glossary with
  `released=` those ids reports no missing id.
- CI already checks out the history with tags (`fetch-depth: 0`, `fetch-tags: true`), so every pull request
  is compared with the last release. On a release pull request the last tag is the previous release.
- A checkout with no `v*` tag fails the test with a message saying to fetch the tags; it never skips, so a
  broken checkout cannot hide a removal.
- Comparing with the last tag equals comparing with every id ever released, because each release is held to
  its predecessor and no earlier release removed an id.
- The history reader sits in the `pdf` package, whose `__init__` imports `reportlab`; the dev environment
  installs the `pdf` extra, so the test pays nothing. Moving the reader into the core package is out of scope.

Not chosen: a `validate --since <tag>` flag (git in the command line, no caller needs it); `validate` reading
git when run in a checkout (a pure function would depend on where it runs).

### 3. Retiring and renaming

- A retired concept keeps its entry with `status: deprecated`. Its definition can name the concept that
  replaces it; there is no `replaced_by` field (no tool needs one yet).
- A rename is a new concept plus the old one deprecated.

### 4. Docs

- `docs/specs/glossary.md`: an "Ids are stable" statement and a new item in the Validation list, each ending
  in the tests that prove it.
- `README.md`: one line beside the `status:` example on what `deprecated` means.
- No changelog file here: the release notes of v0.1.8 carry it.

## Tests (written first, each shown failing)

1. A released id that no concept has gives exactly the message above.
2. A released id whose concept moved to another scheme gives no problem.
3. A deprecated concept counts as present.
4. Without `released`, `validate` returns what it returned before (the real glossary stays valid).
5. Against the real repository's last tag, the packaged glossary has no missing id.
6. In the `glossary_repo` fixture (its v0.2.0 drops `y` and moves `w` to scheme `b`), comparing v0.2.0 with
   v0.1.0's ids reports `y` only.
7. The last tag is the highest version, and a repository with no `v*` tag fails, never skips.

## Delivery

One pull request closes #68, with this design and its plan removed before merge. A release (v0.1.8) follows
only when asked. finance-tools records it in ADR-141 section 5 with its next pin bump, not here.
