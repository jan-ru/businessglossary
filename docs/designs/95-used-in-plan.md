# `used_in` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Record on every glossary term where it is meant to be used (architecture, code, reporting), export it, and show and filter it on the site.

**Architecture:** One optional, closed field on the pydantic `Concept`. The JSON export carries it by itself; JSON-LD and Markdown get a line each. The Svelte site reads the JSON export.

**Tech Stack:** Python 3.14+, pydantic, pytest, ruff, ty, uv; SvelteKit, TypeScript, vitest, pnpm.

**Spec:** `docs/designs/95-used-in.md`

## Global Constraints

- Values are exactly `architecture`, `code`, `reporting`, always in that order. Left out / `null` = not judged yet; `[]` = business meaning only.
- The model field is optional with default `None`: old release tags must keep loading.
- `used_in` is not added to `CONCEPT_FIELDS` in `businessglossary/pdf/history.py`.
- This repository is public and finance-tools is private: never write a finance-tools file path, class name or model name that is not already in this repository.
- No new dependencies. No version bump.
- Specs in `docs/specs/` are present tense; each bullet under `## Behaviour` ends in the tests that prove it, or `untested`. Prose wraps at 120 characters; a line holding a test reference or a table row may be longer.
- Python lines are at most 120 characters. Svelte and TypeScript files are indented with tabs.
- Commit messages end with `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`. Do not push.
- Python checks: `uv run ruff check`, `uv run ruff format --check`, `uv run ty check`, `uv run pytest`. Site check, in `ui/`: `pnpm check`. Run independent checks at the same time.
- Feature check: `python3 ../control-tower/scripts/features.py --root .`

---

### Task 1: The field, its exports and the PDF history

**Files:**
- Modify: `businessglossary/model.py`, `businessglossary/export.py`, `businessglossary/markdown.py`
- Test: `tests/test_glossary.py`, `tests/test_pdf_history.py`
- Docs: `docs/specs/glossary.md`, `docs/specs/exports.md`, `docs/specs/release-pdf.md`

**Interfaces:**
- Produces: `businessglossary.model.UsedIn`; `Concept.used_in: tuple[UsedIn, ...] | None = None`; JSON key `used_in` (list or null); JSON-LD `bg:usedIn`; Markdown fact `Used in`.

- [ ] **Step 1: Write the failing tests.** Append to `tests/test_glossary.py`:

```python
def test_used_in_is_optional_and_kept_in_one_order():
    assert concept("a").used_in is None  # not judged yet
    assert concept("a", used_in=()).used_in == ()  # judged: business meaning only
    assert concept("a", used_in=("reporting", "architecture")).used_in == ("architecture", "reporting")


@pytest.mark.parametrize("bad", [("definition",), ("code", "code")])
def test_used_in_refuses_an_unknown_and_a_repeated_use(bad: tuple[str, ...]):
    with pytest.raises(ValueError, match="used_in"):
        concept("a", used_in=bad)


def test_used_in_in_the_exports():
    schemes = scheme(concept("a", used_in=("reporting", "code")), concept("b", used_in=()), concept("c"))
    assert [c["used_in"] for c in to_json(schemes)["concepts"]] == [["code", "reporting"], [], None]
    a, b, c = (n for n in to_jsonld(schemes)["@graph"] if n["@type"] == "skos:Concept")
    assert a["bg:usedIn"] == ["code", "reporting"]
    assert "bg:usedIn" not in b and "bg:usedIn" not in c
    md = to_markdown(schemes, "s")
    assert "- **Used in:** code, reporting\n- **Status:** draft" in md
    assert md.count("Used in") == 1  # nothing for `[]` or a term not judged yet
```

In `tests/test_pdf_history.py`, rename `test_the_diff_ignores_matches_properties_group_sources_and_owner` to
`test_the_diff_ignores_matches_properties_group_sources_owner_and_used_in` and add `"used_in": ("code",),` to its
`update` dict after `"owner": "someone",`.

- [ ] **Step 2: Run them and see them fail.** `uv run pytest -q tests/test_glossary.py -k used_in` — expected: FAIL (`Extra inputs are not permitted`).

- [ ] **Step 3: Implement.** In `businessglossary/model.py`: import `get_args` from `typing` and `field_validator` from `pydantic`. After `MatchType` add:

