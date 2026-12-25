import { error } from '@sveltejs/kit';
import { concept, concepts, scheme } from '#lib/glossary.js';
import { definitionHtml } from '#lib/markdown.js';
import type { EntryGenerator, PageServerLoad } from './$types';

export const entries: EntryGenerator = () => concepts.map((c) => ({ id: c.id }));

// Runs at build time only (the page is prerendered), so `marked` stays out of the browser bundle.
// Definitions are Markdown from the glossary's own YAML, which is reviewed in this repo.
export const load: PageServerLoad = ({ params }) => {
	const c = concept(params.id);
	if (!c) error(404, 'No such term');
	return {
		concept: c,
		scheme: scheme(c.scheme)!,
		definitionHtml: definitionHtml(c.definition)
	};
};
