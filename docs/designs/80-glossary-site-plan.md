# Glossary site Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring the SvelteKit site in `ui/` (#30) up to the repository's rules, so that it can be merged.

**Architecture:** The Python package exports JSON; SvelteKit prerenders every page from it into static files. Search is a pure function; colours are generated from the design tokens and committed.

**Tech Stack:** SvelteKit 3, Svelte 5, `@sveltejs/adapter-static` 4, Vitest 5, pnpm 12, Node 24, Python 3.14 with uv.

**Spec:** `docs/designs/80-glossary-site.md`

## Global Constraints

- Node 24 (`engines.node` is `24.x`, `ui/.nvmrc` is `24`); locally `export PATH=/opt/homebrew/opt/node@24/bin:$PATH`. Never loosen a pin.
- pnpm only, pinned in `packageManager`; no npm lockfile.
- Tabs and single quotes in `ui/`, as its files have now. Test titles are literal strings (the feature check reads them).
- No counts of terms in tests or docs: the glossary grows.
- Nothing is deployed, and no text says that the site is hosted.
- Commit messages end with `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`. Do not push.

---

### Task 1: pnpm, Node 24, static output and CI

**Files:**
- Modify: `ui/package.json`, `ui/vite.config.ts`, `ui/.gitignore`, `.github/workflows/main.yml` (the `ui` job), `.github/dependabot.yml`, `tests/test_workflows.py`
- Create: `ui/pnpm-lock.yaml`, `ui/pnpm-workspace.yaml` (only if pnpm asks for build approvals), `ui/.nvmrc`, `ui/src/lib/site.test.ts`
- Delete: `ui/package-lock.json`, `ui/wrangler.jsonc`, `ui/.npmrc` (pnpm reads `engines` itself)

**Interfaces:**
- Produces: `pnpm check` (export, svelte-check, build, then Vitest, so a test may read `ui/build/`); `pnpm test` (Vitest only).

- [ ] **Step 1: Write the failing workflow test** in `tests/test_workflows.py`, after the `test` job's test:

```python
def test_ci_checks_the_site_on_node_24_with_the_locked_dependencies():
    ui = workflow("main.yml")["jobs"]["ui"]
    assert ui["defaults"]["run"]["working-directory"] == "ui"
    node = next(s for s in ui["steps"] if s.get("uses", "").startswith("actions/setup-node@"))
    assert node["with"] == {"node-version-file": "ui/.nvmrc"}
    assert (ROOT / "ui" / ".nvmrc").read_text(encoding="utf-8").strip() == "24"
    assert runs(ui) == ["corepack enable", "pnpm install --frozen-lockfile", "pnpm check"]
```

- [ ] **Step 2:** `uv run pytest tests/test_workflows.py -q`. Expected: the new test FAILS.
- [ ] **Step 3: Move to pnpm.** In `ui/`: `corepack pnpm@12.30.1 import` (keeps the resolved versions), delete `package-lock.json`, `wrangler.jsonc` and `.npmrc`, write `24` to `.nvmrc`, and set in `package.json`: `"packageManager": "pnpm@12.30.1"`, `"engines": { "node": "24.x" }` and

```json
"scripts": {
	"glossary": "uv run --project .. python -m businessglossary export --format json --out src/lib/glossary.json",
	"dev": "pnpm glossary && vite dev",
	"build": "pnpm glossary && vite build",
	"preview": "vite preview",
	"test": "vitest run",
	"check": "pnpm glossary && svelte-kit sync && svelte-check --tsconfig ./tsconfig.json && vite build && vitest run"
}
```

  Remove `@sveltejs/adapter-cloudflare` and `wrangler`; add dev dependencies `@sveltejs/adapter-static@^4.0.2`, `vitest@^5.1.2`, `@types/node@^24`. If pnpm refuses a dependency's build script, allow only what the build needs, in `pnpm-workspace.yaml` under `allowBuilds`, with the reason as a comment.
- [ ] **Step 4: Static adapter.** In `vite.config.ts` import `@sveltejs/adapter-static` and use `adapter: adapter({ fallback: '404.html' })`; keep `prerender: { handleHttpError: 'fail' }`. In `ui/.gitignore`, `npm run glossary` becomes `pnpm glossary`.
- [ ] **Step 5: Test the built site**, `ui/src/lib/site.test.ts`:

