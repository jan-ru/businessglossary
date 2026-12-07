# Release PDF Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every businessglossary release gets a PDF, `businessglossary-<tag>.pdf`, in the format of the finance-tools overview PDF. It holds an overview, what changed, the release history and every term.

**Architecture:** A new subpackage, `businessglossary/pdf/`, sits behind an optional `pdf` extra (reportlab).
- `history.py` reads the glossary at each `v*` tag from git and compares two glossaries.
- `markup.py` turns the glossary's Markdown into reportlab paragraph markup.
- `pages.py` turns that data into flowables.
- `document.py` lays them out on A4, with the cover band and a numbered footer.
- `build()` in `pdf/__init__.py` makes two passes, so the contents can show page numbers, and writes the file atomically.

A new `pdf` CLI command and a release workflow sit on top.

**Tech Stack:** Python ≥3.13, reportlab ≥4, pydantic, PyYAML, git (subprocess), pytest, uv, ruff, ty, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-06-release-pdf-design.md`

## Global Constraints

- Packaging: `[project.optional-dependencies] pdf = ["reportlab>=4"]`. The dev group installs reportlab too, so tests and ty see it.
- `import businessglossary` must never import reportlab. Only `businessglossary.pdf` and the `pdf` command do.
- The output is byte-identical for equal input (`rl_config.invariant = 1`). The date always comes from the tag's commit, never from the clock.
- Page format, copied from finance-tools (copied, not imported):
  - A4; side margin 15 mm, top 14 mm, bottom 16 mm; frame padding 6 pt.
  - The cover has an `#1f4e79` band 38 mm tall and no footer.
  - Every other page has a footer: the release date at left, the file name centred, `n/total` at right.
- Refuse rather than guess:
  - a missing tag, a non-git `--repo`, or a tag whose glossary doesn't load stops the build with its name;
  - no partial PDF is ever left behind.
- Escape `<`, `>` and `&` (and `"` in attributes) before handing text to reportlab's `Paragraph`.
- The page text is English.
- Line length 120. ruff check, ruff format --check, ty check and pytest must all stay clean.
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Work on the branch `feat/release-pdf`. Don't push or open a PR until the user asks.

## File Structure

| File | Responsibility |
|---|---|
| `pyproject.toml`, `uv.lock` | The `pdf` extra, and reportlab in the dev group |
| `businessglossary/pdf/__init__.py` | `build(release, out, repo)`: collect, render in two passes, write atomically |
| `businessglossary/pdf/markup.py` | Markdown (emphasis, code, links, bullets, paragraphs) to reportlab markup. Standard library only |
| `businessglossary/pdf/history.py` | `Release`, `Change`, `HistoryRow`, `HistoryError`; `tags`, `release`, `history`, `diff`, `history_rows` |
| `businessglossary/pdf/styles.py` | Colour tokens, paragraph styles, `WIDTH` |
| `businessglossary/pdf/pages.py` | `cover`, `glance`, `changes`, `history_table`, `scheme_section` |
| `businessglossary/pdf/document.py` | `Anchor`, `write_pdf` (A4, cover band, numbered footer, invariant) |
| `businessglossary/__main__.py` | The `pdf` subcommand |
| `.github/workflows/release-pdf.yml` | Builds and uploads the PDF for a release |
| `tests/conftest.py` | `glossary_repo` fixture: a temporary git repository with two tags |
| `tests/test_pdf_markup.py`, `tests/test_pdf_history.py`, `tests/test_pdf_pages.py`, `tests/test_pdf_build.py`, `tests/test_cli_pdf.py` | Tests |
| `README.md` | A short "Release PDF" section |

---

### Task 1: The `pdf` extra and the Markdown converter

**Files:**
- Modify: `pyproject.toml`
- Modify: `uv.lock` (with `uv lock`)
- Create: `businessglossary/pdf/__init__.py`
- Create: `businessglossary/pdf/markup.py`
- Test: `tests/test_pdf_markup.py`

**Interfaces:**
- Produces:
  - `inline(text: str) -> str`: escaped reportlab markup with `<b>`, `<i>`, `<font face="Courier">` and `<link href=…>`.
  - `blocks(text: str) -> list[tuple[str, bool]]`: `(raw text, is_bullet)` for each paragraph or bullet item. The text is not yet passed through `inline`.

- [ ] **Step 1: Add the extra and the dev dependency**

In `pyproject.toml`, add this after the `dependencies` list:

```toml
[project.optional-dependencies]
pdf = ["reportlab>=4"]
```

Then change the dev group to:

```toml
[dependency-groups]
dev = [
    "pytest>=9.2",
    "reportlab>=4",
    "ruff>=0.17",
    "ty>=1.2.0",
]
```

Run: `uv lock && uv sync`
Expected: the lock gains reportlab (and pillow, which it depends on), and `uv run python -c "import reportlab"` succeeds.

- [ ] **Step 2: Create the package marker**

`businessglossary/pdf/__init__.py`:

```python
"""The release PDF: an overview of the glossary at a tag (needs the ``pdf`` extra)."""
```

- [ ] **Step 3: Write the failing tests**

`tests/test_pdf_markup.py`:

```python
"""Markdown in labels and definitions becomes reportlab paragraph markup."""

from businessglossary.pdf.markup import blocks, inline


def test_escapes_markup_characters():
    assert inline("a < b & c > d") == "a &lt; b &amp; c &gt; d"


def test_bold_italic_code():
    assert inline("**RJ** (*Raad*) and `alm`") == '<b>RJ</b> (<i>Raad</i>) and <font face="Courier">alm</font>'


def test_code_is_not_emphasised():
    assert inline("`a*b*c`") == '<font face="Courier">a*b*c</font>'


def test_link_keeps_its_target():
    out = inline("see [ADR-0006](https://example.org/a?x=1&y=2)")
    assert out == 'see <link href="https://example.org/a?x=1&amp;y=2" color="#1f4e79">ADR-0006</link>'


def test_lone_asterisk_is_left_alone():
    assert inline("a * b") == "a * b"


def test_blocks_split_paragraphs_and_bullets():
    text = "First line\ncontinues.\n\n- one\n  wraps\n- two\n\nAfter."
    assert blocks(text) == [
        ("First line continues.", False),
        ("one wraps", True),
        ("two", True),
        ("After.", False),
    ]


def test_blocks_of_a_single_line():
    assert blocks("Just this.") == [("Just this.", False)]
```

- [ ] **Step 4: Run them to see them fail**

Run: `uv run pytest tests/test_pdf_markup.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'businessglossary.pdf.markup'`

- [ ] **Step 5: Implement `markup.py`**

`businessglossary/pdf/markup.py`:

