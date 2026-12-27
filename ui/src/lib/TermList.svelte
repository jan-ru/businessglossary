<script lang="ts">
	import { resolve } from '$app/paths';
	import { type Concept, label, scheme, schemeTitle, secondaryLabels, useLabels } from '#lib/glossary.js';
	import Status from '#lib/Status.svelte';

	let { concepts, showScheme = true }: { concepts: Concept[]; showScheme?: boolean } = $props();
</script>

<ul class="terms">
	{#each concepts as c (c.id)}
		<li>
			<a href={resolve('/term/[id]', { id: c.id })}>{label(c)}</a>
			{#each secondaryLabels(c) as [lang, v] (lang)}
				<span class="muted" lang={lang}>· {v}</span>
			{/each}
			<Status status={c.status} />
			{#if useLabels(c).length}
				<span class="visually-hidden">Used in:</span>
				{#each useLabels(c) as use (use)}
					{' '}<span class="use">{use}</span>
				{/each}
			{/if}
			{#if showScheme}
				<span class="tag">{schemeTitle(scheme(c.scheme)!)}</span>
			{/if}
		</li>
	{/each}
</ul>