```ts
import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { concepts, schemes } from './glossary.js';

/** The built page at a path; `pnpm check` builds before it tests. */
const file = (path: string) => new URL(`../../build/${path}.html`, import.meta.url);

describe('the built site', () => {
	it('has a page for every term and every scheme', () => {
		const paths = [...concepts.map((c) => `term/${c.id}`), ...schemes.map((s) => `scheme/${s.id}`)];
		expect(paths.length).toBeGreaterThan(0);
		expect(paths.filter((path) => !existsSync(file(path)))).toEqual([]);
	});

	it('links a term to its broader, narrower and related terms', () => {
		const linked = concepts.filter((c) => [...c.broader, ...c.narrower, ...c.related].length > 0);
		expect(linked.length).toBeGreaterThan(0);
		const missing = linked.flatMap((c) => {
			const html = readFileSync(file(`term/${c.id}`), 'utf8');
			return [...c.broader, ...c.narrower, ...c.related]
				.filter((id) => !new RegExp(`href="[^"]*/${id}"`).test(html))
				.map((id) => `${c.id} -> ${id}`);
		});
		expect(missing).toEqual([]);
	});

	it('has a page for an address that does not exist', () => {
		expect(existsSync(file('404'))).toBe(true);
	});
});
```

  A relative link to a sibling term may be written `./<id>` or `../term/<id>`; both end in `/<id>`.
- [ ] **Step 6: CI.** The `ui` job's steps become: checkout (`persist-credentials: false`), `astral-sh/setup-uv@v10.4.2` with Python 3.14, `actions/setup-node@v7` with `node-version-file: ui/.nvmrc`, then `corepack enable`, `pnpm install --frozen-lockfile`, `pnpm check`. Add `timeout-minutes: 10`. In `dependabot.yml` add the `npm` ecosystem for `/ui`, weekly on Monday, ignoring major updates of `@types/node` (it follows the Node line, AGENTS.md rule 4).
- [ ] **Step 7:** `pnpm check` in `ui/` and `uv run pytest tests/test_workflows.py -q`. Expected: PASS.
- [ ] **Step 8: Commit**, "ui: pnpm, Node 24 and static output, checked in CI (#80)".

### Task 2: Search as a tested function

**Files:**
- Create: `ui/src/lib/search.ts`, `ui/src/lib/search.test.ts`
- Modify: `ui/src/lib/glossary.ts` (remove `searchText`), `ui/src/routes/+page.svelte`

**Interfaces:**
- Consumes: `Concept` from `glossary.ts`.
- Produces: `searcher(concepts: readonly Concept[]): (query: string, scheme: string) => Concept[]`.

- [ ] **Step 1: Write the failing test**, `search.test.ts`:

```ts
import { describe, expect, it } from 'vitest';
import type { Concept } from './glossary.js';
import { searcher } from './search.js';

const made = (id: string, scheme: string, over: Partial<Concept> = {}): Concept => ({
	id, scheme, iri: `https://example.org/${id}`, pref_label: { en: id }, definition: 'A made-up term.',
	alt_labels: {}, broader: [], narrower: [], related: [], group: null, sources: [], matches: [],
	properties: {}, status: 'draft', owner: null, ...over
});

const search = searcher([
	made('ledger', 'accounting', { pref_label: { en: 'Ledger', nl: 'Grootboek' } }),
	made('journal', 'accounting', { alt_labels: { en: ['Daybook'] } }),
	made('policy', 'governance', { definition: 'What must hold, kept in a ledger of rules.' })
]);
const ids = (query: string, scheme = '') => search(query, scheme).map((c) => c.id);

