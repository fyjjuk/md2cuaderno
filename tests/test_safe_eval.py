import unittest

import numpy as np

from md2cuaderno.plot_engine.expression_parser import ExpressionParser
from md2cuaderno.plot_engine.safe_eval import UnsafeExpressionError, safe_eval_math


class TestSafeEval(unittest.TestCase):
    def test_basic_arithmetic_and_numpy(self):
        self.assertAlmostEqual(safe_eval_math("2 + 3 * 4"), 14.0)
        self.assertAlmostEqual(safe_eval_math("sin(pi / 2)"), 1.0, places=6)
        xs = np.array([0.0, 1.0, 2.0])
        ys = safe_eval_math("x**2 + 1", {"x": xs})
        np.testing.assert_allclose(ys, np.array([1.0, 2.0, 5.0]))

    def test_blocks_code_injection(self):
        payloads = [
            "__import__('os').system('echo hacked')",
            "().__class__.__base__.__subclasses__()",
            "(lambda x: x)(1)",
            "[x for x in range(10)]",
            "open('/etc/passwd')",
            "eval('1+1')",
            "2 ** 100000",
        ]
        for payload in payloads:
            with self.subTest(payload=payload):
                with self.assertRaises(UnsafeExpressionError):
                    safe_eval_math(payload)

    def test_expression_parser_rejects_unsafe_latex(self):
        spec = ExpressionParser.parse_dynamic_math("y = __import__('os').system('id')", is_3d_hint=False)
        self.assertIsNone(spec)

    def test_expression_parser_valid_2d_and_3d(self):
        spec_2d = ExpressionParser.parse_dynamic_math(r"y = x^2 - 1", is_3d_hint=False)
        self.assertIsNotNone(spec_2d)
        self.assertEqual(spec_2d["type"], "explicit_2d")
        self.assertAlmostEqual(spec_2d["fn_y"](3.0), 8.0)

        spec_3d = ExpressionParser.parse_dynamic_math(r"r(t) = (\cos t, \sin t, t)", is_3d_hint=True)
        self.assertIsNotNone(spec_3d)
        self.assertEqual(spec_3d["type"], "parametric_3d")


if __name__ == "__main__":
    unittest.main()
