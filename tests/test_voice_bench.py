import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from peter import voice_bench as bench
from peter.contracts import AudioFrame


class BenchTests(unittest.TestCase):
    def test_missing_consent(self):
        with patch("sys.stderr"), patch.object(bench, "prepare") as read:
            with self.assertRaises(SystemExit):
                bench.main(["stream", "--reference", "test"])
            read.assert_not_called()

    def test_first_and_total(self):
        backend = Mock()
        backend.synthesize.return_value = (AudioFrame(bytes(10), 24000) for _ in range(2))
        with patch.object(bench, "perf_counter", side_effect=[1, 1.5, 3]):
            frames, first, total = bench.measure(backend, "test", True)
        backend.synthesize.assert_called_once_with("test", stream=True)
        self.assertEqual((len(frames), first, total), (2, .5, 2))

    def test_reject_bad_audio(self):
        for outputs in ([], [AudioFrame(bytes(2))], [AudioFrame(bytes(480002), 24000)]):
            backend = Mock()
            backend.synthesize.return_value = (x for x in outputs)
            with self.assertRaises(bench.AdapterError):
                bench.measure(backend, "test", False)

    def test_stream_is_opt_in(self):
        backend = bench.QwenReference.__new__(bench.QwenReference)
        backend.model = Mock()
        backend.token = bench.TurnToken()
        backend.audio = backend.transcript = None
        for stream in (False, True):
            audio = SimpleNamespace(ndim=1, tolist=lambda: [0., .25])
            result = SimpleNamespace(sample_rate=24000, audio=audio)
            backend.model.generate.return_value = (x for x in [result])
            kwargs = {"stream": True} if stream else {}
            self.assertEqual(len(list(backend.synthesize("test", **kwargs))), 1)
            options = backend.model.generate.call_args.kwargs
            self.assertIs(options["stream"], stream)
            self.assertEqual(options["streaming_interval"], .32)
        backend.close()
        with self.assertRaises(bench.AdapterError):
            list(backend.synthesize("test"))