```python
UsedIn = Literal["architecture", "code", "reporting"]  # where a term is meant to be used, in this order
```

In `Concept`, between `properties` and `status`:

```python
    used_in: tuple[UsedIn, ...] | None = None  # None: not judged yet; (): business meaning only
```

and before `label`:

```python
    @field_validator("used_in")
    @classmethod
    def _each_use_once_in_order(cls, value: tuple[UsedIn, ...] | None) -> tuple[UsedIn, ...] | None:
        if value is None:
            return None
        if len(set(value)) != len(value):
            raise ValueError("used_in names a use twice")
        return tuple(use for use in get_args(UsedIn) if use in value)
```

In `businessglossary/export.py`, `_concept_node`, before the `for m in c.matches:` loop:

```python
    if c.used_in:
        node["bg:usedIn"] = list(c.used_in)
```

In `businessglossary/markdown.py`, before the line that appends the `Status` fact:

```python
        if c.used_in:
            facts.append(("Used in", ", ".join(c.used_in)))
```

- [ ] **Step 4: Update the specs.**
  - `docs/specs/glossary.md`: in "The model", name `used_in` in the `Concept` bullet (after `properties`) and say what left out, `[]` and values mean, that an unknown or repeated value is refused, and that the order is fixed. Under Behaviour add statements citing `tests/test_glossary.py::test_used_in_is_optional_and_kept_in_one_order` and `tests/test_glossary.py::test_used_in_refuses_an_unknown_and_a_repeated_use`.
  - `docs/specs/exports.md`: JSON (`used_in` is a list or `null`), JSON-LD (`bg:usedIn`, left out when there are no values, so "not judged" and "business meaning only" look the same there), Markdown (Used in, between Sources and Status). Add a Behaviour statement citing `tests/test_glossary.py::test_used_in_in_the_exports`.
  - `docs/specs/release-pdf.md`: the statement citing the renamed test now also names `used_in`, and cites the new test name.

- [ ] **Step 5: Run every Python check and the feature check.** Expected: all pass.

- [ ] **Step 6: Commit** `feat: used_in, where a term is meant to be used (#95)`

---

### Task 2: Judge all 147 terms

**Files:**
- Modify: `businessglossary/glossary/*.yaml`
- Test: `tests/test_glossary.py`
- Docs: `docs/specs/glossary.md`

**Interfaces:**
- Consumes: `Concept.used_in` from Task 1.
- Produces: every packaged concept has a `used_in` that is not `None`.

- [ ] **Step 1: Write the failing test.** Append to `tests/test_glossary.py`:

```python
def test_every_packaged_term_is_judged_for_its_uses():
    assert [c.id for s in bg.load() for c in s.concepts if c.used_in is None] == []
```

- [ ] **Step 2: Run it and see it fail**, listing 147 ids: `uv run pytest -q tests/test_glossary.py -k judged`

- [ ] **Step 3: Add the values.** Each concept gets one line, `  used_in: [<values>]` (two spaces of indent, flow style, `[]` when none), as the **last** line of its entry, so directly before the next `- id:` or at the end of the file. Do it with a throwaway script outside the repository that inserts text lines; do not load and re-dump the YAML, which would reformat it. The script must fail on an id below that it does not find and on a concept without a value. The values:

