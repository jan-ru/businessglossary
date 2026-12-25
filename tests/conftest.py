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
    return subprocess.run(cmd, cwd=repo, env=env, check=True, capture_output=True, text=True, encoding="utf-8").stdout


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