describe('search', () => {
	it('gives every term, in glossary order, for an empty query', () => {
		expect(ids('  ')).toEqual(['ledger', 'journal', 'policy']);
	});
	it('matches labels in every language, other labels and definitions, whatever the case', () => {
		expect(ids('GROOTBOEK')).toEqual(['ledger']);
		expect(ids('daybook')).toEqual(['journal']);
		expect(ids('must hold')).toEqual(['policy']);
	});
	it('puts terms whose label matches before terms whose definition does', () => {
		expect(ids('ledger')).toEqual(['ledger', 'policy']);
		expect(searcher([made('policy', 'g', { definition: 'A ledger.' }), made('ledger', 'a')])('ledger', '')
			.map((c) => c.id)).toEqual(['ledger', 'policy']);
	});
	it('needs every word of the query', () => {
		expect(ids('ledger rules')).toEqual(['policy']);
		expect(ids('ledger daybook')).toEqual([]);
	});
	it('keeps to one scheme when one is chosen', () => {
		expect(ids('ledger', 'governance')).toEqual(['policy']);
	});
});
```

- [ ] **Step 2:** `pnpm test src/lib/search.test.ts`. Expected: FAIL, `./search.js` does not exist.
- [ ] **Step 3: Implement** `search.ts`:

```ts
import type { Concept } from './glossary.js';

/** A search over the terms: every word must occur; terms whose labels hold every word come first. */
export const searcher = (concepts: readonly Concept[]) => {
	const index = concepts.map((concept) => {
		const labels = [concept.id, ...Object.values(concept.pref_label), ...Object.values(concept.alt_labels).flat()]
			.join(' ')
			.toLowerCase();
		return { concept, labels, all: `${labels} ${concept.definition.toLowerCase()}` };
	});
	return (query: string, scheme: string): Concept[] => {
		const words = query.toLowerCase().split(/\s+/).filter(Boolean);
		const found = index.filter(
			({ concept, all }) => (!scheme || concept.scheme === scheme) && words.every((word) => all.includes(word))
		);
		const [first, rest] = [true, false].map((wanted) =>
			found.filter(({ labels }) => words.every((word) => labels.includes(word)) === wanted)
		);
		return [...first, ...rest].map(({ concept }) => concept);
	};
};
```

- [ ] **Step 4: Use it** in `+page.svelte`: `const search = searcher(concepts);` and `const results = $derived(search(query, schemeFilter));`, replacing `index` and the old `results`; remove `searchText` from `glossary.ts`.
- [ ] **Step 5:** `pnpm check`. Expected: PASS.
- [ ] **Step 6: Commit**, "ui: search as a tested function, label matches first (#80)".

### Task 3: Colours from the design tokens

**Files:**
- Create: `ui/scripts/tokens.ts`, `ui/src/lib/tokens.css` (generated, committed), `ui/src/lib/tokens.test.ts`, `ui/NOTICE`
- Modify: `ui/package.json`, `ui/pnpm-lock.yaml`, `ui/src/app.css`, `ui/tsconfig.json` (`include` gains `scripts`), `ui/src/routes/+layout.svelte`

**Interfaces:**
- Produces: `tokensCss(): string` from `ui/scripts/tokens.ts`; the script `pnpm tokens`, which writes it to `src/lib/tokens.css`.

- [ ] **Step 1:** `pnpm add -D github:jan-ru/design-tokens#v0.1.1`.
- [ ] **Step 2: Write the failing test**, `tokens.test.ts`:

```ts
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { tokensCss } from '../../scripts/tokens.js';

const read = (path: string) => readFileSync(new URL(path, import.meta.url), 'utf8');

describe('the colours', () => {
	it('are the pinned design tokens, Morning Horizon in light and Evening Horizon in dark', () => {
		expect(read('./tokens.css')).toBe(tokensCss());
		expect(tokensCss()).toContain('--accent: light-dark(#0064D9, #008FFF);');
	});
	it('are not written by hand in the stylesheet', () => {
		expect(read('../app.css')).not.toMatch(/#[0-9a-f]{3,8}\b/i);
	});
});
```

- [ ] **Step 3:** `pnpm test src/lib/tokens.test.ts`. Expected: FAIL.
- [ ] **Step 4: Implement** `scripts/tokens.ts`:

