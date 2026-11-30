# Documentation sites

When `[docs] site = "vitepress"`, the project gets a documentation website
built with VitePress and bun in `docs/`. Every site has its own identity. A
reader should recognize the project from its colors, logo, and home page
alone. A site that looks like the default theme with a new title is not
done.

## Stack

- VitePress pinned to an exact version, with Vue. bun installs and runs
  it, and `docs/bun.lock` is committed.
- `docs/package.json` is private, `"type": "module"`, with the scripts
  `dev`, `build`, `preview`, and `verify`.
- Three variable fonts from Fontsource, chosen for the identity: one for
  display, one for body text, one monospace. No font CDN.
- The project ignore file covers `docs/node_modules/`,
  `docs/.vitepress/cache/`, and `docs/.vitepress/dist/`.

## Layout

```
docs/
  package.json
  bun.lock
  index.md                      layout: page, sidebar: false, renders <Home />
  guide/                        introduction, quick start, one page per user task
  reference/                    every CLI, config surface, feature flag, and limit
  internals/                    architecture, performance with how to reproduce
  public/logo.svg
  public/favicon.svg
  scripts/verify-examples.ts    or docs/check/ for compiled languages
  .vitepress/config.mts
  .vitepress/theme/index.ts
  .vitepress/theme/style.css
  .vitepress/theme/components/Home.vue
  .vitepress/theme/components/<Signature>.vue
```

## Identity

Start from one idea about what the project does and turn it into a material
or a metaphor. Existing sites show the range:

- stipplefs, a filesystem image format: ink on paper with one vermilion
  accent. Dotted rules stand in for solid lines, and the logo is a cube
  drawn in stipple dots.
- smudge, a UI toolkit that repaints only what changed: graphite and one
  highlighter. The lime accent marks what changed, and dashed outlines stand
  for damage rectangles.
- stav, a configuration language: timber and resin. Pale birch pages with
  plank seams, pine tar at night, resin amber as the accent, and rules drawn
  as beams resting on posts.

State the idea in two to four sentences in a comment at the top of
`style.css`. Every visual choice follows from it.

- **Palette.** Light neutrals for paper and ink, and a dark mode designed on
  its own, not an inverted light mode. One accent and at most two
  supporting colors. Define project-prefixed variables, such as `--st-ink`,
  then map them onto the VitePress tokens: `--vp-c-bg*`, `--vp-c-text-*`,
  `--vp-c-brand-*`, the tip, warning, and danger colors, buttons, inline
  code, and code blocks. Body text keeps a contrast ratio of at least 4.5:1
  in both modes.
- **Motif.** One graphic device that repeats, such as dotted rules, dashed
  outlines, or beams. Use it where the default theme draws a line that
  carries meaning.
- **Logo.** A hand-written SVG in a 128 by 128 `viewBox` that draws the idea.
  It stays legible at 16 pixels as the favicon. Simplify `favicon.svg` when
  the full logo does not. No raster logo, no stock icon, no text-only mark.
- **Signature component.** One small Vue component that shows the core idea
  working, such as the stipple cube or the damage demo. It uses no external
  library and respects `prefers-reduced-motion`.

## config.mts

Set `title`, `description`, `lang`, `cleanUrls`, and `lastUpdated`. In
`head`, add the SVG favicon, `theme-color` set to the accent, and Open Graph
title and description. Pick a code theme that fits the palette. In
`themeConfig`, set the logo, a nav entry per section with `activeMatch`, a
sidebar grouped into Guide, Reference, and Internals, the repository in
`socialLinks` and `editLink`, local search, `outline: { level: [2, 3] }`,
and a footer with the license.

## Home page

`index.md` uses `layout: page` and `sidebar: false` and renders `<Home />`.
`Home.vue` has these sections in order:

1. Hero: an eyebrow of three plain words, an `h1` stating the benefit in one
   line with one accent span, a lead paragraph saying what the project is,
   and two or three actions, starting with Get started.
2. Numbers: three or four measured results, each saying what was measured
   and what it compares against. Every number is reproduced on
   `internals/performance.md`.
3. Features: six cards, each a title and two sentences of fact.
4. How it works: three to five steps.
5. The signature component, where it explains the idea best.

All copy follows `style.md`. No marketing adjectives.

## Content

- `guide/introduction.md`: a lead paragraph, what you get, a comparison with
  measured numbers, where it fits and when it is the wrong tool, a table of
  the pieces, and a link to the quick start.
- `guide/quick-start.md`: from install to a working result in the fewest
  steps, with every command and its output.
- One guide page per task a user performs.
- `reference/`: complete and exact. Every flag, option, default, and error.
  Generate from the code where it can print the facts, such as `--help`.
- `internals/`: the architecture, and performance with how to reproduce
  every number.

## Verified examples

Every code example is checked, so the docs never drift from the code.

- Compiled languages: a check package in `docs/check/` with one module per
  page that holds the page's samples verbatim, built and tested as a gate.
- Interpreted languages and CLIs: `scripts/verify-examples.ts`, run by
  `bun run verify`, driven by markers in the Markdown.
  `<!-- file: NAME -->` writes the next code block to a scratch file.
  `<!-- run: ARGS -->` runs the tool, and when a code block follows, the
  output must equal it. `<!-- unchecked -->` skips the next block.

## Gates

When the site exists, `[commands]` holds two gate keys:

```toml
docs = "cd docs && bun install --frozen-lockfile && bun run build"
docs_verify = "cd docs && bun run verify"
```

The VitePress build fails on dead links, so the `docs` gate catches them.

## Review

- Foundation tasks for the site use `area: docs`. Their critics come from
  `[review] docs_critics`.
- `docs` checks accuracy against the code, verified examples, complete
  reference pages, links, and `style.md`.
- `visual` builds the site. When the harness has a browser tool, it captures
  the home page and one guide page in light and dark mode, at 1440 and 390
  pixels wide. It judges the identity, contrast, the logo at favicon size,
  the mobile layout, and reduced motion. Without a browser tool it reviews
  the CSS and components, and says so in `notes`.
- A feature task that changes user-visible behavior updates the matching
  pages in the same task. The `integration` critic checks it.
