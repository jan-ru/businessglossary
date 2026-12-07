"""Markdown in labels and definitions becomes reportlab paragraph markup."""

from businessglossary.pdf.markup import blocks, inline


def test_escapes_markup_characters():
    assert inline("a < b & c > d") == "a &lt; b &amp; c &gt; d"


def test_bold_italic_code():
    assert inline("**RJ** (*Raad*) and `alm`") == '<b>RJ</b> (<i>Raad</i>) and <font face="Courier">alm</font>'


def test_code_is_not_emphasised():
    assert inline("`a*b*c`") == '<font face="Courier">a*b*c</font>'


def test_link_keeps_its_target():
    out = inline("see [ADR-0006](https://example.org/a?x=1&y=2)")
    assert out == 'see <link href="https://example.org/a?x=1&amp;y=2" color="#1f4e79">ADR-0006</link>'


def test_lone_asterisk_is_left_alone():
    assert inline("a * b") == "a * b"


def test_blocks_split_paragraphs_and_bullets():
    text = "First line\ncontinues.\n\n- one\n  wraps\n- two\n\nAfter."
    assert blocks(text) == [
        ("First line continues.", False),
        ("one wraps", True),
        ("two", True),
        ("After.", False),
    ]


def test_blocks_of_a_single_line():
    assert blocks("Just this.") == [("Just this.", False)]


def test_core_import_does_not_load_reportlab():
    import subprocess
    import sys

    code = "import sys, businessglossary; businessglossary.load(); assert 'reportlab' not in sys.modules"
    subprocess.run([sys.executable, "-c", code], check=True)
