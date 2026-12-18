from threading import Thread
from unittest import TestCase

from peter.cancellation import TurnToken
from peter.errors import OperationCancelled


class CancellationTests(TestCase):
    def test_signal_is_sticky_and_scoped(self):
        first, second = TurnToken(), TurnToken()
        first.checkpoint()
        for _ in range(2):
            first.cancel()
            with self.assertRaises(OperationCancelled):
                first.checkpoint()
            second.checkpoint()

    def test_cross_thread_signal(self):
        token = TurnToken()
        worker = Thread(target=token.cancel)
        worker.start()
        worker.join(timeout=2)
        self.assertFalse(worker.is_alive())
        with self.assertRaises(OperationCancelled):
            token.checkpoint()
