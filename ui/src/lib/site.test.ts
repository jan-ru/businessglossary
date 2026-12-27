import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { concepts, propertyName, schemes, schemeTitle, useLabels, uses } from './glossary.js';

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
			// Not the header, and only links to terms: a scheme can have the same id as a term.
			const main = html.slice(html.indexOf('<main>'), html.indexOf('</main>'));
			return [...c.broader, ...c.narrower, ...c.related]
				.filter((id) => !new RegExp(`href="[^"]*/term/${id}"`).test(main))
				.map((id) => `${c.id} -> ${id}`);
		});
		expect(missing).toEqual([]);
	});

	it("has a term's page at the path of its IRI", () => {
		const elsewhere = concepts.filter(
			(c) => c.iri !== `https://glossary.jrmuller.nl/term/${c.id}` || !existsSync(file(new URL(c.iri).pathname.slice(1)))
		);
		expect(elsewhere.map((c) => c.iri)).toEqual([]);
	});

	it('names a property in words', () => {
		expect(propertyName('made_up_name')).toBe('made up name');
		const named = concepts.flatMap((c) =>
			Object.keys(c.properties)
				.filter((key) => key.includes('_'))
				.map((key) => ({ id: c.id, key }))
		);
		for (const { id, key } of named) {
			const html = readFileSync(file(`term/${id}`), 'utf8');
			expect(html, id).toContain(`>${propertyName(key)}</dt>`);
			expect(html, id).not.toContain(`>${key}</dt>`);
		}
	});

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
		expect(concepts.some((c) => useLabels(c).length > 0)).toBe(true);
		const wrong = concepts.filter((c) => {
			const start = html.search(new RegExp(`href="[^"]*/term/${c.id}"`));
			const item = html.slice(start, html.indexOf('</li>', start));
			const shown = [...item.matchAll(/<span class="use">([^<]*)<\/span>/g)].map((m) => m[1]);
			// Tags removed, not replaced, so only the spaces in the page's own text keep the words apart.
			const text = item.replace(/<[^>]*>/g, '').replace(/\s+/g, ' ');
			const labelled = useLabels(c).length
				? text.includes(`Used in: ${useLabels(c).join(' ')}`)
				: !text.includes('Used in:');
			return start < 0 || shown.join() !== useLabels(c).join() || !labelled;
		});
		expect(wrong.map((c) => c.id)).toEqual([]);
		for (const [use, name] of Object.entries(uses)) expect(html).toContain(`<option value="${use}">${name}</option>`);
	});

	it('shows its title and what it is on the home page', () => {
		const html = readFileSync(file('index'), 'utf8');
		const main = html.slice(html.indexOf('<main>'), html.indexOf('</main>'));
		expect(main).toMatch(/<h1>Business glossary<\/h1>\s*(<!--.*?-->)*\s*<p>[^<]+<\/p>/);
	});

	it("marks a scheme in the bar on that scheme's page, and nowhere else", () => {
		const marked = (path: string) => {
			const html = readFileSync(file(path), 'utf8');
			const bar = html.slice(html.indexOf('<header'), html.indexOf('</header>'));
			return [...bar.matchAll(/<a\b[^>]*aria-current="page"[^>]*>([^<]*)<\/a>/g)].map((m) => m[1]);
		};
		for (const s of schemes) expect(marked(`scheme/${s.id}`)).toEqual([schemeTitle(s)]);
		expect(marked('index')).toEqual([]);
		expect(marked(`term/${concepts[0]!.id}`)).toEqual([]);
	});

	it('has a named button for dark mode, hidden until the script that works it has started', () => {
		for (const path of ['index', `scheme/${schemes[0]!.id}`, `term/${concepts[0]!.id}`]) {
			const button = /<button\b[^>]*>/.exec(readFileSync(file(path), 'utf8'))?.[0];
			expect(button, path).toContain('aria-label="Dark mode"');
			expect(button, path).toMatch(/\shidden(=""|\s|>)/);
		}
	});

	it('applies a remembered light or dark choice before the page is drawn', () => {
		for (const path of ['index', `term/${concepts[0]!.id}`, '404']) {
			const html = readFileSync(file(path), 'utf8');
			const script = /<script>([^]*?)<\/script>/.exec(html.slice(0, html.indexOf('</head>')))?.[1] ?? '';
			const run = (stored: string | null | Error) => {
				const document = { documentElement: { dataset: {} as Record<string, string> } };
				const localStorage = {
					getItem: () => {
						if (stored instanceof Error) throw stored;
						return stored;
					}
				};
				new Function('document', 'localStorage', script)(document, localStorage);
				return document.documentElement.dataset.theme;
			};
			expect(['light', 'dark', 'other', null, new Error('refused')].map(run), path).toEqual([
				'light',
				'dark',
				undefined,
				undefined,
				undefined
			]);
		}
	});

	it('has a page for an address that does not exist', () => {
		expect(existsSync(file('404'))).toBe(true);
	});
});
