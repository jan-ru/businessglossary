"""The glossary's Markdown as reportlab paragraph markup.

Labels and definitions use a small Markdown subset: ``**bold**``, ``*italic*``, ```code```,
``[text](url)``, ``- `` bullets and blank-line paragraphs. Anything else is shown as text,
escaped, so reportlab never reads it as markup.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

from businessglossary.pdf.styles import ACCENT_HEX

_CODE = re.compile(r"`([^`]+)`")
_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
_BOLD_ITALIC = re.compile(r"\*\*\*(.+?)\*\*\*")
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_ITALIC = re.compile(r"(?<![*\w])\*(?=\S)(.+?)(?<=\S)\*(?![*\w])")
_HELD = re.compile("\x00(\\d+)\x00")


def inline(text: str) -> str:
    """``text`` with Markdown emphasis, code and links as reportlab markup, the rest escaped.

    Links are held back before anything else runs, so the target keeps only its escaping:
    ``*``, ``_``, backticks and ``"`` in a URL come out as written (``"`` as ``&quot;``).
    The label gets emphasis and code like running text. ``***x***`` is bold and italic.

    The result is checked to be well-formed XML. Overlapping emphasis such as
    ``**a *b** c*`` would give misnested tags, which reportlab rejects; for that input
    the function returns the escaped text with no markup at all.
    """
    held: list[str] = []

    def hold(markup: str) -> str:
        held.append(markup)
        return f"\x00{len(held) - 1}\x00"

    def spans(s: str) -> str:
        # Code first, so its contents are never emphasised; then emphasis on the rest.
        s = _CODE.sub(lambda m: hold(f'<font face="Courier">{m.group(1)}</font>'), s)
        s = _BOLD_ITALIC.sub(r"<b><i>\1</i></b>", s)
        s = _BOLD.sub(r"<b>\1</b>", s)
        return _ITALIC.sub(r"<i>\1</i>", s)

    escaped = escape(text, {'"': "&quot;"})
    s = _LINK.sub(lambda m: hold(f'<link href="{m.group(2)}" color="{ACCENT_HEX}">{spans(m.group(1))}</link>'), escaped)
    s = spans(s)
    while _HELD.search(s):
        s = _HELD.sub(lambda m: held[int(m.group(1))], s)
    try:
        ET.fromstring(f"<p>{s}</p>")
    except ET.ParseError:
        return escaped
    return s


def blocks(text: str) -> list[tuple[str, bool]]:
    """``text`` split into paragraphs and ``- `` bullet items, as ``(text, is_bullet)``.

    A blank line ends a block; a line that starts with ``- `` starts a bullet; any other
    line continues the current block.
    """
    out: list[tuple[str, bool]] = []
    lines: list[str] = []
    bullet = False
    for raw in text.splitlines():
        line = raw.strip()
        if line and not line.startswith("- "):
            lines.append(line)
            continue
        if lines:
            out.append((" ".join(lines), bullet))
        lines, bullet = ([line[2:]], True) if line else ([], False)
    if lines:
        out.append((" ".join(lines), bullet))
    return out