<!-- values:begin -->
```text
architecture, code, reporting: jaarrekening rgs toelichting proef-en-saldibalans auditfile-financieel control budget policy procedure risk control-run process-state investment-opportunity position custodian metrics-json
architecture, code: nt mapping-account-rgs engagement audit-trail aanslag approval projection objective policy-register evidence-store process-model client reader-ir-writer ir connector repo-config
architecture, reporting: controledossier overview-pdf
code, reporting: boekjaar verslagperiode categorie level0-level1 balans resultatenrekening kasstroomoverzicht grootboekrekening beginsaldo-eindsaldo mutatie aansluitingsblad correctieboeking vergelijkende-cijfers risk-appetite key-indicators-kri-kci-kpi run-state due-by-date status-snapshot kci-breach breach-resolution gross-net-rating unsupported-net-rating tax-control-checks review-date
architecture: sbr governance product-system shared-substrate ghcr-image production-environment
code: balance-side display-order crosswalk-categorie-concept override-account-concept decision provenance tegenboeking herclassificatie prior-engagement partner termijn werkdag correction linked-date risk-scale pseudonymous-client-id reference-repository-document logging-chain repo-check generated-block config-drift feature-registry
reporting: bv jaarverslag categorisch-model grondslagen-voor-waardering-en-resultaatbepaling mutatieoverzicht eigen-vermogen geplaatst-kapitaal agio wettelijke-reserves statutaire-reserves overige-reserves onverdeeld-resultaat-van-het-boekjaar verkrijgingsprijs boekwaarde afschrijving bijzondere-waardevermindering nominale-waarde voorziening deelneming loonheffing omzetbelasting vennootschapsbelasting quality-snapshot coverage-at-the-tag coverage-asset
none: titel-9-boek-2-bw mission vision adr workspace-member standalone-package pnpm-workspace constellation-of-apps c4-model src-layout top-level-name-clash function-primary-style observe-only gates affected-subset ratchet rank-a preflight guard-self-tests refactor-gate builder-skeptic proven-by-mutation ruleset-floor calver-tag release-train finance-train education-train train-boundary release-pr data-only release-image-tag deploy-compose cutover rollback delegation made-up-data
```
<!-- values:end -->

- [ ] **Step 4: Check the diff.** `git diff --numstat businessglossary/glossary` shows 60, 33, 3 and 51 added lines (accounting-planning, governance, investment, repository) and 0 removed.

- [ ] **Step 5: Update `docs/specs/glossary.md`.** Under "The packaged glossary": every term has a `used_in`, judged by the rule in ADR-0001 (`../adr/0001-used-in-records-intended-use.md`, written in Task 4); correct the accounting-planning count from 59 to 60. Add the Behaviour statement: every packaged term has been judged, so a new term needs a judgement before it is merged, although the model does not require one: `tests/test_glossary.py::test_every_packaged_term_is_judged_for_its_uses`.

- [ ] **Step 6: Run every Python check and the feature check**, and `uv run python -m businessglossary validate` (expected `ok: 147 concepts in 4 schemes`).

- [ ] **Step 7: Commit** `glossary: where each term is meant to be used (#95)`

---

### Task 3: The site

**Files:**
- Modify: `ui/src/lib/glossary.ts`, `ui/src/lib/search.ts`, `ui/src/lib/TermList.svelte`, `ui/src/routes/+page.svelte`, `ui/src/routes/term/[id]/+page.svelte`, `ui/src/app.css`
- Test: `ui/src/lib/search.test.ts`, `ui/src/lib/site.test.ts`
- Docs: `docs/specs/ui.md`, `ui/README.md`

**Interfaces:**
- Consumes: JSON key `used_in: ("architecture" | "code" | "reporting")[] | null`.
- Produces: `UsedIn`, `uses` and `useLabels(c)` in `glossary.ts`; `searcher(concepts)(query, scheme, use = '')`.

- [ ] **Step 1: Write the failing tests.** In `search.test.ts`, add `used_in: null,` to `made`'s defaults (after `properties: {},`) and this test in the `describe`:

```ts
	it('keeps to one use when one is chosen, together with a query and a scheme', () => {
		const byUse = searcher([
			made('ledger', 'accounting', { used_in: ['code', 'reporting'] }),
			made('ledger-policy', 'governance', { used_in: ['code'] }),
			made('ledger-law', 'accounting', { used_in: [] }),
			made('ledger-draft', 'accounting')
		]);
		const found = (query: string, scheme: string, use: string) => byUse(query, scheme, use).map((c) => c.id);
		expect(found('', '', '')).toHaveLength(4);
		expect(found('', '', 'code')).toEqual(['ledger', 'ledger-policy']);
		expect(found('ledger', 'accounting', 'code')).toEqual(['ledger']);
		expect(found('policy', '', 'reporting')).toEqual([]);
	});
```

In `site.test.ts`, import `uses` and `useLabels` too, and add in the `describe`:

