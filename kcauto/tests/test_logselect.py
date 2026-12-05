"""Pure-Python checks of the log selection helpers (no Textual needed)."""

import unittest

from cui import logselect as S


class SpanTest(unittest.TestCase):
    def test_click_without_movement_selects_nothing(self):
        self.assertTrue(S.is_empty((3, 4), (3, 4)))
        self.assertIsNone(S.span_for_line((3, 4), (3, 4), 3, 20))
        self.assertTrue(S.is_empty(None, (1, 1)))

    def test_single_line_includes_both_end_cells(self):
        self.assertEqual(S.span_for_line((2, 3), (2, 6), 2, 20), (3, 7))

    def test_backwards_drag_is_the_same_selection(self):
        self.assertEqual(S.normalize((5, 9), (2, 1)), ((2, 1), (5, 9)))
        self.assertEqual(S.span_for_line((5, 9), (2, 1), 2, 20), (1, 20))
        self.assertEqual(S.span_for_line((5, 9), (2, 1), 5, 30), (0, 10))

    def test_middle_lines_are_whole(self):
        self.assertEqual(S.span_for_line((1, 4), (3, 2), 2, 17), (0, 17))

    def test_outside_the_range(self):
        self.assertIsNone(S.span_for_line((1, 4), (3, 2), 0, 10))
        self.assertIsNone(S.span_for_line((1, 4), (3, 2), 4, 10))

    def test_empty_line_in_the_middle_has_no_span(self):
        self.assertIsNone(S.span_for_line((1, 0), (3, 0), 2, 0))

    def test_span_is_clamped_to_the_line(self):
        self.assertEqual(S.span_for_line((0, 2), (0, 99), 0, 10), (2, 10))
        self.assertIsNone(S.span_for_line((0, 50), (0, 60), 0, 10))

    def test_line_range(self):
        self.assertEqual(list(S.line_range((4, 0), (2, 3))), [2, 3, 4])

    def test_clamp(self):
        self.assertEqual(S.clamp((-3, -1), 10), (0, 0))
        self.assertEqual(S.clamp((50, 7), 10), (9, 7))
        self.assertEqual(S.clamp((5, 2), 0), (0, 2))


if __name__ == "__main__":
    unittest.main()
