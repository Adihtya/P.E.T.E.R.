from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from peter import apps


class AppTests(TestCase):
    def test_exact_names(self):
        path = Path("/Applications/Visual Studio Code.app")
        with patch.object(apps, "installed", return_value=[path]):
            self.assertEqual(apps.resolve("VS Code"), path)
            for bad in ("VS Code --args", "/Applications/Visual Studio Code.app", "https://bad", "code"):
                with self.assertRaises(apps.AdapterError):
                    apps.resolve(bad)

    def test_duplicate(self):
        with patch.object(apps, "installed", return_value=[Path("/a/Test.app"), Path("/b/Test.app")]):
            with self.assertRaises(apps.AdapterError):
                apps.resolve("test")

    @patch("peter.apps.subprocess.run")
    @patch("peter.apps.identity", return_value=(1,))
    @patch("peter.apps.resolve", return_value=Path("/Applications/Test.app"))
    def test_confirmation_and_verification(self, resolve, identity, run):
        apps.launch("test", lambda _: False)
        run.assert_not_called()
        run.return_value.returncode = 0
        run.return_value.stdout = b"verified"
        self.assertIn("open", apps.launch("test", lambda _: True))
        self.assertEqual(run.call_args.args[0][-1], "/Applications/Test.app")
        run.return_value.stdout = b""
        with self.assertRaises(apps.AdapterError):
            apps.launch("test", lambda _: True)
        identity.side_effect = [(1,), (2,)]
        with self.assertRaises(apps.AdapterError):
            apps.launch("test", lambda _: True)
        self.assertEqual(run.call_count, 2)

    @patch("peter.apps.sys.stdin.isatty", return_value=False)
    def test_no_piped_permission(self, tty):
        self.assertFalse(apps.confirm("Open app?"))
