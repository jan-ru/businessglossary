<script lang="ts">
	import { onMount } from 'svelte';
	import { MediaQuery } from 'svelte/reactivity';

	const system = new MediaQuery('(prefers-color-scheme: dark)');

	// The reader's own choice, or undefined to follow the system. The script in app.html has already applied it.
	let choice = $state<string>();
	// A button that needs this script stays hidden until it runs.
	let ready = $state(false);
	onMount(() => {
		choice = document.documentElement.dataset.theme;
		ready = true;
	});

	const dark = $derived(choice ? choice === 'dark' : system.current);

	function toggle() {
		choice = dark ? 'light' : 'dark';
		document.documentElement.dataset.theme = choice;
		try {
			localStorage.setItem('theme', choice);
		} catch {
			// Storage is refused: the choice holds until the page is left.
		}
	}
</script>

<button
	class="theme"
	type="button"
	hidden={!ready}
	aria-label="Dark mode"
	aria-pressed={dark}
	title={dark ? 'Switch to light mode' : 'Switch to dark mode'}
	onclick={toggle}
>
	<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true">
		{#if dark}
			<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5Z" />
		{:else}
			<circle cx="12" cy="12" r="4.5" />
			<path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8" />
		{/if}
	</svg>
</button>
