<script lang="ts">
	import favicon from '#lib/assets/favicon.svg';
	import { resolve } from '$app/paths';
	import { schemes, schemeTitle } from '#lib/glossary.js';
	import type { LayoutProps } from './$types';
	import '#lib/tokens.css';
	import '../app.css';

	let { children }: LayoutProps = $props();
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
	<title>Business glossary</title>
</svelte:head>

<header>
	<a class="home" href={resolve('/')}>Business glossary</a>
	<nav>
		{#each schemes as s (s.id)}
			<a href={resolve('/scheme/[id]', { id: s.id })}>{schemeTitle(s)}</a>
		{/each}
	</nav>
</header>

<main>
	{@render children()}
</main>
