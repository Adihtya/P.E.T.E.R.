# Progress

## M6C · Incremental playback

[Offline and output-only results](docs/evaluation/M6C.md). Eight native and
transport tests passed in 0.775 s, 14 voice-turn tests in 0.016 s and 168
full tests in 12.032 s. Fixed an offline boundary mismatch and a live shutdown
crash. Warm first acknowledgements took 337 and 338 ms after recognition.
Why could the player run out of audio even with a fast first chunk?

## M6B · Repeated English voice turns

[Six synthetic turns](docs/evaluation/M6B.md) passed across two sessions.
Qwen stayed loaded. Complete follow-up replies took 0.709–0.914 s to prepare.
12 session tests passed in 0.012 s, six Qwen tests in 0.002 s, and all 158
tests passed in 9.201 s. No live use. Why does each turn need a new cancellation
token even when it uses the same speech model?

## 2026-12-20 · M6A English voice turn

Two synthetic turns passed with Whisper Base, Qwen and silent native rendering.
Elapsed times were 9.508 and 7.322 s, including preparation, fixture creation,
model load, rendering and two recognition passes. Replies lasted 0.880 and
0.960 s. Reported peak footprints were 5.223 and 5.242 GB. Transformers still
warned about the model type. Seven focused tests passed in 0.005 s. All 145
tests on this branch passed in 8.883 s. PRs #8 and #9 were separate at test
time. These times cannot predict live latency.

One separately authorized live turn completed in 10.423 s including capture
and playback. No transcript or response choice was logged. The cue may have
arrived late. Recognition correctness and audible delivery remain unconfirmed.
Permission was single-use and has expired.

Why should the assistant finish recording before playing its reply?

## 2026-12-18 · Milestone 1 complete

Built a replaceable turn loop and terminal harness to test control flow before selecting audio dependencies. Created README.md, PROGRESS.md, docs/ARCHITECTURE.md, .gitignore, peter/{__init__,__main__,core}.py and tests/test_core.py.

Python 3.14.7 ran four passing unittest methods. Piped Hi, open Safari and /quit through the CLI and observed a greeting, fallback and clean exit.

Best of five runs of 100,000 in-memory greeting turns was 77.3 ns per turn. This excludes terminal I/O, audio and inference. Memory use remains unmeasured.

```sh
python3 -m timeit -n 100000 -r 5 -s 'from peter.core import Assistant, basic_reply; a = Assistant(lambda: "Hi", basic_reply, lambda text: None)' 'a.turn()'
```

Passing functions into Assistant lets a test supply a transcript without recording sound. Which two functions would you replace to keep the same reply logic while adding voice?

## Original audio plan · rescheduled to M3

Discuss local audio dependencies, then build push-to-talk capture and playback. Verify microphone permission denial, clean stop and a local round trip before adding recognition and custom synthesis. V1 still requires offline voice, basic conversation, persistent memory and permission-controlled Mac commands.

## M2A · Documentation

Established project instructions, decisions, roadmap, security and test procedures. No runtime change.

## M2B · Contracts

Added immutable records, adapter protocols and offline configuration. The default 20 ms mono PCM16 frame is 640 bytes. No device is opened.

## M2C · Lifecycle

Four state tests cover text and audio paths, recovery, rejected transitions and terminal shutdown. Confirmation and execution remain unreachable.

## M2D · Cancellation

Added per-turn cancellation and recoverable adapter errors. Cancellation takes effect at checkpoints. It cannot preempt blocking calls.

## M2E · Core integration

Integrated text and optional synthetic audio turns. Known adapter failures emit a fixed message. Unexpected errors propagate after state cleanup. Only terminal input can issue /quit.

## M2F · Verification

Five focused integration tests passed on Python 3.14.7. Best of five 100,000-turn runs measured 1.13 µs per in-memory greeting. A separate 100,000-turn process peaked at 18,235,392 bytes RSS via resource.getrusage. See TESTING.md. No audio, inference or terminal I/O was timed.

## 2026-12-18 · M2G complete

M2A–F commit sequence on main: 9145c11, a899e96, 080454e, df63a06, 5ec09eb, 943a572. Full discovery passed 23 tests. CORE-1 through CORE-3 and SEC-1 are covered by the text and synthetic paths. No real device or execution adapter exists. Cancellation is cooperative.

A fresh token keeps a previous turn's cancellation separate from the next turn. Why must a future player also check for cancellation between audio chunks?

Next is M3 audio dependency review, then push-to-talk capture and playback.

## M3A · Audio format and dependency review

Python wrote a synthetic 640-byte PCM16 block in a WAV container. Apple Swift 6.4.2 and AVFoundation decoded identical bytes on arm64 macOS 27.3. Three focused tests passed in 0.832 s and all 26 passed in 0.364 s with the native test enabled. These times include compilation and are not audio latency. The 30-second default budget is 960,000 raw bytes. No devices, downloads or new packages. M3B will investigate device discovery.

