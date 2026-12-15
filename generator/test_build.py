import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from build import BuildError, DOCS_DIR, parse_recipe, render_site


class ParseRecipeTests(unittest.TestCase):
    def parse_text(self, text: str) -> None:
        with TemporaryDirectory() as temporary_directory:
            recipe_path = Path(temporary_directory) / "sample-recipe.md"
            recipe_path.write_text(text, encoding="utf-8")
            parse_recipe(recipe_path)

    def test_missing_front_matter_fails_with_clear_error(self) -> None:
        with self.assertRaisesRegex(BuildError, "missing YAML front matter"):
            self.parse_text("# Recipe\n\nIngredients")

    def test_malformed_front_matter_fails_with_clear_error(self) -> None:
        with self.assertRaisesRegex(BuildError, "malformed YAML front matter"):
            self.parse_text("---\ntitle: [\n---\nRecipe body")

    def test_title_is_html_escaped_in_rendered_page(self) -> None:
        with TemporaryDirectory() as temporary_directory:
            recipe_path = Path(temporary_directory) / "sample-recipe.md"
            recipe_path.write_text(
                '---\ntitle: "<script>alert(1)</script>"\n'
                "date: 2026-01-01\n"
                'description: "Test description"\ntags: []\n---\nBody\n',
                encoding="utf-8",
            )
            recipe = parse_recipe(recipe_path)

        page = render_site([recipe])[DOCS_DIR / "sample-recipe.html"]
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)


if __name__ == "__main__":
    unittest.main()
