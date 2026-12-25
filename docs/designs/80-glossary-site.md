# Design: a read-only site to search and browse the glossary (#80)

Approved by the owner on 2026-12-25. Working document: removed before the merge.

- **Scope.** Three kinds of page: search (`/`), scheme (`/scheme/<id>`), term (`/term/<id>`). Read-only: terms change
  through pull requests on the YAML. No login, no server, no database.
- **Data.** `python -m businessglossary export --format json`, written to `ui/src/lib/glossary.json` before every
  check and build, never committed. A broken term link fails the build.
- **Output.** Every page is prerendered by `@sveltejs/adapter-static` into `ui/build/`, with a `404.html`.
- **Toolchain.** Node 24, pnpm pinned by `packageManager`, started through Corepack, as in a-bos-effect.
- **Look.** Colours come from jan-ru/design-tokens v0.1.1: Morning Horizon in light mode, Evening Horizon in dark.
- **Tests.** Search and the token build as unit tests; the built site's pages and links as tests over `ui/build/`.
- **Not here.** Hosting is a second pull request, from code (Alchemy), after the owner decides who can reach the site.
