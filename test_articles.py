"""Render contributed markdown the way the build does. Needs Quarto."""
import shutil
import unittest

from export import ROOT, articles, render

BIB = ROOT / "collection/references.bib"


@unittest.skipUnless(shutil.which("quarto"), "Quarto unavailable")
class TestArticles(unittest.TestCase):
    def test_citations_math_and_notes(self):
        html = render("Lead $x^2$ [@hayes2016].\n\n## Keeper’s notes\n\nNote.", BIB)
        self.assertIn("<math", html)
        self.assertIn('id="keepers-notes"', html)
        self.assertIn("<h2>References</h2>", html)
        self.assertNotIn("<h1", html)

    def test_raw_html_and_script_links(self):
        self.assertIn("&lt;script&gt;", render("<script>alert(1)</script>", BIB))
        with self.assertRaisesRegex(ValueError, "scripts"):
            render("[x](javascript:alert(1))", BIB)

    def test_unknown_citation_fails(self):
        with self.assertRaises(Exception):
            render("[@nobody1999]", BIB)

    def test_collection(self):
        result = articles(ROOT / "collection")
        for key, article in result["animals"].items():
            with self.subTest(animal=key):
                self.assertTrue(article["lead"].startswith("<p>"))
                self.assertNotIn("<section", article["lead"])
                self.assertNotIn("<section", article["intro"])
                self.assertTrue(article["body"].startswith("<section"))


if __name__ == "__main__":
    unittest.main()
