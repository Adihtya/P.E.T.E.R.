"""Use pipes and offline AVFoundation only."""
import os
from pathlib import Path
import sys
from unittest import TestCase, skipUnless
from unittest.mock import patch

from peter import stream_player as sp
from peter.errors import OperationCancelled


class StreamTests(TestCase):
    def test_cancelled_before_launch(self):
        token = sp.TurnToken()
        token.cancel()
        with patch.object(sp.subprocess, "Popen") as spawn:
            with self.assertRaises(OperationCancelled):
                sp.render(Path("unused"), iter(()), token)
            spawn.assert_not_called()

    def test_bad_ack(self):
        with patch.object(sp.select, "select", side_effect=[([], [2], []), ([3], [], [])]), \
                patch.object(sp.os, "write", return_value=6), patch.object(sp.os, "read", return_value=b""):
            with self.assertRaisesRegex(sp.AdapterError, "acknowledgement"):
                sp.exchange(2, 3, bytes(2), sp.TurnToken())

    def test_stalled_pipe(self):
        with patch.object(sp, "monotonic", side_effect=[0, 7]):
            with self.assertRaisesRegex(sp.AdapterError, "timed out"):
                sp.exchange(2, 3, bytes(2), sp.TurnToken())

    def test_partial_writes(self):
        sent = bytearray()
        def write(fd, data):
            sent.extend(data[:2])
            return 2
        with patch.object(sp.select, "select", side_effect=lambda r,w,x,t:
                          ([], w, []) if w else (r, [], [])), \
                patch.object(sp.os, "write", side_effect=write), \
                patch.object(sp.os, "read", return_value=b"\x01"):
            sp.exchange(2, 3, b"abcd", sp.TurnToken())
        self.assertEqual(sent, b"\x04\x00\x00\x00abcd")


@skipUnless(sys.platform == "darwin" and os.getenv("PETER_TEST_RENDER") == "1",
            "requires macOS offline rendering")
class NativeStreamTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.binary = cls.enterClassContext(sp.compile_player())

    def test_first_render_before_next_chunk_and_partial_tail(self):
        data = b"\x01\x00\xff\xff" * 3840
        tail = b"\x02\x00"
        with patch.object(sp, "exchange", wraps=sp.exchange) as exchange:
            def chunks():
                yield sp.AudioFrame(data, 24000)
                self.assertEqual(exchange.call_count, 1)
                yield sp.AudioFrame(tail, 24000)
            result = sp.render(self.binary, chunks(), sp.TurnToken())
        self.assertEqual(result.pcm, data + tail)
        self.assertEqual(result.samples, 7681)
        self.assertLess(result.first_ack, result.elapsed)

    def test_cancel_between_chunks(self):
        token = sp.TurnToken()
        def chunks():
            yield sp.AudioFrame(bytes(2000), 24000)
            token.cancel()
            yield sp.AudioFrame(bytes(100), 24000)
        with self.assertRaises(OperationCancelled):
            sp.render(self.binary, chunks(), token)

    def test_invalid_audio(self):
        for samples in ([], [sp.AudioFrame(bytes(4))], [sp.AudioFrame(bytes(15362), 24000)],
                        [sp.AudioFrame(b"\xff\x7f", 24000)]):
            with self.assertRaises(sp.AdapterError):
                sp.render(self.binary, iter(samples), sp.TurnToken())

    def test_drain_more_than_queue_capacity_and_exit_cleanly(self):
        frames = [sp.AudioFrame(b"\x20\x00\x01\x00" * 3840, 24000)] * 7
        frames.append(sp.AudioFrame(bytes(7680), 24000))
        result = sp.render(self.binary, iter(frames), sp.TurnToken())
        self.assertEqual(result.samples, 57600)
        self.assertEqual(result.pcm, b"".join(f.samples for f in frames))

class ClockTests(TestCase):
    def test_buffered_time_offsets_late_packet(self):
        clock = sp.PlaybackClock()
        clock.accept(10, .32)
        clock.accept(10.1, .32)
        clock.accept(10.6, .32)
        self.assertEqual(clock.gap, 0)
        clock.accept(11, .1)
        clock.accept(11.2, .1)
        self.assertAlmostEqual(clock.gap, .14)
