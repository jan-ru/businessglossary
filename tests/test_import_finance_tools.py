"""``scripts/import_finance_tools.py``: the retired one-off migration, against a minimal finance-tools checkout."""

import importlib.util
import sys
from pathlib import Path

import pytest

from businessglossary.model import load_glossary

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "import_finance_tools.py"
CASEWARE = """# Glossary

## 1. Equity

| Dutch term | English | Definition |
|---|---|---|
| **Agio** | Share premium | Paid above par; see [RGS](../../docs/rgs.md#codes) and [web](https://example.org). |
"""
ABOS = """# Events

## Approval

A governance decision.

---
"""
REPO = """# Vocabulary

## Gates

| Term | Meaning | Owner |
|---|---|---|
| **Gate** | A check that must pass. | [CI](../.github/workflows/ci.yml) |
"""


def load_script():
    spec = importlib.util.spec_from_file_location("import_finance_tools", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # a dataclass looks its module up while the class is made
    try:
        spec.loader.exec_module(module)
    finally:
        del sys.modules[spec.name]
    return module


def checkout(root: Path, caseware: str = CASEWARE, abos: str = ABOS, repo: str = REPO) -> Path:
    for path, text in (
        ("caseware/docs/glossary.md", caseware),
        ("a-bos/docs/events/glossary.md", abos),
        ("docs/glossary.md", repo),
    ):
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")
    return root


def test_the_script_writes_one_scheme_file_per_source_every_concept_draft(tmp_path: Path, capsys):
    out = tmp_path / "glossary"
    load_script().main(checkout(tmp_path / "finance-tools"), out)
    assert sorted(p.name for p in out.iterdir()) == ["accounting-planning.yaml", "governance.yaml", "repository.yaml"]
    schemes = load_glossary(out)
    assert {s.id: [c.id for c in s.concepts] for s in schemes} == {
        "accounting-planning": ["agio"],
        "governance": ["approval"],
        "repository": ["gate"],
    }
    assert {c.status for s in schemes for c in s.concepts} == {"draft"}
    assert "accounting-planning: 1 concepts" in capsys.readouterr().out


def test_a_row_whose_cell_count_differs_from_its_header_stops_the_import(tmp_path: Path):
    broken = CASEWARE.replace("| **Agio** | Share premium |", "| **Agio** | Share premium | extra |")
    with pytest.raises(ValueError, match="row has 4 cells, header 3"):
        load_script().main(checkout(tmp_path / "finance-tools", caseware=broken), tmp_path / "glossary")


def test_an_id_shared_by_two_sources_stops_the_import_before_any_file_is_written(tmp_path: Path):
    clash = REPO.replace("**Gate**", "**Approval**")
    out = tmp_path / "glossary"
    with pytest.raises(SystemExit, match="id collision"):
        load_script().main(checkout(tmp_path / "finance-tools", repo=clash), out)
    assert list(out.glob("*")) == []


def test_relative_links_are_rewritten_to_absolute_finance_tools_urls(tmp_path: Path):
    out = tmp_path / "glossary"
    load_script().main(checkout(tmp_path / "finance-tools"), out)
    agio = next(c for s in load_glossary(out) for c in s.concepts if c.id == "agio")
    assert "[RGS](https://github.com/jan-ru/finance-tools/blob/main/docs/rgs.md#codes)" in agio.definition
    assert "[web](https://example.org)" in agio.definition  # an absolute link is left as it is
    gate = next(c for s in load_glossary(out) for c in s.concepts if c.id == "gate")
    assert gate.sources == ("https://github.com/jan-ru/finance-tools/blob/main/.github/workflows/ci.yml",)
