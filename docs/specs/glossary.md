# Glossary: the terms as SKOS-shaped YAML, a frozen model, consistency checks and lookup

- **Date:** 2026-12-09
- **Status:** implemented and in use; finance-tools reads its glossary pages from a pinned release of this package
  (finance-tools ADR-128, as the README says). The packaged glossary holds 147 terms in 4 schemes, every one of them
  `draft`, with no owner and no external-vocabulary match. Describes the code at `e87b6e6`
- **Decision records:** [ADR-0001](../adr/0001-used-in-records-intended-use.md) on `used_in`. `validate.py` cites
  finance-tools ADR-127 section 4 and ADR-129 section 3 for the shared-label rule; the README's "Term shape" and
  "Seeded content" sections record the rest
- **Code:** [`model.py`](../../businessglossary/model.py), [`validate.py`](../../businessglossary/validate.py),
  [`lookup.py`](../../businessglossary/lookup.py), [`__init__.py`](../../businessglossary/__init__.py), the data in
  [`glossary/`](../../businessglossary/glossary/)
- **Related:** [exports](exports.md) (JSON, JSON-LD, Markdown and the command line), [release PDF](release-pdf.md),
  [finance-tools import](finance-tools-import.md) (where the terms came from), [workspace](workspace.md)

## Goal

One business glossary, kept as YAML in git and shipped inside the Python package, that other projects look terms up
in instead of keeping their own copy, and that is checked for consistency before anything is exported from it.

## Decisions

