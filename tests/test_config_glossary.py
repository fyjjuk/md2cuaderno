import tempfile
import unittest
from pathlib import Path

from md2cuaderno.config import NotebookProfile
from md2cuaderno.glossary import Glossary, PrefixRule


class TestConfigAndGlossary(unittest.TestCase):
    def test_load_default_profile(self):
        profile = NotebookProfile("profiles/justus_2caras.json")
        self.assertTrue(profile.ink_blue_hex.startswith("#"))
        self.assertGreaterEqual(len(profile.molds), 2)
        m1 = profile.get_mold(1)
        m2 = profile.get_mold(2)
        m3 = profile.get_mold(3)
        self.assertEqual(m1.page_index, m3.page_index)
        self.assertNotEqual(m1.top_mm, m2.top_mm)

    def test_set_noise_intensity_public_api(self):
        profile = NotebookProfile("profiles/justus_2caras.json")
        profile.set_noise_intensity("off")
        self.assertFalse(profile.noise.enabled)
        profile.set_noise_intensity("high")
        self.assertTrue(profile.noise.enabled)
        self.assertEqual(profile.noise.intensity, "high")
        with self.assertRaises(ValueError):
            profile.set_noise_intensity("extreme")

    def test_glossary_longest_prefix_and_css_sanitization(self):
        g = Glossary(None)
        g.rules = [
            PrefixRule(prefix="N:", name="negro", color="#111827"),
            PrefixRule(prefix="Nota:", name="nota", color="red; background: url(http://evil)", border_left="2px solid #dc2626; evil:1"),
        ]
        matched = g.match_line("  Nota: texto de prueba")
        self.assertIsNotNone(matched)
        self.assertEqual(matched.name, "nota")

        css = g.generate_css()
        self.assertNotIn("url(", css)
        self.assertNotIn("evil", css)

    def test_glossary_save_and_reload(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "glossary.json")
            g = Glossary(None)
            g.save(path)
            g2 = Glossary(path)
            self.assertEqual(len(g.rules), len(g2.rules))


if __name__ == "__main__":
    unittest.main()
