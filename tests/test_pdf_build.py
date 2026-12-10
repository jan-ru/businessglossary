"""Building the PDF: deterministic, atomic, with the contents' page numbers right."""

import io
import subprocess
from pathlib import Path

import pytest
from reportlab.platypus import PageBreak, Paragraph

from businessglossary.pdf import build, pages
from businessglossary.pdf import styles as st
from businessglossary.pdf.document import Anchor, write_pdf
from businessglossary.pdf.history import HistoryError, tags
from tests.conftest import _concept, _scheme, write_tag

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
        pytest.skip("this checkout has no release tags; fetch them with git fetch --tags")
    assert build(found[-1], tmp_path / "real.pdf", ROOT).read_bytes().startswith(b"%PDF")


def test_a_previous_tag_with_markup_characters_builds(glossary_repo: Path, tmp_path: Path):
    schemes = {"a": _scheme("a", _concept("x"))}
    write_tag(glossary_repo, "v0.2.1<b&x", "2026-03-01T12:00:00+00:00", schemes)
    write_tag(glossary_repo, "v0.3.0", "2026-03-10T12:00:00+00:00", {"a": _scheme("a", _concept("x"), _concept("y"))})
    assert tags(glossary_repo)[-2:] == ["v0.2.1<b&x", "v0.3.0"]
    assert build("v0.3.0", tmp_path / "g.pdf", glossary_repo).read_bytes().startswith(b"%PDF")


def test_the_contents_show_the_anchor_pages(glossary_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    seen = []
    real = pages.cover

    def spy(rel, contents):
        seen.append([page for _, _, page in contents])
        return real(rel, contents)

    monkeypatch.setattr(pages, "cover", spy)
    build("v0.2.0", tmp_path / "g.pdf", glossary_repo)
    assert seen[0] == ["", "", "", "", ""]
    assert seen[1] == ["2", "3", "4", "5", "6"]


def test_a_failure_during_rendering_leaves_no_partial_file(glossary_repo: Path, tmp_path: Path, monkeypatch):
    from businessglossary import pdf

    real = pdf.write_pdf

    def fails_while_writing(story, target, **meta):
        if isinstance(target, io.BytesIO):
            return real(story, target, **meta)  # the first pass, in memory
        Path(target).write_bytes(b"%PDF-partial")
        raise RuntimeError("rendering failed")

    monkeypatch.setattr(pdf, "write_pdf", fails_while_writing)
    out = tmp_path / "out" / "g.pdf"
    out.parent.mkdir()
    out.write_bytes(b"old")
    with pytest.raises(RuntimeError, match="rendering failed"):
        build("v0.2.0", out, glossary_repo)
    assert out.read_bytes() == b"old"
    assert [p.name for p in out.parent.iterdir()] == ["g.pdf"]