```python
"""The glossary's Markdown as reportlab paragraph markup.

Labels and definitions use a small Markdown subset: ``**bold**``, ``*italic*``, ```code```,
``[text](url)``, ``- `` bullets and blank-line paragraphs. Anything else is shown as text,
escaped, so reportlab never reads it as markup.
"""

from __future__ import annotations

import re
from xml.sax.saxutils import escape

ACCENT_HEX = "#1f4e79"

_CODE = re.compile(r"`([^`]+)`")
_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_ITALIC = re.compile(r"(?<![*\w])\*(?=\S)(.+?)(?<=\S)\*(?![*\w])")
_HELD = re.compile("\x00(\\d+)\x00")


def inline(text: str) -> str:
    """``text`` with Markdown emphasis, code and links as reportlab markup, the rest escaped."""
    s = escape(text, {'"': "&quot;"})
    held: list[str] = []

    def hold(m: re.Match[str]) -> str:
        held.append(m.group(1))
        return f"\x00{len(held) - 1}\x00"

    s = _CODE.sub(hold, s)
    s = _LINK.sub(lambda m: f'<link href="{m.group(2)}" color="{ACCENT_HEX}">{m.group(1)}</link>', s)
    s = _BOLD.sub(r"<b>\1</b>", s)
    s = _ITALIC.sub(r"<i>\1</i>", s)
    return _HELD.sub(lambda m: f'<font face="Courier">{held[int(m.group(1))]}</font>', s)


def blocks(text: str) -> list[tuple[str, bool]]:
    """``text`` split into paragraphs and ``- `` bullet items, as ``(text, is_bullet)``.

    A blank line ends a block; a line that starts with ``- `` starts a bullet; any other
    line continues the current block.
    """
    out: list[tuple[str, bool]] = []
    lines: list[str] = []
    bullet = False
    for raw in text.splitlines():
        line = raw.strip()
        if line and not line.startswith("- "):
            lines.append(line)
            continue
        if lines:
            out.append((" ".join(lines), bullet))
        lines, bullet = ([line[2:]], True) if line else ([], False)
    if lines:
        out.append((" ".join(lines), bullet))
    return out
```

- [ ] **Step 6: Run them to see them pass**

Run: `uv run pytest tests/test_pdf_markup.py -v`
Expected: all 7 PASS.

- [ ] **Step 7: Check that `import businessglossary` doesn't pull in reportlab**

Add this to `tests/test_pdf_markup.py`:

```python
def test_core_import_does_not_load_reportlab():
    import subprocess
    import sys

    code = "import sys, businessglossary; businessglossary.load(); assert 'reportlab' not in sys.modules"
    subprocess.run([sys.executable, "-c", code], check=True)
```

Run: `uv run pytest tests/test_pdf_markup.py -v && uv run ruff check && uv run ruff format --check && uv run ty check`
Expected: 8 PASS; the linters are clean.

- [ ] **Step 8: Commit**

```bash
git add pyproject.toml uv.lock businessglossary/pdf/__init__.py businessglossary/pdf/markup.py tests/test_pdf_markup.py
git commit -m "$(cat <<'EOF'
PDF: the pdf extra and a Markdown-to-reportlab converter

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
)"
```

---

### Task 2: The glossary at each tag, and what changed

**Files:**
- Create: `businessglossary/pdf/history.py`
- Create: `tests/conftest.py`
- Test: `tests/test_pdf_history.py`

**Interfaces:**
- Consumes: `businessglossary.model.Scheme`, `businessglossary.model.PIVOT_LANGUAGE`.
- Produces:
  - `class HistoryError(Exception)`
  - `@dataclass(frozen=True) class Release`: `tag: str`, `date: str` (YYYY-MM-DD), `commit: str` (8 hex), `schemes: tuple[Scheme, ...]`
  - `@dataclass(frozen=True) class Change`: `added: tuple[str, ...]`, `removed: tuple[str, ...]`, `changed: tuple[tuple[str, tuple[str, ...]], ...]`, each sorted by id
  - `@dataclass(frozen=True) class HistoryRow`: `tag: str`, `date: str`, `terms: int`, `change: Change | None`
  - `GLOSSARY_PATH = "businessglossary/glossary"`
  - `FIELDS = ("pref_label", "alt_labels", "definition", "broader", "related", "status", "scheme")`
  - `tags(repo: Path) -> list[str]`: the `v*` tags in version order, oldest first
  - `release(repo: Path, tag: str) -> Release`
  - `history(repo: Path, upto: str) -> list[Release]`: every tag up to and including `upto`, oldest first
  - `diff(old: tuple[Scheme, ...], new: tuple[Scheme, ...]) -> Change`
  - `history_rows(releases: list[Release]) -> list[HistoryRow]`: newest first; the first release has `change=None`
- Fixture `glossary_repo` (`tests/conftest.py`): a `Path` to a git repository with tags `v0.1.0` (2026-01-10) and `v0.2.0` (2026-02-20). Between them:
  - `x` changes its definition;
  - `y` is removed;
  - `z` is added (in scheme `a`);
  - `w` moves from scheme `a` to scheme `b`.

- [ ] **Step 1: Write the fixture**

`tests/conftest.py`:

```python
"""Shared fixtures: a throwaway git repository with a tagged glossary history."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
import yaml

GLOSSARY = "businessglossary/glossary"


def _concept(cid: str, definition: str = "A term.", **kw) -> dict:
    return {"id": cid, "pref_label": {"en": cid.upper()}, "definition": definition, **kw}


def _scheme(sid: str, *concepts: dict) -> dict:
    return {
        "id": sid,
        "title": {"en": f"Scheme {sid.upper()}"},
        "description": f"About {sid}.",
        "concepts": list(concepts),
    }


def _git(repo: Path, *args: str, date: str = "2026-01-01T12:00:00+00:00") -> str:
    env = {**os.environ, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}
    cmd = [
        "git",
        "-c",
        "user.name=test",
        "-c",
        "user.email=test@example.invalid",
        "-c",
        "commit.gpgsign=false",
        "-c",
        "tag.gpgsign=false",
        *args,
    ]
    return subprocess.run(cmd, cwd=repo, env=env, check=True, capture_output=True, text=True).stdout


def write_tag(repo: Path, tag: str, date: str, schemes: dict[str, dict]) -> None:
    """Replace the glossary with ``schemes`` (file stem -> scheme), commit and tag it on ``date``."""
    folder = repo / GLOSSARY
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.yaml"):
        old.unlink()
    for stem, scheme in schemes.items():
        (folder / f"{stem}.yaml").write_text(yaml.safe_dump(scheme, sort_keys=False), encoding="utf-8")
    _git(repo, "add", "-A", date=date)
    _git(repo, "commit", "-q", "-m", tag, date=date)
    _git(repo, "tag", "-a", tag, "-m", tag, date=date)


@pytest.fixture
def glossary_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "master")
    write_tag(
        repo,
        "v0.1.0",
        "2026-01-10T12:00:00+00:00",
        {
            "a": _scheme("a", _concept("x", "Old."), _concept("y"), _concept("w", group="G")),
            "b": _scheme("b", _concept("v", pref_label={"en": "V", "nl": "Vau"}, status="approved")),
        },
    )
    write_tag(
        repo,
        "v0.2.0",
        "2026-02-20T12:00:00+00:00",
        {
            "a": _scheme(
                "a", _concept("x", "New, with **bold** & <angle>.", related=["z"]), _concept("z", related=["x"])
            ),
            "b": _scheme(
                "b", _concept("v", pref_label={"en": "V", "nl": "Vau"}, status="approved"), _concept("w", broader=["v"])
            ),
        },
    )
    return repo
```

Note: `_concept("w", group="G")` in v0.1.0 and `_concept("w", broader=["v"])` in v0.2.0 differ in `broader` as well as in `scheme`. So `w` is expected to change `("broader", "scheme")`. `group` is not one of the compared fields.

- [ ] **Step 2: Write the failing tests**

`tests/test_pdf_history.py`:

```python
"""Reading the glossary at each tag, and comparing two glossaries."""

from pathlib import Path

import pytest

from businessglossary.pdf.history import Change, HistoryError, diff, history, history_rows, release, tags
from tests.conftest import write_tag


def test_tags_in_version_order(glossary_repo: Path):
    write_tag(glossary_repo, "v0.10.0", "2026-03-01T12:00:00+00:00", {})
    assert tags(glossary_repo) == ["v0.1.0", "v0.2.0", "v0.10.0"]


def test_release_reads_the_tag_not_the_worktree(glossary_repo: Path):
    (glossary_repo / "businessglossary/glossary/a.yaml").unlink()
    rel = release(glossary_repo, "v0.1.0")
    assert (rel.tag, rel.date, len(rel.commit)) == ("v0.1.0", "2026-01-10", 8)
    assert [s.id for s in rel.schemes] == ["a", "b"]
    assert [c.id for c in rel.schemes[0].concepts] == ["x", "y", "w"]


def test_diff_added_removed_changed_and_moved(glossary_repo: Path):
    old, new = release(glossary_repo, "v0.1.0"), release(glossary_repo, "v0.2.0")
    assert diff(old.schemes, new.schemes) == Change(
        added=("z",),
        removed=("y",),
        changed=(("w", ("broader", "scheme")), ("x", ("definition", "related"))),
    )


def test_history_up_to_a_tag(glossary_repo: Path):
    assert [r.tag for r in history(glossary_repo, "v0.1.0")] == ["v0.1.0"]
    assert [r.tag for r in history(glossary_repo, "v0.2.0")] == ["v0.1.0", "v0.2.0"]


def test_history_rows_newest_first_first_release_has_no_change(glossary_repo: Path):
    rows = history_rows(history(glossary_repo, "v0.2.0"))
    assert [(r.tag, r.terms) for r in rows] == [("v0.2.0", 4), ("v0.1.0", 4)]
    assert rows[0].change is not None and rows[0].change.added == ("z",)
    assert rows[1].change is None


def test_missing_tag(glossary_repo: Path):
    with pytest.raises(HistoryError, match="no tag 'v9.9.9'"):
        history(glossary_repo, "v9.9.9")


def test_not_a_git_checkout(tmp_path: Path):
    with pytest.raises(HistoryError, match="not a git checkout"):
        tags(tmp_path)


def test_a_tag_whose_glossary_does_not_load(glossary_repo: Path):
    write_tag(glossary_repo, "v0.3.0", "2026-03-01T12:00:00+00:00", {"bad": {"id": "Not Valid", "title": {}}})
    with pytest.raises(HistoryError, match=r"v0\.3\.0: businessglossary/glossary/bad\.yaml"):
        release(glossary_repo, "v0.3.0")
```

Also create an empty `tests/__init__.py` (if none exists) so that `from tests.conftest import write_tag` works.

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest tests/test_pdf_history.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'businessglossary.pdf.history'`

- [ ] **Step 4: Implement `history.py`**

`businessglossary/pdf/history.py`:

```python
"""The glossary at each release tag, read from git, and what changed between two of them."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

import yaml
from pydantic import ValidationError

from businessglossary.model import Concept, Scheme

GLOSSARY_PATH = "businessglossary/glossary"
FIELDS = ("pref_label", "alt_labels", "definition", "broader", "related", "status", "scheme")


class HistoryError(Exception):
    """The repository, a tag, or the glossary at a tag cannot be read."""


@dataclass(frozen=True)
class Release:
    tag: str
    date: str  # YYYY-MM-DD, the tagged commit's date
    commit: str  # 8 hex digits
    schemes: tuple[Scheme, ...]


@dataclass(frozen=True)
class Change:
    added: tuple[str, ...]
    removed: tuple[str, ...]
    changed: tuple[tuple[str, tuple[str, ...]], ...]  # (id, the FIELDS that differ)


@dataclass(frozen=True)
class HistoryRow:
    tag: str
    date: str
    terms: int
    change: Change | None  # None for the first release


def _git(repo: Path, *args: str) -> str:
    try:
        done = subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True)
    except (subprocess.CalledProcessError, FileNotFoundError, NotADirectoryError) as e:
        raise HistoryError(f"git {' '.join(args)} failed in {repo}") from e
    return done.stdout


