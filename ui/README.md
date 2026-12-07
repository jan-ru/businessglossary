# Glossary UI

A read-only browse and search site for the glossary, built with SvelteKit and deployed to a
Cloudflare Worker (`@sveltejs/adapter-cloudflare`, static assets). Every page is prerendered
from the plain JSON export, so the Worker serves static files only.

| Route | What |
|---|---|
| `/` | Search over labels (all languages), alt labels and definitions; filter by scheme. `?q=` and `?scheme=` deep-link |
| `/scheme/<id>` | One scheme, its terms grouped under their headings |
| `/term/<id>` | One term: labels, definition (Markdown), broader / narrower / related, matches, sources, properties |

## Use

Needs Node 22+ and `uv` (the glossary is exported from the Python package in `..`).

```bash
npm ci
npm run dev       # exports the glossary to src/lib/glossary.json, then starts Vite
npm run check     # svelte-check
npm run build     # prerenders every page into .svelte-kit/cloudflare
npm run preview   # build, then serve it with `wrangler dev`
npm run deploy    # build, then `wrangler deploy` (needs `wrangler login` or CLOUDFLARE_API_TOKEN)
```

`src/lib/glossary.json` is generated and not committed. A term link that points nowhere fails
the build.

The Worker is named `businessglossary` in `wrangler.jsonc`. To add server routes later
(editing, an API), drop `export const prerender = true` for those routes in a `+layout.ts` or
`+page.ts`; the adapter already runs a Worker in front of the assets.
