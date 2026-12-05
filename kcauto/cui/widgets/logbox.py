"""Log box: shows kcauto output and the CUI's own messages.

Design notes
  * Keeps its own bounded history (``history``). While the box is hidden (no room in the layout) nothing is written to the RichLog, because a hidden RichLog buffers writes without limit; when it is shown again or the window width changes, it is redrawn from the history (which also recomputes word wrap for the new width).
  * Output lines are coloured by the ANSI colour convention (see ``ansi.py``).
  * Text selection: the log is the one place where text can be selected (``KcautoCui.ALLOW_SELECT`` is off everywhere else,
    and RichLog has no selection of its own, so it is done here). Drag with the left button over the log: the text is
    highlighted and copied to the clipboard when the button is released (the platform's clipboard tool first, see
    ``clipboard.py``, and OSC 52 through ``App.copy_to_clipboard`` as well). The terminal's own copy keys cannot be used,
    because the highlight is drawn by this program and the terminal does not know about it. A plain click clears the
    selection; so do the right button and leaving the log. A drag never counts as a click, so it cannot trigger *apply*.
  * While the box has focus, ↑ ↓ and the paging keys scroll the log; ← returns to the boxes (when the log is below, ↑ at the very top returns too).
    Pressing an arrow key toward the log from the boxes enters the log (see ``KcautoCui.action_move_focus``). Esc still works.
"""

from __future__ import annotations

import time
from collections import deque

from rich.markup import escape
from rich.segment import Segment
from rich.style import Style
from rich.text import Text
from textual import events
from textual.binding import Binding
from textual.strip import Strip
from textual.widgets import RichLog

from .. import clipboard
from .. import logselect as sel
from ..ansi import parse_ansi
from ..i18n import t
from ..runner import LOG_OUTPUT

BUFFER_LINES = 3000
SYSTEM_STYLE = "italic #7f848e"
SELECTION_STYLE = Style(bgcolor="#3d5a80")  # added on top of the line's own colours
REWRAP_DELAY = 0.2  # redraw delay (seconds) when the window is resized, to avoid redrawing continuously while dragging


