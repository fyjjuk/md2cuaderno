import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from md2cuaderno.glossary import Glossary
from md2cuaderno.parser import MarkdownParser
from md2cuaderno.plot_engine.base import BasePlotEngine


class _DummyPlotEngine(BasePlotEngine):
    def __init__(self):
        super().__init__()
        self.render_calls = 0

    def render(self, plot_title: str, plot_spec: dict, output_path: str) -> bool:
        self.render_calls += 1
        # Minimal valid 1x1 transparent PNG
        png_bytes = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
            b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01"
            b"\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        Path(output_path).write_bytes(png_bytes)
        return True


class TestMarkdownParser(unittest.TestCase):
    def test_plot_cache_hit_and_xss_sanitization(self):
        with tempfile.TemporaryDirectory() as tmp:
            eng = _DummyPlotEngine()
            parser = MarkdownParser(eng, plots_cache_dir=tmp, glossary=Glossary(None), use_cache=True)

            md = '![Parábola "x" <script>|width=50%;background:red,align=invalid](plot: y = x^2)\n'
            html1 = parser.parse(md)
            html2 = parser.parse(md)

            self.assertEqual(eng.render_calls, 1, "Second identical parse should hit plot cache")
            self.assertIn("plot-align-center", html1)
            self.assertNotIn("background:red", html1)
            self.assertNotIn("<script>", html1)
            self.assertEqual(html1, html2)

    def test_code_and_math_protection(self):
        with tempfile.TemporaryDirectory() as tmp:
            eng = _DummyPlotEngine()
            parser = MarkdownParser(eng, plots_cache_dir=tmp, glossary=Glossary(None))
            md = (
                "Def: Sea $x = 1$.\n\n"
                "```python\n"
                "Def: not a glossary rule\n"
                "x = '$not_math$'\n"
                "```\n"
            )
            html_out = parser.parse(md)
            self.assertIn('class="prefix-definicion"', html_out)
            self.assertIn("$x = 1$", html_out)
            self.assertIn("Def: not a glossary rule", html_out)


if __name__ == "__main__":
    unittest.main()
