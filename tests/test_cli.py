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


@pytest.mark.parametrize("command", [["validate"], ["export"]])
def test_validate_and_export_refuse_a_dir_that_is_missing_or_has_no_schemes(tmp_path: Path, capsys, command):
    empty = tmp_path / "empty"
    empty.mkdir()
    (empty / "notes.txt").write_text("not a scheme", encoding="utf-8")
    missing = tmp_path / "no" / "such"
    for directory, problem in ((missing, "not a directory"), (empty, "no *.yaml scheme files")):
        assert main(["--dir", str(directory), *command]) == 1
        out, err = capsys.readouterr()
        assert out == ""
        assert err == f"{directory}: {problem}\n"


@pytest.mark.parametrize("command", [["validate"], ["export"]])
def test_validate_and_export_report_every_schema_error_in_every_file_as_a_problem(tmp_path: Path, capsys, command):
    glossary = write_glossary(tmp_path / "g", term("Bad_Id"), {**term("b"), "colour": "red"})
    (glossary / "t.yaml").write_text("id: t\ntitle: [unclosed\n", encoding="utf-8")
    (glossary / "u.yaml").write_text("", encoding="utf-8")
    assert main(["--dir", str(glossary), *command]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    lines = err.splitlines()
    assert lines[0].startswith(f"{glossary / 's.yaml'}: concepts.0.id: String should match pattern")
    assert lines[1] == f"{glossary / 's.yaml'}: concepts.1.colour: Extra inputs are not permitted"
    assert lines[2].startswith(f"{glossary / 't.yaml'}: not valid YAML: ")
    assert lines[3] == f"{glossary / 'u.yaml'}: Input should be a valid dictionary or instance of Scheme"
    assert len(lines) == 4  # one line each, and no consistency checks on a glossary that did not load
    assert "Traceback" not in err
