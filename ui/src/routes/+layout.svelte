<script lang="ts">
	import favicon from '#lib/assets/favicon.svg';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import { schemes, schemeTitle } from '#lib/glossary.js';
	import ThemeButton from '#lib/ThemeButton.svelte';
	import type { LayoutProps } from './$types';
	import '#lib/tokens.css';
	import '../app.css';

	let { children }: LayoutProps = $props();
	const current = $derived(page.route.id === '/scheme/[id]' ? page.params.id : undefined);
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
	<title>Business glossary</title>
</svelte:head>

<header>
	<a class="home" href={resolve('/')}>Business glossary</a>
	<nav>
		{#each schemes as s (s.id)}
			<a href={resolve('/scheme/[id]', { id: s.id })} aria-current={s.id === current ? 'page' : undefined}
				>{schemeTitle(s)}</a
			>
		{/each}
	</nav>
	<ThemeButton />
</header>

<main>
	{@render children()}
</main>
