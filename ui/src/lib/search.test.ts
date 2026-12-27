import { describe, expect, it } from 'vitest';
import type { Concept } from './glossary.js';
import { searcher } from './search.js';

const made = (id: string, scheme: string, over: Partial<Concept> = {}): Concept => ({
	id, scheme, iri: `https://example.org/${id}`, pref_label: { en: id }, definition: 'A made-up term.',
	alt_labels: {}, broader: [], narrower: [], related: [], group: null, sources: [], matches: [],
	properties: {}, used_in: null, status: 'draft', owner: null, ...over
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
		expect(ids('MUST HOLD')).toEqual(['policy']);
	});
	it('finds a term by its id', () => {
		const byId = searcher([made('grootboek', 'accounting', { pref_label: { en: 'Ledger' } }), made('journal', 'accounting')]);
		expect(byId('grootboek', '').map((c) => c.id)).toEqual(['grootboek']);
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
});