def tags(repo: Path) -> list[str]:
    """The ``v*`` tags, oldest version first."""
    try:
        subprocess.run(["git", "rev-parse", "--git-dir"], cwd=repo, check=True, capture_output=True)
    except (subprocess.CalledProcessError, FileNotFoundError, NotADirectoryError) as e:
        raise HistoryError(f"not a git checkout: {repo}") from e
    return _git(repo, "tag", "--list", "v*", "--sort=v:refname").split()


def release(repo: Path, tag: str) -> Release:
    """The glossary as it was at ``tag``, read from git (not from the working tree)."""
    if tag not in tags(repo):
        raise HistoryError(f"no tag {tag!r} in {repo}")
    commit = f"{tag}^{{commit}}"
    date = _git(repo, "log", "-1", "--format=%cs", commit).strip()
    short = _git(repo, "rev-parse", "--short=8", commit).strip()
    paths = [
        p for p in _git(repo, "ls-tree", "--name-only", commit, f"{GLOSSARY_PATH}/").split() if p.endswith(".yaml")
    ]
    schemes = []
    for path in sorted(paths):
        try:
            schemes.append(Scheme.model_validate(yaml.safe_load(_git(repo, "show", f"{commit}:{path}"))))
        except (ValidationError, yaml.YAMLError) as e:
            raise HistoryError(f"{tag}: {path} does not load: {e}") from e
    return Release(tag=tag, date=date, commit=short, schemes=tuple(schemes))


def history(repo: Path, upto: str) -> list[Release]:
    """Every release up to and including ``upto``, oldest first."""
    all_tags = tags(repo)
    if upto not in all_tags:
        raise HistoryError(f"no tag {upto!r} in {repo}")
    return [release(repo, t) for t in all_tags[: all_tags.index(upto) + 1]]


def _by_id(schemes: tuple[Scheme, ...]) -> dict[str, tuple[str, Concept]]:
    return {c.id: (s.id, c) for s in schemes for c in s.concepts}


def _fields(old: tuple[str, Concept], new: tuple[str, Concept]) -> tuple[str, ...]:
    (old_scheme, a), (new_scheme, b) = old, new
    out = [f for f in FIELDS[:-1] if getattr(a, f) != getattr(b, f)]
    return (*out, "scheme") if old_scheme != new_scheme else tuple(out)


def diff(old: tuple[Scheme, ...], new: tuple[Scheme, ...]) -> Change:
    """What changed from ``old`` to ``new``, by term id; a moved term is changed in ``scheme``."""
    before, after = _by_id(old), _by_id(new)
    changed = []
    for cid in sorted(before.keys() & after.keys()):
        fields = _fields(before[cid], after[cid])
        if fields:
            changed.append((cid, fields))
    return Change(
        added=tuple(sorted(after.keys() - before.keys())),
        removed=tuple(sorted(before.keys() - after.keys())),
        changed=tuple(changed),
    )


def history_rows(releases: list[Release]) -> list[HistoryRow]:
    """One row per release, newest first; each compared with the release before it."""
    rows = []
    for i, rel in enumerate(releases):
        change = diff(releases[i - 1].schemes, rel.schemes) if i else None
        rows.append(HistoryRow(rel.tag, rel.date, sum(len(s.concepts) for s in rel.schemes), change))
    return rows[::-1]
