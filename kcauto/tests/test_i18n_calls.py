"""Regression: ``t(text, **fmt)`` already has a parameter called ``text``; a format field of that name crashes the call."""

import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "cui"


class TranslationCallsTest(unittest.TestCase):
    def test_no_format_field_named_text_or_fmt(self):
        bad = []
        for path in sorted(ROOT.rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "t":
                    for kw in node.keywords:
                        if kw.arg in ("text", "fmt"):
                            bad.append(f"{path.name}:{node.lineno} t(..., {kw.arg}=...)")
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
