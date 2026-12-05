"""Checks of the clipboard helper with fake tools (no Textual, no real clipboard)."""

import subprocess
import unittest

from cui import clipboard as C


class Recorder:
    def __init__(self, fail=()):
        self.calls = []
        self.fail = set(fail)

    def __call__(self, command, **kwargs):
        self.calls.append((command, kwargs["input"]))
        if command[0] in self.fail:
            raise subprocess.CalledProcessError(1, command)


def _which(*present):
    return lambda name: f"/bin/{name}" if name in present else None


class CopyNativeTest(unittest.TestCase):
    def test_macos_uses_pbcopy_with_utf8(self):
        run = Recorder()
        self.assertEqual(C.copy_native("日本語 log", platform="darwin", env={}, which=_which("pbcopy"), run=run), "pbcopy")
        self.assertEqual(run.calls[0], (["pbcopy"], "日本語 log".encode("utf-8")))

    def test_windows_uses_clip_with_utf16_bom(self):
        run = Recorder()
        self.assertEqual(C.copy_native("a\nb", platform="win32", env={}, which=_which("clip"), run=run), "clip")
        command, data = run.calls[0]
        self.assertEqual(command, ["clip"])
        self.assertEqual(data.decode("utf-16"), "a\r\nb")
        self.assertTrue(data.startswith((b"\xff\xfe", b"\xfe\xff")))

    def test_wayland_before_x11(self):
        run = Recorder()
        env = {"WAYLAND_DISPLAY": "wayland-0", "DISPLAY": ":0"}
        got = C.copy_native("x", platform="linux", env=env, which=_which("wl-copy", "xclip"), run=run)
        self.assertEqual(got, "wl-copy")

    def test_falls_through_to_the_next_tool(self):
        run = Recorder(fail={"wl-copy"})
        env = {"WAYLAND_DISPLAY": "wayland-0", "DISPLAY": ":0"}
        got = C.copy_native("x", platform="linux", env=env, which=_which("wl-copy", "xclip"), run=run)
        self.assertEqual(got, "xclip")
        self.assertEqual([c[0][0] for c in run.calls], ["wl-copy", "xclip"])

    def test_wsl_uses_clip_exe(self):
        run = Recorder()
        got = C.copy_native("x", platform="linux", env={}, which=_which("clip.exe"), run=run)
        self.assertEqual(got, "clip.exe")

    def test_no_tool_or_all_failing_gives_none(self):
        self.assertIsNone(C.copy_native("x", platform="linux", env={}, which=_which(), run=Recorder()))
        self.assertIsNone(C.copy_native("x", platform="darwin", env={}, which=_which("pbcopy"), run=Recorder(fail={"pbcopy"})))

    def test_timeout_and_missing_binary_are_survived(self):
        def boom(command, **kwargs):
            raise subprocess.TimeoutExpired(command, 1)

        self.assertIsNone(C.copy_native("x", platform="darwin", env={}, which=_which("pbcopy"), run=boom))

        def gone(command, **kwargs):
            raise FileNotFoundError(command[0])

        self.assertIsNone(C.copy_native("x", platform="darwin", env={}, which=_which("pbcopy"), run=gone))


class PreviewTest(unittest.TestCase):
    def test_preview(self):
        self.assertEqual(C.preview("  first line  \nsecond"), "first line")
        self.assertEqual(C.preview("x" * 100, 10), "x" * 9 + "…")
        self.assertEqual(C.preview("   "), "")


if __name__ == "__main__":
    unittest.main()