class LogBox(RichLog, can_focus=True):
    ALLOW_SELECT = False  # Textual's own selection does not work in a RichLog; ours is below

    BINDINGS = [
        Binding("up", "log_arrow(0,-1)", show=False),
        Binding("down", "log_arrow(0,1)", show=False),
        Binding("left", "log_arrow(-1,0)", show=False),
        Binding("right", "log_arrow(1,0)", show=False),
    ]

    # A click that merely gives the log the focus must not apply; the focus arrives on mouse-down, a moment
    # before the click, so only a click on a log that has had the focus for a while counts.
    CLICK_FOCUS_GRACE = 0.4

    def on_focus(self, event: events.Focus) -> None:
        self._focused_at = time.monotonic()

    def on_blur(self, event: events.Blur) -> None:
        self.clear_selection()

    def on_click(self, event: events.Click) -> None:
        if self._suppress_click:  # the release of a drag that selected text
            self._suppress_click = False
            event.stop()
            return
        if event.chain != 1 or not self.has_focus:
            return
        if time.monotonic() - self._focused_at < self.CLICK_FOCUS_GRACE:
            return
        activate = getattr(self.app, "activate_log", None)
        if activate is not None:
            event.stop()
            activate()

    def action_log_arrow(self, dx: int, dy: int) -> None:
        """Arrow keys: leave the log when appropriate by handing over to the App, otherwise scroll the log."""
        leave = getattr(self.app, "log_arrow", None)
        if leave is not None and leave(dx, dy, self.scroll_y <= 0):
            return
        if dy < 0:
            self.scroll_up(animate=False)
        elif dy > 0:
            self.scroll_down(animate=False)

    def __init__(self, **kwargs) -> None:
        super().__init__(
            max_lines=BUFFER_LINES,
            wrap=True,
            markup=False,
            highlight=False,
            auto_scroll=True,
            **kwargs,
        )
        self.history: deque[Text] = deque(maxlen=BUFFER_LINES)
        self._stale = False
        self._rewrap_timer = None
        self._last_width = 0
        self._focused_at = 0.0
        self._anchor: sel.Pos | None = None  # selection: where the drag started ...
        self._head: sel.Pos | None = None  # ... and where it is now
        self._selecting = False
        self._suppress_click = False

    # ------------------------------------------------------------------ #
    # writing
    # ------------------------------------------------------------------ #
    @staticmethod
    def to_text(kind: str, text: str) -> Text:
        if kind == LOG_OUTPUT:
            line = Text(no_wrap=False)
            for chunk, style in parse_ansi(text):
                line.append(chunk, style=style or None)
            return line
        return Text(f"── {text}", style=SYSTEM_STYLE)

    def add(self, kind: str, text: str) -> None:
        line = self.to_text(kind, text)
        self.history.append(line)
        if self._visible():
            self.write(line)
        else:
            self._stale = True

    def plain_lines(self) -> list[str]:
        return [line.plain for line in self.history]

    # ------------------------------------------------------------------ #
    # display / redraw
    # ------------------------------------------------------------------ #
    def _visible(self) -> bool:
        return self.display and self.size.width > 0

    def sync(self) -> None:
        """Call after a layout change: if the box is now visible and its content is stale, redraw from the history."""
        if self._stale and self._visible():
            self._rewrite()

    def _rewrite(self) -> None:
        self.clear_selection()
        self.clear()
        for line in self.history:
            self.write(line)
        self._stale = False
        self._last_width = self.size.width

    def on_resize(self, event) -> None:
        width = event.size.width
        if width <= 0 or width == self._last_width:
            return
        self._last_width = width
        if not self.history:
            return
        if self._rewrap_timer is not None:
            self._rewrap_timer.stop()
        self._rewrap_timer = self.set_timer(REWRAP_DELAY, self._rewrite)

    # ------------------------------------------------------------------ #
    # text selection (left-button drag) and copy
    # ------------------------------------------------------------------ #
    def _pos_at(self, event: events.MouseEvent) -> sel.Pos | None:
        """Displayed line and cell column under the pointer (may lie outside the box while dragging)."""
        if not self.lines:
            return None
        origin = self.content_region.offset - self.region.offset  # padding / border of the box itself
        scroll_x, scroll_y = self.scroll_offset
        return scroll_y + event.y - origin.y, scroll_x + event.x - origin.x

    def has_selection(self) -> bool:
        return not sel.is_empty(self._anchor, self._head)

    def clear_selection(self) -> bool:
        """Drop the selection; True when there was one (the right button then does only this)."""
        had = self.has_selection()
        self._anchor = self._head = None
        self._selecting = False
        if had:
            self.refresh()
        return had

    def selected_text(self) -> str:
        if not self.has_selection():
            return ""
        out: list[str] = []
        for index in sel.line_range(self._anchor, self._head):  # type: ignore[arg-type]
            if index >= len(self.lines):
                break
            strip = self.lines[index]
            span = sel.span_for_line(self._anchor, self._head, index, strip.cell_length)
            out.append(strip.crop(*span).text.rstrip() if span else "")
        return "\n".join(out).rstrip("\n")

    def on_mouse_down(self, event: events.MouseDown) -> None:
        if event.button != 1:
            return
        self._suppress_click = False
        pos = self._pos_at(event)
        if pos is None:
            return
        pos = sel.clamp(pos, len(self.lines))
        if self.has_selection():
            self.refresh()
        self._anchor = self._head = pos
        self._selecting = True
        self.capture_mouse()  # keep getting the movement when the pointer leaves the box

    def on_mouse_move(self, event: events.MouseMove) -> None:
        if not self._selecting:
            return
        pos = self._pos_at(event)
        if pos is None:
            return
        origin_y = self.content_region.y - self.region.y
        if event.y - origin_y < 0:  # dragging above / below the box scrolls it
            self.scroll_up(animate=False)
        elif event.y - origin_y >= self.content_region.height:
            self.scroll_down(animate=False)
        self._head = sel.clamp(pos, len(self.lines))
        self.refresh()

    def on_mouse_up(self, event: events.MouseUp) -> None:
        if not self._selecting:
            return
        self._selecting = False
        self.release_mouse()
        if not self.has_selection():
            self._anchor = self._head = None  # a plain click: nothing selected
            return
        self._suppress_click = True  # the Click that follows this release is the end of a drag
        self._copy_selection()

    def _copy_selection(self) -> None:
        """Copy with the platform's clipboard tool and, as well, with OSC 52 (the only way over ssh).

        OSC 52 can fail silently, so the message says which route is certain and shows what was copied: a clipboard
        that still holds something older is then easy to recognise. An error here must never take the program down.
        """
        try:
            text = self.selected_text()
            if not text:
                return
            native = clipboard.copy_native(text)
            osc = False
            copy = getattr(self.app, "copy_to_clipboard", None)
            if copy is not None:
                try:
                    copy(text)
                    osc = True
                except Exception:  # noqa: BLE001  (a driver without clipboard support)
                    osc = False
            lines = text.count("\n") + 1
            # a toast reads its text as markup, and log lines may hold [brackets]
            shown = escape(clipboard.preview(text))
            if native:
                message = (
                    t("Copied 1 line: {what}", what=shown)
                    if lines == 1
                    else t("Copied {n} lines: {what}", n=lines, what=shown)
                )
                self.notify(message, timeout=3)
            elif osc:
                self.notify(
                    t(
                        "Sent {n} lines to the terminal clipboard (OSC 52): {what}\n"
                        "If pasting gives something else, the terminal ignores it; hold Shift while dragging to use its own selection.",
                        n=lines,
                        what=shown,
                    ),
                    severity="warning",
                    timeout=8,
                )
            else:
                self.notify(
                    t("Could not reach the clipboard; hold Shift while dragging to use the terminal's own selection"),
                    severity="error",
                    timeout=8,
                )
        except Exception as exc:  # noqa: BLE001
            self.notify(f"{type(exc).__name__}: {exc}", severity="error", timeout=8)

    def render_line(self, y: int) -> Strip:
        strip = super().render_line(y)
        if not self.has_selection():
            return strip
        scroll_x, scroll_y = self.scroll_offset
        width = strip.cell_length
        span = sel.span_for_line(self._anchor, self._head, scroll_y + y, width + scroll_x)
        if span is None:
            return strip
        start, end = max(0, span[0] - scroll_x), min(width, span[1] - scroll_x)
        if end <= start:
            return strip
        middle = Strip(
            [
                Segment(seg.text, (seg.style + SELECTION_STYLE) if seg.style else SELECTION_STYLE, seg.control)
                for seg in strip.crop(start, end)
            ]
        )
        return Strip.join([strip.crop(0, start), middle, strip.crop(end, width)])
