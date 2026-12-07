<script lang="ts">
	import type { Status } from '#lib/glossary.js';
	let { status }: { status: Status } = $props();
</script>

{#if status !== 'draft'}<span class="status {status}">{status}</span>{/if}
