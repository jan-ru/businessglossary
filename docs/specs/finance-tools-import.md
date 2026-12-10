# Finance-tools import: the retired one-off migration of finance-tools' Markdown glossaries into YAML

- **Date:** 2026-12-09
- **Status:** retired. It ran for the first import and once more on 2026-12-06 (finance-tools `6bdd75a`); its
  docstring says "do not run". Kept for the record. Its tests run it against a minimal finance-tools checkout. Describes the code at `e87b6e6`
- **Decision records:** none in this repository; retired by finance-tools ADR-128, under which finance-tools renders
  its glossary pages from this package. The README's "Seeded content" section records the import
- **Code:** [`scripts/import_finance_tools.py`](../../scripts/import_finance_tools.py)
- **Related:** [glossary](glossary.md) (the schemes it seeded), [exports](exports.md) (the Markdown export that now
  feeds finance-tools instead)

## Goal

Seed the glossary from the three Markdown glossaries finance-tools kept, one scheme each, without inventing links
the source text does not state.

## Decisions

- **One source, one scheme**: caseware's Dutch GAAP and RGS glossary became `accounting-planning` (default language
  `nl`), the a-bos event glossary `governance`, and the repository vocabulary `repository`.
- **Everything is `draft`**: the script sets no status, so the model's default applies.
- **Links only where the text states them**: a fixed list of twenty `broader` and `related` pairs (`RELATIONS`), added
  when the source concept exists.
- **The YAML becomes the source of truth** after the import; the script overwrites the three files it writes.

## What it does

`python scripts/import_finance_tools.py /path/to/finance-tools` reads the three files from the checkout and writes
`businessglossary/glossary/<scheme>.yaml` for each, with `imported_from: finance-tools:<path>`.

- **Tables** (caseware and the repository vocabulary): every Markdown table row is a concept, its group the heading
  above the table (a leading "N. " dropped). Three table shapes:
  - `Dutch term | English | ...`: the bold Dutch term is the `nl` label (further bold terms and italic expansions
    become `nl` alt labels) and the English column the `en` label; eight rows listed in `ENGLISH_FIRST` have an
    English first column instead, which becomes the `en` label with the second column as an `en` alt label.
  - `Term | ... | Where it appears | What it means here`: an `en` label, and `where` as a property.
  - `Term | Meaning | Owner`: the label in the scheme's language, the owner's links as `sources` and its text as the
    `source_text` property.

  A row with a different number of cells from its header stops the import.
- **a-bos**: each `## ` section between `---` lines is a concept titled by the heading; lines before the first of
  `Aggregate:`, `Possible States:`, `Related Events:`, `Examples:`, `Relationship:` are the definition, and the
  `- ` items under each label become a property (`aggregate`, `states`, `events`, `examples`, `relationship`).
- **Ids** are ASCII slugs of the first label (accents dropped). **Links** in definitions that are relative to the
  finance-tools repository are rewritten to `https://github.com/jan-ru/finance-tools/blob/main/...`.
- An id that occurs in two sources stops the import before anything is written.
- YAML is written with `sort_keys=False`, Unicode kept, width 100, multi-line strings as block scalars.

## Behaviour

`uv run pytest`. Each statement ends in the tests that prove it, written `path::test` from the repository root.

- The script writes one scheme file per source, every concept `draft`: `tests/test_import_finance_tools.py::test_the_script_writes_one_scheme_file_per_source_every_concept_draft`
- A row whose cell count differs from its header stops the import: `tests/test_import_finance_tools.py::test_a_row_whose_cell_count_differs_from_its_header_stops_the_import`
- An id shared by two sources stops the import before any file is written: `tests/test_import_finance_tools.py::test_an_id_shared_by_two_sources_stops_the_import_before_any_file_is_written`
- Relative links are rewritten to absolute finance-tools URLs: `tests/test_import_finance_tools.py::test_relative_links_are_rewritten_to_absolute_finance_tools_urls`

## Known gaps (as found on 2026-12-09)

- **Running it now would damage the glossary.** It overwrites `accounting-planning.yaml`, `governance.yaml` and
  `repository.yaml`, discarding every edit made here since 2026-12-06, and writes the old scheme descriptions (the
  `governance` one still says "investment lifecycle"). It does not touch `investment.yaml`, and its id-collision
  check covers only its three sources: the investment terms that moved out of `governance` on 2026-12-06 would come
  back into `governance` from the a-bos source, duplicating the ids in `investment.yaml` (if the a-bos glossary still
  has them), which `validate` would then report. Not reproduced, by design: running it writes into the package.
- **The docstring's "overwrites wholesale" overstates it**: it writes three files and leaves any other YAML in the
  folder.
- **`dump` registers a string representer on PyYAML's global `SafeDumper`**, changing how every later `safe_dump` in
  the process writes multi-line strings.
- **No tests**, and the feature registry gives it no test files.

## Out of scope

- Keeping finance-tools and this repository in sync; since finance-tools ADR-128 the flow runs the other way.
- Any other source.
