import { error } from '@sveltejs/kit';
import { concepts, scheme, schemes } from '#lib/glossary.js';
import type { EntryGenerator, PageLoad } from './$types';

export const entries: EntryGenerator = () => schemes.map((s) => ({ id: s.id }));

export const load: PageLoad = ({ params }) => {
	const s = scheme(params.id);
	if (!s) error(404, 'No such scheme');
	const members = concepts.filter((c) => c.scheme === s.id);
	// Keep the YAML's order, grouped under the heading each term was listed under.
	const groups = Map.groupBy(members, (c) => c.group ?? '');
	return { scheme: s, groups: [...groups] };
};
