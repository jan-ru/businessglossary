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
