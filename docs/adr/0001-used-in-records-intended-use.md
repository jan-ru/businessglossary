---
status: Accepted
date: 2026-12-27
decision-makers: Jan-Ru Muller (sole maintainer)
---
# ADR-0001: A term records where it is meant to be used, not where it is used

- **Proposed:** 2026-12-27, for [#95](https://github.com/jan-ru/businessglossary/issues/95). Accepted by the
  maintainer by merging the pull request that builds it.
- **Related:** finance-tools ADR-141 (artifacts link to a concept by its id; its section 7 leaves this field to
  businessglossary), [the glossary's spec](../specs/glossary.md)

## Context

A term is more than its definition. It is meant to be used in up to three other places: as an element of an
architecture model, as a name in code, and as an entity or field of a report. The glossary did not say so, and a
reader could not see which terms are meant for which use.

## Decision

### 1. An optional field with three values

A concept has `used_in`, a list of `architecture`, `code` and `reporting`, exported in that order.

| Value | Meaning |
|---|---|
| left out (`null` in the JSON) | Not judged yet |
| `[]` | Judged: business meaning only |
| one or more values | Meant for those uses, besides its meaning |

"Definition" is not a value: every term has one.

### 2. Intended use, not actual use

Where a term is used today is recorded on the artifacts that use it, in their own repository. `used_in` holds no
code paths, class names or report names.

### 3. The rule for judging a term

Judge the concept itself, not where its definition happens to mention it. Ask each question separately:

| Value | Give it when |
|---|---|
| `architecture` | An architecture model would draw it: a system, component, store, external party or process, or a business object that moves between them |
| `code` | Code that implements the domain would name a type, module, function, field or setting after it |
| `reporting` | It is a statement, section, line, column or measure that a reader of a report or dashboard sees, or an entity or field of the data behind one |
| none: `[]` | It is background: a law, a principle, or a way of working that is explained but not modelled |

## Considered Options

- **A field of its own, with fixed values.** Chosen: a typing error is refused, and a reader of the export can rely on
  the values.
- **Under `properties`.** Not chosen: a typing error would pass, and `properties` holds attributes of the domain, such
  as states and events.
- **Derived from the links in finance-tools.** Not chosen: that is actual use, and it would make the two repositories
  depend on each other.

## Consequences

- **Good.** The glossary says what each term is for, and the site filters on it.
- **Good.** Intended use can later be compared with actual use, in the repository that holds the links.
- **Cost.** Every new term needs a judgement: a test fails without one.
- **Cost.** A value cannot be renamed or removed once it is in a release, because the release PDF loads the glossary
  of every earlier tag under today's model. Adding a value does not break an old tag, but the
  site's labels and every reader of the export must accept it.
- **Care.** The values are a judgement. Nothing checks that a term is in fact used where it is meant to be.
