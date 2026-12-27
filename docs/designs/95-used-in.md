# Design: what each term is for (`used_in`)

- **Issue:** [#95](https://github.com/jan-ru/businessglossary/issues/95)
- **Date:** 2026-12-27
- **Status:** for the owner's approval
- **Class:** architectural: the field is added to the JSON export, which other repositories read

## Goal

A term has a business meaning, its definition. It can also be meant for use in three other places: as an element of an
architecture model, as a name in code, and as an entity or field of a report (finance-tools ADR-141). The glossary
records which of these each term is meant for, and the site shows it and filters on it.

## Decisions

### 1. The field

```yaml
used_in: [architecture, reporting]
```

`Concept` gets `used_in: tuple[UsedIn, ...] | None = None`, with
`UsedIn = Literal["architecture", "code", "reporting"]`.

| Value | Meaning |
|---|---|
| left out (`null` in the JSON) | Not judged yet |
| `[]` | Judged: business meaning only |
| one or more values | Meant for those uses, besides its meaning |

- The model refuses an unknown value and a repeated one. It puts the values in the order architecture, code,
  reporting, so the exports do not depend on the order in the YAML.
- "Definition" is not a value: every term has one.
- The field is optional. The release PDF loads the glossary of every earlier tag under today's model, and those
  terms do not have the field.
- For the same reason a value cannot be renamed or removed once it is in a release: the PDF of every later release
  would fail. Adding a value is safe here, but a reader of the export must accept it.

### 2. Intended use, not actual use

`used_in` says what a term is meant for. Where it is used today is recorded on the artifacts that use it, in their own
repository, and this glossary holds no paths or names from there (finance-tools ADR-141, section 2).

### 3. The rule for judging a term

Judge the concept itself, not where its definition happens to mention it. Ask each question separately:

| Value | Give it when |
|---|---|
| `architecture` | An architecture model would draw it: a system, component, store, external party or process, or a business object that moves between them |
| `code` | Code that implements the domain would name a type, module, function, field or setting after it |
| `reporting` | It is a statement, section, line, column or measure that a reader of a report or dashboard sees, or an entity or field of the data behind one |
| none: `[]` | It is background: a law, a principle, or a way of working that is explained but not modelled |

Examples, including less obvious ones:

| Term | Proposed | Why |
|---|---|---|
| `titel-9-boek-2-bw` | `[]` | A law: cited, not modelled |
| `balans` | `code`, `reporting` | A statement with a type of its own; too fine-grained for an architecture model |
| `agio` | `reporting` | A line on the balance sheet; to code it is data |
| `grootboekrekening` | `code`, `reporting` | A type, and a field of the reporting data |
| `auditfile-financieel` | `architecture`, `code`, `reporting` | A file that systems exchange, a format that code reads, and a source of the reporting data |
| `display-order` | `code` | A field that a report's reader never sees as such |
| `control` | `architecture`, `code`, `reporting` | A business object, a type, and a row in a status overview |
| `kci-breach` | `code`, `reporting` | Computed by code and shown in a status overview |
| `evidence-store` | `architecture`, `code` | A store, and the module that writes it |
| `position` | `architecture`, `code`, `reporting` | A business object, a type, and a row in a portfolio report |
| `function-primary-style` | `[]` | A way of working |
| `connector` | `architecture`, `code` | A component and its interface |

All 147 terms are judged in the build. The build also checks the proposals against the 22 terms that finance-tools
links to today: each kind of use found there must be among the term's proposed values, or the difference is named in
the pull request. That comparison is made once, by hand. The owner corrects the values in the pull request.

### 4. The exports

- **JSON:** `used_in` is a list or `null`. `to_json` writes every field of the model, so it needs no change. A
  consumer that keeps a copy sees the new key when it takes the release.
- **JSON-LD:** `bg:usedIn`, one string per value, and nothing when there are none. SKOS has no property for this.
  "Not judged yet" and "business meaning only" therefore look the same here; the JSON tells them apart.
- **Markdown:** a fact `- **Used in:** architecture, reporting`, placed before Status, and nothing when there are no
  values.

### 5. The release PDF

No change. `used_in` is not added to `CONCEPT_FIELDS`, so a change to it does not count as a changed term. Otherwise
the release that fills it in would list nearly every term as changed.

### 6. The site

- **Term lists** (`TermList.svelte`): a badge per value, on the home page and the scheme pages.
- **Term page:** a "Used in" row. `[]` reads "Business meaning only"; a term not judged yet has no row.
- **Home page:** a second select, "Any use / Architecture / Code / Reporting", beside the scheme filter. It keeps the
  terms that have the chosen value, together with the search and the scheme. `?used_in=code` holds it, as `?scheme=`
  does for the scheme.
- **Search** (`search.ts`): the search function takes the chosen use as a third argument. The words of a query are
  not matched against `used_in`.

### 7. Documentation

- **README:** a short section, "What the glossary is for", naming the meaning and the three uses; and `used_in` in
  "Term shape".
- **ADR:** `docs/adr/0001-used-in-records-intended-use.md`, with an index in `docs/adr/README.md`. These are this
  repository's first. It records sections 1 to 3, because the values are hard to change after a release.
- **Specs:** `glossary.md`, `exports.md`, `ui.md`, and in `release-pdf.md` that a change to `used_in` is not reported.

## Alternatives

- **Under `properties`.** It needs no change to the model and is already shown everywhere. Not chosen: a typing error
  would pass, and `properties` holds attributes of the domain, such as states and events.
- **Derived from the links in finance-tools.** Not chosen: that is actual use, and it would make the two repositories
  depend on each other.
- **Only the terms linked today, or no values at first.** Not chosen by the owner (2026-12-27): the filter would show
  little.

## Tests

- **Model:** the three values load; an unknown and a repeated value are refused; the order is fixed; a term without the
  field loads as not judged.
- **Exports:** each export with values, with `[]` and without the field.
- **The packaged glossary:** every term has been judged. A new term therefore needs a judgement before it is merged,
  although the model does not require one.
- **PDF history:** a change to `used_in` alone is not a changed term.
- **Site:** the search keeps to one use, also together with a scheme and a query; the built term page shows the row,
  and "Business meaning only" for `[]`; the built home page has the badges and the filter's options.

The filter's address and the Back button stay without a browser test, as the scheme filter's do. The spec's known gaps
will say so.

## Not included

- Showing actual use on the site.
- Comparing intended with actual use: an issue for finance-tools.
- Publishing: the site changes when a release is cut and jan-ru/infra deploys it, not on the merge.
