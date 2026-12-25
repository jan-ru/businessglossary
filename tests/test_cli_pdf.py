"""``python -m businessglossary pdf``."""

import builtins
from pathlib import Path

import pytest

from businessglossary.__main__ import main


def test_pdf_command_writes_the_default_name(glossary_repo: Path, tmp_path: Path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["pdf", "--release", "v0.2.0", "--repo", str(glossary_repo)]) == 0
    assert (tmp_path / "businessglossary-v0.2.0.pdf").read_bytes().startswith(b"%PDF")
    assert "businessglossary-v0.2.0.pdf" in capsys.readouterr().out


def test_pdf_command_reports_a_missing_tag(glossary_repo: Path, tmp_path: Path, capsys):
    assert main(["pdf", "--release", "v9.9.9", "--repo", str(glossary_repo), "--out", str(tmp_path / "x.pdf")]) == 1
    assert "no tag 'v9.9.9'" in capsys.readouterr().err


def test_pdf_command_without_reportlab(monkeypatch, capsys):
    real_import = builtins.__import__

    def fake(name, *args, **kwargs):
        if name.startswith(("businessglossary.pdf", "reportlab")):
            raise ModuleNotFoundError("No module named 'reportlab'", name="reportlab")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake)
    assert main(["pdf", "--release", "v0.1.0"]) == 1
    assert "businessglossary[pdf]" in capsys.readouterr().err


def test_pdf_command_requires_release():
    with pytest.raises(SystemExit):
        main(["pdf"])


def test_pdf_command_reports_an_unwritable_output(glossary_repo: Path, tmp_path: Path, capsys):
    out = tmp_path / "a-directory"
    out.mkdir()
    assert main(["pdf", "--release", "v0.2.0", "--repo", str(glossary_repo), "--out", str(out)]) == 1
    assert capsys.readouterr().err.startswith("error:")
