# Omni Military Loans, redesigned

A redesign concept for [omnimilitaryloans.com](https://www.omnimilitaryloans.com):
all 152 public pages of the live site, rebuilt as a fast static site with a new
look called Afterburner.

**Preview:** https://omni-military-loans.vercel.app

> This is an unofficial concept. It is not affiliated with or endorsed by Omni
> Financial. The page copy, the Omni name and the Omni logo belong to Omni
> Financial and appear here only to show the design with real content. The
> preview is served with `noindex`, and its Apply and Login buttons go to the
> real site.

## The one rule

Every word on the site comes from the live site. Nothing is rewritten,
summarized or invented, and nothing in the page content is left out. A checker
compares each built page with the text of the page it came from, in both
directions, and fails if a single string differs:

```bash
make verify
```

There is one deliberate exception: the rating headline loses its "(almost)".

## How it works

1. `tools/snapshot.py` downloads the pages listed in the live site's sitemaps.
2. `tools/extract.py` walks each page and writes its content as a tree of
   plain nodes (headings, rich text, images, buttons, reviews and so on) to
   `content/pages.json`. Markup is cut down to a short whitelist of tags.
3. `sitegen` renders that tree into the new design and writes `dist/`.
4. `tools/verify.py` checks the result against the live text.

The snapshot is not in the repository, but its output in `content/` is, so you
can build without touching the live site.

## Build it

You need Python 3.9 or later and Node 18 or later. The build itself has no
other dependencies.

```bash
python3 -m sitegen
```

```bash
python3 -m http.server 8000 --directory dist
```

Then open http://localhost:8000.

## Work on it

```bash
python3 -m venv .venv && source .venv/bin/activate
```

```bash
pip install -r requirements-dev.txt && npm install
```

| Command         | What it does                                       |
| --------------- | -------------------------------------------------- |
| `make build`    | Build the site into `dist/`                        |
| `make serve`    | Build, then serve it at http://localhost:8000      |
| `make verify`   | Build, then check every page against the live text |
| `make test`     | Run the tests                                      |
| `make lint`     | Check formatting and lint rules                    |
| `make format`   | Format Python, JavaScript, CSS and Markdown        |
| `make snapshot` | Download the live pages again                      |
| `make content`  | Rebuild `content/` from the snapshot               |
| `make deploy`   | Verify, then deploy `dist/` with the Vercel CLI    |

### Where things are

```
content/      The content snapshot the site is built from
public/       Files copied into the site as they are: CSS, JavaScript, photos, video
sitegen/      The site generator (standard library only)
templates/    The home page template and the icon set
tests/        Tests for the generator and the tools
tools/        Scripts that refresh the snapshot and check the build
```

Inner pages are rendered straight from their content tree by
`sitegen/nodes.py`. The home page has its own layout, so it is a template
(`templates/home.cjs`) filled from `content/home.json`.

### Map tiles

The branch pages show a map on CARTO tiles. It works without a key. To use
your own, copy `.env.example` to `.env` and set `CARTO_API_KEY`. The key is
read at build time and is never committed.

## What differs from the live site

- **Design.** Layout, type, color and motion are new. The words are not.
- **Forms** are shown but switched off. A static preview has nowhere to send
  them.
- **Links** to pages in the snapshot stay on the preview. Everything else,
  including the loan application, opens on the live site.
- **Blog artwork** is replaced in places with public-domain U.S. government
  photographs, and the hero plays public-domain footage.
- **The debit card and app screens** are redrawn in HTML from the live site's
  own images, so they stay sharp and can move.
- **Branch addresses** become a map that also shows nearby installations.

Sources for the photographs, video, map data and fonts are in
[CREDITS.md](CREDITS.md).
