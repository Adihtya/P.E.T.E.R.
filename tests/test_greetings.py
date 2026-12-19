import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import wave

from peter import greetings as g


class Greetings(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.enterContext(patch.object(g, "ROOT", root))
        self.play = self.enterContext(patch.object(g, "play"))
        self.folder = root / "greetings"
        self.folder.mkdir()
        for i, tone in enumerate(g.TONES, 1):
            with wave.open(str(self.folder / (tone + ".wav")), "wb") as wav:
                wav.setparams((1, 2, 24000, 0, "NONE", ""))
                wav.writeframes(bytes([i, 0]))

    def test_exact_selection(self):
        for i, tone in enumerate(g.TONES, 1):
            self.assertEqual(g.greeting(tone).frames[0].samples, bytes([i, 0]))

    def test_explicit_play_only(self):
        with patch("builtins.print"):
            g.main(["friendly"])
        self.play.assert_not_called()
        g.main(["professional", "--play"])
        self.play.assert_called_once_with(g.greeting("professional"))

    def test_no_fallback(self):
        (self.folder / "friendly.wav").unlink()
        for tone in ("friendly", "../professional"):
            with self.assertRaises(g.AdapterError):
                g.greeting(tone)

    def test_link_and_truncation(self):
        path = self.folder / "friendly.wav"
        path.write_bytes(path.read_bytes()[:-1])
        with self.assertRaises(g.AdapterError):
            g.greeting("friendly")
        path.unlink()
        path.symlink_to(self.folder / "professional.wav")
        with self.assertRaises(g.AdapterError):
            g.greeting("friendly")

    def test_offline_never_plays(self):
        with patch.object(g, "verify_offline", return_value=(1, 0.1)) as verify, patch("builtins.print"):
            g.main(["friendly", "--offline"])
            verify.assert_called_once_with(g.greeting("friendly"))
        with patch("sys.stderr"), self.assertRaises(SystemExit):
            g.main(["friendly", "--offline", "--play"])
        self.play.assert_not_called()
