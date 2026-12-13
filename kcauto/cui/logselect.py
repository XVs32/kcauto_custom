"""Pure helpers for selecting text in the log box (no Textual here, so they can be tested alone).

A position is ``(line, col)``: ``line`` is the index of a displayed (already word-wrapped) line, ``col`` a cell column.
A selection runs from the anchor to the head, both cells included, like dragging over text in a terminal.
"""

from __future__ import annotations

Pos = tuple[int, int]
Span = tuple[int, int]  # half-open cell range [start, end)


def normalize(anchor: Pos, head: Pos) -> tuple[Pos, Pos]:
    """Return the two ends in reading order (the user may drag backwards)."""
    return (anchor, head) if anchor <= head else (head, anchor)


def is_empty(anchor: Pos | None, head: Pos | None) -> bool:
    """A click without movement selects nothing."""
    return anchor is None or head is None or anchor == head


def span_for_line(
    anchor: Pos | None, head: Pos | None, line: int, width: int
) -> Span | None:
    """The selected cell range of displayed line ``line`` (``width`` cells long), or None when it has none."""
    if is_empty(anchor, head):
        return None
    (l0, c0), (l1, c1) = normalize(anchor, head)  # type: ignore[arg-type]
    if line < l0 or line > l1:
        return None
    start = c0 if line == l0 else 0
    end = c1 + 1 if line == l1 else width
    start, end = max(0, start), min(width, end)
    return (start, end) if end > start else None


def line_range(anchor: Pos, head: Pos) -> range:
    """Indexes of all lines the selection touches."""
    (l0, _), (l1, _) = normalize(anchor, head)
    return range(l0, l1 + 1)


def clamp(pos: Pos, line_count: int) -> Pos:
    """Keep a position inside the buffer (dragging outside the box gives negative or too large values)."""
    line, col = pos
    return max(0, min(line, max(0, line_count - 1))), max(0, col)
