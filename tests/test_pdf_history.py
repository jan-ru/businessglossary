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


def test_an_empty_release_is_refused(glossary_repo: Path):
    write_tag(glossary_repo, "v0.3.0", "2026-03-01T12:00:00+00:00", {})
    with pytest.raises(HistoryError, match=r"v0\.3\.0: no businessglossary/glossary/\*\.yaml"):
        release(glossary_repo, "v0.3.0")


def test_a_scheme_file_with_a_space_and_a_non_ascii_name_loads(glossary_repo: Path):
    scheme = {"id": "e", "title": {"en": "E"}, "description": "About e.", "concepts": []}
    write_tag(glossary_repo, "v0.3.0", "2026-03-01T12:00:00+00:00", {"é a": scheme})
    assert [s.id for s in release(glossary_repo, "v0.3.0").schemes] == ["e"]


def test_the_diff_ignores_matches_properties_group_sources_owner_and_used_in():
    from businessglossary.model import Concept, Match, Scheme

    def one(term: Concept) -> tuple[Scheme, ...]:
        return (Scheme(id="s", title={"en": "S"}, concepts=(term,)),)

    term = Concept(id="a", pref_label={"en": "A"}, definition="d")
    ignored = term.model_copy(
        update={
            "matches": (Match(type="exact", source="FINOS CDM", url="https://cdm.finos.org"),),
            "properties": {"events": ("X",)},
            "group": "G",
            "sources": ("finance-tools",),
            "owner": "someone",
            "used_in": ("code",),
        }
    )
    assert diff(one(term), one(ignored)) == Change(added=(), removed=(), changed=())
    compared = term.model_copy(update={"definition": "other"})
    assert diff(one(term), one(compared)).changed == (("a", ("definition",)),)  # a compared field still counts