```

- [ ] **Step 5: Run them to see them pass**

Run: `uv run pytest tests/test_pdf_history.py -v`
Expected: all 8 PASS. If `test_a_tag_whose_glossary_does_not_load` fails on its `match`, check that the message starts with `v0.3.0: businessglossary/glossary/bad.yaml`.

- [ ] **Step 6: Lint, type-check, run the whole suite**

Run: `uv run ruff check && uv run ruff format --check && uv run ty check && uv run pytest`
Expected: clean; every test passes. Fix ruff's long-line and format complaints with `uv run ruff format`.

- [ ] **Step 7: Commit**

```bash
git add businessglossary/pdf/history.py tests/__init__.py tests/conftest.py tests/test_pdf_history.py
git commit -m "$(cat <<'EOF'
PDF: read the glossary at each tag and compare releases

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
)"
```

---

### Task 3: Styles and the page sections

**Files:**
- Create: `businessglossary/pdf/styles.py`
- Create: `businessglossary/pdf/pages.py`
- Test: `tests/test_pdf_pages.py`

**Interfaces:**
- Consumes:
  - `inline` and `blocks` (Task 1);
  - `Release`, `Change` and `HistoryRow` (Task 2);
  - `Scheme`, `Concept` and `PIVOT_LANGUAGE` (model).
- Produces (each returns `list[Flowable]`, with no leading or trailing `PageBreak`):
  - `cover(rel: Release, contents: Sequence[tuple[str, str, str]]) -> list[Flowable]`, where `contents` is `(title, description, page number)`
  - `glance(schemes: tuple[Scheme, ...]) -> list[Flowable]`
  - `changes(rel: Release, previous: Release | None, change: Change | None) -> list[Flowable]`
  - `history_table(rows: Sequence[HistoryRow]) -> list[Flowable]`
  - `scheme_section(scheme: Scheme, labels: Mapping[str, str]) -> list[Flowable]`, where `labels` maps every term id to its English label
  - `labels_of(schemes: tuple[Scheme, ...]) -> dict[str, str]`
  - `scheme_title(scheme: Scheme) -> str`: the English title (the id if it has none)
  - `styles.WIDTH` (float, points): the frame's inner width

- [ ] **Step 1: Copy the styles**

`businessglossary/pdf/styles.py`. These are the finance-tools overview tokens: only the styles this PDF uses, plus `WIDTH` and the group heading:

```python
"""Colour tokens and paragraph styles, copied from the finance-tools overview PDF so both read alike."""

from __future__ import annotations

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm

ACCENT = colors.HexColor("#1f4e79")
MUTED = colors.HexColor("#555555")
TINT = colors.HexColor("#f2f6fa")
RULE = colors.HexColor("#cccccc")

#: The frame's inner width: A4 less two 15 mm margins and two 6 pt frame paddings.
WIDTH = 210 * mm - 2 * 15 * mm - 2 * 6

title = ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=ACCENT)
sub = ParagraphStyle("s", fontName="Helvetica", fontSize=8.5, leading=11, textColor=MUTED)
lead = ParagraphStyle("l", fontName="Helvetica", fontSize=9.6, leading=12.8)
head = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=11, leading=13.5, textColor=ACCENT, spaceAfter=2)
tag = ParagraphStyle("g", fontName="Helvetica-Oblique", fontSize=7.9, leading=9.8, textColor=MUTED, spaceAfter=3)
body = ParagraphStyle("b", fontName="Helvetica", fontSize=8.9, leading=11.6)
bullet = ParagraphStyle("bl", parent=body, leftIndent=9, bulletIndent=1, spaceAfter=2)
section = ParagraphStyle("sec", parent=head, spaceBefore=8)
group_head = ParagraphStyle("gh", parent=section, keepWithNext=1, spaceAfter=4)

kpi_num = ParagraphStyle("kn", fontName="Helvetica-Bold", fontSize=19, leading=22, textColor=ACCENT)
kpi_lbl = ParagraphStyle("kl", fontName="Helvetica", fontSize=7.9, leading=9.8, textColor=MUTED)
th = ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=8.4, leading=10.4, textColor=colors.white)
td = ParagraphStyle("td", fontName="Helvetica", fontSize=8.4, leading=10.4)
tdr = ParagraphStyle("tdr", parent=td, alignment=2)

cover_title = ParagraphStyle("ct", fontName="Helvetica-Bold", fontSize=40, leading=46, textColor=ACCENT)
cover_sub = ParagraphStyle("cs", fontName="Helvetica", fontSize=16, leading=21, textColor=colors.HexColor("#333333"))
cover_meta = ParagraphStyle("cm", fontName="Helvetica", fontSize=10, leading=14, textColor=MUTED)
toc_txt = ParagraphStyle("tt", fontName="Helvetica", fontSize=11, leading=15)
toc_num = ParagraphStyle("tn", parent=toc_txt, alignment=2, textColor=MUTED)
toc_desc = ParagraphStyle("td2", fontName="Helvetica", fontSize=8.6, leading=11, textColor=MUTED)

term = ParagraphStyle("term", fontName="Helvetica", fontSize=10, leading=13, spaceAfter=2)
```

- [ ] **Step 2: Write the failing tests**

`tests/test_pdf_pages.py`:

```python
"""Each section function returns flowables for a small glossary; markup characters render."""

from pathlib import Path

from reportlab.platypus import Flowable, PageBreak, Paragraph

from businessglossary.pdf import pages
from businessglossary.pdf.history import diff, history, history_rows, release


def _text(flowables: list[Flowable]) -> str:
    """The markup of every Paragraph, nested tables included."""
    out: list[str] = []

    def walk(f: object) -> None:
        if isinstance(f, Paragraph):
            out.append(f.text)
        for row in getattr(f, "_cellvalues", []):
            for cell in row:
                for item in cell if isinstance(cell, list) else [cell]:
                    walk(item)

    for f in flowables:
        walk(f)
    return "\n".join(out)


def _ok(flowables: list[Flowable]) -> None:
    assert flowables and not any(isinstance(f, PageBreak) for f in flowables)


def test_cover(glossary_repo: Path):
    rel = release(glossary_repo, "v0.2.0")
    out = pages.cover(rel, [("At a glance", "Totals", "2")])
    _ok(out)
    text = _text(out)
    assert "Business glossary: 4 terms in 2 schemes" in text
    assert f"2026-02-20 · release v0.2.0 ({rel.commit})" in text
    assert "At a glance" in text


def test_glance_counts(glossary_repo: Path):
    out = pages.glance(release(glossary_repo, "v0.2.0").schemes)
    _ok(out)
    text = _text(out)
    assert "Dutch labels" in text and "Scheme A" in text and "1 approved" in text


def test_changes_lists_added_removed_changed(glossary_repo: Path):
    old, new = release(glossary_repo, "v0.1.0"), release(glossary_repo, "v0.2.0")
    text = _text(pages.changes(new, old, diff(old.schemes, new.schemes)))
    assert "What changed in v0.2.0" in text
    assert "Z" in text and "y" in text and "broader, scheme" in text


def test_changes_first_release(glossary_repo: Path):
    text = _text(pages.changes(release(glossary_repo, "v0.1.0"), None, None))
    assert "First release: 4 terms." in text


def test_changes_empty_card_says_none(glossary_repo: Path):
    rel = release(glossary_repo, "v0.2.0")
    text = _text(pages.changes(rel, rel, diff(rel.schemes, rel.schemes)))
    assert text.count("none") == 3


def test_history_table(glossary_repo: Path):
    text = _text(pages.history_table(history_rows(history(glossary_repo, "v0.2.0"))))
    assert "v0.2.0" in text and "+1" in text and "−1" in text and "~2" in text


def test_scheme_section_escapes_and_links(glossary_repo: Path):
    rel = release(glossary_repo, "v0.2.0")
    labels = pages.labels_of(rel.schemes)
    text = _text(pages.scheme_section(rel.schemes[0], labels))
    assert "<b>bold</b> &amp; &lt;angle&gt;" in text
    assert "Related: Z" in text


