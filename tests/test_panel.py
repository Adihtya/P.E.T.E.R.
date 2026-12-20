import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from unittest import TestCase, skipUnless
from unittest.mock import patch

from peter import panel
from peter.memory import Preferences


class PanelTests(TestCase):
    def test_code_is_single_use(self):
        with patch.object(panel.secrets, "token_hex", side_effect=["abcdef", "123456"]), \
                patch.object(panel.simpledialog, "askstring", return_value="abcdef"):
            self.assertTrue(panel.confirm(None, "Open app?"))
            self.assertFalse(panel.confirm(None, "Open app?"))
            self.assertFalse(panel.confirm(None, "unsafe\ntext"))

    def test_cancel_audio(self):
        with patch.object(panel, "capture") as mic, patch.object(panel.subprocess, "run") as run:
            self.assertIsNone(panel.dictate(lambda _: False))
            panel.speak("Hello", lambda _: False)
            panel.speak("x" * 241, lambda _: True)
            mic.assert_not_called()
            run.assert_not_called()

    def test_speech_uses_pipe(self):
        with patch.object(panel.subprocess, "run") as run:
            panel.speak("Example", lambda _: True)
            self.assertEqual(run.call_args.kwargs["input"], b"Example")
            self.assertNotIn("Example", run.call_args.args[0])

    @skipUnless(os.getenv("PETER_TEST_PANEL") == "1", "Requires a Mac desktop")
    def test_window(self):
        root = panel.tk.Tk()
        self.addCleanup(root.destroy)
        p = panel.Panel(root)
        self.addCleanup(p.ned.close)
        p.peter.store = Preferences(Path(self.enterContext(TemporaryDirectory())) / "test.db")

        def settle():
            end = time.monotonic() + 45
            while p.busy and time.monotonic() < end:
                root.update()
                time.sleep(.02)
            self.assertFalse(p.busy)

        root.update()
        self.assertGreater(p.listing.size(), 0)
        p.draft("Once upon a time")
        p.send()
        settle()
        self.assertTrue(p.ned.running)
        self.assertTrue(p.last)
        p.toggle()
        self.assertFalse(p.ned.running)
        self.assertEqual(p.log.get("1.0", "end").count(p.last), 1)
        with patch.object(panel.simpledialog, "askstring", return_value=None), \
                patch.object(panel, "capture") as mic, patch.object(panel.subprocess, "run") as run:
            p.record()
            settle()
            p.play()
            settle()
            p.listing.selection_set(0)
            p.launch()
            settle()
            p.draft("Remember my color is blue")
            p.send()
            settle()
            self.assertFalse(p.peter.store.path.exists())
            self.assertIn("Cancelled", p.last)
            mic.assert_not_called()
            run.assert_not_called()
        p.clear()
        self.assertFalse(p.peter.chat.history)
        self.assertFalse(p.last)

    def test_launcher_and_no_overwrite(self):
        from peter.install_panel import install
        with TemporaryDirectory() as tmp:
            dest = Path(tmp) / "Peter.app"
            install(dest)
            self.assertTrue(os.access(dest / "Contents/MacOS/Peter", os.X_OK))
            with self.assertRaises(FileExistsError):
                install(dest)

    def test_ready_marker_only_once(self):
        from peter.capture import capture
        from unittest.mock import Mock

        def simulate(command, *args, **kw):
            if "--panel" in command:
                Path(command[0]).with_name("ready").touch()
                kw["poll"]()
                kw["poll"]()
                return (8000).to_bytes(4, "little") + bytes(16000)
            return b""

        ready = Mock()
        with patch("peter.capture._run", side_effect=simulate):
            capture(1, consent=True, ready=ready)
        ready.assert_called_once_with()
