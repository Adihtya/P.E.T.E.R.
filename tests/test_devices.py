import json
import subprocess
from unittest import TestCase
from unittest.mock import patch

from peter.devices import describe, discover
from peter.errors import AdapterError


class DeviceTests(TestCase):
    def setUp(self):
        self.row = dict(name="USB", direction="input", default=True,
                        channels=1, current=[48000], ranges=[[44100, 48000]])

    @patch("peter.devices.subprocess.run")
    def test_shared_name_preserves_direction(self, run):
        output = dict(self.row, direction="output", default=False, channels=2)
        run.return_value.stdout = json.dumps([self.row, output])
        lines = discover()
        self.assertEqual(len(lines), 2)
        self.assertIn("input (default): USB | 1 ch", lines[0])
        self.assertIn("output: USB | 2 ch", lines[1])
        self.assertIn("44100-48000 Hz", lines[0])

    def test_no_visible_devices(self):
        self.assertIn("No audio endpoints visible", describe([])[0])

    def test_unknown_rate_and_untrusted_name(self):
        line = describe([dict(self.row, name="a\n\x1b", ranges=[])])[0]
        self.assertIn("a??", line)
        self.assertIn("unknown", line)

    @patch("peter.devices.subprocess.run", side_effect=FileNotFoundError)
    def test_missing_compiler(self, run):
        with self.assertRaisesRegex(AdapterError, "Swift"):
            discover()

    @patch("peter.devices.subprocess.run")
    def test_invalid_probe_result_and_timeout(self, run):
        for result in [subprocess.TimeoutExpired("probe", 10),
                       subprocess.CompletedProcess([], 0, stdout=b"invalid")]:
            run.side_effect = [None, result]
            with self.assertRaisesRegex(AdapterError, "inventory"):
                discover()