```ts
// Writes src/lib/tokens.css from jan-ru/design-tokens: `pnpm tokens`, after moving the package's tag.
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

/** The site's names, and the Horizon token that gives each its colour. */
const NAMES = {
	'--fg': 'sapTextColor',
	'--bg': 'sapBackgroundColor',
	'--muted': 'sapContent_LabelColor',
	'--line': 'sapGroup_ContentBorderColor',
	'--field-line': 'sapField_BorderColor',
	'--accent': 'sapLinkColor',
	'--focus': 'sapContent_FocusColor',
	'--chip': 'sapNeutralBackground',
	'--positive': 'sapPositiveTextColor',
	'--positive-bg': 'sapSuccessBackground',
	'--negative': 'sapNegativeTextColor',
	'--negative-bg': 'sapErrorBackground'
};

const PACKAGE = path.dirname(createRequire(import.meta.url).resolve('@jan-ru/design-tokens/package.json'));

/** Every opaque colour of a theme, by token name. */
function colours(theme: string): Map<string, string> {
	const found = new Map<string, string>();
	const walk = (node: Record<string, unknown>) => {
		for (const [key, value] of Object.entries(node)) {
			if (key.startsWith('$') || typeof value !== 'object' || value === null) continue;
			const token = (value as { $value?: { hex?: string; alpha?: number } }).$value;
			if (token === undefined) walk(value as Record<string, unknown>);
			else if (token.hex !== undefined && token.alpha === 1) found.set(key, token.hex);
		}
	};
	walk(JSON.parse(readFileSync(path.join(PACKAGE, `design_tokens/horizon/${theme}.tokens.json`), 'utf8')));
	return found;
}

export function tokensCss(): string {
	const [light, dark] = [colours('morning'), colours('evening')];
	const lines = Object.entries(NAMES).map(([name, token]) => {
		const [day, night] = [light.get(token), dark.get(token)];
		if (day === undefined || night === undefined) throw new Error(`design-tokens has no opaque colour ${token}`);
		return `\t${name}: light-dark(${day}, ${night});`;
	});
	return `/* Generated by \`pnpm tokens\` from jan-ru/design-tokens: do not edit. See NOTICE. */\n:root {\n${lines.join('\n')}\n}\n`;
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
	writeFileSync(new URL('../src/lib/tokens.css', import.meta.url), tokensCss());
}
```

  Add `"tokens": "node scripts/tokens.ts"` to the scripts and run `pnpm tokens`.
- [ ] **Step 5: Use them.** Import `#lib/tokens.css` before `../app.css` in `+layout.svelte`. In `app.css` drop the five colour variables from `:root` and add `background: var(--bg);` there; the field border uses `var(--field-line)`; `.status.approved` uses `--positive-bg` and `--positive`, `.status.deprecated` uses `--negative-bg` and `--negative`; add `:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }`. `NOTICE` credits SAP as `my-svelte-app/NOTICE` does, for `src/lib/tokens.css` and `scripts/tokens.ts`; its licence line says the rest is Apache-2.0.
- [ ] **Step 6:** `pnpm check`. Expected: PASS.
- [ ] **Step 7: Commit**, "ui: colours from the Horizon design tokens (#80)".

### Task 4: The feature, its spec and the docs

**Files:**
- Create: `docs/specs/ui.md`
- Modify: `features.toml`, `docs/specs/workspace.md`, `ui/README.md`, `README.md`

- [ ] **Step 1: Register it** in `features.toml`, after `exports`:

```toml
[[feature]]
id = "ui"
name = "The site: search and browse the glossary"
spec = "docs/specs/ui.md"
code = ["ui/**"]
```

- [ ] **Step 2: Write `docs/specs/ui.md`** in the shape of `docs/specs/exports.md`: goal, decisions (static files, the JSON export, tokens, no hosting yet), and `## Behaviour`, one statement per test in `site.test.ts`, `search.test.ts` and `tokens.test.ts`, each ending in its citation, such as `ui/src/lib/search.test.ts::search::needs every word of the query`. Known gap: the pages have no browser test.
- [ ] **Step 3: `workspace.md`**: the `ui` job under CI, npm for `/ui` under Dependabot, and the statement "CI checks, builds and tests the site on Node 24 with the locked dependencies", citing `tests/test_workflows.py::test_ci_checks_the_site_on_node_24_with_the_locked_dependencies`.
- [ ] **Step 4: READMEs.** `ui/README.md`: Node 24, pnpm commands (`dev`, `check`, `build`, `preview`, `tokens`), static output in `build/`, not hosted yet; nothing about Cloudflare or wrangler. In `README.md` the `ui/` row reads "The site: search and browse the glossary, prerendered to static files (see `ui/README.md`)".
- [ ] **Step 5:** `git add -A` and `python3 ~/Projects/control-tower/scripts/features.py --root .` (Python 3.14 or later). Expected: no problems.
- [ ] **Step 6: Commit**, "docs: the site's feature and spec (#80)".
