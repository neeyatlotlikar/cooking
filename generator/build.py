from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path, PurePosixPath
from typing import Any

import frontmatter
import markdown
import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape


ROOT = Path(__file__).resolve().parents[1]
RECIPES_DIR = ROOT / "recipes"
TEMPLATES_DIR = ROOT / "templates"
DOCS_DIR = ROOT / "docs"
SLUG_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class BuildError(Exception):
    """Raised when a recipe cannot be included in the generated site."""


@dataclass(frozen=True, slots=True)
class Recipe:
    slug: str
    title: str
    date: date
    description: str
    tags: tuple[str, ...]
    image: str | None
    body_html: str


def parse_recipe(path: Path) -> Recipe:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise BuildError(f"{path}: missing YAML front matter (expected opening ---)")
    if not any(line.strip() == "---" for line in lines[1:]):
        raise BuildError(f"{path}: malformed YAML front matter (missing closing ---)")

    try:
        post = frontmatter.loads(text)
    except yaml.YAMLError as error:
        raise BuildError(f"{path}: malformed YAML front matter: {error}") from error

    metadata: dict[str, Any] = post.metadata
    slug = path.stem
    if not SLUG_PATTERN.fullmatch(slug):
        raise BuildError(f"{path}: filename must use a lowercase, hyphenated slug")

    title = metadata.get("title")
    if not isinstance(title, str) or not title.strip():
        raise BuildError(f"{path}: front matter field 'title' must be a non-empty string")

    raw_date = metadata.get("date")
    if isinstance(raw_date, datetime):
        raise BuildError(f"{path}: front matter field 'date' must be a calendar date")
    if isinstance(raw_date, date):
        recipe_date = raw_date
    elif isinstance(raw_date, str):
        try:
            recipe_date = date.fromisoformat(raw_date)
        except ValueError as error:
            raise BuildError(
                f"{path}: front matter field 'date' must use YYYY-MM-DD"
            ) from error
    else:
        raise BuildError(f"{path}: front matter field 'date' must use YYYY-MM-DD")

    description = metadata.get("description")
    if not isinstance(description, str) or not description.strip():
        raise BuildError(
            f"{path}: front matter field 'description' must be a non-empty string"
        )

    raw_tags = metadata.get("tags")
    if not isinstance(raw_tags, list) or any(
        not isinstance(tag, str) or not tag.strip() for tag in raw_tags
    ):
        raise BuildError(f"{path}: front matter field 'tags' must be a list of strings")

    image = metadata.get("image")
    if image is not None:
        if (
            not isinstance(image, str)
            or not image.strip()
            or "\\" in image
            or PurePosixPath(image).is_absolute()
            or ".." in PurePosixPath(image).parts
        ):
            raise BuildError(
                f"{path}: front matter field 'image' must be a relative path inside docs/"
            )
        if not (DOCS_DIR / image).is_file():
            raise BuildError(f"{path}: image file does not exist in docs/: {image}")

    body_html = markdown.markdown(
        post.content,
        extensions=["fenced_code", "tables", "footnotes"],
        output_format="html5",
    )
    return Recipe(
        slug=slug,
        title=title.strip(),
        date=recipe_date,
        description=description.strip(),
        tags=tuple(tag.strip() for tag in raw_tags),
        image=image,
        body_html=body_html,
    )


def render_site(recipes: list[Recipe]) -> dict[Path, str]:
    environment = Environment(
        loader=FileSystemLoader(TEMPLATES_DIR),
        autoescape=select_autoescape(("html", "xml")),
    )
    newest_first = sorted(recipes, key=lambda recipe: recipe.date, reverse=True)

    rendered = {
        DOCS_DIR / f"{recipe.slug}.html": environment.get_template(
            "recipe.html"
        ).render(recipe=recipe)
        for recipe in newest_first
    }
    rendered[DOCS_DIR / "index.html"] = environment.get_template("index.html").render(
        recipes=newest_first
    )
    return rendered


def build_site() -> list[Path]:
    recipe_paths = sorted(RECIPES_DIR.glob("*.md"))
    if not recipe_paths:
        raise BuildError(f"No Markdown recipes found in {RECIPES_DIR}")

    recipes = [parse_recipe(path) for path in recipe_paths]
    rendered = render_site(recipes)

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    for output_path, content in rendered.items():
        output_path.write_text(content, encoding="utf-8")
    return sorted(rendered)


def main() -> int:
    try:
        outputs = build_site()
    except BuildError as error:
        print(f"Recipe site build failed: {error}", file=sys.stderr)
        return 1

    for output_path in outputs:
        print(f"Generated {output_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
