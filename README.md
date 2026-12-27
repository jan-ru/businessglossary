# businessglossary

A business glossary modelled as SKOS concepts, kept as YAML in git, validated in CI and
exported as JSON (for apps), JSON-LD (for semantic tooling) and Markdown (for docs).

Search and browse it at <https://glossary.jrmuller.nl>.

## What the glossary is for

Every term has a business meaning: its definition. Many are also meant to be used elsewhere, and `used_in` says where:

| Use | The term is |
|---|---|
| `architecture` | An element of an architecture model: a system, a component, a store, an external party, a process or a business object |
| `code` | The name of a type, module, function, field or setting |
| `reporting` | A statement, section, line, column or measure in a report or dashboard, or an entity or field of the data behind it |

An empty list means that the term is explained but not meant to be used elsewhere, such as a law. A term without the
field has not been judged yet (`null` in the JSON). The field records intended use, not where a term is used today
([ADR-0001](docs/adr/0001-used-in-records-intended-use.md)).

## Layout

| Path | What |
|---|---|
| `businessglossary/glossary/*.yaml` | The terms: one file per scheme (source of truth), shipped inside the package |
| `businessglossary/lookup.py` | `load()`, `concept(id)`, `label(id, lang)` over the packaged glossary |
| `businessglossary/model.py` | Frozen pydantic model: `Scheme`, `Concept` |
| `businessglossary/validate.py` | Unique scheme and concept ids, links resolve, no `broader` cycles, `en` label required, a label two concepts share only when each lists the other in `related`, a verbatim match names its version and license (one per term) |
| `businessglossary/export.py` | `to_json` (adds `narrower`, symmetric `related`) and `to_jsonld` (SKOS) |
| `businessglossary/markdown.py` | `to_markdown`: one scheme as a Markdown page, deterministic, with an anchor per term |
| `businessglossary/__main__.py` | The command line: `validate`, `export` and `pdf` |
| `businessglossary/pdf/` | The release PDF (needs the `pdf` extra): glossary history from the tags, pages, styles, layout |
| `ui/` | The site: search and browse the glossary, prerendered to static files (see `ui/README.md`) |
| `scripts/import_finance_tools.py` | One-off migration from the finance-tools Markdown glossaries |
| `scripts/release_metrics.py` | Writes a release's `metrics.json` (see [Release assets](#release-assets)) |
| `features.toml` | The feature registry: every tracked file belongs to a feature (checked in CI) |
| `docs/adr/` | The design decisions |
| `docs/specs/` | One as-built spec per feature, each statement citing its tests |
| `CONTRIBUTING.md` | How to contribute |

## Use

```bash
uv sync                                   # Python 3.14+, installs deps into .venv
uv run python -m businessglossary validate
uv run python -m businessglossary export --format json --out dist/glossary.json
uv run python -m businessglossary export --format jsonld --out dist/glossary.jsonld
uv run python -m businessglossary export --format markdown --scheme governance --out dist/governance.md
uv run python -m businessglossary export --format markdown --scheme governance --no-title   # to embed in a page
uv run pytest
uv run ruff check && uv run ruff format --check
uv run ty check
uv run deptry .                           # every dependency declared and used
```

Python 3.14 is the floor (`requires-python`); `.python-version` pins 3.15, so a plain `uv sync`
uses 3.15 locally.

## CI

`.github/workflows/main.yml` runs on every pull request and on `main`:

- `test`: `uv sync --locked`, ruff (check and format), ty, deptry (no unused or undeclared dependencies) and
  pytest, on Python 3.14 and 3.15.
