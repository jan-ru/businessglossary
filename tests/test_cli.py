"""``python -m businessglossary validate|export``."""

from pathlib import Path

import pytest
import yaml

from businessglossary.__main__ import main


def write_glossary(directory: Path, *concepts: dict) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    scheme = {"id": "s", "title": {"en": "S"}, "concepts": list(concepts)}
    (directory / "s.yaml").write_text(yaml.safe_dump(scheme), encoding="utf-8")
    return directory


def term(cid: str, **kw) -> dict:
    return {"id": cid, "pref_label": {"en": cid}, "definition": "d", **kw}


@pytest.mark.parametrize("command", [["validate"], ["export"], ["export", "--format", "markdown", "--scheme", "s"]])
def test_validate_and_export_refuse_an_invalid_glossary_with_exit_1_and_the_problems_on_stderr(
    tmp_path: Path, capsys, command: list[str]
):
    glossary = write_glossary(tmp_path / "g", term("a", broader=["zzz"]), term("a"))
    assert main(["--dir", str(glossary), *command]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert "duplicate id: a (2 times)" in err
    assert "a: broader -> unknown id 'zzz'" in err


@pytest.mark.parametrize(
    "args",
    [
        ["export", "--scheme", "s"],  # --scheme without markdown
        ["export", "--format", "markdown"],  # markdown without --scheme
        ["export", "--no-title"],  # --no-title without markdown
        ["export", "--format", "jsonld", "--no-title"],
    ],
)
def test_export_refuses_a_scheme_without_markdown_markdown_without_a_scheme_and_no_title_without_markdown(
    tmp_path: Path, capsys, args: list[str]
):
    glossary = write_glossary(tmp_path / "g", term("a"))
    with pytest.raises(SystemExit) as refused:
        main(["--dir", str(glossary), *args])
    assert refused.value.code == 2
    assert "error:" in capsys.readouterr().err
    assert main(["--dir", str(glossary), "export", "--format", "markdown", "--scheme", "s", "--no-title"]) == 0


def test_export_out_writes_the_file_creating_its_folder(tmp_path: Path, capsys):
    glossary = write_glossary(tmp_path / "g", term("a"))
    out = tmp_path / "new" / "folder" / "glossary.json"
    assert main(["--dir", str(glossary), "export", "--out", str(out)]) == 0
    assert '"id": "a"' in out.read_text(encoding="utf-8")
    assert capsys.readouterr().out == ""  # written to the file, not to stdout
