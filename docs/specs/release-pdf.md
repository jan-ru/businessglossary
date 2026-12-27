# Release PDF: an A4 overview of the glossary at a release tag, built from git and attached to the release

- **Date:** 2026-12-09
- **Status:** implemented and attached to every release by the `pdf` job of `release-assets.yml`. Describes the code
  at `e87b6e6`
- **Decision records:** [release PDF design](https://github.com/jan-ru/businessglossary/blob/89c93164ef78f2d9732c7946a819d8e9e5c01a99/docs/superpowers/specs/2026-12-06-release-pdf-design.md) (approved
  2026-12-06, amended 2026-12-07) and its [implementation plan](https://github.com/jan-ru/businessglossary/blob/89c93164ef78f2d9732c7946a819d8e9e5c01a99/docs/superpowers/plans/2026-12-07-release-pdf.md). The
  code differs from them in two names: the workflow is `release-assets.yml`, not `release-pdf.yml`, and it runs
  `uv sync --locked --extra pdf`. The plan's "Python ≥3.13" predates the 3.14 floor ([workspace](workspace.md))
- **Code:** [`pdf/__init__.py`](../../businessglossary/pdf/__init__.py) (`build`),
  [`pdf/history.py`](../../businessglossary/pdf/history.py), [`pdf/pages.py`](../../businessglossary/pdf/pages.py),
  [`pdf/document.py`](../../businessglossary/pdf/document.py), [`pdf/markup.py`](../../businessglossary/pdf/markup.py),
  [`pdf/styles.py`](../../businessglossary/pdf/styles.py); the `pdf` command in
  [`__main__.py`](../../businessglossary/__main__.py)
- **Related:** [glossary](glossary.md) (the model each tag is read through), [exports](exports.md) (the rest of the
  command line), [release metrics](release-metrics.md) (the other release assets), [workspace](workspace.md) (the
  `pdf` extra and the workflow)

## Goal

Every release carries `businessglossary-<tag>.pdf`: the glossary at that tag at a glance, what changed since the
previous tag, the release history and every term, in the look of the finance-tools overview PDF.

## Decisions

- **An optional extra.** reportlab comes with `businessglossary[pdf]`; `import businessglossary` never imports it.
- **The data comes from git, not the working tree.** Each tag's glossary is read with `git show <tag>:<path>`, so
  the PDF of an old tag can be built by today's code.
- **Byte-identical output for equal input** (`rl_config.invariant = 1`); the date is the tagged commit's date, never
  the clock.
- **Refuse rather than guess, and leave no partial file.** A missing tag, a folder that is not a git checkout, or a
  tag whose glossary does not load stops the build with its name; the PDF is written under a temporary name and only
  then replaces the output.
- **Styles copied from finance-tools, not imported**: finance-tools is private and this repository public.

## Reading the releases (`history.py`)

- **Tags** are the `v*` tags in version order (`git tag --sort=v:refname`), so `v0.10.0` follows `v0.2.0`. A folder
  that is not a git checkout raises `HistoryError("not a git checkout: ...")`.
- **A release** is the tag, its commit's committer date (`YYYY-MM-DD`), the commit's 8-digit short hash and the
  schemes of every `businessglossary/glossary/*.yaml` at that commit, sorted by path. Each goes through
  `Scheme.model_validate`, the model only: `validate()` is not run. A tag with no YAML, or a file that does not load,
  raises `HistoryError` naming the tag (and the file).
- **`history(repo, upto)`** is every release up to and including `upto`, oldest first. Every earlier tag is read too,
  so each must still load under the current model.
- **`diff(old, new)`** compares by term id: added and removed ids (sorted), and changed ids with the fields that
  differ among `pref_label`, `alt_labels`, `definition`, `broader`, `related`, `status`, plus `scheme` when the term
  moved. A moved term is changed, not removed and added.
- **`history_rows`** is one row per release, newest first, each compared with the release before it; the first has
  no change.

## The document (`build`)

`build(release, out, repo=".")` renders these sections, each after a page break:

1. **Cover**: an accent band, "businessglossary", "Business glossary: N terms in M schemes", the line
   "<date> · release <tag> (<commit>) · rendered from businessglossary/glossary/", and the contents: a title, a
   description and a page number per section.
2. **The glossary at a glance**: four totals (terms, schemes, Dutch labels, broader plus related links) and a card per
   scheme with its title, description and terms per status.
3. **What changed in <tag>**: three cards (added, with label and scheme; removed, by id; changed, with label and
   fields), each saying "none" when empty; for the first release, "First release: N terms."
4. **Release history**: a table of tag, date, terms, +added, −removed, ~changed, newest first; "—" for the first.
5. **One section per scheme**: its English title (or id) and description, then a card per term in YAML order, under
   its group heading. Ungrouped terms go under "Other", last; a scheme with no groups has no group headings. A card
   shows the English label with the Dutch one beside it, alt labels, the definition (paragraphs and `- ` bullets),
   Broader and Related as labels, and the status. A card moves whole to the next page when it fits on one, and
   splits when it is taller than a page.

Every page but the cover has a footer: the release date, the file name, and `n/total`.

It renders twice: the first pass, into memory, records the page each section starts on; the second prints those
numbers in the contents and writes `.<name>.tmp` beside the output, which then replaces it. If the two passes put a
section on different pages it raises `RuntimeError`. The temporary file is removed in every case.

## Markdown in the PDF (`markup.py`)

Labels and definitions are Markdown; `inline` turns `**bold**`, `*italic*`, `***both***`, `` `code` `` (Courier) and
`[text](url)` into reportlab markup and escapes everything else. Code is never emphasised; a link's target keeps its
characters as written (only escaped). The result is checked to be well-formed XML; if overlapping emphasis would
misnest tags, the whole text comes out escaped, without markup. `blocks` splits a definition into paragraphs (a blank
line ends one) and `- ` bullets (indented continuation lines join the bullet).

## The command

`python -m businessglossary pdf --release TAG [--out FILE] [--repo DIR]` writes `businessglossary-<tag>.pdf` in the
current folder by default and prints the path. A `HistoryError`, an `OSError` or a `RuntimeError` is printed as
`error: ...` on stderr with exit code 1. Without reportlab it says to install `businessglossary[pdf]` and exits 1.

## Behaviour

`uv run pytest`. Each statement ends in the tests that prove it, written `path::test` from the repository root.

- Tags are listed in version order: `tests/test_pdf_history.py::test_tags_in_version_order`
- A release is read from the tag, not the working tree, with its commit date and an 8-digit commit: `tests/test_pdf_history.py::test_release_reads_the_tag_not_the_worktree`
- A scheme file whose name has a space and a non-ASCII character is read: `tests/test_pdf_history.py::test_a_scheme_file_with_a_space_and_a_non_ascii_name_loads`
- The diff lists added, removed and changed terms, with the changed fields, and a moved term as changed in `scheme`: `tests/test_pdf_history.py::test_diff_added_removed_changed_and_moved`
- The history runs from the first tag up to the asked one: `tests/test_pdf_history.py::test_history_up_to_a_tag`
- History rows are newest first, and the first release has no change: `tests/test_pdf_history.py::test_history_rows_newest_first_first_release_has_no_change`
- A missing tag, a folder that is not a git checkout, a tag whose glossary does not load and a tag with no glossary
  each raise `HistoryError` with the reason: `tests/test_pdf_history.py::test_missing_tag`, `tests/test_pdf_history.py::test_not_a_git_checkout`, `tests/test_pdf_history.py::test_a_tag_whose_glossary_does_not_load`, `tests/test_pdf_history.py::test_an_empty_release_is_refused`
- Markdown becomes reportlab markup and the rest is escaped: `tests/test_pdf_markup.py::test_escapes_markup_characters`, `tests/test_pdf_markup.py::test_bold_italic_code`, `tests/test_pdf_markup.py::test_triple_asterisk_is_bold_italic`, `tests/test_pdf_markup.py::test_lone_asterisk_is_left_alone`
- Code is not emphasised, and a link's target keeps its characters while its label is emphasised: `tests/test_pdf_markup.py::test_code_is_not_emphasised`, `tests/test_pdf_markup.py::test_link_keeps_its_target`, `tests/test_pdf_markup.py::test_link_target_is_not_emphasised`, `tests/test_pdf_markup.py::test_link_target_keeps_double_asterisks`, `tests/test_pdf_markup.py::test_link_target_keeps_underscores`, `tests/test_pdf_markup.py::test_link_target_keeps_backticks`, `tests/test_pdf_markup.py::test_link_target_escapes_double_quote`, `tests/test_pdf_markup.py::test_link_label_is_emphasised`
- Overlapping emphasis falls back to the escaped text, and every converted text is accepted by reportlab: `tests/test_pdf_markup.py::test_overlapping_emphasis_falls_back_to_plain_text`, `tests/test_pdf_markup.py::test_output_is_accepted_by_reportlab`
- A definition splits into paragraphs and bullets: `tests/test_pdf_markup.py::test_blocks_split_paragraphs_and_bullets`, `tests/test_pdf_markup.py::test_blocks_of_a_single_line`
- `import businessglossary` does not load reportlab: `tests/test_pdf_markup.py::test_core_import_does_not_load_reportlab`
- The cover shows the totals, the release line and the contents: `tests/test_pdf_pages.py::test_cover`
- The glance page shows the totals and each scheme's terms per status: `tests/test_pdf_pages.py::test_glance_counts`
- The changes page lists added (with scheme), removed and changed terms, says "none" for an empty card, and
  "First release" for the first: `tests/test_pdf_pages.py::test_changes_lists_added_removed_changed`, `tests/test_pdf_pages.py::test_changes_empty_card_says_none`, `tests/test_pdf_pages.py::test_changes_first_release`
- The history table shows each release's counts: `tests/test_pdf_pages.py::test_history_table`
- A scheme section escapes markup characters, renders emphasis, shows Related as labels, puts "Other" after the
  groups, and has no group headings when the scheme has no groups: `tests/test_pdf_pages.py::test_scheme_section_escapes_and_links`, `tests/test_pdf_pages.py::test_scheme_section_groups`, `tests/test_pdf_pages.py::test_scheme_without_groups_has_no_group_headings`, `tests/test_pdf_pages.py::test_scheme_section_builds`
- A term taller than a page splits instead of failing the build: `tests/test_pdf_pages.py::test_term_taller_than_a_page_splits_instead_of_crashing`
- `write_pdf` records the page each anchor lands on, and the contents show those pages on the second pass: `tests/test_pdf_build.py::test_anchor_pages`, `tests/test_pdf_build.py::test_the_contents_show_the_anchor_pages`
- `build` writes a PDF, creating its folder and leaving no temporary file: `tests/test_pdf_build.py::test_build_writes_a_pdf`
- Two builds of one tag are byte-identical: `tests/test_pdf_build.py::test_two_builds_are_byte_identical`
- The first release builds: `tests/test_pdf_build.py::test_first_release_builds`
- A build refused for a missing tag leaves an existing output untouched and no other file: `tests/test_pdf_build.py::test_a_failed_build_leaves_nothing`
- A failure during rendering leaves no partial file: `tests/test_pdf_build.py::test_a_failure_during_rendering_leaves_no_partial_file`
- A previous tag with markup characters in its name builds: `tests/test_pdf_build.py::test_a_previous_tag_with_markup_characters_builds`
- The newest real release tag builds (skipped in a checkout without tags): `tests/test_pdf_build.py::test_the_real_glossary_builds`
- The command writes the default file name and prints it; reports a missing tag and an unwritable output as errors
  with exit 1; says to install the extra without reportlab; and requires `--release`: `tests/test_cli_pdf.py::test_pdf_command_writes_the_default_name`, `tests/test_cli_pdf.py::test_pdf_command_reports_a_missing_tag`, `tests/test_cli_pdf.py::test_pdf_command_reports_an_unwritable_output`, `tests/test_cli_pdf.py::test_pdf_command_without_reportlab`, `tests/test_cli_pdf.py::test_pdf_command_requires_release`
- The diff ignores changes to `matches`, `properties`, `group`, `sources`, `owner` and `used_in`: `tests/test_pdf_history.py::test_the_diff_ignores_matches_properties_group_sources_owner_and_used_in`

## Known gaps (as found on 2026-12-09)

- **The diff misses some changes.** Only the seven fields above count. Reproduced with a throwaway call: a term that
  gained a group, a source, an owner, a property and a match compares as unchanged, so a release that only adds
  external-vocabulary matches shows "none" in all three cards.
- **Every earlier tag must load under today's model** (the design's known limit). A model change that an old tag's
  YAML does not satisfy breaks the PDF of every later release; the real-glossary test catches it in CI, which
  fetches tags.
- **Tags are not validated**, only parsed: a tag with a dangling link or a duplicate id still builds.
- **`rl_config.invariant` is set for the whole process** and never restored, so any later reportlab output in the
  same process is invariant too.
- **The PDF and the exports differ in small ways**: a term card's Related is as written, not symmetric, and shows no
  Narrower; scheme titles are always English, where the Markdown uses the scheme's default language; removed terms
  are shown by id.
- **Old releases' PDFs change when the code changes**: the workflow builds with the default branch's code, so
  rebuilding an old tag's PDF may differ from the one first attached.

## Out of scope

- A PDF per scheme, or for an untagged commit.
- Translating the page text; it is English.
- Sharing code with finance-tools' PDF.
