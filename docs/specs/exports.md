# Exports: the glossary as plain JSON, SKOS JSON-LD and Markdown, and the command line that writes them

- **Date:** 2026-12-09
- **Status:** implemented. finance-tools renders its glossary pages with the Markdown export (finance-tools ADR-128);
  the JSON export's docstring names finance-tools and my-svelte-app as its readers. Describes the code at `e87b6e6`,
  and the command line's loading as changed for issue #56
- **Decision records:** [ADR-0001](../adr/0001-used-in-records-intended-use.md) for `used_in`; the README's "Use"
  section documents the commands
- **Code:** [`export.py`](../../businessglossary/export.py), [`markdown.py`](../../businessglossary/markdown.py),
  [`__main__.py`](../../businessglossary/__main__.py)
- **Related:** [glossary](glossary.md) (the model and `validate`), [release PDF](release-pdf.md) (the `pdf` command
  in the same command line), [workspace](workspace.md)

## Goal

Give each kind of reader the glossary in the form it wants: apps a JSON document they need no graph logic for,
semantic tooling SKOS, and documentation sites a Markdown page per scheme that they can regenerate in CI and compare.

## Decisions

- **The JSON export does the graph work.** It adds `narrower` (the inverse of `broader`) and makes `related`
  symmetric, so a reader needs neither.
- **JSON-LD is the same data as SKOS nodes**, with IRIs under `https://glossary.jrmuller.nl/`
  (`term/<id>`, `scheme/<id>`, and `vocab#` for the `bg:` terms SKOS lacks). That is [the site](ui.md)'s address, so a
  term's or scheme's IRI opens its page; there is no page for `vocab`. Up to v0.1.10 the IRIs were under
  `https://jan-ru.github.io/businessglossary/`, where nothing was ever served.
- **Markdown is one scheme per file and deterministic**: file order, no timestamp, no version, so a consumer can
  regenerate it in CI and fail on any difference. The other schemes are passed in only to resolve links.
- **The command line validates first.** `validate` and `export` load the glossary, run `validate()`, and stop with
  exit code 1 and the problems on stderr if there are any; nothing is exported from an invalid glossary.
- **A glossary that cannot be read is a problem, not a traceback and not an empty glossary.** Unlike the library's
  `load_glossary`, the command line refuses a `--dir` that is missing or holds no `*.yaml` file, and reports every
  schema error in every file, one line each, the same way as the consistency checks.

## Plain JSON (`to_json`)

`{"schemes": [...], "concepts": [...]}`. Each scheme carries `id`, `title`, `description` and `imported_from` (not its
languages). Each concept is the model's dump with `scheme` (its scheme id), `iri`, `narrower` (ids, in YAML order of
the children) and `related` (sorted, symmetric) added. `used_in` is a list, or `null` for a term not judged yet.
Called directly on a glossary that has not been validated, a `broader` or `related` id that names no concept raises
`KeyError`.

## SKOS JSON-LD (`to_jsonld`)

An `@context` with the `skos`, `dcterms` and `bg` prefixes and one `@graph`. Per scheme, a `skos:ConceptScheme` node
with `dcterms:title` (no description); then its concepts as `skos:Concept` nodes:

- `skos:inScheme`, `skos:prefLabel` and `skos:altLabel` (language-tagged), `skos:definition` tagged with the
  scheme's `definition_language`, `bg:status`;
- `skos:broader` as written and `skos:related` made symmetric; no `skos:narrower`;
- one `skos:<type>Match` per match, pointing at its `url`;
- `dcterms:source`: the concept's `sources`, plus a verbatim match's `url` if it is not already among them;
  `bg:definitionLicense`: the verbatim match's license;
- `bg:usedIn`, one string per `used_in` value. It is left out when there are no values, so "not judged" and "business
  meaning only" look the same here; the JSON export tells them apart.

`group`, `properties` and `owner` are not exported to JSON-LD.

## Markdown (`to_markdown`)

`to_markdown(schemes, scheme_id, *, title=True)` raises `KeyError("no scheme 'x'; have ...")` for an unknown scheme.
The page is:

