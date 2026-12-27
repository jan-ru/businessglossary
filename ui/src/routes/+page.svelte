<script lang="ts">
	import { afterNavigate, replaceState } from '$app/navigation';
	import { concepts, schemes, schemeTitle, uses } from '#lib/glossary.js';
	import { searcher } from '#lib/search.js';
	import TermList from '#lib/TermList.svelte';

	const search = searcher(concepts);

	// Read the search from the browser's address, after every navigation: prerendered pages have no query string at
	// build time, and `page.url` keeps the old address after `replaceState`, so Back would restore an old search.
	let query = $state('');
	let schemeFilter = $state('');
	let useFilter = $state('');
	afterNavigate(() => {
		const params = new URL(location.href).searchParams;
		query = params.get('q') ?? '';
		schemeFilter = params.get('scheme') ?? '';
		useFilter = params.get('used_in') ?? '';
	});

	const results = $derived(search(query, schemeFilter, useFilter));

	function sync() {
		const url = new URL(location.href);
		for (const [k, v] of [['q', query], ['scheme', schemeFilter], ['used_in', useFilter]]) {
			if (v) url.searchParams.set(k, v);
			else url.searchParams.delete(k);
		}
		replaceState(url, {});
	}
</script>

<svelte:head><title>Business glossary</title></svelte:head>

<h1>Business glossary</h1>
<p>The business terms our projects share: what each one means, and where it is used.</p>

<div class="search">
	<!-- svelte-ignore a11y_autofocus (searching is what this page is for) -->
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
	<select aria-label="Used in" bind:value={useFilter} onchange={sync}>
		<option value="">Any use</option>
		{#each Object.entries(uses) as [use, name] (use)}
			<option value={use}>{name}</option>
		{/each}
	</select>
</div>

<p class="muted" role="status">{results.length} of {concepts.length} terms</p>

<TermList concepts={results} showScheme={!schemeFilter} />
