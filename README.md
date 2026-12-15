# Neeyat's Cooking Journal

Welcome! This repository is a small, static recipe journal: recipes are written
in Markdown, turned into HTML with a Python build script, and published with
GitHub Pages. There is no application server; the published site is just HTML,
CSS, and images.

## At a glance

- Write and edit recipes in `recipes/*.md`.
- Run the generator with a suitable Python version and [uv](https://docs.astral.sh/uv/).
- Preview the generated site from `docs/index.html`.
- Push to `main` to build and deploy `docs/` with GitHub Actions.

## Repository layout

| Path | Purpose |
| --- | --- |
| `recipes/*.md` | Source of truth for published recipe pages. Each Markdown file has YAML front matter. |
| `generator/build.py` | Reads, validates, and renders the Markdown recipe collection. |
| `pyproject.toml` | Project metadata, Python version range, and pinned runtime dependencies for uv. |
| `uv.lock` | Locked dependency resolution used by local builds and CI. |
| `.python-version` | Selects a suitable Python version for uv. |
| `generator/test_build.py` | Focused tests for front matter errors and HTML escaping. |
| `templates/base.html` | Shared page structure, document metadata, and stylesheet link. |
| `templates/recipe.html` | Recipe page layout. |
| `templates/index.html` | Homepage layout and newest-first recipe cards. |
| `docs/` | GitHub Pages publishing folder: generated HTML plus the CSS and images used by the site. |
| `.github/workflows/pages.yml` | Builds the site and deploys it to GitHub Pages on pushes to `main`. |

The legacy HTML pages are not converted automatically. Make recipe changes in
Markdown; the Markdown files are the source for the generated, published site.

## Get started

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) if it is
not already available, then run these commands from the repository root.
`pyproject.toml` declares the project dependencies and `.python-version` selects
Python version. uv creates and maintains the project-local `.venv/`.

Create or update `.venv/` from the project manifest and lockfile:

```sh
uv sync
```

`uv sync` installs the declared dependencies into `.venv/`. The `.venv/`
directory is local and ignored by Git; `uv.lock` is committed to make dependency
resolution repeatable. Run `uv sync` again after changing project dependencies
or pulling an updated lockfile.

Build the site:

```sh
uv run python generator/build.py
```

`uv run` uses the project's `.venv/` and synchronizes it when needed. You can
also run `uv sync` explicitly before building.

Open `docs/index.html` in a browser to preview the site. The generated pages
refer to CSS, images, and each other using relative paths, so the same files
work at the root of a GitHub Pages project URL, such as
`https://username.github.io/recipe-journal/`.

Run the generator tests with:

```sh
uv run python -m unittest discover -s generator -p 'test_*.py'
```

## Writing a recipe

Create a UTF-8 Markdown file directly in `recipes/`. Use a lowercase,
hyphen-separated filename; its name (without `.md`) becomes the output page
slug. For example, `quick-tomato-toast.md` produces
`docs/quick-tomato-toast.html`. Avoid the slug `index`, which is reserved for
the generated homepage.

Start each file with YAML front matter. `title`, `date`, `description`, and
`tags` are required. `image` is optional:

```markdown
---
title: "Quick Tomato Toast"
date: 2026-12-15
description: "A quick, savory tomato toast with a crisp edge."
tags:
  - "Weeknight"
  - "Vegetarian"
image: "images/quick-tomato-toast.jpg"
---

## Ingredients

- 1 slice of bread
- 1 small tomato
- 1 teaspoon olive oil

## Method

1. Toast the bread until crisp.
2. Dice the tomato, season it, and spoon it over the toast.
3. Finish with olive oil and serve.
```

### Front matter rules

- Put an opening `---` on the first line and a closing `---` on its own line
  before the recipe body.
- `title` and `description` must be non-empty strings.
- Write `date` as a calendar date in `YYYY-MM-DD` form. It determines where the
  recipe appears in the newest-first index.
- `tags` must be a YAML list of strings. Use `tags: []` if the recipe has no
  tags.
