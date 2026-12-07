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
    a = build("v0.2.0", tmp_path / "a" / "g.pdf", glossary_repo).read_bytes()
    b = build("v0.2.0", tmp_path / "b" / "g.pdf", glossary_repo).read_bytes()
    assert a == b


def test_first_release_builds(glossary_repo: Path, tmp_path: Path):
    assert build("v0.1.0", tmp_path / "g.pdf", glossary_repo).read_bytes().startswith(b"%PDF")


def test_a_failed_build_leaves_nothing(glossary_repo: Path, tmp_path: Path):
    out = tmp_path / "out" / "g.pdf"
    out.parent.mkdir()
    out.write_bytes(b"old")
    with pytest.raises(HistoryError):
        build("v9.9.9", out, glossary_repo)
    assert out.read_bytes() == b"old"
    assert [p.name for p in out.parent.iterdir()] == ["g.pdf"]


def test_the_real_glossary_builds(tmp_path: Path):
    found = subprocess.run(
        ["git", "tag", "--list", "v*", "--sort=v:refname"], cwd=ROOT, capture_output=True, text=True, check=False
    ).stdout.split()
    if not found:
        pytest.skip("this checkout has no release tags (CI checks out without them)")
    assert build(found[-1], tmp_path / "real.pdf", ROOT).read_bytes().startswith(b"%PDF")