## M3B · Device discovery

Five focused tests passed. Full discovery with PETER_TEST_SWIFT=1 passed 31 tests in 0.691 s. A live read-only comparison matched System Profiler for two inputs and two outputs, their defaults, channels and 48 kHz current rates. Neither input advertised 16 kHz. One diagnostic run took 2.220 s including compilation. No capture or playback. Next is M3C microphone permission and bounded capture.

## 2026-12-19 · M3C implementation

Six focused tests passed in 0.643 s and all 37 passed in 1.154 s with native checks enabled. Two synthetic 4,096-sample buffers yielded exactly 8,000 samples (16,000 bytes) at 8 kHz. Tested bounds, cancellation, timeout, malformed payloads and simulated permission/device failures. Live authorization, recording and stop latency remain unverified. No microphone accessed.

## 2026-12-19 · M3D

Seven focused tests passed in 0.042 s. All 44 tests passed in 0.836 s with native checks enabled. Synthetic 48 kHz conversion took 37 ms for one second and 1.191 s for 30 seconds (1,500 frames, 960,000 bytes), single observations after tone tests. Interior RMS for 1 and 12 kHz test tones was 8,485 and 0 PCM units respectively. These are synthetic measurements. M3C live consent remains pending.

## 2026-12-19 · M3E

All 50 tests passed in 2.323 s including native offline rendering. The 440 Hz diagnostic produced 4,000 samples at 16 kHz with peak 0.01999. One approved live tone completed with exit 0 in 0.842 s including compilation and 250 ms playback. Audibility and physical stop latency were not measured. No microphone use. Next is M3F push-to-talk.

## 2026-12-19 · M3F

Seven focused control tests passed in 0.006 s. Full native-enabled discovery passed 57 tests in 1.437 s. The synthetic Swift helper checked wait, newline and invalid input and stopped after 4,096 of 8,000 possible samples. Piped CLI input was rejected with exit 1. No live microphone or speaker use. Physical stop latency remains unknown.

## 2026-12-19 · M3G integration

Three focused tests and all 60 native-enabled tests passed (full run 2.679 s). One offline benchmark measured fixture generation 572.7 ms, conversion 85.5 ms and rendering 462.9 ms. Peak was 0.02008. Native stages include helper builds.

One authorized two-second live capture and replay completed. Mono 48 kHz input yielded 192,000 bytes. Conversion produced 100 frames totaling 64,000 bytes at 16 kHz. Both contained nonzero PCM. Stage times were 2.592 s capture, 0.105 s conversion and 2.476 s playback including helper startup. No audio was saved or uploaded. This verifies M3C fixed capture and M3E playback completion. Audibility, live Enter-to-stop, physical cancellation latency and microphone indicator cleanup were not verified. No further live access authorized.

## M4A · Recognition design

Compared native CLI, Python and training options. Found whisper.cpp 1.9.6 installed and verified candidate metadata only. See DECISIONS.md.

## M4B · Candidate preflight

Local CLI discovery and pinned base integrity checks passed four synthetic tests. Git ignores the private model path. Preflight rejected absent weights as expected. No automatic install or download.

## M4C · Offline adapter

Five mocked adapter tests passed. WAV bytes travel through stdin. Language choices are auto, en and hi. A successful fixture test does not verify real inference. No weights installed during adapter development.

## M4D · English smoke test

Aditya approved multilingual Base. Verified pinned SHA-256 locally. The initial CLI call returned empty stdout despite exit 0. Explicit -otxt -of - returned “Hello Peter, open the calendar.” from a Samantha fixture with no output file. Added a real opt-in regression test. The ignored weights stay local.

## M4E · Hindi and mixed speech

Added five synthetic prompts per group and Unicode-aware word edit scoring. First Hindi question returned an incorrect English statement despite the hi hint. The mixed-script sample returned another script in auto mode. Treat these as failures. No execution or translation enabled.

## M4F · Microphone interface

Added separate one-turn transcription with explicit consent, preflight before capture, cancellation and text-only output. Four focused tests passed using simulated input. No live recording used in these tests.

## 2026-12-19 · M4G baseline

[All 15 synthetic trials](docs/evaluation/M4G.md). English matched 5/5, Hindi and Hinglish each matched 0/5. Script mismatch and meaning changes make Base unsuitable for unattended commands. Voice and language hints differ across groups. Full suite passed 77 tests before benchmark reporting. One authorized three-second English microphone attempt returned nonempty text in 4.906 seconds including preflight, capture and inference. Accuracy unknown. No user audio or text saved. Approval spent.

## 2026-12-19 · M4H

