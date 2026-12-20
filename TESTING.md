# Verification

From the repository root use `python3 -B -m unittest discover -s tests -v`. Add `-p 'test_core.py'` for a focused run. Use synthetic fixtures only. Reproduce failures before fixes and keep assertions.

Smoke test with `printf 'Hi\nopen Safari\n/quit\n' | python3 -B -m peter`. Expect greeting, fallback and clean exit. Record Python version, input, repetitions and units for benchmarks. Never extrapolate voice latency from terminal timings.

## M6A

Run `python3 -B -m unittest discover -s tests -p test_voice_turn.py`.
The tests mock recording, recognition, synthesis and playback. For the local
integration check use the README voice_turn command without --live under
/usr/bin/time -l. Require both normalized greeting matches and an offline
render count equal to generated PCM length. The Samantha input fixture uses
a temporary WAV. The generated reply stays in memory. Live mode requires
fresh consent and is excluded from automated tests.

## M2F synthetic measurements on macOS

Run from the project root. The memory command reports process peak RSS in bytes on macOS, including the interpreter. It runs separately from the timing test.

```sh
python3 -B -m timeit -n 100000 -r 5 -s 'from peter.core import Assistant, basic_reply; a = Assistant(lambda: "Hi", basic_reply, lambda text: None)' 'a.turn()'
python3 -B -c 'import resource
from peter.core import Assistant,basic_reply
a=Assistant(lambda:"Hi",basic_reply,lambda text:None)
for _ in range(100000): a.turn()
print(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)'
```

The integration suite simulates recognition with synthetic silence and a mock transcript. It checks cancellation while a worker waits, silent responses, terminal-only quit, missing recognition and CLI behavior.

## M3A optional native check

On macOS with Apple Swift command line tools, run `PETER_TEST_SWIFT=1 python3 -B -m unittest discover -s tests -v`. Check that test_native_pcm_round_trip ran. Without opt-in or the toolchain it skips. Compilation can take longer on a cold cache. Only synthetic samples enter the temporary WAV. The test never records or plays sound.

## M3B device inventory

Run `python3 -B -m unittest discover -s tests -p test_devices.py -v` for synthetic tests. Separately compare `python3 -B -m peter.devices` with `system_profiler SPAudioDataType` in a device-visible macOS terminal. Compare directions, defaults, channels and current rates. Only the probe lists nominal rate ranges. Avoid saving personal device names.

## M3C synthetic capture

Run `PETER_TEST_SWIFT=1 python3 -B -m unittest discover -s tests -p test_capture.py -v`. The native synthetic branch bypasses permissions and the microphone. Failure exits simulate denial and device errors. After explicit consent only, use the README diagnostic and verify byte count equals twice the rate times seconds. Check the microphone indicator clears. Never commit recordings.

## M3D synthetic benchmark

Run `python3 -B -m unittest discover -s tests -p test_resample.py -v`. The tone tests measure the middle 1,400 of 1,600 output samples to exclude edges. Reproduce the timing with a synthetic 48 kHz mono byte pattern. Each duration runs once.

```sh
python3 -B - <<'PY'
from time import perf_counter
from peter.contracts import AudioFrame
from peter.resample import prepare_audio
for seconds in (1, 30):
    source = AudioFrame(bytes(range(256)) * (375 * seconds), 48000)
    start = perf_counter()
    frames = prepare_audio(source).frames
    print(seconds, perf_counter() - start, len(frames), sum(len(f.samples) for f in frames))
PY
```

## M3E playback

Run `PETER_TEST_RENDER=1 PETER_TEST_SWIFT=1 python3 -B -m unittest discover -s tests -q` with macOS audio engine access. All automated audio is synthetic and offline. Restricted sandboxes may prevent player initialization. Omit PETER_TEST_RENDER to skip that check. Audible testing is separate and requires consent. Completion cannot verify physical audibility.

## M3F terminal controls

Run `python3 -B -m unittest discover -s tests -p test_talk.py -v`. The opt-in native synthetic capture test also exercises the stop-key reader using a pipe, plus early completion on synthetic input. Piped input to the public talk command must fail before microphone access. Live recording and replay require separate consent. Check early stop, automatic stop, cancellation and indicator cleanup during live validation.

## M3G integration

Run `python3 -B -m peter.audio_check` for a single offline benchmark or `PETER_TEST_RENDER=1 PETER_TEST_SWIFT=1 python3 -B -m unittest discover -s tests -q` for all native checks. The benchmark includes Swift compilation and process startup in the first and last stages. The fixture is generated without waiting two seconds. Results do not predict conversational latency.

