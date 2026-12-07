"""Colour tokens and paragraph styles, copied from the finance-tools overview PDF so both read alike."""

from __future__ import annotations

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm

ACCENT = colors.HexColor("#1f4e79")
MUTED = colors.HexColor("#555555")
TINT = colors.HexColor("#f2f6fa")
RULE = colors.HexColor("#cccccc")

#: The frame's inner width: A4 less two 15 mm margins and two 6 pt frame paddings.
WIDTH = 210 * mm - 2 * 15 * mm - 2 * 6

title = ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=ACCENT)
sub = ParagraphStyle("s", fontName="Helvetica", fontSize=8.5, leading=11, textColor=MUTED)
lead = ParagraphStyle("l", fontName="Helvetica", fontSize=9.6, leading=12.8)
head = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=11, leading=13.5, textColor=ACCENT, spaceAfter=2)
tag = ParagraphStyle("g", fontName="Helvetica-Oblique", fontSize=7.9, leading=9.8, textColor=MUTED, spaceAfter=3)
body = ParagraphStyle("b", fontName="Helvetica", fontSize=8.9, leading=11.6)
bullet = ParagraphStyle("bl", parent=body, leftIndent=9, bulletIndent=1, spaceAfter=2)
section = ParagraphStyle("sec", parent=head, spaceBefore=8)
group_head = ParagraphStyle("gh", parent=section, keepWithNext=1, spaceAfter=4)

kpi_num = ParagraphStyle("kn", fontName="Helvetica-Bold", fontSize=19, leading=22, textColor=ACCENT)
kpi_lbl = ParagraphStyle("kl", fontName="Helvetica", fontSize=7.9, leading=9.8, textColor=MUTED)
th = ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=8.4, leading=10.4, textColor=colors.white)
td = ParagraphStyle("td", fontName="Helvetica", fontSize=8.4, leading=10.4)
tdr = ParagraphStyle("tdr", parent=td, alignment=2)

cover_title = ParagraphStyle("ct", fontName="Helvetica-Bold", fontSize=40, leading=46, textColor=ACCENT)
cover_sub = ParagraphStyle("cs", fontName="Helvetica", fontSize=16, leading=21, textColor=colors.HexColor("#333333"))
cover_meta = ParagraphStyle("cm", fontName="Helvetica", fontSize=10, leading=14, textColor=MUTED)
toc_txt = ParagraphStyle("tt", fontName="Helvetica", fontSize=11, leading=15)
toc_num = ParagraphStyle("tn", parent=toc_txt, alignment=2, textColor=MUTED)
toc_desc = ParagraphStyle("td2", fontName="Helvetica", fontSize=8.6, leading=11, textColor=MUTED)

term = ParagraphStyle("term", fontName="Helvetica", fontSize=10, leading=13, spaceAfter=2)
