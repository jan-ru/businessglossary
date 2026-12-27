# Glossary UI

A read-only site to search and browse the glossary, built with SvelteKit. Every page is prerendered from the plain
JSON export into static files. jan-ru/infra publishes it, from a release, at <https://glossary.jrmuller.nl>. What it
does is described in [`docs/specs/ui.md`](../docs/specs/ui.md).

| Route | What |
|---|---|
| `/` | Search over labels (all languages), alt labels and definitions; filter by scheme and by use. `?q=`, `?scheme=` and `?used_in=` deep-link |
| `/scheme/<id>` | One scheme, its terms grouped under their headings |
| `/term/<id>` | One term: labels, definition (Markdown), broader / narrower / related, matches, sources, properties, uses |

## Use

Needs Node 26 and `uv` (the glossary is exported from the Python package in `..`). pnpm is the version that
`package.json` pins, run through Corepack, which Node 26 does not bring.

```bash
npm install --global corepack@0.37.0
corepack enable
pnpm install
pnpm dev       # exports the glossary to src/lib/glossary.json, then starts Vite
pnpm check     # export, type check, build and tests, as CI runs them
pnpm build     # export, then prerender every page into build/
pnpm preview   # preview the last build; run `pnpm build` first
pnpm tokens    # rewrite src/lib/tokens.css, after moving the design-tokens tag
```

`src/lib/glossary.json` is generated and not committed. A term link that points nowhere fails the build.
