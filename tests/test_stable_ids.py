"""Released concept ids never disappear: each pull request is held to the last release tag.

finance-tools links code, its C4 model and dbt YAML to concept ids (its ADR-141), so a released id is an
interface. The rule is ``validate``'s ``released`` argument; this test reads the last tag in HEAD's history from git.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

import businessglossary as bg
from businessglossary.pdf.history import release
from businessglossary.validate import validate

ROOT = Path(__file__).resolve().parent.parent
MISSING = "released id {!r} is missing: keep it and mark it deprecated"


def ids_at(repo: Path, tag: str) -> frozenset[str]:
    return frozenset(c.id for s in release(repo, tag).schemes for c in s.concepts)


def reachable_tags(repo: Path) -> list[str]:
    """The ``v*`` tags reachable from HEAD, oldest version first."""
    head = subprocess.run(["git", "rev-parse", "-q", "--verify", "HEAD"], check=False, cwd=repo, capture_output=True)
    if head.returncode:
        return []  # no commit yet, so no tag can be reachable
    out = subprocess.run(
        ["git", "tag", "--merged", "HEAD", "--list", "v*", "--sort=v:refname"],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout
    return out.split()


def last_release_ids(repo: Path) -> frozenset[str]:
    """The concept ids of the last ``v*`` tag in HEAD's history; fails, never skips, when there is none."""
    found = reachable_tags(repo)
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


def test_the_last_release_is_the_last_tag_in_heads_history(glossary_repo: Path):
    assert last_release_ids(glossary_repo) == {"x", "z", "v", "w"}


def test_a_checkout_behind_a_newer_tag_compares_with_its_own_last_tag(glossary_repo: Path):
    subprocess.run(["git", "checkout", "-q", "v0.1.0"], cwd=glossary_repo, check=True)
    assert last_release_ids(glossary_repo) == {"x", "y", "w", "v"}


def test_a_repository_without_tags_fails_rather_than_skips(tmp_path: Path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    with pytest.raises(pytest.fail.Exception, match="fetch the tags"):
        last_release_ids(tmp_path)