Expect 192,000 input bytes, 100 mono 640-byte blocks, 32,000 rendered samples and peak 0.019–0.021. Live testing requires fresh consent. The previous one-time recording and playback permission is spent.

## M4 preflight and adapter

Use unittest discovery with test_asr_model.py and test_recognition.py. The tests use synthetic checksums and simulated CLI output. Run python3 -B -m peter.asr_model separately to verify actual prerequisites. Do not report recognition quality from mock results.

## M4G local inference

With approved private weights and installed Samantha and Lekha voices, run `PETER_TEST_ASR=1 PETER_TEST_SWIFT=1 PETER_TEST_RENDER=1 python3 -B -m unittest discover -s tests -q`. Run `python3 -B -m peter.asr_eval` for the 15 synthetic cases. Temporary WAV files contain generated phrases only. No live recording in either command. WER divides total word insertions, deletions and substitutions by total reference words. Insertions can push it above 100%. Changing scripts counts as a mismatch. Do not tune and claim independent validation on this same set.

## M4H prompt comparison

Run `python3 -B -m peter.asr_compare` with the same weights, voice and macOS access as M4G. No live audio is needed. The original Hindi and Hinglish cases select one setting per group by total word edits, then exact matches, then median latency. The selected setting and original baseline receive the same five fresh clips per group. Repeated experiments on these clips are regression checks. Future tuning needs new held-out data.

## M4I model comparison

Verify each model using `python3 -B -m peter.asr_model --model base` and `python3 -B -m peter.asr_model --model small`. For all tests use `PETER_TEST_SMALL=1 PETER_TEST_ASR=1 PETER_TEST_SWIFT=1 PETER_TEST_RENDER=1 python3 -B -m unittest discover -s tests -q` with native macOS audio access. This uses synthetic audio only.

Run `python3 -B -m peter.asr_models_eval` in a quiet system workload. The first 15 references repeat M4G. The next 15 were new for M4I. Each pair shares one clip and uses the M4G language hint. Exact match and pooled word error rate ignore case and punctuation. Keep prompts disabled to isolate the model difference. Compare medians within groups. Run fresh speakers and new phrases before generalizing.

## M5B synthetic routing

Run `python3 -B -m unittest discover -s tests -p test_synthesis.py -v`. The mock uses silence and an injected memory consumer. Measure routing overhead only with the following command.

```sh
python3 -B -m timeit -n 10000 -r 5 -s 'from peter.synthesis import VoiceRouter, SilentMock, Speaker, deliver_clip, TurnToken; r=VoiceRouter({"en":SilentMock},deliver_clip(lambda clip,t:None));r.register(Speaker("mock"));s=r.bind("mock","en")' 's("hello",TurnToken())'
```

## M5C reference preparation

Run `python3 -B -m unittest discover -s tests -p test_voice_reference.py -v` and repeat with test_resample.py. Fixtures are synthetic temporary files. Time only the 5 s, 48 kHz to 24 kHz conversion with the following command.

```sh
python3 -B -m timeit -n 1 -r 3 -s 'from peter.resample import AudioFrame, reference_audio, TurnToken; frame=AudioFrame(bytes(range(256))*1875,48000)' 'reference_audio(frame,TurnToken())'
```

## M5D · Offline Maya2 preset check

