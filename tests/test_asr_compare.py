from unittest import TestCase
from unittest.mock import Mock, patch

from peter.asr_compare import HELD_OUT, Result, evaluate, rank
from peter.asr_eval import CASES
from peter.asr_scores import words
from peter.contracts import AudioFrame, AudioUtterance, Transcript
from peter.recognition import LocalRecognizer, SCRIPT_PROMPT


class ComparisonTests(TestCase):
    def test_holdout_is_fresh(self):
        dev = {tuple(words(p)) for _, _, phrases in CASES.values() for p in phrases}
        fresh = [tuple(words(p)) for cases in HELD_OUT.values() for p in cases]
        self.assertEqual(len(set(fresh)), 10)
        self.assertTrue(dev.isdisjoint(fresh))

    def test_rank_prefers_edits_then_matches_then_latency(self):
        def row(errors, ms):
            return Result("a b", "", ms, errors, 2)
        self.assertLess(rank([row(1, 900)]), rank([row(2, 100)]))
        self.assertLess(rank([row(0, 900), row(2, 900)]), rank([row(1, 100)] * 2))
        self.assertLess(rank([row(0, 100)]), rank([row(0, 200)]))

    @patch("peter.asr_compare.synthesize")
    def test_paired_audio(self, synth):
        engines = {"hi": Mock(), "auto": Mock()}
        for engine in engines.values():
            engine.transcribe.return_value = Transcript("समय")
        rows = evaluate(["समय"], engines)
        synth.assert_called_once_with("समय", "Lekha")
        for name, engine in engines.items():
            engine.transcribe.assert_called_once_with(synth.return_value)
            self.assertEqual(rows[name][0].edits, 0)

    @patch("peter.recognition.preflight", return_value=("cli", "model"))
    @patch("peter.recognition._run", return_value=b"ok")
    def test_prompt_is_opt_in(self, run, preflight):
        audio = AudioUtterance((AudioFrame(b"ab"),))
        LocalRecognizer("hi").transcribe(audio)
        self.assertNotIn("--prompt", run.call_args.args[0])
        LocalRecognizer("auto", devanagari=True).transcribe(audio)
        command = run.call_args.args[0]
        self.assertEqual(command[command.index("--prompt")+1], SCRIPT_PROMPT)
        self.assertEqual(command[command.index("-l")+1], "auto")

    def test_model_comparison_uses_new_references(self):
        from peter.asr_models_eval import FRESH
        prior = {tuple(words(p)) for _, _, seq in CASES.values() for p in seq}
        prior.update(tuple(words(p)) for seq in HELD_OUT.values() for p in seq)
        fresh = [tuple(words(p)) for seq in FRESH.values() for p in seq]
        self.assertEqual(set(FRESH), set(CASES))
        self.assertEqual(len(set(fresh)), 15)
        self.assertTrue(prior.isdisjoint(fresh))

    @patch("peter.asr_models_eval.backend")
    def test_invalid_utf8_counts_as_full_deletion(self, backend):
        from peter.asr_models_eval import measure
        from peter.errors import AdapterError

        error = AdapterError("failed")
        error.__cause__ = UnicodeDecodeError("utf-8", b"\xeb ", 0, 1, "invalid continuation")
        backend.return_value.transcribe.side_effect = error
        audio = AudioUtterance((AudioFrame(b"ab"),))
        row, _ = measure("base", "hi", "दिन बताओ", audio)
        self.assertEqual((row.edits, row.words), (2, 2))
        self.assertIn("no usable text", row.text)
        backend.return_value.transcribe.side_effect = AdapterError("runtime missing")
        with self.assertRaises(AdapterError):
            measure("base", "hi", "दिन बताओ", audio)
