import { readdirSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { isPrivate, privateSource } from './links.js';
import { definitionHtml } from './markdown.js';

const PRIVATE = 'https://github.com/jan-ru/finance-tools';

describe('private links', () => {
	it('are those to the private repository, and not to one whose name only starts the same', () => {
		expect(isPrivate(PRIVATE)).toBe(true);
		expect(isPrivate(`${PRIVATE}/issues/1`)).toBe(true);
		expect(isPrivate(`${PRIVATE}-made-up/issues/1`)).toBe(false);
		expect(isPrivate('https://github.com/jan-ru/control-tower/issues/1')).toBe(false);
	});

	it('are named by repository and path', () => {
		expect(privateSource(`${PRIVATE}/blob/main/docs/made-up.md`)).toBe('finance-tools: docs/made-up.md');
		expect(privateSource(`${PRIVATE}/issues/1`)).toBe('finance-tools: issues/1');
		expect(privateSource(PRIVATE)).toBe('finance-tools');
	});

	it('become their text in a definition, and other links stay', () => {
		const html = definitionHtml(`See [ADR *1*](${PRIVATE}/blob/main/a.md) and [B](https://example.com/b).`);
		expect(html).toBe('<p>See ADR <em>1</em> and <a href="https://example.com/b">B</a>.</p>\n');
	});

	it('are on no page of the built site', () => {
		const build = new URL('../../build/', import.meta.url);
		const pages = readdirSync(build, { recursive: true, encoding: 'utf8' }).filter((f) => f.endsWith('.html'));
		expect(pages.length).toBeGreaterThan(0);
		const linked = pages.filter((page) => readFileSync(new URL(page, build), 'utf8').includes(`href="${PRIVATE}`));
		expect(linked).toEqual([]);
	});
});