Compared four decoding settings across ten development phrases, then two settings across ten fresh phrases. All 60 synthetic trials used Lekha and the same verified multilingual Base model. [Full results](docs/evaluation/M4H.md). Hindi held-out WER fell from 104% to 64%. Hinglish WER rose from 100% to 109.5%. Neither setting exactly matched any fresh phrase. The prompted Hinglish output for “नया project शुरू करें” contained only “रहे हैं।” which also appears in the hint. The experiment cannot establish causation. Kept the hint opt-in. No microphone or new model.

## 2026-12-19 · M4I

Verified both local checksums. [Paired comparison](docs/evaluation/M4I.md) covers 30 synthetic clips and 60 completed trials. An initial run stopped on invalid UTF-8. Added strict decoding regression tests and reran the entire comparison counting unusable output as a full deletion. Base returned no usable text on one fresh Hindi clip. On fresh English, both wrote 7 for seven. Small reduced Hindi WER from 104.3% to 34.8% and Hinglish from 82.6% to 52.2%. Small matched just one fresh Hindi and zero fresh Hinglish phrases. Keep Base default. All 88 tests passed in 13.090 s with both models and native checks enabled. No microphone use.

## 2026-12-19 · M5A

The original M5A comparison covered eight TTS approaches. M5B supersedes the multi-model recommendation, Qwen3 variant descriptions and unmeasured combined memory estimate. See [corrected research](docs/research/M5A-TTS-Comparison.md).

## M5B · Voice architecture complete

13 focused tests passed. All 101 tests passed in 26.490 s with native and both ASR profiles enabled. Silent routing took 3.16 µs per call in the best of five 10,000-call runs. This excludes speech generation, actual model loading and audio I/O. No real reference, TTS weights, live recording or playback. See TESTING.md.

The consumer requests one chunk at a time, so a slower consumer naturally limits production. Why does the whole-clip bridge still delay the first audible sound? Next is M5C reference preparation after speaker choice and consent.

## M5C · Reference tooling

Built an opt-in reference checker with in-memory conversion, source level reporting and authorization checks. Nine focused tests passed in 0.331 s, seven recognition resampling tests passed and all 110 native-enabled tests passed in 11.615 s. The first fixture dropped four samples at 44.1 kHz. Corrected the fixture and covered one sample below the minimum. Five seconds of synthetic audio converted in 197 ms best of three. No real reference used, no speaker selected or enrolled.

Why would sending a voice reference through the 16 kHz recognition path first lose detail that conversion back to 24 kHz cannot restore?

## M5D · Local preset synthesis

Six focused tests passed in 0.003 s. All 116 tests passed in 10.915 s including native and both ASR profiles. Partial weights were rejected. After transfer recovery, both Maya2 shards and the tokenizer passed SHA-256 verification. The first English preset run produced 2.640 s of audio at −9.6 dBFS peak. Verification, loading and synthesis took 40.071 s. macOS reported a peak memory footprint of 5,839,852,344 bytes. No playback or reference conditioning. Speech quality remains untested.

Repeat verification passed 6 focused tests in 0.004 s and all 116 tests in 10.208 s. A second process generated 2.560 s at −8.7 dBFS in 8.058 s including verification and loading. Peak footprint was 5,932,127,032 bytes. These two timings do not isolate generation speed.

Why might loading the model for every reply make a conversation slower?

## M5E · English reference preview

11 focused tests passed in 0.006 s and 121 full tests in 11.422 s. One local icl
run produced 2.800 s of audio at −17.9 dBFS peak in 10.269 s including model
verification and load. Peak footprint was 7,049,892,832 bytes. Verified Git
exclusion and mode 0600. Whisper Small matched the nine-word prompt exactly after
normalization. Base returned nine words without an exact match. No listening
test or speaker similarity assessment. Next is M5F multilingual evaluation.

Why can two voices transcribe to the same words and still sound different?

## 2026-12-20 · Approved English greetings

Preserved both approved Qwen takes as private WAVs and verified byte equality.
Professional lasts 2.880 s and friendly lasts 3.520 s. Four focused tests
passed in 0.003 s and 125 full tests passed in 11.403 s. No playback.
These are delivery references for future speech. Can a fixed recording alone
control the tone of a new sentence?

## 2026-12-20 · M5E Qwen comparison

Maya2 previews did not meet the owner's realism goal. Preserved Maya2 and
tested two English Qwen takes. Six focused tests passed in 0.002 s and 122
full tests passed in 11.539 s on the independent Qwen branch. Both weight
hashes matched. Output lengths were 2.480 and 2.160 s. Times including
verification, loading and writing were 10.290 and 5.265 s. Peak footprints
were 11.16 and 11.08 GB. Both local Whisper models matched both greetings.
Transformers warned of a model type mismatch on both loads. Naturalness
and speaker similarity await listening. No playback or training.

