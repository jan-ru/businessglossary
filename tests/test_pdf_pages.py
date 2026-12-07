"""Each section function returns flowables for a small glossary; markup characters render."""

import io
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.platypus import Flowable, PageBreak, Paragraph, SimpleDocTemplate

from businessglossary.pdf import pages
from businessglossary.pdf.history import diff, history, history_rows, release


def _paras(flowables: list[Flowable]) -> list[str]:
    """The markup of every Paragraph, nested tables and KeepTogether included."""
    out: list[str] = []

    def walk(f: object) -> None:
        if isinstance(f, Paragraph):
            out.append(f.text)
        for item in getattr(f, "_content", []):
            walk(item)
        for row in getattr(f, "_cellvalues", []):
            for cell in row:
                for item in cell if isinstance(cell, list) else [cell]:
                    walk(item)

    for f in flowables:
        walk(f)
    return out


def _text(flowables: list[Flowable]) -> str:
    return "\n".join(_paras(flowables))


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
    paras = _paras(pages.changes(new, old, diff(old.schemes, new.schemes)))
    assert "What changed in v0.2.0" in paras
    assert 'Z <font color="#555555">(Scheme A)</font>' in paras
    assert "y" in paras  # the removed card's bullet
    assert any("broader, scheme" in p for p in paras)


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


def _build(flowables: list[Flowable]) -> None:
    SimpleDocTemplate(io.BytesIO(), pagesize=A4).build(list(flowables))


def test_scheme_section_builds(glossary_repo: Path):
    rel = release(glossary_repo, "v0.2.0")
    _build(pages.scheme_section(rel.schemes[0], pages.labels_of(rel.schemes)))


def test_term_taller_than_a_page_splits_instead_of_crashing(glossary_repo: Path):
    rel = release(glossary_repo, "v0.2.0")
    scheme = rel.schemes[0]
    long = scheme.concepts[0].model_copy(update={"definition": "word " * 3000})
    scheme = scheme.model_copy(update={"concepts": (long, *scheme.concepts[1:])})
    _build(pages.scheme_section(scheme, pages.labels_of(rel.schemes)))
