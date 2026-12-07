"""Lay the story out on A4: the cover band, the numbered footer, byte-identical output."""

from __future__ import annotations

from collections.abc import Sequence
from functools import partial
from pathlib import Path
from typing import Any, BinaryIO

from reportlab import rl_config
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import Flowable, SimpleDocTemplate

from businessglossary.pdf.styles import ACCENT, MUTED, RULE

MARGIN_SIDE, MARGIN_TOP, MARGIN_BOTTOM = 15 * mm, 14 * mm, 16 * mm


class Anchor(Flowable):
    """Takes no room; ``write_pdf`` records the page it lands on, for the contents."""

    def __init__(self, key: str) -> None:
        super().__init__()
        self.key = key

    def wrap(self, availWidth: float, availHeight: float) -> tuple[float, float]:
        return 0, 0

    def draw(self) -> None:
        pass


class _Doc(SimpleDocTemplate):
    def __init__(self, *args: Any, anchors: dict[str, int], **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.anchors = anchors

    def afterFlowable(self, flowable: Flowable) -> None:
        if isinstance(flowable, Anchor):
            self.anchors[flowable.key] = self.page


class _NumberedCanvas(canvas.Canvas):
    """Holds each page back until the end, so every footer can show the page total."""

    def __init__(self, *args: Any, release_date: str, file_name: str, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._saved: list[dict[str, Any]] = []
        self._release_date = release_date
        self._file_name = file_name

    def showPage(self) -> None:
        self._saved.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        total = len(self._saved)
        for state in self._saved:
            self.__dict__.update(state)
            _decorate(self, total, release_date=self._release_date, file_name=self._file_name)
            super().showPage()
        super().save()


def _decorate(c: canvas.Canvas, total: int, *, release_date: str, file_name: str) -> None:
    w, h = A4
    if c.getPageNumber() == 1:
        c.setFillColor(ACCENT)
        c.rect(0, h - 38 * mm, w, 38 * mm, stroke=0, fill=1)
        return
    y = 7 * mm
    c.setStrokeColor(RULE)
    c.setLineWidth(0.4)
    c.line(MARGIN_SIDE, y + 3.5 * mm, w - MARGIN_SIDE, y + 3.5 * mm)
    c.setFont("Helvetica", 7.5)
    c.setFillColor(MUTED)
    c.drawString(MARGIN_SIDE, y, release_date)
    c.drawCentredString(w / 2, y, file_name)
    c.drawRightString(w - MARGIN_SIDE, y, f"{c.getPageNumber()}/{total}")


def write_pdf(
    story: Sequence[Flowable], out: Path | BinaryIO, *, release_date: str, file_name: str, title: str
) -> dict[str, int]:
    """Write ``story`` as an A4 PDF, byte-identical for equal input; return each Anchor's page."""
    # Fixed document id and timestamps: equal input, equal bytes. Not in reportlab's stubs.
    rl_config.invariant = 1  # ty: ignore[missing-attribute]
    anchors: dict[str, int] = {}
    doc = _Doc(
        str(out) if isinstance(out, Path) else out,
        anchors=anchors,
        pagesize=A4,
        leftMargin=MARGIN_SIDE,
        rightMargin=MARGIN_SIDE,
        topMargin=MARGIN_TOP,
        bottomMargin=MARGIN_BOTTOM,
        title=title,
        author="businessglossary",
    )
    doc.build(list(story), canvasmaker=partial(_NumberedCanvas, release_date=release_date, file_name=file_name))
    return anchors
