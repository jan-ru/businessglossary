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
    since = f"Added, removed and changed terms since {inline(previous.tag)}" if previous else "The first release"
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