- **SKOS-shaped.** A scheme (`skos:ConceptScheme`) groups concepts (`skos:Concept`). Labels are per language;
  `broader` and `related` hold concept ids; `properties` carries domain attributes SKOS has no slot for (an
  aggregate's states, its events).
- **English is the pivot language** (`PIVOT_LANGUAGE = "en"`): every concept needs an `en` preferred label, and the
  lookup falls back to it.
- **The YAML is the source of truth and ships in the package** (`businessglossary/glossary/*.yaml`), so a project
  that pins a release tag gets the terms of that release.
- **Two layers of checking.** The pydantic model refuses what a schema can express (shape, id pattern, unknown keys);
  `validate()` finds what it cannot (links, cycles, shared labels) and returns every problem as a list, never raising.
- **Released ids are stable.** Other repositories link to concept ids (finance-tools ADR-141), so an id in a
  release is never removed or renamed: a retired concept stays, marked `deprecated` (its definition can name the
  concept that replaces it), and a rename is a new concept plus the old one deprecated. `validate()` checks the ids
  it is given; a test gives it the ids of the last tag in HEAD's history. A clone without the tags fails that test rather
  than skipping it: run `git fetch --tags`.
- **A label two concepts share is allowed only when each lists the other in `related`**, so that reusing another
  context's word is acknowledged in both entries.

## The model (`model.py`)

All three classes are frozen and refuse unknown keys (`extra="forbid"`).

- **`Scheme`**: `id` (lowercase slug, `^[a-z0-9]+(-[a-z0-9]+)*$`), `title` per language, `description`,
  `default_language` and `definition_language` (two lowercase letters, default `en`), `imported_from`, `concepts`.
- **`Concept`**: `id` (same slug pattern), `pref_label` per language, a non-empty `definition` (Markdown),
  `alt_labels`, `broader`, `related`, `group` (the heading it was listed under), `sources`, `matches`, `properties`,
  `used_in`, `status` (`draft`, `approved` or `deprecated`; default `draft`) and `owner`. `used_in` says where a term
  is meant to be used besides its business meaning: `architecture`, `code` and `reporting`. Left out, it is not judged
  yet; `[]` means business meaning only; one or more values name the uses. An unknown or repeated value is refused,
  and the values are kept in the order above, whatever the order in the YAML.
- **`Match`**: a mapping to a term in an external vocabulary such as FINOS CDM. `type` is the SKOS mapping property
  (`exact`, `close`, `broad`, `narrow`, `related`); `url` must start with `http://` or `https://`; `id`, `version`,
  `license` (SPDX) are optional; `verbatim` says the definition is copied word for word from this term.

`load_glossary(directory)` reads every `*.yaml` in the directory, sorted by file name, through `yaml.safe_load` and
`Scheme.model_validate`. A directory with no YAML files gives no schemes, which is valid here; the command line
refuses it ([exports](exports.md)). A file that does not load raises.

## Validation (`validate.py`)

`validate(schemes, released=frozenset())` returns, in this order:

1. ids used by more than one scheme (`duplicate scheme id: s (2 times)`), then ids used by more than one concept,
   across all schemes (`duplicate id: x (2 times)`). Then every id in `released` that no concept in any scheme has
   (`released id 'x' is missing: keep it and mark it deprecated`), sorted;
2. per concept: a language tag that is not two lowercase letters (in `pref_label` or `alt_labels`; the model checks
   only the scheme's language fields), no `en` preferred label, a preferred label that is blank, and an `approved`
   concept without an `owner`;
3. per concept: a `broader` or `related` id that points at the concept itself or at no concept in any scheme;
4. per concept: more than one `verbatim` match, and a verbatim match without a `version` or a `license`;
5. every pair of concepts that share a label (preferred or alternative, in the same language, compared after case
   folding and collapsing whitespace) without each listing the other in `related`; the same word in two languages
   is not shared;
6. every concept from which `broader` leads back to itself (one line per concept on the cycle).

`group`, `sources` and `properties` are not checked at all.

## Lookup (`lookup.py`, re-exported by `businessglossary`)

- `load()` reads the packaged glossary once per process (`functools.cache`). It does **not** run `validate()`.
- `concept(id)` returns the concept from any scheme, or raises `KeyError("no concept 'x' in the glossary")`.
- `label(id, lang="en")` is the preferred label in `lang`, or the English one when the concept has none in `lang`.
- `__version__` is read from the installed package's metadata, so `pyproject.toml` is its single source.

## The packaged glossary

| File | Scheme | Terms | Default language |
|---|---|---|---|
| `accounting-planning.yaml` | Accounting and Planning (Dutch GAAP and RGS) | 60 | `nl` |
| `governance.yaml` | Governance (the a-bos event model) | 33 | `en` |
| `investment.yaml` | Investment | 3 | `en` |
| `repository.yaml` | finance-tools repository vocabulary | 51 | `en` |

All three schemes but `investment` carry `imported_from`; `investment` was split out of `governance` on 2026-12-06.

Every term has a `used_in`, judged by the rule in
[ADR-0001](../adr/0001-used-in-records-intended-use.md).

## Behaviour

`uv run pytest`. Each statement ends in the tests that prove it, written `path::test` from the repository root.

- The packaged glossary loads as the four schemes and passes every check: `tests/test_glossary.py::test_real_glossary_is_valid`
- An id used twice is reported: `tests/test_glossary.py::test_duplicate_id`
- A released id that no concept has is reported, after the duplicate ids; a concept that moved to another scheme
  or is `deprecated` is still present: `tests/test_glossary.py::test_a_released_id_that_no_concept_has_is_reported`,
  `tests/test_glossary.py::test_a_released_id_that_moved_to_another_scheme_is_present`,
  `tests/test_glossary.py::test_a_deprecated_concept_is_present`,
  `tests/test_glossary.py::test_missing_released_ids_follow_the_duplicates_and_precede_the_concepts`
- No id of the last `v*` tag is missing from the packaged glossary; a dropped id is found and a moved one is not;
  the last release is the last `v*` tag in HEAD's history, so a checkout behind a newer tag compares with its own,
  and a checkout without tags fails rather than skips:
  `tests/test_stable_ids.py::test_no_id_of_the_last_release_is_missing`,
  `tests/test_stable_ids.py::test_a_dropped_id_is_reported_and_a_moved_one_is_not`,
  `tests/test_stable_ids.py::test_the_last_release_is_the_last_tag_in_heads_history`,
  `tests/test_stable_ids.py::test_a_checkout_behind_a_newer_tag_compares_with_its_own_last_tag`,
  `tests/test_stable_ids.py::test_a_repository_without_tags_fails_rather_than_skips`
- A label two concepts share, compared without case, is reported unless each lists the other in `related`; one
  direction is not enough: `tests/test_glossary.py::test_shared_label_needs_both_related_links`
- The same word as labels in two different languages is not a shared label: `tests/test_glossary.py::test_same_word_in_two_languages_is_not_shared`
- A shared label is also found when the labels differ only in spacing: `tests/test_glossary.py::test_a_shared_label_is_found_when_the_labels_differ_only_in_spacing`
- A `broader` or `related` id that names no concept, or the concept itself, is reported: `tests/test_glossary.py::test_dangling_and_self_links`
- A `broader` cycle is reported: `tests/test_glossary.py::test_broader_cycle`
- A concept without an `en` preferred label is reported: `tests/test_glossary.py::test_pivot_label_required`
- An `approved` concept without an owner is reported: `tests/test_glossary.py::test_approved_needs_owner`
- A verbatim match needs a version and a license, and a concept may have only one: `tests/test_glossary.py::test_verbatim_match_needs_version_and_license_and_is_unique`
- A match whose `url` is not http or https is refused by the model: `tests/test_glossary.py::test_match_url_must_be_http`
- `used_in` is optional, `[]` differs from left out, and its values are kept in one order: `tests/test_glossary.py::test_used_in_is_optional_and_kept_in_one_order`
- An unknown or repeated `used_in` value is refused by the model: `tests/test_glossary.py::test_used_in_refuses_an_unknown_and_a_repeated_use`
- Every packaged term has been judged, so a new term needs a judgement before it is merged, although the model does
  not require one: `tests/test_glossary.py::test_every_packaged_term_is_judged_for_its_uses`
- A bad language tag or a blank preferred label is reported: `tests/test_glossary.py::test_a_bad_language_tag_or_a_blank_preferred_label_is_reported`
- `label` gives the label in the asked language and falls back to English; `concept` raises `KeyError` for an
  unknown id: `tests/test_glossary.py::test_lookup`
- `import businessglossary` and `load()` do not import reportlab: `tests/test_pdf_markup.py::test_core_import_does_not_load_reportlab`
- A scheme id used by two schemes is reported: `tests/test_glossary.py::test_a_scheme_id_used_twice_is_reported`

## Known gaps (as found on 2026-12-09)

- **Nothing in the packaged glossary uses the workflow fields.** Every term is `draft` with no owner, and no term has
  a `matches` entry, so the owner and verbatim rules and the match exports are exercised only by tests.
- **`load()` does not validate.** A consumer reading the packaged glossary relies on CI having run `validate`; the
  `glossary` tests do that for the shipped files.

## Out of scope

- Editing terms through anything but the YAML files.
- Translating definitions; a scheme's definitions are in its one `definition_language`.
- The exports and the command line ([exports](exports.md)).