- `ui`: in `ui/`, `pnpm check` (export, type check, build and tests) on Node 26.
- `features`: [jan-ru/control-tower](https://github.com/jan-ru/control-tower)'s `features.py`
  checks that `features.toml` owns every tracked file and that every spec statement cites a test
  that exists. See [CONTRIBUTING.md](CONTRIBUTING.md) to run it locally.
- `secrets`: on a pull request, gitleaks over its own commits, with `.gitleaks.toml`.

## Use from another project

The YAML ships inside the package, so a project that depends on `businessglossary` reads
terms from it instead of keeping a copy. Pin a release tag:

```bash
uv add "businessglossary @ git+https://github.com/jan-ru/businessglossary@v0.1.13"
```

```python
import businessglossary as bg

bg.concept("eigen-vermogen").definition
bg.label("eigen-vermogen", "nl")  # "Eigen vermogen"; falls back to English
```

## Release assets

Every GitHub release carries three files, which the `Release assets` workflow
(`.github/workflows/release-assets.yml`) builds and attaches when a release is published. Run it
by hand, with the `tag` input, for an existing release.

- `businessglossary-<tag>.pdf`: an overview of the glossary at that tag, what changed since the
  previous tag, the release history, and every term.
- `metrics.json`: the code at the tag, measured. It holds line coverage, the test counts, lint
  and type errors, and whether each of CI's checks passed. It also holds the OpenSSF
  Scorecard result and the number of secrets gitleaks finds in the files at the tag. It is
  written in [jan-ru/control-tower](https://github.com/jan-ru/control-tower)'s metrics format
  v1, and control-tower collects it into its cross-repository report.
  `scripts/release_metrics.py` writes it.
- `sbom.cdx.json`: a CycloneDX 1.5 SBOM of the runtime dependencies at the tag, the `pdf`
  extra's included. It is read from `uv.lock` by `uv export`. control-tower checks it against
  OSV on every collection, so an advisory published after a release still shows against it.

Scorecard and gitleaks run from shared actions in [jan-ru/.github](https://github.com/jan-ru/.github) (its ADR-0002).
Every pull request is also checked for secrets in its own commits, with `.gitleaks.toml`.

To build the PDF locally, from a checkout with its tags:

    uv sync --extra pdf
    uv run python -m businessglossary pdf --release v0.1.2

## Term shape

```yaml
- id: eigen-vermogen          # lowercase slug, unique across all schemes
  pref_label: {nl: Eigen vermogen, en: Shareholders' equity}   # `en` is required
  definition: ...
  alt_labels: {nl: [...]}
  broader: [...]              # skos:broader (is-a / part-of)
  related: [...]              # skos:related (symmetric in the export)
  group: ...                  # heading it was listed under
  sources: [https://...]
  matches:                    # mappings to external vocabularies, e.g. FINOS CDM
  - type: exact               # exact | close | broad | narrow | related -> skos:<type>Match
    source: FINOS CDM
    id: cdm.event.common.TradeState
    url: https://...
    version: 6.0.0            # the release mapped against
    license: Apache-2.0       # SPDX id; with version, required when verbatim
    verbatim: true            # the definition is copied word-for-word; exports credit it
  properties: {states: [...], events: [...]}   # domain attributes SKOS has no slot for
  used_in: [reporting]        # any of architecture, code, reporting; [] = business meaning only (ADR-0001)
  status: draft               # draft | approved | deprecated (approved needs an owner; deprecated retires a released id, never delete it)
  owner: ...
```

## Seeded content

`businessglossary/glossary/` was seeded from three finance-tools glossaries. Each became one
scheme, named after the finance-tools bounded context it serves:

| Scheme | Context | Seeded from (finance-tools) |
|---|---|---|
| `accounting-planning` | Accounting & Planning | `caseware/docs/glossary.md` (Dutch GAAP and RGS) |
| `governance` | Governance | `a-bos/docs/events/glossary.md` (the a-bos event model) |
| `investment` | Investment | `a-bos/docs/events/glossary.md`: Investment Opportunity, Position and Custodian, moved out of `governance` on 2026-12-06 |
| `repository` | none: the repository's own engineering vocabulary | `docs/glossary.md` |

Every imported term is `draft`; links (`broader`/`related`) were added only where the source
text states them.

Last synced with finance-tools `main` at `6bdd75a` (2026-12-06). Since then finance-tools renders
its glossary pages from a pinned release of this package (its ADR-128), so terms are changed
here only, and a change reaches finance-tools as a release and a version bump there.
