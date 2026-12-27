# The site: search and browse the glossary

- **Date:** 2026-12-25
- **Status:** built and checked in CI; published at <https://glossary.jrmuller.nl>
- **Decision records:** [ADR-0001](../adr/0001-used-in-records-intended-use.md)
- **Code:** [`ui/src/routes/`](../../ui/src/routes), [`ui/src/lib/`](../../ui/src/lib),
  [`ui/scripts/tokens.ts`](../../ui/scripts/tokens.ts), [`ui/vite.config.ts`](../../ui/vite.config.ts)
- **Related:** [exports](exports.md) (the JSON the site is built from), [glossary](glossary.md),
  [workspace](workspace.md) (CI and Dependabot)

## Goal

Let a reader search the glossary and browse it by scheme and by term. The site is read-only: terms change through
pull requests on the YAML.

## Decisions

- **Static files.** SvelteKit with `@sveltejs/adapter-static` prerenders every page into `ui/build/`, with a
  `404.html`. There is no server, database or login.
- **The JSON export is the data.** `pnpm glossary` writes it to `ui/src/lib/glossary.json`, which is not committed.
  `pnpm dev`, `check` and `build` run it first. A link that fails during prerendering fails the build.
- **Colours come from jan-ru/design-tokens**, pinned to a tag: Morning Horizon in light mode, Evening Horizon in dark.
  `pnpm tokens` writes `ui/src/lib/tokens.css`, which is committed. `ui/NOTICE` credits the source.
- **The layout follows the docs sites'** that jan-ru/infra also publishes, made with Great Docs: a bar of the same
  height, headings of the same size and weight, underlined links in the text, and a light/dark button. Their "Copy
  page" and keyboard buttons and their right-hand column are left out.
- **Light or dark follows the system until the reader chooses.** The button in the bar keeps the choice in the
  browser's `localStorage` under `theme`, for this site only. A script in `ui/src/app.html` applies it before the page
  is drawn. Without JavaScript the button is hidden and the site follows the system.
- **The site is for everyone.** Many sources are in jan-ru/finance-tools, a private repository. The site names them as
  text, marked "private", and does not link to them, so no reader is sent to a 404.
- **Published by jan-ru/infra.** Its Deploy sites workflow, started by hand, builds a release of this repository and
  puts it on Cloudflare Workers. A merge here changes nothing on the site.

## The pages

| Route | What it shows |
|---|---|
| `/` | Every term, with badges for its uses, a search box, a scheme filter and a use filter. `?q=`, `?scheme=` and `?used_in=` hold the search, so it can be linked |
| `/scheme/<id>` | One scheme: its description and its terms, with badges for their uses, under their group headings |
| `/term/<id>` | One term: labels, definition, links to other terms, matches, sources, properties, a "Used in" row, owner and IRI. A term with no use reads "Business meaning only"; a term not judged yet has no row |

A term's definition is Markdown, rendered when the site is built. A term quoted word for word from another
vocabulary names its source and, if it has them, its version and license.

The bar on every page links to the start page and to each scheme, and holds the light/dark button. It stays in view
while scrolling, except on a screen narrower than 60 rem, where it takes several lines.

## Behaviour

`pnpm check` in `ui/` builds the site and then runs the tests. Each statement ends in the tests that prove it,
written `path::describe::it` from the repository root.

- The build has a page for every term and every scheme: `ui/src/lib/site.test.ts::the built site::has a page for every term and every scheme`
- A term's page links to each of its broader, narrower and related terms: `ui/src/lib/site.test.ts::the built site::links a term to its broader, narrower and related terms`
- A term's IRI is the address of its page: `ui/src/lib/site.test.ts::the built site::has a term's page at the path of its IRI`
- A term's page shows a property's name with spaces for its underscores: `ui/src/lib/site.test.ts::the built site::names a property in words`
- A link to the private repository is recognised by its whole name: `ui/src/lib/links.test.ts::private links::are those to the private repository, and not to one whose name only starts the same`
- A private source is named by its repository and path: `ui/src/lib/links.test.ts::private links::are named by repository and path`
- A private link in a definition is shown as its text, and other links stay: `ui/src/lib/links.test.ts::private links::become their text in a definition, and other links stay`
- No page links to the private repository: `ui/src/lib/links.test.ts::private links::are on no page of the built site`
- The home page shows its title and what the glossary is: `ui/src/lib/site.test.ts::the built site::shows its title and what it is on the home page`
- The bar marks a scheme on that scheme's page, and nowhere else: `ui/src/lib/site.test.ts::the built site::marks a scheme in the bar on that scheme's page, and nowhere else`
- The light/dark button has a name for a screen reader, and is hidden until its script has started: `ui/src/lib/site.test.ts::the built site::has a named button for dark mode, hidden until the script that works it has started`
- A remembered choice is applied before the page is drawn, and any other stored value is ignored: `ui/src/lib/site.test.ts::the built site::applies a remembered light or dark choice before the page is drawn`
- The build has a `404.html`: `ui/src/lib/site.test.ts::the built site::has a page for an address that does not exist`
- An empty search gives every term, in glossary order: `ui/src/lib/search.test.ts::search::gives every term, in glossary order, for an empty query`
- A search matches labels in every language, other labels and definitions, whatever the case: `ui/src/lib/search.test.ts::search::matches labels in every language, other labels and definitions, whatever the case`
- A search looks at a term's id: `ui/src/lib/search.test.ts::search::finds a term by its id`
- Terms whose labels match come before terms whose definition does: `ui/src/lib/search.test.ts::search::puts terms whose label matches before terms whose definition does`
- A search needs every word of the query: `ui/src/lib/search.test.ts::search::needs every word of the query`
- A search keeps to one scheme when one is chosen: `ui/src/lib/search.test.ts::search::keeps to one scheme when one is chosen`
- A search keeps to one use when one is chosen, together with the query and the scheme: `ui/src/lib/search.test.ts::search::keeps to one use when one is chosen, together with a query and a scheme`
- A term's page says where the term is meant to be used, or "Business meaning only": `ui/src/lib/site.test.ts::the built site::says on a term's page where the term is meant to be used`
- The home page shows each term's uses and offers a filter on them: `ui/src/lib/site.test.ts::the built site::shows the uses of each term, and a filter on them, on the home page`
- The committed `tokens.css` is what `scripts/tokens.ts` builds from the pinned design tokens, Morning Horizon in
  light mode and Evening Horizon in dark: `ui/src/lib/tokens.test.ts::the colours::are the pinned design tokens, Morning Horizon in light and Evening Horizon in dark`
- `app.css` holds no hex colour: `ui/src/lib/tokens.test.ts::the colours::are not written by hand in the stylesheet`

## Known gaps (as found on 2026-12-25)

- **The pages have no browser test.** The tests read the built HTML, the search function and the stylesheets. The
  search box, the scheme filter, the use filter, the `?q=`, `?scheme=` and `?used_in=` links, that Back keeps the
  search, a click on the light/dark button, and the look of the pages are not tested.
- **Some of what the pages show has no test:** the group headings and the use badges on a scheme's page, the rendering
  of a definition's Markdown, the credit of a quoted definition, and a term page's fields other than its links to other
  terms, its property names and its "Used in" row.
- **A term not judged yet having no "Used in" row is not tested,** because every packaged term is judged.

## Out of scope

- Editing terms, and any login or server.
- Hosting the site: jan-ru/infra does.