def test_scheme_section_groups(glossary_repo: Path):
    rel = release(glossary_repo, "v0.1.0")
    text = _text(pages.scheme_section(rel.schemes[0], pages.labels_of(rel.schemes)))
    assert text.index("G") < text.index("Other")


def test_scheme_without_groups_has_no_group_headings(glossary_repo: Path):
    rel = release(glossary_repo, "v0.2.0")
    text = _text(pages.scheme_section(rel.schemes[0], pages.labels_of(rel.schemes)))
    assert "Other" not in text
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest tests/test_pdf_pages.py -v`
Expected: FAIL with `ImportError: cannot import name 'pages'`

- [ ] **Step 4: Implement `pages.py`**

`businessglossary/pdf/pages.py`:

```python
"""The PDF's sections as flowable lists: data in, flowables out, no PageBreaks."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from xml.sax.saxutils import escape

from reportlab.lib.units import mm
from reportlab.platypus import Flowable, Paragraph, Spacer, Table, TableStyle

from businessglossary.model import PIVOT_LANGUAGE, Concept, Scheme
from businessglossary.pdf import styles as st
from businessglossary.pdf.history import Change, HistoryRow, Release
from businessglossary.pdf.markup import blocks, inline

STATUSES = ("approved", "draft", "deprecated")
CARD = TableStyle(
    [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, -1), st.TINT),
        ("LINEABOVE", (0, 0), (-1, 0), 1.6, st.ACCENT),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
)
GRID = TableStyle(
    [
        *CARD.getCommands(),
        ("LINEABOVE", (0, 0), (-1, -1), 1.6, st.ACCENT),
        ("LINEAFTER", (0, 0), (0, -1), 4, "white"),
        ("LINEBELOW", (0, 0), (-1, -2), 4, "white"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]
)


def labels_of(schemes: tuple[Scheme, ...]) -> dict[str, str]:
    """Every term id's English label."""
    return {c.id: c.pref_label[PIVOT_LANGUAGE] for s in schemes for c in s.concepts}


def _terms(schemes: tuple[Scheme, ...]) -> int:
    return sum(len(s.concepts) for s in schemes)


def scheme_title(scheme: Scheme) -> str:
    return scheme.title.get(PIVOT_LANGUAGE, scheme.id)


def _heading(title: str, subtitle: str) -> list[Flowable]:
    return [Paragraph(title, st.title), Paragraph(subtitle, st.sub), Spacer(1, 8)]


def _card(content: list[Flowable]) -> Table:
    """One tinted card the width of the page; it never splits across pages."""
    return Table([[content]], colWidths=[st.WIDTH], style=CARD)


def _list_card(head: str, items: Sequence[str]) -> Table:
    """A tinted card with a row per item; long lists split across pages between rows."""
    rows = [[Paragraph(head, st.head)]] + [[Paragraph(i, st.bullet, bulletText="•")] for i in items or ["none"]]
    return Table(rows, colWidths=[st.WIDTH], style=CARD)


def _grid(cells: Sequence[list[Flowable]]) -> Table:
    rows = [list(cells[i : i + 2]) for i in range(0, len(cells), 2)]
    rows[-1] += [[]] * (2 - len(rows[-1]))
    return Table(rows, colWidths=[st.WIDTH / 2] * 2, style=GRID)


def _kpi_row(tiles: Sequence[tuple[str, str]]) -> Table:
    cells = [[Paragraph(n, st.kpi_num), Paragraph(lbl, st.kpi_lbl)] for n, lbl in tiles]
    style = TableStyle(
        [
            *CARD.getCommands(),
            ("LINEABOVE", (0, 0), (-1, -1), 1.6, st.ACCENT),
            ("LINEAFTER", (0, 0), (-2, -1), 4, "white"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]
    )
    return Table([cells], colWidths=[st.WIDTH / len(cells)] * len(cells), style=style)


def cover(rel: Release, contents: Sequence[tuple[str, str, str]]) -> list[Flowable]:
    """The cover: title, subtitle, the release line and the contents with page numbers."""
    toc = Table(
        [
            [[Paragraph(f"<b>{t}</b>", st.toc_txt), Paragraph(d, st.toc_desc)], Paragraph(n, st.toc_num)]
            for t, d, n in contents
        ],
        colWidths=[st.WIDTH - 28 * mm, 28 * mm],
        style=TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, st.RULE),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        ),
    )
    subtitle = f"Business glossary: {_terms(rel.schemes)} terms in {len(rel.schemes)} schemes"
    meta = f"{rel.date} · release {escape(rel.tag)} ({rel.commit}) · rendered from businessglossary/glossary/"
    return [
        Spacer(1, 55 * mm),
        Paragraph("businessglossary", st.cover_title),
        Spacer(1, 6),
        Paragraph(subtitle, st.cover_sub),
        Spacer(1, 10),
        Paragraph(meta, st.cover_meta),
        Spacer(1, 22 * mm),
        Paragraph("Contents", st.head),
        Spacer(1, 2),
        toc,
    ]


def _status_line(concepts: Sequence[Concept]) -> str:
    counts = Counter(c.status for c in concepts)
    return " · ".join([f"{len(concepts)} terms", *(f"{counts[s]} {s}" for s in STATUSES if counts[s])])


def glance(schemes: tuple[Scheme, ...]) -> list[Flowable]:
    """Totals, then one card per scheme with its description and terms per status."""
    concepts = [c for s in schemes for c in s.concepts]
    tiles = [
        (str(len(concepts)), "terms"),
        (str(len(schemes)), "schemes"),
        (str(sum("nl" in c.pref_label for c in concepts)), "Dutch labels"),
        (str(sum(len(c.broader) + len(c.related) for c in concepts)), "links (broader and related)"),
    ]
    cards = [
        [
            Paragraph(inline(scheme_title(s)), st.head),
            Paragraph(inline(s.description), st.body),
            Paragraph(_status_line(s.concepts), st.tag),
        ]
        for s in schemes
    ]
    return [
        *_heading("The glossary at a glance", "Every scheme and how many of its terms are approved."),
        _kpi_row(tiles),
        Spacer(1, 10),
        _grid(cards),
    ]


def changes(rel: Release, previous: Release | None, change: Change | None) -> list[Flowable]:
    """Added, removed and changed terms since the previous release; the first release says so."""
    title = f"What changed in {escape(rel.tag)}"
    if previous is None or change is None:
        return [
            *_heading(title, "There is no earlier release to compare with."),
            Paragraph(f"First release: {_terms(rel.schemes)} terms.", st.lead),
        ]
    labels = labels_of(rel.schemes)
    scheme_of = {c.id: scheme_title(s) for s in rel.schemes for c in s.concepts}
    added = [f'{inline(labels[i])} <font color="#555555">({inline(scheme_of[i])})</font>' for i in change.added]
    removed = [escape(i) for i in change.removed]
    changed = [f"{inline(labels[i])}: {', '.join(fields)}" for i, fields in change.changed]
    return [
        *_heading(title, f"Compared with {escape(previous.tag)} ({previous.date})."),
        _list_card(f"Added ({len(added)})", added),
        Spacer(1, 8),
        _list_card(f"Removed ({len(removed)})", removed),
        Spacer(1, 8),
        _list_card(f"Changed ({len(changed)})", changed),
    ]