```ts
	it("says on a term's page where the term is meant to be used", () => {
		expect(concepts.some((c) => c.used_in?.length === 0)).toBe(true);
		const wrong = concepts.filter((c) => {
			const html = readFileSync(file(`term/${c.id}`), 'utf8');
			const row = /<dt>Used in<\/dt>\s*<dd>([^<]*)<\/dd>/.exec(html)?.[1];
			return row !== (c.used_in === null ? undefined : useLabels(c).join(', ') || 'Business meaning only');
		});
		expect(wrong.map((c) => c.id)).toEqual([]);
	});

	it('shows the uses of each term, and a filter on them, on the home page', () => {
		const html = readFileSync(file('index'), 'utf8');
		const wrong = concepts.filter((c) => {
			const start = html.search(new RegExp(`href="[^"]*/term/${c.id}"`));
			const item = html.slice(start, html.indexOf('</li>', start));
			const shown = [...item.matchAll(/<span class="use">([^<]*)<\/span>/g)].map((m) => m[1]);
			return start < 0 || shown.join() !== useLabels(c).join();
		});
		expect(wrong.map((c) => c.id)).toEqual([]);
		for (const [use, name] of Object.entries(uses)) expect(html).toContain(`<option value="${use}">${name}</option>`);
	});
```

- [ ] **Step 2: Run them and see them fail.** In `ui/`: `pnpm glossary && pnpm exec vitest run` — expected: FAIL (the new tests).

- [ ] **Step 3: Implement.** `glossary.ts`, after `MatchType`:

```ts
export type UsedIn = 'architecture' | 'code' | 'reporting';
```

In `Concept`, after `properties`:

```ts
	/** Where the term is meant to be used; `null` is not judged yet, `[]` is business meaning only. */
	used_in: UsedIn[] | null;
