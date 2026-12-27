import type { Concept } from './glossary.js';

/** A search over the terms: every word must occur; terms whose labels hold every word come first.
 * A chosen scheme or use leaves out the other terms. */
export const searcher = (concepts: readonly Concept[]) => {
	const index = concepts.map((concept) => {
		const labels = [concept.id, ...Object.values(concept.pref_label), ...Object.values(concept.alt_labels).flat()]
			.join(' ')
			.toLowerCase();
		return { concept, labels, all: `${labels} ${concept.definition.toLowerCase()}` };
	});
	return (query: string, scheme: string, use = ''): Concept[] => {
		const words = query.toLowerCase().split(/\s+/).filter(Boolean);
		const found = index.filter(
			({ concept, all }) =>
				(!scheme || concept.scheme === scheme) &&
				(!use || (concept.used_in ?? []).some((u) => u === use)) &&
				words.every((word) => all.includes(word))
		);
		const [first, rest] = [true, false].map((wanted) =>
			found.filter(({ labels }) => words.every((word) => labels.includes(word)) === wanted)
		);
		return [...first, ...rest].map(({ concept }) => concept);
	};
};