def history_table(rows: Sequence[HistoryRow]) -> list[Flowable]:
    """One row per release, newest first: tag, date, terms and the changes it brought."""

    def counts(r: HistoryRow) -> list[str]:
        if r.change is None:
            return ["—", "—", "—"]
        return [f"+{len(r.change.added)}", f"−{len(r.change.removed)}", f"~{len(r.change.changed)}"]

    header = ["Release", "Date", "Terms", "Added", "Removed", "Changed"]
    cells = [[Paragraph(h, st.th) for h in header]]
    cells += [
        [
            Paragraph(escape(r.tag), st.td),
            Paragraph(r.date, st.td),
            *(Paragraph(c, st.tdr) for c in [str(r.terms), *counts(r)]),
        ]
        for r in rows
    ]
    table = Table(cells, colWidths=[st.WIDTH * w for w in (0.2, 0.2, 0.15, 0.15, 0.15, 0.15)], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), st.ACCENT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), ["white", st.TINT]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 2.2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2),
                ("LINEBELOW", (0, -1), (-1, -1), 0.6, st.ACCENT),
            ]
        )
    )
    return [*_heading("Release history", "Every release, newest first, compared with the one before it."), table]


def _term_card(c: Concept, labels: Mapping[str, str]) -> Table:
    head = f"<b>{inline(c.pref_label[PIVOT_LANGUAGE])}</b>"
    if "nl" in c.pref_label:
        head += f' <font color="#555555">· {inline(c.pref_label["nl"])}</font>'
    content: list[Flowable] = [Paragraph(head, st.term)]
    alts = [a for lang in sorted(c.alt_labels) for a in c.alt_labels[lang]]
    if alts:
        content.append(Paragraph("Also: " + "; ".join(inline(a) for a in alts), st.tag))
    for text, is_bullet in blocks(c.definition):
        content.append(
            Paragraph(inline(text), st.bullet, bulletText="•") if is_bullet else Paragraph(inline(text), st.body)
        )
    meta = [
        f"{name}: " + ", ".join(inline(labels.get(i, i)) for i in ids)
        for name, ids in (("Broader", c.broader), ("Related", c.related))
        if ids
    ]
    content.append(Paragraph(" · ".join([*meta, f"Status: {c.status}"]), st.tag))
    return _card(content)


def scheme_section(scheme: Scheme, labels: Mapping[str, str]) -> list[Flowable]:
    """The scheme's title and description, then every term under its group heading, in YAML order.

    Terms without a group go under "Other", last. A scheme whose terms have no groups at all
    gets no group headings.
    """
    out = _heading(inline(scheme_title(scheme)), inline(scheme.description))
    grouped: dict[str | None, list[Concept]] = {}
    for c in scheme.concepts:
        grouped.setdefault(c.group, []).append(c)
    if None in grouped:
        grouped[None] = grouped.pop(None)  # "Other" goes last
    for group, concepts in grouped.items():
        if len(grouped) > 1 or group is not None:
            out.append(Paragraph(inline(group) if group is not None else "Other", st.group_head))
        for c in concepts:
            out += [_term_card(c, labels), Spacer(1, 4)]
    return out
```

Note: `CARD.getCommands()` returns the command list of a `TableStyle`. If ty rejects the string colour `"white"`, use `reportlab.lib.colors.white`.

- [ ] **Step 5: Run them to see them pass**

Run: `uv run pytest tests/test_pdf_pages.py -v`
Expected: all 9 PASS.

- [ ] **Step 6: Lint, type-check, run the whole suite**

Run: `uv run ruff format && uv run ruff check && uv run ty check && uv run pytest`
Expected: clean, all pass.

- [ ] **Step 7: Commit**

```bash
git add businessglossary/pdf/styles.py businessglossary/pdf/pages.py tests/test_pdf_pages.py
git commit -m "$(cat <<'EOF'
PDF: styles and the page sections

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
)"
```

---

### Task 4: The document and `build()`

**Files:**
- Create: `businessglossary/pdf/document.py`
- Modify: `businessglossary/pdf/__init__.py`
- Test: `tests/test_pdf_build.py`

**Interfaces:**
- Consumes:
  - everything in `pages` (Task 3);
  - `history`, `diff`, `history_rows`, `Release` and `HistoryError` (Task 2).
- Produces:
  - `document.Anchor(key: str)`: a zero-size flowable whose page number `write_pdf` records.
  - `document.write_pdf(story: Sequence[Flowable], out: Path | BinaryIO, *, release_date: str, file_name: str, title: str) -> dict[str, int]`: writes the PDF and returns the page of each `Anchor`.
  - `businessglossary.pdf.build(release: str, out: Path, repo: Path = Path(".")) -> Path`: raises `HistoryError`; returns `out`.

- [ ] **Step 1: Write the failing tests**

`tests/test_pdf_build.py`:

```python
"""Building the PDF: deterministic, atomic, with the contents' page numbers right."""

import io
import subprocess
from pathlib import Path

import pytest
from reportlab.platypus import PageBreak, Paragraph

from businessglossary.pdf import build
from businessglossary.pdf import styles as st
from businessglossary.pdf.document import Anchor, write_pdf
from businessglossary.pdf.history import HistoryError

ROOT = Path(__file__).resolve().parent.parent


def test_anchor_pages():
    story = [
        Paragraph("cover", st.body),
        PageBreak(),
        Anchor("one"),
        Paragraph("1", st.body),
        PageBreak(),
        Anchor("two"),
        Paragraph("2", st.body),
    ]
    pages = write_pdf(story, io.BytesIO(), release_date="2026-01-01", file_name="x.pdf", title="t")
    assert pages == {"one": 2, "two": 3}


def test_build_writes_a_pdf(glossary_repo: Path, tmp_path: Path):
    out = build("v0.2.0", tmp_path / "out" / "g.pdf", glossary_repo)
    assert out.read_bytes().startswith(b"%PDF")
    assert [p.name for p in out.parent.iterdir()] == ["g.pdf"]


def test_two_builds_are_byte_identical(glossary_repo: Path, tmp_path: Path):
    a = build("v0.2.0", tmp_path / "a.pdf", glossary_repo).read_bytes()
    b = build("v0.2.0", tmp_path / "b.pdf", glossary_repo).read_bytes()
    assert a == b


def test_first_release_builds(glossary_repo: Path, tmp_path: Path):
    assert build("v0.1.0", tmp_path / "g.pdf", glossary_repo).read_bytes().startswith(b"%PDF")


def test_a_failed_build_leaves_nothing(glossary_repo: Path, tmp_path: Path):
    out = tmp_path / "g.pdf"
    out.write_bytes(b"old")
    with pytest.raises(HistoryError):
        build("v9.9.9", out, glossary_repo)
    assert out.read_bytes() == b"old"
    assert [p.name for p in tmp_path.iterdir()] == ["g.pdf"]


def test_the_real_glossary_builds(tmp_path: Path):
    found = subprocess.run(
        ["git", "tag", "--list", "v*", "--sort=v:refname"], cwd=ROOT, capture_output=True, text=True, check=False
    ).stdout.split()
    if not found:
        pytest.skip("this checkout has no release tags (CI checks out without them)")
    assert build(found[-1], tmp_path / "real.pdf", ROOT).read_bytes().startswith(b"%PDF")
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/test_pdf_build.py -v`
Expected: FAIL with `ImportError: cannot import name 'build'`

- [ ] **Step 3: Implement `document.py`**

`businessglossary/pdf/document.py`:

```python
"""Lay the story out on A4: the cover band, the numbered footer, byte-identical output."""

from __future__ import annotations

from collections.abc import Sequence
from functools import partial
from pathlib import Path
from typing import Any, BinaryIO

from reportlab import rl_config
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import Flowable, SimpleDocTemplate

from businessglossary.pdf.styles import ACCENT, MUTED, RULE

MARGIN_SIDE, MARGIN_TOP, MARGIN_BOTTOM = 15 * mm, 14 * mm, 16 * mm


