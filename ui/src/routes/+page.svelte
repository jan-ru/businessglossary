<script lang="ts">
	import { page } from '$app/state';
	import { replaceState } from '$app/navigation';
	import { concepts, schemes, schemeTitle, searchText } from '#lib/glossary.js';
	import TermList from '#lib/TermList.svelte';

	const index = concepts.map((c) => ({ c, text: searchText(c) }));

	// Prerendered pages have no query string at build time, so read it only in the browser.
	let query = $state('');
	let schemeFilter = $state('');
	$effect.pre(() => {
		query = page.url.searchParams.get('q') ?? '';
		schemeFilter = page.url.searchParams.get('scheme') ?? '';
	});

	const results = $derived.by(() => {
		const words = query.toLowerCase().split(/\s+/).filter(Boolean);
		return index
			.filter(({ c }) => !schemeFilter || c.scheme === schemeFilter)
			.filter(({ text }) => words.every((w) => text.includes(w)))
			.map(({ c }) => c);
	});

	function sync() {
		const url = new URL(page.url.href);
		for (const [k, v] of [['q', query], ['scheme', schemeFilter]]) {
			if (v) url.searchParams.set(k, v);
			else url.searchParams.delete(k);
		}
		replaceState(url, {});
	}
</script>

<div class="search">
	<!-- svelte-ignore a11y_autofocus -->
	<input
		type="search"
		placeholder="Search {concepts.length} terms…"
		aria-label="Search terms"
		autofocus
		bind:value={query}
		oninput={sync}
	/>
	<select aria-label="Scheme" bind:value={schemeFilter} onchange={sync}>
		<option value="">All schemes</option>
		{#each schemes as s (s.id)}
			<option value={s.id}>{schemeTitle(s)}</option>
		{/each}
	</select>
</div>

<p class="muted">{results.length} of {concepts.length} terms</p>

<TermList concepts={results} showScheme={!schemeFilter} />
