# Stable concept ids Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `validate` reports a released concept id that no concept has, and a test holds every pull request to the last release tag (#68).

**Architecture:** A pure rule in `validate.py` (an optional `released` id set, one set difference); git is read only at the edge, in `tests/test_stable_ids.py`, through the existing `businessglossary.pdf.history` (`tags`, `release`).

**Tech Stack:** Python 3.14, pydantic models, pytest, uv, ruff, ty.

**Spec:** `docs/designs/68-stable-ids.md` (approved 2026-12-17).

## Global Constraints

- Python 3.14+; run everything with `uv run` (`uv run pytest`, `uv run ruff check`, `uv run ruff format --check`, `uv run ty check`, `uv run deptry .`).
- The message is exactly: `released id '<id>' is missing: keep it and mark it deprecated` (the id through `!r`).
- Missing-id problems come after the duplicate-id problems and before the per-concept problems; ids sorted.
- `validate(schemes)` without `released` returns exactly what it returns today.
- No git in `businessglossary/` code: only the test reads tags. `import businessglossary` must still not load reportlab (`tests/test_pdf_markup.py::test_core_import_does_not_load_reportlab`).
- Every tracked file is owned by a feature in `features.toml`, and every spec Behaviour bullet ends in `path::test` citations that exist (control-tower's features check, run in CI).
- Do not touch `docs/designs/`. Commits end with `Co-Authored-By: <your model> <noreply@anthropic.com>` and mention #68.
- After committing, run the whole suite (`uv run pytest`) and the four linters on a clean `git status`, and report their last lines.

---

### Task 1: The rule in `validate`

**Files:**
- Modify: `businessglossary/validate.py` (imports; new `_missing_released`; `validate`)
- Test: `tests/test_glossary.py` (four new tests, after `test_duplicate_id`)

**Interfaces:**
- Produces: `validate(schemes: tuple[Scheme, ...], released: AbstractSet[str] = frozenset()) -> list[str]`.

- [ ] **Step 1: Write the failing tests** in `tests/test_glossary.py`, after `test_duplicate_id`:

```python
MISSING = "released id {!r} is missing: keep it and mark it deprecated"


def test_a_released_id_that_no_concept_has_is_reported():
    assert validate(scheme(concept("a")), released=frozenset({"a", "c", "b"})) == [
        MISSING.format("b"),
        MISSING.format("c"),
    ]


def test_a_released_id_that_moved_to_another_scheme_is_present():
    moved = (
        Scheme(id="s", title={"en": "S"}, concepts=(concept("a"),)),
        Scheme(id="t", title={"en": "T"}, concepts=(concept("b"),)),
    )
    assert validate(moved, released=frozenset({"a", "b"})) == []


def test_a_deprecated_concept_is_present():
    assert validate(scheme(concept("a", status="deprecated")), released=frozenset({"a"})) == []


def test_missing_released_ids_follow_the_duplicates_and_precede_the_concepts():
    problems = validate(scheme(concept("a"), concept("a", pref_label={"nl": "a"})), released=frozenset({"z"}))
    assert problems == ["duplicate id: a (2 times)", MISSING.format("z"), "a: no 'en' prefLabel"]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/test_glossary.py -k "released or deprecated" -v`
Expected: FAIL with `TypeError: validate() got an unexpected keyword argument 'released'`.

- [ ] **Step 3: Implement** in `businessglossary/validate.py`:

Change the import line `from collections.abc import Iterable` to:

```python
from collections.abc import Iterable
from collections.abc import Set as AbstractSet
```

Add after `_duplicates`:

```python
def _missing_released(released: AbstractSet[str], ids: set[str]) -> list[str]:
    """One problem per released id that no concept has (finance-tools ADR-141 section 5).

    A released id is an interface other repositories link to: retire a concept by marking it
    ``deprecated``, never by deleting it.
    """
    return [f"released id {i!r} is missing: keep it and mark it deprecated" for i in sorted(set(released) - ids)]
```

Replace `validate` with:

```python
def validate(schemes: tuple[Scheme, ...], released: AbstractSet[str] = frozenset()) -> list[str]:
    """Every problem found across ``schemes``; ``released`` holds the ids of the last release."""
    concepts = concepts_of(schemes)
    ids = {c.id for c in concepts}
    problems = _duplicates("scheme id", (s.id for s in schemes)) + _duplicates("id", (c.id for c in concepts))
    problems += _missing_released(released, ids)
    for concept in concepts:
        problems += _label_problems(concept)
        problems += _link_problems(concept, ids)
        problems += _match_problems(concept)
    return problems + _shared_labels(concepts) + _broader_cycles(concepts)
```

Update the module docstring's first paragraph only if it lists the checks (it does not today; leave it).

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/test_glossary.py -v`
Expected: all pass, including `test_real_glossary_is_valid` (the default is unchanged).

- [ ] **Step 5: Lint, type-check and commit**

```bash
uv run ruff check && uv run ruff format --check && uv run ty check
git add businessglossary/validate.py tests/test_glossary.py
git commit -m "validate: report a released concept id that no concept has (#68)"
```

---

### Task 2: Hold each pull request to the last release; spec and README

**Files:**
- Create: `tests/test_stable_ids.py`
- Modify: `features.toml` (glossary feature `code` list: add `"tests/test_stable_ids.py",` after `"tests/test_glossary.py",`)
- Modify: `docs/specs/glossary.md` (Decisions, Validation list, Behaviour)
- Modify: `README.md` (the `status:` line of the YAML example)

**Interfaces:**
- Consumes: `validate(schemes, released=...)` from Task 1; `businessglossary.pdf.history.tags(repo) -> list[str]` (oldest version first) and `release(repo, tag) -> Release` (`.schemes`); the `glossary_repo` fixture in `tests/conftest.py` (v0.1.0: a = x, y, w; b = v. v0.2.0: a = x, z; b = v, w).

- [ ] **Step 1: Write the tests** — `tests/test_stable_ids.py`:

```python
"""Released concept ids never disappear: each pull request is held to the last release tag.

finance-tools links code, its C4 model and dbt YAML to concept ids (its ADR-141), so a released id is an
interface. The rule is ``validate``'s ``released`` argument; this test reads the last tag from git.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

import businessglossary as bg
from businessglossary.pdf.history import release, tags
from businessglossary.validate import validate

ROOT = Path(__file__).resolve().parent.parent
MISSING = "released id {!r} is missing: keep it and mark it deprecated"


def ids_at(repo: Path, tag: str) -> frozenset[str]:
    return frozenset(c.id for s in release(repo, tag).schemes for c in s.concepts)


def last_release_ids(repo: Path) -> frozenset[str]:
    """The concept ids of the highest ``v*`` tag in ``repo``; fails, never skips, when there is none."""
    found = tags(repo)
    if not found:
        pytest.fail(f"no v* tag in {repo}: fetch the tags (git fetch --tags) to compare with the last release")
    return ids_at(repo, found[-1])


def missing(problems: list[str]) -> list[str]:
    return [p for p in problems if p.startswith("released id ")]


def test_no_id_of_the_last_release_is_missing():
    assert missing(validate(bg.load(), released=last_release_ids(ROOT))) == []


def test_a_dropped_id_is_reported_and_a_moved_one_is_not(glossary_repo: Path):
    new = release(glossary_repo, "v0.2.0").schemes
    assert missing(validate(new, released=ids_at(glossary_repo, "v0.1.0"))) == [MISSING.format("y")]


def test_the_last_release_is_the_highest_tag(glossary_repo: Path):
    assert last_release_ids(glossary_repo) == {"x", "z", "v", "w"}


def test_a_repository_without_tags_fails_rather_than_skips(tmp_path: Path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    with pytest.raises(pytest.fail.Exception, match="fetch the tags"):
        last_release_ids(tmp_path)
```

- [ ] **Step 2: Show the guard works.** Temporarily delete one concept from `businessglossary/glossary/governance.yaml`, run `uv run pytest tests/test_stable_ids.py -v`, and see `test_no_id_of_the_last_release_is_missing` FAIL naming that id; restore the file (`git checkout -- businessglossary/glossary/governance.yaml`) and see all four pass. Put both outputs in the report.

- [ ] **Step 3: Register the file** in `features.toml` (glossary feature, as above).

- [ ] **Step 4: Spec** — `docs/specs/glossary.md`:

In `## Decisions`, after the "Two layers of checking" bullet, add:

```markdown
- **Released ids are stable.** Other repositories link to concept ids (finance-tools ADR-141), so an id in a
  release is never removed or renamed: a retired concept stays, marked `deprecated` (its definition can name the
  concept that replaces it), and a rename is a new concept plus the old one deprecated. `validate()` checks the ids
  it is given; a test gives it the last release tag's.
```

In `## Validation`, change the opening sentence to `` `validate(schemes, released=frozenset())` returns, in this order: `` and append to item 1 (same bullet, new sentence):

```markdown
   then every id in `released` that no concept in any scheme has
   (`released id 'x' is missing: keep it and mark it deprecated`), sorted;
```

In `## Behaviour`, after the "An id used twice is reported" bullet, add:

```markdown
- A released id that no concept has is reported, after the duplicate ids; a concept that moved to another scheme
  or is `deprecated` is still present: `tests/test_glossary.py::test_a_released_id_that_no_concept_has_is_reported`,
  `tests/test_glossary.py::test_a_released_id_that_moved_to_another_scheme_is_present`,
  `tests/test_glossary.py::test_a_deprecated_concept_is_present`,
  `tests/test_glossary.py::test_missing_released_ids_follow_the_duplicates_and_precede_the_concepts`
- No id of the last `v*` tag is missing from the packaged glossary; a dropped id is found and a moved one is not;
  the last tag is the highest version, and a checkout without tags fails rather than skips:
  `tests/test_stable_ids.py::test_no_id_of_the_last_release_is_missing`,
  `tests/test_stable_ids.py::test_a_dropped_id_is_reported_and_a_moved_one_is_not`,
  `tests/test_stable_ids.py::test_the_last_release_is_the_highest_tag`,
  `tests/test_stable_ids.py::test_a_repository_without_tags_fails_rather_than_skips`
```

Keep the file's existing line wrapping style (about 120 characters).

- [ ] **Step 5: README** — in the YAML example, replace the comment on the `status:` line so it reads:

```yaml
  status: draft               # draft | approved | deprecated (approved needs an owner; deprecated retires a released id, never delete it)
```

- [ ] **Step 6: Verify and commit**

```bash
uv run pytest && uv run ruff check && uv run ruff format --check && uv run ty check && uv run deptry .
git add tests/test_stable_ids.py features.toml docs/specs/glossary.md README.md
git commit -m "test: hold each pull request to the last release's concept ids; spec and README (#68)"
```

If control-tower is checked out beside this repository, also run its features check
(`python3 <control-tower>/scripts/features.py --root .`) and paste its result; otherwise say so.
