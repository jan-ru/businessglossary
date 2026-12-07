"""The PDF's sections as flowable lists: data in, flowables out, no PageBreaks."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from xml.sax.saxutils import escape

from reportlab.lib.units import mm
from reportlab.platypus import Flowable, KeepTogether, Paragraph, Spacer, Table, TableStyle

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
    """The scheme's English title, or its id if it has none."""
    return scheme.title.get(PIVOT_LANGUAGE, scheme.id)


def _heading(title: str, subtitle: str) -> list[Flowable]:
    return [Paragraph(title, st.title), Paragraph(subtitle, st.sub), Spacer(1, 8)]


def _card(content: list[Flowable]) -> Flowable:
    """One tinted card the width of the page, a row per flowable.

    A card that fits on a page moves whole to the next page (KeepTogether); one taller than a page
    splits between rows, and inside a row, instead of aborting the build.
    """
    style = TableStyle(
        [
            *CARD.getCommands(),
            ("TOPPADDING", (0, 1), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -2), 2),
        ]
    )
    return KeepTogether(Table([[f] for f in content], colWidths=[st.WIDTH], style=style, splitInRow=1))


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
    """The cover: title, subtitle, the release line and the contents with page numbers.

    contents: (title, description, page) as reportlab markup, already escaped by the caller.
    """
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
    cards: list[list[Flowable]] = [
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


def _term_card(c: Concept, labels: Mapping[str, str]) -> Flowable:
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