Run `python3 -B -m unittest discover -s tests -p test_maya.py` without weights.
For the approved Mac experiment use Python 3.12 with mlx-audio==0.6.12, [Maya2 Native](https://huggingface.co/maya-research/maya2-native/tree/87a83efdd6551e038246b6b37836a6264713eec3) under private/models/maya2-native including backbone, voices and config files. Cache the Mimi tokenizer `tokenizer-e351c8d8-checkpoint125.safetensors` from kyutai/moshiko-pytorch-bf16 under HF_HOME=$PWD/private/maya-cache. Run `/usr/bin/time -l private/maya-env/bin/python -B -m peter.maya`. Require successful exit and nonconstant audio. Record duration, peak, wall time and maximum resident size. This does not measure speaker similarity.

## M5E · Private preview

Repeat M5D focused tests. With explicit reference permission follow README.md.
Check the output is ignored by Git, mode 0600, 24 kHz mono PCM16 and nonconstant.
For intelligibility, resample a temporary private copy to 16 kHz and compare
English Whisper Base and Small words with the fixed greeting, lowercasing and
ignoring punctuation. Discard the copy. Do not log transcripts. This check cannot
measure speaker similarity. Audible review requires fresh consent.

Run `python3 -B -m unittest discover -s tests -p test_greetings.py` for temporary
fixtures and mocked playback. Use the README commands without --play to check
the two local files silently.

## M5E · Qwen comparison

Use the M5D Python environment. With approval, provision the JSON, TXT and
safetensors files from [Qwen3-TTS 0.6B Base BF16](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-0.6B-Base-bf16/tree/1eccf1cb2519b5a4e8a95b5f0544f3303568164f)
(Apache 2.0) preserving the speech_tokenizer directory under private/models/qwen3-tts-base.
Run `python3 -B -m unittest discover -s tests -p test_qwen.py` without weights.
For a permitted comparison run the README command twice under /usr/bin/time -l.
Check each preview is ignored by Git, mode 0600, mono PCM16 at 24 kHz. Use
temporary private 16 kHz copies for Whisper Base and Small. Compare lowercase
English word sequences to PROMPT without logging the transcript.

## M5H offline rendering

Run unittest discovery for test_greetings.py and test_playback.py with
PETER_TEST_RENDER=1. Use the two README offline greeting checks. For saved
24 kHz mono PCM16 previews, split PCM at 15,360-byte boundaries, preserve the
last partial frame, and pass the AudioUtterance to playback.verify_offline.
Compare the count with the WAV header. No live consent is required for these
memory-only tests. See docs/evaluation/M5H.md.

## M5F

Run `python3 -B -m unittest discover -s tests -p test_voice_eval.py` and repeat
under private/maya-env/bin/python. Check test_resample.py and test_playback.py
including the slow pipe test on Python 3.12. With authorized reference files,
Maya2 and Whisper Small available, run
`private/maya-env/bin/python -B -m peter.voice_eval hi --reference sample --authorized`.
Repeat with hinglish. For en the local Qwen weights are required. Run one language at a time. Each creates two private WAVs.
Only metrics and random file names are printed by the evaluator. Never log
reference or recognition text. See docs/evaluation/M5F.md for limitations.

## M5G

Run unittest discovery with test_voice_bench.py and test_qwen.py. With the
authorized Qwen setup run
`/usr/bin/time -l private/maya-env/bin/python -B -m peter.voice_bench limited --reference sample --authorized`.
Repeat in separate processes for whole and stream. Add --save only to keep
three owner-only previews per process. For the M5G comparison use whole,
stream, limited with saving, then reverse without saving. Use the M5E Qwen
recognition check with the three LINES prompts. Do not play automatically.

## M6B

Run `python3 -B -m unittest discover -s tests -p test_voice_turn.py` and repeat
for test_qwen.py. With the authorized local M6A setup run the following twice
in separate processes. Do not append --live for automated checks.

```sh
/usr/bin/time -l private/maya-env/bin/python -B -m peter.voice_turn --reference sample --authorized --turns 3
```

Expect three verified greetings. Verify per-turn permission, cleanup, stopping
and token isolation with mocks. See docs/evaluation/M6B.md for timing boundaries.

## M6C

Run `PETER_TEST_RENDER=1 python3 -B -m unittest discover -s tests -p test_stream_player.py`
and repeat with test_voice_turn.py. For the authorized synthetic session use
the M6B command with --stream. Check all three offline greetings and compare
the first acknowledgement with completion for each reply. Live mode needs
fresh consent for every turn. A device completion callback cannot establish
physical audibility or perceived quality.

## V1 acceptance

Run `python3 -B -m unittest discover -s tests -p test_release.py` to check
preferences across sessions with temporary storage. Follow the full suite
with the README silent voice command plus `--turns 3 --stream`. Do not add
`--live` for automation. List apps with `python3 -B -m peter --apps`.
Real launches require fresh, app-specific approval. See docs/evaluation/V1.md.

Run `python3 -B -m unittest discover -s tests -p test_local_chat.py` for
mocked streaming and failure checks. For a separate local integration check
use the README service and ask the recursion question and folder follow-up.
Check that text streams once and the second answer uses the first topic.

With local Gemma running on port 11435, set PETER_TEST_PANEL=1 for the
desktop integration test. Run python3 -B -m unittest discover -s tests
-p test_panel.py on a Mac desktop. This opens a temporary window, sends
a synthetic question and simulates denied approvals. No devices required.
