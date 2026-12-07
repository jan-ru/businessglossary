# Release PDF: design

**Status:** approved in conversation on 2026-12-06; this file records it for review.

## Goal

Every businessglossary release carries a PDF, `businessglossary-<tag>.pdf`. Its format and
content follow the overview PDF of a finance-tools release: an A4 cover with an accent band and
contents, one topic per page in light-blue cards, and a footer with the date, file name and
page n/total. The content is an overview of the glossary, what changed in the release, the
release history, and every term.

## Out of scope

- A PDF per scheme, or for a commit that is not tagged.
- Translating the page text: it is English, as the glossary's pivot language is.
- Sharing code with finance-tools: businessglossary is public and finance-tools private. The
  styles are copied, not imported.

## Architecture

A new subpackage, `businessglossary/pdf/`, behind an optional extra:

```toml
[project.optional-dependencies]
pdf = ["reportlab>=4"]
```

The dev group installs the extra, so tests and ty see reportlab. `import businessglossary`
never imports reportlab; only `businessglossary.pdf` and the `pdf` command do.

| Module | Does | Depends on |
|---|---|---|
| `pdf/history.py` | Reads git: the `v*` tags in version order, each tag's date and commit, and the glossary as it was at a tag. Compares two glossaries. | `git` (subprocess), `model`, `lookup` |
| `pdf/styles.py` | Colour tokens and paragraph styles, copied from finance-tools `overview/render/styles.py` | reportlab |
| `pdf/pages.py` | Pure functions: data in, reportlab flowables out. One function per section. | `styles`, `model`, `history`'s data classes |
| `pdf/document.py` | Lays the flowables out on A4: the cover band and the numbered footer. The output is byte-identical for equal input (`rl_config.invariant`). | reportlab |
| `pdf/__init__.py` | `build(release, out, repo)`: collects, renders, writes. | the above |

### Data

- **`Release`**: tag, date (`YYYY-MM-DD`, the tag's commit date), short commit, and the
  glossary at that tag (`tuple[Scheme, ...]`).
- **The glossary at a tag** is read with `git show <tag>:<path>` for every
  `businessglossary/glossary/*.yaml` that `git ls-tree` lists at the tag. It goes through the
  same pydantic model as `load()`. A tag whose files do not validate is reported by name.
- **`Change`** between two glossaries, by term id:
  - added and removed ids;
  - changed ids, each with the fields that differ: `pref_label`, `alt_labels`, `definition`,
    `broader`, `related`, `status`, `scheme`.
  - A term that moved to another scheme counts as changed in `scheme`, not as removed and added.
- **The previous release** is the tag before the release in version order. The first release
  has none, and its change page says "first release: N terms".

## Content, in order

1. **Cover**: "businessglossary"; the subtitle "Business glossary: N terms in M schemes"; the
   meta line "<date> · release <tag> (<commit>) · rendered from businessglossary/glossary/".
   Then the contents: a title and a one-line description for each section, with its page
   number.
2. **The glossary at a glance**:
   - a row of totals: terms, schemes, Dutch labels, links (`broader` + `related`);
   - one card per scheme: its title, description, term count, and terms per status.
3. **What changed in <tag>**: compared with the previous tag. Three cards: added (label and
   scheme), removed (id), changed (label and the fields that changed). An empty card says
   "none".
4. **Release history**: a table with one row per tag (tag, date, terms, +added, −removed,
   ~changed), newest first.
5. **One section per scheme**: it starts on a new page, headed by the scheme title and description. Then every
   term under its `group` heading, in YAML order (terms without a group under "Other"; a scheme
   in which no term has a group gets no group headings (amended 2026-12-07)). Each term
   shows:
   - its English label, with the Dutch label beside it;
   - alt labels;
   - the definition, with its Markdown emphasis kept as bold/italic and code as monospace;
   - broader and related, as labels;
   - status.

   A term's card is never split across pages unless it is taller than a page, in which case it
   splits rather than failing the build (amended 2026-12-07).

## Command

```
python -m businessglossary pdf --release v0.1.3 [--out businessglossary-v0.1.3.pdf] [--repo .]
```

- It refuses when `--repo` is not a git checkout or the tag does not exist, with an error that
  says which. It does not require HEAD to be the tag: the release's data is read from the tag.
- Without the extra installed, it says to install `businessglossary[pdf]`.

## Release workflow

`.github/workflows/release-pdf.yml`:

- **Triggers:** `release: published`, and `workflow_dispatch` with a `tag` input for a release
  that already exists.
- **Steps:**
  1. Check out the default branch with `fetch-depth: 0` and `fetch-tags: true` (amended
     2026-12-07: not the tag, because an older tag's tree has no `pdf` command; the tag's data
     is read through git. Known limit: every earlier tag is validated against the current model,
     so a model change that old tags do not satisfy breaks the PDF. The CI job that fetches
     tags and builds the newest tag's PDF catches this).
  2. `uv sync --extra pdf`.
  3. Build the PDF.
  4. `gh release upload <tag> businessglossary-<tag>.pdf --clobber`.
- **Permissions:** `contents: write` for this job only. The tag reaches the shell through `env`,
  never interpolated into the script.
- **After merging:** run it by hand for `v0.1.2`, so the current release gets its PDF.

## Error handling

- Refuse rather than guess, as finance-tools does:
  - a tag that does not exist, or a tag whose glossary does not load, stops the build with its
    name;
  - no partial PDF is written: the file goes to a temporary name in the output's folder, then
    replaces the output.
- A label or definition with characters that reportlab's Paragraph treats as markup (`<`, `&`)
  is escaped before rendering.

## Testing

- **`history`**: a temporary git repository with two tags, built in the test. The tests cover:
  - tag order and dates;
  - added, removed and changed terms;
  - a term that moved scheme;
  - the first release, with no previous tag.
- **`pages`**: each section function returns flowables for a small fixture glossary. A term
  with `<` and `&` in its definition renders.
- **`build`**:
  - builds a PDF for the fixture repository;
  - two builds are byte-identical;
  - the file starts with `%PDF`.
- **The real glossary:** `build` for the current repository's newest tag succeeds. It is
  skipped when the checkout has no tags.
- ruff, ruff format and ty stay clean.
