// Types and helpers over the plain JSON export (`python -m businessglossary export --format json`).
// `npm run glossary` writes that export to src/lib/glossary.json.
import data from './glossary.json';

export type Status = 'draft' | 'approved' | 'deprecated';
export type MatchType = 'exact' | 'close' | 'broad' | 'narrow' | 'related';

export interface Match {
	type: MatchType;
	source: string;
	url: string;
	id: string | null;
	version: string | null;
	license: string | null;
	verbatim: boolean;
}

export interface Scheme {
	id: string;
	title: Record<string, string>;
	description: string;
	imported_from: string | null;
}

export interface Concept {
	id: string;
	scheme: string;
	iri: string;
	pref_label: Record<string, string>;
	definition: string;
	alt_labels: Record<string, string[]>;
	broader: string[];
	narrower: string[];
	related: string[];
	group: string | null;
	sources: string[];
	matches: Match[];
	properties: Record<string, string[]>;
	status: Status;
	owner: string | null;
}

export const schemes = data.schemes as unknown as Scheme[];
export const concepts = data.concepts as unknown as Concept[];

const byId = new Map(concepts.map((c) => [c.id, c]));
const schemeById = new Map(schemes.map((s) => [s.id, s]));

export const concept = (id: string) => byId.get(id);
export const scheme = (id: string) => schemeById.get(id);

/** The English label (always present), with a Dutch label as a secondary when it differs. */
export const label = (c: Concept) => c.pref_label.en;
export const secondaryLabels = (c: Concept) =>
	Object.entries(c.pref_label).filter(([lang, v]) => lang !== 'en' && v !== c.pref_label.en);

export const schemeTitle = (s: Scheme) => s.title.en ?? s.id;

/** Lower-cased text a search matches against: labels, alt labels, id and definition. */
export const searchText = (c: Concept) =>
	[
		c.id,
		...Object.values(c.pref_label),
		...Object.values(c.alt_labels).flat(),
		c.definition
	]
		.join(' ')
		.toLowerCase();
