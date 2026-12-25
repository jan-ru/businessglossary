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
