"""The glossary at each release tag, read from git, and what changed between two of them."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

import yaml
from pydantic import ValidationError

from businessglossary.model import Concept, Scheme, parse_scheme

GLOSSARY_PATH = "businessglossary/glossary"
#: The concept fields a change is reported in, then "scheme" for a term that moved to another scheme.
CONCEPT_FIELDS = ("pref_label", "alt_labels", "definition", "broader", "related", "status")
FIELDS = (*CONCEPT_FIELDS, "scheme")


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
        done = subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True, encoding="utf-8")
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
    listing = _git(repo, "ls-tree", "-z", "--name-only", commit, f"{GLOSSARY_PATH}/")
    paths = [p for p in listing.split("\0") if p.endswith(".yaml")]
    if not paths:
        raise HistoryError(f"{tag}: no {GLOSSARY_PATH}/*.yaml")
    schemes = []
    for path in sorted(paths):
        try:
            schemes.append(parse_scheme(_git(repo, "show", f"{commit}:{path}")))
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
    fields = tuple(f for f in CONCEPT_FIELDS if getattr(a, f) != getattr(b, f))
    return (*fields, "scheme") if old_scheme != new_scheme else fields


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