class Anchor(Flowable):
    """Takes no room; ``write_pdf`` records the page it lands on, for the contents."""

    def __init__(self, key: str) -> None:
        super().__init__()
        self.key = key

    def wrap(self, aW: float, aH: float) -> tuple[float, float]:  # noqa: N803 -- reportlab's API names
        return 0, 0

    def draw(self) -> None:
        pass


class _Doc(SimpleDocTemplate):
    def __init__(self, *args: Any, anchors: dict[str, int], **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.anchors = anchors

    def afterFlowable(self, flowable: Flowable) -> None:  # noqa: N802 -- reportlab's API name
        if isinstance(flowable, Anchor):
            self.anchors[flowable.key] = self.page


class _NumberedCanvas(canvas.Canvas):
    """Holds each page back until the end, so every footer can show the page total."""

    def __init__(self, *args: Any, release_date: str, file_name: str, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._saved: list[dict[str, Any]] = []
        self._release_date = release_date
        self._file_name = file_name

    def showPage(self) -> None:  # noqa: N802 -- reportlab's API name
        self._saved.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        total = len(self._saved)
        for state in self._saved:
            self.__dict__.update(state)
            _decorate(self, total, release_date=self._release_date, file_name=self._file_name)
            super().showPage()
        super().save()


def _decorate(c: canvas.Canvas, total: int, *, release_date: str, file_name: str) -> None:
    w, h = A4
    if c.getPageNumber() == 1:
        c.setFillColor(ACCENT)
        c.rect(0, h - 38 * mm, w, 38 * mm, stroke=0, fill=1)
        return
    y = 7 * mm
    c.setStrokeColor(RULE)
    c.setLineWidth(0.4)
    c.line(MARGIN_SIDE, y + 3.5 * mm, w - MARGIN_SIDE, y + 3.5 * mm)
    c.setFont("Helvetica", 7.5)
    c.setFillColor(MUTED)
    c.drawString(MARGIN_SIDE, y, release_date)
    c.drawCentredString(w / 2, y, file_name)
    c.drawRightString(w - MARGIN_SIDE, y, f"{c.getPageNumber()}/{total}")


def write_pdf(
    story: Sequence[Flowable], out: Path | BinaryIO, *, release_date: str, file_name: str, title: str
) -> dict[str, int]:
    """Write ``story`` as an A4 PDF, byte-identical for equal input; return each Anchor's page."""
    # Fixed document id and timestamps: equal input, equal bytes. Not in reportlab's stubs.
    rl_config.invariant = 1  # ty: ignore[unresolved-attribute]
    anchors: dict[str, int] = {}
    doc = _Doc(
        str(out) if isinstance(out, Path) else out,
        anchors=anchors,
        pagesize=A4,
        leftMargin=MARGIN_SIDE,
        rightMargin=MARGIN_SIDE,
        topMargin=MARGIN_TOP,
        bottomMargin=MARGIN_BOTTOM,
        title=title,
        author="businessglossary",
    )
    doc.build(list(story), canvasmaker=partial(_NumberedCanvas, release_date=release_date, file_name=file_name))
    return anchors
```

If ty reports that the ignore code on the `rl_config.invariant` line is wrong (or unused), use the code it names. finance-tools uses `missing-attribute`.

- [ ] **Step 4: Implement `build()`**

Replace `businessglossary/pdf/__init__.py` with:

```python
"""The release PDF: an overview of the glossary at a tag (needs the ``pdf`` extra)."""

from __future__ import annotations

import io
import os
from collections.abc import Callable, Mapping
from pathlib import Path

from reportlab.platypus import Flowable, PageBreak

from businessglossary.pdf import pages
from businessglossary.pdf.document import Anchor, write_pdf
from businessglossary.pdf.history import diff, history, history_rows
from businessglossary.pdf.markup import inline

__all__ = ["build"]


def build(release: str, out: Path, repo: Path = Path(".")) -> Path:
    """Write the PDF for ``release`` (a ``v*`` tag in ``repo``) to ``out``.

    It renders twice: the first pass finds the page each section starts on, the second
    prints those numbers in the contents. The file is written under a temporary name in
    ``out``'s folder and only then replaces ``out``, so a failed build leaves no partial file.

    Raises:
        HistoryError: ``repo`` is not a git checkout, the tag does not exist, or the
            glossary at a tag does not load.
    """
    releases = history(repo, release)
    rel = releases[-1]
    previous = releases[-2] if len(releases) > 1 else None
    change = diff(previous.schemes, rel.schemes) if previous else None
    labels = pages.labels_of(rel.schemes)
    since = f"Added, removed and changed terms since {previous.tag}" if previous else "The first release"
    sections: list[tuple[str, str, str, Callable[[], list[Flowable]]]] = [
        (
            "glance",
            "The glossary at a glance",
            "Totals, and the terms per scheme and status",
            lambda: pages.glance(rel.schemes),
        ),
        ("changes", f"What changed in {inline(rel.tag)}", since, lambda: pages.changes(rel, previous, change)),
        (
            "history",
            "Release history",
            "Every release, with its terms and changes",
            lambda: pages.history_table(history_rows(releases)),
        ),
        *(
            (
                f"scheme:{s.id}",
                inline(pages.scheme_title(s)),
                f"{len(s.concepts)} terms",
                (lambda s=s: pages.scheme_section(s, labels)),
            )
            for s in rel.schemes
        ),
    ]

    def story(at: Mapping[str, int]) -> list[Flowable]:
        flow = pages.cover(rel, [(title, desc, str(at.get(key, ""))) for key, title, desc, _ in sections])
        for key, _, _, make in sections:
            flow += [PageBreak(), Anchor(key), *make()]
        return flow

    meta = {"release_date": rel.date, "file_name": out.name, "title": f"businessglossary {rel.tag}"}
    first = write_pdf(story({}), io.BytesIO(), **meta)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(f".{out.name}.tmp")
    try:
        second = write_pdf(story(first), tmp, **meta)
        if second != first:
            raise RuntimeError(f"the contents moved a section: {first} then {second}")
        os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)
    return out
```

- [ ] **Step 5: Run the tests to see them pass**

Run: `uv run pytest tests/test_pdf_build.py -v`
Expected: all 6 PASS, including `test_the_real_glossary_builds` locally, since the checkout has tags `v0.1.0`–`v0.1.2`.

If `test_anchor_pages` gives `{"one": 1, ...}`, the Anchor was laid out before the page break took effect. In that case, record `self.page` in `afterFlowable` only after `handle_pageBegin`. Check by printing `self.page`.

- [ ] **Step 6: Look at the real PDF**

Run: `uv run python -c "from pathlib import Path; from businessglossary.pdf import build; print(build('v0.1.2', Path('/private/tmp/claude-501/s/137782835182/scratchpad/businessglossary-v0.1.2.pdf')))" && open /private/tmp/claude-501/s/137782835182/scratchpad/businessglossary-v0.1.2.pdf`

Check by eye:
- the cover band and the contents page numbers;
- the footer on page 2 and later;
- the scheme sections each starting on a new page;
- the term cards not split across pages;
- the governance definitions' links and bullets rendering.

Fix anything off before committing.

- [ ] **Step 7: Lint, type-check, run the whole suite**

Run: `uv run ruff format && uv run ruff check && uv run ty check && uv run pytest`
Expected: clean, all pass.

- [ ] **Step 8: Commit**

```bash
git add businessglossary/pdf/__init__.py businessglossary/pdf/document.py tests/test_pdf_build.py
git commit -m "$(cat <<'EOF'
PDF: the A4 document and build(), with page numbers in the contents

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
)"
```

---

### Task 5: The `pdf` command

**Files:**
- Modify: `businessglossary/__main__.py`
- Test: `tests/test_cli_pdf.py`

**Interfaces:**
- Consumes: `businessglossary.pdf.build` and `businessglossary.pdf.history.HistoryError` (Task 4). They are imported inside the command, so the other commands never import reportlab.
- Produces: `python -m businessglossary pdf --release TAG [--out PATH] [--repo DIR]`:
  - exit 0, printing the path written;
  - exit 1, printing `error: …` to stderr, when the build fails;
  - exit 1, printing the install hint, when reportlab is missing.

- [ ] **Step 1: Write the failing tests**

`tests/test_cli_pdf.py`:

```python
"""``python -m businessglossary pdf``."""

