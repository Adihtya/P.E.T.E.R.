from unittest import TestCase

from peter.errors import InvalidStateError
from peter.state import AssistantState as S, StateMachine


class StateTests(TestCase):
    def test_voice_and_text(self):
        machine = StateMachine()
        self.assertIs(machine.state, S.IDLE)
        for middle in [(), (S.TRANSCRIBING,)]:
            for state in (S.LISTENING, *middle, S.THINKING, S.SPEAKING, S.IDLE):
                machine.transition(state)
                self.assertIs(machine.state, state)

    def test_invalid_preserves_state(self):
        machine = StateMachine()
        for current in [S.LISTENING, S.THINKING]:
            machine.transition(current)
            for target in (S.EXECUTING, S.CONFIRMING, current):
                with self.assertRaises(InvalidStateError):
                    machine.transition(target)
                self.assertIs(machine.state, current)

    def test_terminal(self):
        machine = StateMachine()
        machine.transition(S.STOPPED)
        for target in S:
            with self.assertRaises(InvalidStateError):
                machine.transition(target)

    def test_recovery(self):
        path = (S.LISTENING, S.TRANSCRIBING, S.THINKING, S.SPEAKING)
        for length in range(1, 5):
            for recovery in (S.CANCELLING, S.ERROR):
                machine = StateMachine()
                for target in (*path[:length], recovery, S.IDLE):
                    machine.transition(target)
                self.assertIs(machine.state, S.IDLE)
