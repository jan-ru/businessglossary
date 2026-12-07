"""The glossary's Markdown as reportlab paragraph markup.

Labels and definitions use a small Markdown subset: ``**bold**``, ``*italic*``, ```code```,
``[text](url)``, ``- `` bullets and blank-line paragraphs. Anything else is shown as text,
escaped, so reportlab never reads it as markup.
"""

from __future__ import annotations

import re
from xml.sax.saxutils import escape

ACCENT_HEX = "#1f4e79"

_CODE = re.compile(r"`([^`]+)`")
_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
_BOLD = re.compile(r"\*\*(.+?)\*\*")
_ITALIC = re.compile(r"(?<![*\w])\*(?=\S)(.+?)(?<=\S)\*(?![*\w])")
_HELD = re.compile("\x00(\\d+)\x00")


def inline(text: str) -> str:
    """``text`` with Markdown emphasis, code and links as reportlab markup, the rest escaped."""
    s = escape(text, {'"': "&quot;"})
    held: list[str] = []

    def hold(m: re.Match[str]) -> str:
        held.append(m.group(1))
        return f"\x00{len(held) - 1}\x00"

    s = _CODE.sub(hold, s)
    s = _LINK.sub(lambda m: f'<link href="{m.group(2)}" color="{ACCENT_HEX}">{m.group(1)}</link>', s)
    s = _BOLD.sub(r"<b>\1</b>", s)
    s = _ITALIC.sub(r"<i>\1</i>", s)
    return _HELD.sub(lambda m: f'<font face="Courier">{held[int(m.group(1))]}</font>', s)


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
