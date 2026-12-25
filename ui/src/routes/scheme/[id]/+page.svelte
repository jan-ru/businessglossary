<script lang="ts">
	import { schemeTitle } from '#lib/glossary.js';
	import TermList from '#lib/TermList.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
</script>

<svelte:head><title>{schemeTitle(data.scheme)} · Business glossary</title></svelte:head>

<h1>{schemeTitle(data.scheme)}</h1>
<p>{data.scheme.description}</p>
{#if data.scheme.imported_from}
	<p class="muted">Imported from {data.scheme.imported_from}</p>
{/if}

{#each data.groups as [group, members] (group)}
	{#if group}<h2>{group}</h2>{/if}
	<TermList concepts={members} showScheme={false} />
{/each}