- an HTML comment naming the generator and the scheme, and saying not to edit the file. It names no version, so a
  release changes only the pages whose terms changed; a consumer that needs the version records its own pin
  (finance-tools' `glossary_docs` marker does);
- with `title`, the scheme's `#` title and its description;
- the terms in YAML order, under `##` group headings in order of first appearance (a term without a group goes under
  "Other", placed where the first such term is), or as `##` headings when no term has a group, else `###`.

Labels and titles are in the scheme's `default_language`, falling back to English and then to any label. Each term has
an `<a id>` anchor equal to its id, its other-language labels in italics, the definition as written, a credit line
for a verbatim match, then a bullet list: Also (alt labels), Broader, Narrower, Related (symmetric), each property,
Matches, Sources, Used in (the `used_in` values, left out when there are none) and Status (with the owner). A link to
a term in the same scheme is an anchor link; a link into another scheme is plain text naming that scheme.

## The command line (`python -m businessglossary`)

- `--dir DIR`: the folder of scheme YAML files; default the packaged glossary. Before anything else, `validate` and
  `export` read every file in it, and stop with exit 1 and one line per problem on stderr when `DIR` is not a
  directory (`DIR: not a directory`), holds no `*.yaml` file (`DIR: no *.yaml scheme files`), or has files that are
  not YAML (`FILE: not valid YAML: ...`) or that the model refuses (`FILE: field.path: message`, or `FILE: message`
  for the file as a whole). A glossary that did not load is not checked for consistency, since a file left out would
  make links into it look dangling.
- `validate`: prints `ok: N concepts in M schemes`, exit 0; or the problems on stderr, exit 1.
- `export [--format json|jsonld|markdown] [--scheme ID] [--no-title] [--out FILE]`: JSON is the default. `--scheme`
  is required with `markdown` and refused without it; `--no-title` is refused without `markdown`; an unknown scheme
  is an argument error (exit 2). JSON is indented, UTF-8 and not ASCII-escaped. `--out` creates missing folders;
  without it the text goes to stdout.
- `pdf`: see [release PDF](release-pdf.md).

## Behaviour

`uv run pytest`. Each statement ends in the tests that prove it, written `path::test` from the repository root.

- The JSON export adds `narrower` and makes `related` symmetric: `tests/test_glossary.py::test_json_export_adds_inverse_links`
- The JSON-LD export has a `skos:ConceptScheme` node and `skos:Concept` nodes with language-tagged preferred labels: `tests/test_glossary.py::test_jsonld_is_skos`
- Matches become `skos:<type>Match` links; a verbatim match adds its URL to `dcterms:source` and its license as
  `bg:definitionLicense`; the JSON export keeps the match as written: `tests/test_glossary.py::test_matches_in_jsonld_and_markdown`
- `used_in` is a list or `null` in the JSON export, `bg:usedIn` in JSON-LD and a "Used in" line before Status in
  Markdown; the last two leave it out when there are no values: `tests/test_glossary.py::test_used_in_in_the_exports`
- Markdown renders one scheme: the generator comment, the title, group headings with "Other" for ungrouped terms,
  anchors, labels in the scheme's language, anchor links within the scheme, plain-text links naming another scheme,
  the inverse `narrower`, properties, and no terms of other schemes; two renders are equal: `tests/test_glossary.py::test_markdown_renders_one_scheme`
- Markdown of a verbatim term credits its source and license, and lists every match: `tests/test_glossary.py::test_matches_in_jsonld_and_markdown`
- Markdown without a title leaves out the heading and description but keeps the generator comment; a scheme with no
  groups has its terms as `##` headings: `tests/test_glossary.py::test_markdown_without_title_and_ungrouped_terms`
- The generator comment names no version, so a page renders the same under every release for the same terms: `tests/test_glossary.py::test_markdown_names_no_version_so_a_release_changes_only_pages_whose_terms_changed`
- Markdown of an unknown scheme raises `KeyError`: `tests/test_glossary.py::test_markdown_unknown_scheme`
- Every packaged scheme renders, with its title in its default language: `tests/test_glossary.py::test_markdown_renders_every_real_scheme`
- "Other" is placed where the first ungrouped term is, not last: `tests/test_glossary.py::test_other_is_placed_where_the_first_ungrouped_term_is`
- `validate` and `export` refuse an invalid glossary with exit code 1 and the problems on stderr: `tests/test_cli.py::test_validate_and_export_refuse_an_invalid_glossary_with_exit_1_and_the_problems_on_stderr`
- `export` refuses `--scheme` without `--format markdown`, `markdown` without `--scheme`, and `--no-title` without
  `markdown`: `tests/test_cli.py::test_export_refuses_a_scheme_without_markdown_markdown_without_a_scheme_and_no_title_without_markdown`
- `export --out` writes the file, creating its folder: `tests/test_cli.py::test_export_out_writes_the_file_creating_its_folder`
- `validate` and `export` refuse a `--dir` that does not exist or holds no `*.yaml` file, with exit code 1 and the
  reason on stderr: `tests/test_cli.py::test_validate_and_export_refuse_a_dir_that_is_missing_or_has_no_schemes`
- `validate` and `export` report every schema error in every file, one line each, with exit code 1 and no traceback,
  and do not run the consistency checks on a glossary that did not load: `tests/test_cli.py::test_validate_and_export_report_every_schema_error_in_every_file_as_a_problem`

## Known gaps (as found on 2026-12-09)

- **The exporters trust their input.** `to_json`, `to_jsonld` and `to_markdown` do not validate; given a dangling
  link they raise `KeyError` (reproduced for `to_json`). The command line is safe because it validates first.
- **The JSON-LD export leaves out** `skos:narrower`, scheme descriptions, `group`, `properties` and `owner`.

## Out of scope

- Turtle or other RDF serialisations; the module docstring suggests loading the JSON-LD with rdflib for that.
- Publishing the exports anywhere; consumers run the command themselves.
- The release PDF ([release PDF](release-pdf.md)).