```

After `propertyName`:

```ts
/** The uses as shown, in the order of the export. */
export const uses: Record<UsedIn, string> = { architecture: 'Architecture', code: 'Code', reporting: 'Reporting' };
export const useLabels = (c: Concept) => (c.used_in ?? []).map((use) => uses[use]);
```

`search.ts`: change the returned function's signature and filter, and the doc comment to mention the use:

```ts
	return (query: string, scheme: string, use = ''): Concept[] => {
		const words = query.toLowerCase().split(/\s+/).filter(Boolean);
		const found = index.filter(
			({ concept, all }) =>
				(!scheme || concept.scheme === scheme) &&
				(!use || (concept.used_in ?? []).some((u) => u === use)) &&
				words.every((word) => all.includes(word))
		);
```

`TermList.svelte`: import `useLabels`, and after `<Status status={c.status} />`:

```svelte
			{#each useLabels(c) as use (use)}
				<span class="use">{use}</span>
			{/each}
```

`+page.svelte` (home): import `uses`; add `let useFilter = $state('');`; in `afterNavigate` add `useFilter = params.get('used_in') ?? '';`; results become `search(query, schemeFilter, useFilter)`; `sync` loops over `[['q', query], ['scheme', schemeFilter], ['used_in', useFilter]]`; after the scheme select:

```svelte
	<select aria-label="Used in" bind:value={useFilter} onchange={sync}>
		<option value="">Any use</option>
		{#each Object.entries(uses) as [use, name] (use)}
			<option value={use}>{name}</option>
		{/each}
	</select>
```

`term/[id]/+page.svelte`: import `useLabels`; after the properties loop, before `{#if c.owner}`:

```svelte
	{#if c.used_in}
		<dt>Used in</dt>
		<dd>{useLabels(c).join(', ') || 'Business meaning only'}</dd>
	{/if}
```

`app.css`: let the search row wrap now that it holds three controls, and style the badge:

```css
.search { display: flex; flex-wrap: wrap; gap: 0.5rem; }
.search input { flex: 1; min-width: 12rem; }
```

(these replace the two existing `.search` lines) and after the `.terms .tag` line:

```css
.use { font-size: 0.75rem; padding: 0 0.35rem; border: 1px solid var(--line); border-radius: 4px; color: var(--muted); }
```

- [ ] **Step 4: Update the docs.** `docs/specs/ui.md`: the three rows of "The pages" (badges, the filter, `?used_in=`, the "Used in" row and "Business meaning only"); Behaviour statements citing `ui/src/lib/search.test.ts::search::keeps to one use when one is chosen, together with a query and a scheme`, `ui/src/lib/site.test.ts::the built site::says on a term's page where the term is meant to be used` and `ui/src/lib/site.test.ts::the built site::shows the uses of each term, and a filter on them, on the home page`; the known gap about browser tests also names the use filter and `?used_in=`; and that badges on the scheme pages are untested. `ui/README.md`: the `/` row names the filter by use and `?used_in=`, the `/term/<id>` row names the uses.

- [ ] **Step 5: Run `pnpm check` in `ui/` and the feature check.** Expected: all pass, no svelte-check warnings.

- [ ] **Step 6: Commit** `ui: show and filter on where a term is meant to be used (#95)`

---

### Task 4: The ADR and the README

**Files:**
- Create: `docs/adr/README.md`, `docs/adr/0001-used-in-records-intended-use.md`
- Modify: `README.md`, `docs/specs/glossary.md`, `docs/specs/ui.md`

**Interfaces:**
- Consumes: the field and rule as built in Tasks 1 to 3.

- [ ] **Step 1: Write `docs/adr/README.md`:**

```markdown
# Design decisions

One decision per ADR, in the format of jan-ru/control-tower's records. A changed decision is a new ADR that
supersedes the old one, which stays, with its status set to `Superseded by ADR-N`.

| ADR | Title | Status | File |
|---|---|---|---|
| ADR-0001 | A term records where it is meant to be used, not where it is used | Proposed | [0001-used-in-records-intended-use.md](0001-used-in-records-intended-use.md) |
```

- [ ] **Step 2: Write `docs/adr/0001-used-in-records-intended-use.md`:**

```markdown
---
status: Proposed
date: 2026-12-27
decision-makers: Jan-Ru Muller (sole maintainer)
---
# ADR-0001: A term records where it is meant to be used, not where it is used

- **Related:** finance-tools ADR-141 (artifacts link to a concept by its id; its section 7 leaves this field to
  businessglossary), [the glossary's spec](../specs/glossary.md)

## Context and Problem Statement

A term is more than its definition. It is meant to be used in up to three other places: as an element of an
architecture model, as a name in code, and as an entity or field of a report. The glossary did not say so, and a
reader could not see which terms are meant for which use.

## Decision Outcome

### 1. An optional field with three values

A concept has `used_in`, a list of `architecture`, `code` and `reporting`, exported in that order.

| Value | Meaning |
|---|---|
| left out (`null` in the JSON) | Not judged yet |
| `[]` | Judged: business meaning only |
| one or more values | Meant for those uses, besides its meaning |

"Definition" is not a value: every term has one.

### 2. Intended use, not actual use

Where a term is used today is recorded on the artifacts that use it, in their own repository. The glossary holds no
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
  of every earlier tag under today's model. Adding a value is safe here, but a reader of the export must accept it.
- **Care.** The values are a judgement. Nothing checks that a term is in fact used where it is meant to be.
```

- [ ] **Step 3: Edit `README.md`.** After the line "Search and browse it at …" and before `## Layout`, add:

```markdown
## What the glossary is for

Every term has a business meaning: its definition. Many are also meant to be used elsewhere, and `used_in` says where:

| Use | The term is |
|---|---|
| `architecture` | An element of an architecture model: a system, a store, a process or a business object |
| `code` | The name of a type, module, function, field or setting |
| `reporting` | A statement, line, column or measure in a report, or a field of the data behind it |

An empty list means that the term is explained but not used as a name elsewhere, such as a law. The field records
intended use, not where a term is used today ([ADR-0001](docs/adr/0001-used-in-records-intended-use.md)).
```

In the Layout table, before the `docs/specs/` row, add ``| `docs/adr/` | The design decisions |``. In "Term shape", after the `properties` line, add:

```yaml
  used_in: [architecture, code, reporting]   # where it is meant to be used; [] = business meaning only (ADR-0001)
```

- [ ] **Step 4: Point the specs at the ADR.** In `docs/specs/glossary.md` and `docs/specs/ui.md`, the "Decision records" line names [ADR-0001](../adr/0001-used-in-records-intended-use.md); keep what `glossary.md`'s line says about the finance-tools ADRs.

- [ ] **Step 5: Check** that every relative link in the changed files resolves, and run the feature check.

- [ ] **Step 6: Commit** `docs: what the glossary is for, and ADR-0001 on used_in (#95)`