Why can two clips with the same peak level sound different in loudness?

## 2026-12-20 · Preferred address

Changed greetings to “Boss”. The CLI smoke check and 20 focused tests passed. All 121 tests passed in 9.388 s. Both private greeting replacements matched their prompts with Whisper Small. No playback.

## 2026-12-20 · M5F

[Six trials](docs/evaluation/M5F.md) completed after fixing the Python 3.12
slow pipe timeout. Seven evaluation tests passed in 0.143 s on system Python
and 0.141 s on Python 3.12. Seven resampling tests passed. All 132 tests passed
in 11.648 s. Both English lines matched. Hindi and mixed speech need listening
review. Why might an accurate spoken English word score as an edit in Hinglish?

## 2026-12-20 · M5H offline acceptance

[Five clips](docs/evaluation/M5H.md) passed offline rendering. Five greeting tests
passed in 0.005 s, nine playback tests in 1.738 s and all 142 tests on the M5H
branch in 10.097 s. This branch was tested independently of pending PR #8.
What can still delay audible speech after the first audio frame is available?

## 2026-12-20 · English voice scope

The owner chose English only for V1 after reviewing the M5F trials. Hindi and
Hinglish are deferred. Keep prior results, models and voice samples local.
M5G will evaluate English delivery, latency and memory use. This documentation
change leaves runtime behavior unchanged.

## 2026-12-20 · M5G

[18 English generations](docs/evaluation/M5G.md) across six processes.
Median first PCM over four follow-up replies fell from 1.776 s to 0.316 s
with limited streaming. Peak footprint was about 4.35 GB. Four benchmark
tests and six Qwen tests passed. All 142 tests passed in 11.093 s.
The model-type warning remains. Why does earlier PCM availability help
only if the player can consume chunks?

## M6D · Recognition and buffer timing

Three synthetic greeting turns passed with 0.000 s estimated gap per turn.
Whisper Base CLI separately reported load times of 39.35, 46.65 and 45.66 ms
within 847.43, 826.96 and 824.01 ms total. Keep the subprocess for now.
169 tests passed in 10.603 s. No live device test.

## M7 · Rule-based conversation

Three focused and 172 full tests passed (9.454 s full). No conversational model
loaded. Greetings, time, date, identity, thanks and repeat use deterministic rules.

## M8 · Explicit local memory

Three focused tests passed in 0.005 s and 175 full tests in 11.635 s. Tested
reopening, editing and forgetting synthetic preferences in temporary databases.

## M9 · Confirmed app opening

108 bundles discovered, 107 passed executable validation. Four focused tests
and all 179 tests passed in 9.565 s full. Swift type-check passed. Unknown or
ambiguous targets fail closed. No arbitrary command execution.

## M10 · Shared request handling

Four request tests passed in 0.006 s. All 183 tests passed in 10.120 s.
Confirmed memory operations stay outside repeat history. Only direct user
input can propose opening an app.

## M11 · Integrated English sessions

All 184 tests passed in 9.469 s. Three silent greeting turns verified in
7.976, 3.694 and 3.204 s. The app list showed 107 eligible entries.
One approved interactive Calculator request returned a verified running
bundle at /System/Applications/Calculator.app. No live audio used.

## M12 · English V1 candidate

The cross-session preference test passed in 0.007 s. All 185 tests passed in
10.804 s. See [acceptance results](docs/evaluation/V1.md) and README.md for
startup. Manual review and live voice acceptance remain.

## M13 · Time request acceptance

Four conversation tests passed in 0.001 s and 186 full tests in 9.581 s.
Synthetic time routing improved from 2/4 to 4/4. Both live attempts missed.
See docs/evaluation/V1.md. Next check user-timed capture in Terminal.

## M14 · Local conversational answers

Added the approved local Gemma 4 E4B through Ollama for text and live voice.
Four focused tests passed in 0.002 s and all 190 tests passed in 11.105 s.
Verified a terminal follow-up and a silent generated voice answer.
See docs/evaluation/V1.md. Next measure live capture and first audible reply
with fresh permission.

## Mac control panel

The first four focused tests passed in 1.849 s. After adding launcher and
recording marker coverage, all 196 tests passed in 16.064 s with desktop,
Swift, ASR, Small and rendering enabled. Verified the launcher plist and
running process after opening it. Tested local streaming and simulated denials.
Live device use and real panel launches remain untested.

## NED-10M integration

Replaced Gemma and its dedicated Ollama service with an on-demand local
NED worker across panel, terminal and voice. Four focused tests passed in
0.101 s. All 196 tests passed in 13.494 s including the real panel. See
docs/evaluation/V1.md. Next assess story quality separately from instruction
following. No changes to NED, model downloads or training.