- If supplied, `image` must be a relative path to an existing file inside
  `docs/`, such as `images/quick-tomato-toast.jpg`. Do not use absolute paths
  or `..` path segments. The same image path is used by the recipe page and
  homepage card.
- The filename must contain only lowercase letters, digits, and single
  hyphens between words (for example, `quick-tomato-toast.md`).

Malformed or missing front matter, invalid required fields, an invalid slug,
or a missing image stops the build with an error identifying the recipe.
Correct the source file and run the generator again.

### Markdown body

Write the body in standard Markdown. The generator enables fenced code blocks,
tables, and footnotes in addition to the Markdown package's standard syntax.
Headings, paragraphs, lists, emphasis, links, and images are also suitable.
The Markdown body is inserted into the recipe template as rendered HTML; only
add raw HTML to recipes you trust.

## How the build pipeline works

When you run `generator/build.py`, it:

1. Finds every `*.md` file directly inside `recipes/`.
2. Parses each file's YAML front matter and body. Missing or malformed
   front matter and invalid metadata stop the build with a clear error.
3. Validates the filename slug and, when provided, checks that the image path
   stays within `docs/` and points to a file that exists.
4. Converts each Markdown body to HTML using Python-Markdown with the
   `fenced_code`, `tables`, and `footnotes` extensions.
5. Stores each validated recipe as an immutable `Recipe` dataclass instance,
   then sorts recipes by publication date, newest first.
6. Renders each recipe with `templates/recipe.html` and the homepage with
   `templates/index.html`. Both extend `templates/base.html`. Jinja autoescapes
   template values such as titles, tags, and descriptions; the already-rendered
   Markdown body is inserted as HTML.
7. Writes each recipe to `docs/<slug>.html` and the recipe listing to
   `docs/index.html`.

The whole recipe collection is parsed and rendered before the generator writes
the output files. It does not clean or delete `docs/` and does not remove
unrelated files. If you rename or remove a recipe, manually remove its old
generated HTML page from `docs/` if you no longer want it there.

## Templates, styling, and images

Edit the templates in `templates/` to change the generated page structure.
`base.html` supplies the HTML document and stylesheet link; the recipe and
index templates supply their respective page content. Generated links assume
the stylesheet is at `docs/style.css` and recipe images are under `docs/`.

The generator does not copy or generate CSS and images. Put any assets needed
by the published site in `docs/` and refer to them by paths relative to that
folder. Keep the root-level `style.css` and `images/` in sync yourself if you
also want the legacy preview to reflect those changes. The `.nojekyll` file in
`docs/` tells GitHub Pages not to apply Jekyll processing.

## Dependencies

Runtime dependencies are pinned in `pyproject.toml` and resolved in `uv.lock`:

- `python-frontmatter` and `PyYAML` parse and validate YAML front matter.
- `Markdown` converts recipe bodies to HTML.
- `Jinja2` renders the HTML templates.
- `MarkupSafe` is a Jinja2 dependency, pinned directly for reproducibility.

uv and GitHub Actions use `pyproject.toml` and `uv.lock`.
A suitable Python version specified in `.python-version` is used both for local builds and in the publishing workflow.

## Publishing with GitHub Pages

The workflow in `.github/workflows/pages.yml` runs on pushes to `main` and can
also be started manually with `workflow_dispatch`. It checks out the
repository, configures GitHub Pages, sets up uv, syncs the locked project
environment, builds the site with the specified Python version, uploads `docs/` as the Pages
artifact, and deploys it.

To enable deployment, configure the repository's GitHub Pages source to use
**GitHub Actions**. The workflow publishes the generated contents of `docs/`;
it does not commit generated files back to the repository.

## Troubleshooting

- **Missing or malformed front matter:** Check that the file starts with `---`,
  has a closing `---`, and uses valid YAML with all required fields.
- **Image not found:** Confirm the `image` value is a relative path within
  `docs/` and that the file exists at that path.
- **Recipe not listed:** Ensure the Markdown file is directly in `recipes/`,
  has a `.md` extension, and the build completed successfully.
- **Old page still appears after renaming a recipe:** The generator deliberately
  preserves existing files; remove the stale generated page from `docs/`
  manually.