import builtins
from pathlib import Path

import pytest

from businessglossary.__main__ import main


def test_pdf_command_writes_the_default_name(glossary_repo: Path, tmp_path: Path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["pdf", "--release", "v0.2.0", "--repo", str(glossary_repo)]) == 0
    assert (tmp_path / "businessglossary-v0.2.0.pdf").read_bytes().startswith(b"%PDF")
    assert "businessglossary-v0.2.0.pdf" in capsys.readouterr().out


def test_pdf_command_reports_a_missing_tag(glossary_repo: Path, tmp_path: Path, capsys):
    assert main(["pdf", "--release", "v9.9.9", "--repo", str(glossary_repo), "--out", str(tmp_path / "x.pdf")]) == 1
    assert "no tag 'v9.9.9'" in capsys.readouterr().err


def test_pdf_command_without_reportlab(monkeypatch, capsys):
    real_import = builtins.__import__

    def fake(name, *args, **kwargs):
        if name.startswith("businessglossary.pdf") or name.startswith("reportlab"):
            raise ModuleNotFoundError("No module named 'reportlab'", name="reportlab")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake)
    assert main(["pdf", "--release", "v0.1.0"]) == 1
    assert "businessglossary[pdf]" in capsys.readouterr().err


def test_pdf_command_requires_release():
    with pytest.raises(SystemExit):
        main(["pdf"])
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/test_cli_pdf.py -v`
Expected: FAIL with `argument command: invalid choice: 'pdf'` (SystemExit 2).

- [ ] **Step 3: Add the subcommand**

In `businessglossary/__main__.py`, change the module docstring to `"""``python -m businessglossary validate|export|pdf``."""`. In `_parser()`, before `return parser`, add:

```python
    pdf = sub.add_parser("pdf", help="write the release PDF for a tag (needs businessglossary[pdf])")
    pdf.add_argument("--release", required=True, help="the release tag, e.g. v0.1.3")
    pdf.add_argument("--out", type=Path, help="output file (default: businessglossary-<tag>.pdf)")
    pdf.add_argument("--repo", type=Path, default=Path("."), help="the git checkout to read the tags from")
```

Add this function above `main`:

```python
def _pdf(args: argparse.Namespace) -> int:
    try:
        from businessglossary.pdf import build
        from businessglossary.pdf.history import HistoryError
    except ModuleNotFoundError as e:
        if (e.name or "").split(".")[0] != "reportlab":
            raise
        print("error: the pdf command needs reportlab: pip install 'businessglossary[pdf]'", file=sys.stderr)
        return 1
    out = args.out or Path(f"businessglossary-{args.release}.pdf")
    try:
        print(build(args.release, out, args.repo))
    except HistoryError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0
```

In `main`, right after `args = parser.parse_args(argv)`, add:

```python
    if args.command == "pdf":
        return _pdf(args)
```

The `pdf` command reads the glossary from the tag, not from `--dir`, so it returns before the glossary is loaded.

- [ ] **Step 4: Run them to see them pass**

Run: `uv run pytest tests/test_cli_pdf.py -v`
Expected: all 4 PASS.

- [ ] **Step 5: Lint, type-check, run the whole suite**

Run: `uv run ruff format && uv run ruff check && uv run ty check && uv run pytest`
Expected: clean, all pass. ruff may flag the import inside `_pdf` (PLC0415) if that rule is on; the project's ruff config uses the defaults, which don't include it.

- [ ] **Step 6: Commit**

```bash
git add businessglossary/__main__.py tests/test_cli_pdf.py
git commit -m "$(cat <<'EOF'
PDF: the pdf command

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
)"
```

---

### Task 6: The release workflow and the README

**Files:**
- Create: `.github/workflows/release-pdf.yml`
- Modify: `README.md`

**Interfaces:**
- Consumes: the `pdf` command (Task 5).
- Produces: a workflow that, for a published release (or a `tag` given by hand), uploads `businessglossary-<tag>.pdf` to that release.

- [ ] **Step 1: Write the workflow**

`.github/workflows/release-pdf.yml`:

```yaml
name: Release PDF
on:
  release:
    types: [published]
  workflow_dispatch:
    inputs:
      tag:
        description: "The release tag to build the PDF for, e.g. v0.1.2"
        required: true

permissions: {}

jobs:
  pdf:
    runs-on: ubuntu-latest
    permissions:
      contents: write
    env:
      TAG: ${{ github.event.release.tag_name || inputs.tag }}
      GH_TOKEN: ${{ github.token }}
    steps:
      - uses: actions/checkout@v7
        with:
          ref: ${{ github.event.repository.default_branch }}
          fetch-depth: 0
          fetch-tags: true
      - uses: astral-sh/setup-uv@v10.4.0
      - run: uv sync --locked --extra pdf
      - run: uv run python -m businessglossary pdf --release "$TAG" --out "businessglossary-$TAG.pdf"
      - run: gh release upload "$TAG" "businessglossary-$TAG.pdf" --clobber
```

- The tag reaches the shell only through `$TAG`.
- The job checks out `master`, not the tag. The tag's glossary is read from git, so this changes no content. It means the PDF code is always the newest: `v0.1.2` has no `pdf` command, and a hand-run for an older release needs one.
- This is a deliberate change from the spec's "check out the tag". Note it in the PR description.

- [ ] **Step 2: Check the YAML parses**

Run: `uv run python -c "import yaml; yaml.safe_load(open('.github/workflows/release-pdf.yml'))" && echo ok`
Expected: `ok`. If `actionlint` is installed, run `actionlint .github/workflows/release-pdf.yml` as well.

- [ ] **Step 3: Document it in the README**

Add a section to `README.md`, after its usage or export section:

```markdown
## Release PDF

Every GitHub release carries `businessglossary-<tag>.pdf`: an overview of the glossary at that
tag, what changed since the previous tag, the release history, and every term. The
`Release PDF` workflow builds and attaches it when a release is published; run it by hand
(with the `tag` input) for an existing release.

To build one locally, from a checkout with its tags:

    uv sync --extra pdf
    uv run python -m businessglossary pdf --release v0.1.2
```

- [ ] **Step 4: Run the full check**

Run: `uv sync --locked && uv run ruff check && uv run ruff format --check && uv run ty check && uv run pytest`
Expected: clean, all pass (the same commands CI runs).

- [ ] **Step 5: Commit**

```bash
git add .github/workflows/release-pdf.yml README.md
git commit -m "$(cat <<'EOF'
PDF: attach it to every release

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
)"
```

---

### After the plan (needs the user's go-ahead)

1. Push `feat/release-pdf` and open a PR against `master`.
2. Merge it once it is green.
3. Run the workflow by hand for `v0.1.2`: `gh workflow run release-pdf.yml -f tag=v0.1.2`.
4. Check that the release now lists `businessglossary-v0.1.2.pdf`.

