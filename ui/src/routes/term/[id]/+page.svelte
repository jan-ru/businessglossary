<script lang="ts">
	import { resolve } from '$app/paths';
	import { concept, label, propertyName, schemeTitle, secondaryLabels, useLabels } from '#lib/glossary.js';
	import { isPrivate, privateSource } from '#lib/links.js';
	import Status from '#lib/Status.svelte';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();
	const c = $derived(data.concept);
	const links = $derived(
		(
			[
				['Broader', c.broader],
				['Narrower', c.narrower],
				['Related', c.related]
			] as const
		).filter(([, ids]) => ids.length)
	);
	const verbatim = $derived(c.matches.find((m) => m.verbatim));
</script>

<svelte:head><title>{label(c)} · Business glossary</title></svelte:head>

<p class="muted">
	<a href={resolve('/scheme/[id]', { id: data.scheme.id })}>{schemeTitle(data.scheme)}</a>
	{#if c.group}· {c.group}{/if}
</p>

<h1>{label(c)} <Status status={c.status} /></h1>
{#each secondaryLabels(c) as [lang, v] (lang)}
	<p class="secondary" {lang}><span class="tag">{lang}</span> {v}</p>
{/each}

<!-- Rendered from the glossary's own Markdown at build time -->
<div class="definition">{@html data.definitionHtml}</div>
{#if verbatim}
	<p class="muted">
		Definition quoted from <a href={verbatim.url}>{verbatim.source}{verbatim.version ? ` ${verbatim.version}` : ''}</a>{verbatim.license ? `, ${verbatim.license}` : ''}.
	</p>
{/if}

<dl>
	{#each Object.entries(c.alt_labels).filter(([, v]) => v.length) as [lang, values] (lang)}
		<dt>Also called <span class="tag">{lang}</span></dt>
		<dd {lang}>{values.join(', ')}</dd>
	{/each}

	{#each links as [name, ids] (name)}
		<dt>{name}</dt>
		<dd>
			{#each ids as id, i (id)}{i ? ', ' : ''}<a href={resolve('/term/[id]', { id })}
					>{label(concept(id)!)}</a
				>{/each}
		</dd>
	{/each}

	{#if c.matches.length}
		<dt>Matches</dt>
		<dd>
			<ul>
				{#each c.matches as m (m.url)}
					<li>
						<span class="tag">{m.type}</span>
						<a href={m.url}>{m.source}{m.id ? `: ${m.id}` : ''}</a>
						{#if m.version}<span class="muted">v{m.version}</span>{/if}
					</li>
				{/each}
			</ul>
		</dd>
	{/if}

	{#if c.sources.length}
		<dt>Sources</dt>
		<dd>
			<ul>
				{#each c.sources as s (s)}
					<li>
						{#if isPrivate(s)}{privateSource(s)} <span class="tag">private</span>{:else}<a href={s}>{s}</a>{/if}
					</li>
				{/each}
			</ul>
		</dd>
	{/if}

	{#each Object.entries(c.properties) as [key, values] (key)}
		<dt class="prop">{propertyName(key)}</dt>
		<dd>{values.join(', ')}</dd>
	{/each}

	{#if c.used_in}
		<dt>Used in</dt>
		<dd>{useLabels(c).join(', ') || 'Business meaning only'}</dd>
	{/if}

	{#if c.owner}
		<dt>Owner</dt>
		<dd>{c.owner}</dd>
	{/if}

	<dt>IRI</dt>
	<dd><code>{c.iri}</code></dd>
</dl>
