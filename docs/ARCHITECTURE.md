# Architecture

## M6A · Single English voice turn

The standalone voice_turn process configures offline Hugging Face mode and a
256 MiB MLX free cache limit. Assistant.turn receives either synthetic or
explicitly authorized microphone audio. LocalRecognizer uses English Base.
Only a greeting with an optional Peter suffix selects the Boss greeting.
Other nonempty transcripts select fixed fallback text. Neither route echoes
the transcript or dispatches actions. VoiceRouter passes the selected reply
to Qwen and checks the entire waveform before output. Empty recognition,
cancellation or failure cannot trigger retries.

The silent path uses the native manual renderer and transcribes the generated
PCM independently. The live path collects separate terminal consent for one
capture and reply. Playback starts after the whole reply is generated.
This is a single process per turn with no background listener.

## Current turn

One owner runs Assistant.turn() synchronously. Inject listen, respond and speak functions. Terminal text bypasses recognition. A supplied AudioUtterance requires an injected SpeechRecognizer. Tests supply a fake recognizer. There is no microphone or real playback.

```text
IDLE → LISTENING → [TRANSCRIBING] → THINKING → [SPEAKING] → IDLE
active → CANCELLING or ERROR → IDLE
IDLE → STOPPED
```

Blank input skips response. Only terminal text can issue /quit. EOF and keyboard interruption stop the loop. A responder returns a string or AssistantResponse. Silent responses skip output. AdapterError reports a fixed message without raw details. Unexpected exceptions propagate after cleanup. The state machine rejects invalid transitions before changing state. CONFIRMING and EXECUTING are reserved and inaccessible.

Each turn owns a fresh TurnToken. Another thread may call cancel(). Checkpoints discard results when cancellation is observed. This cannot interrupt blocking input, retract output already started or guarantee an atomic stop between a check and a callback. Future streaming adapters need checks between chunks.

Contracts describe signed little-endian PCM16 buffers. AudioFrame checks byte alignment and positive dimensions. An AudioUtterance requires one consistent format. AssistantConfig defines proposed capture limits, including 640 bytes per default frame and a 30-second maximum. Future capture code must enforce these limits. The current core accepts synthetic utterances directly.

## Planned V1 boundaries

- Replace input with explicit push-to-talk capture and local transcription. Replace print with local synthesis using an authorized sample and blocking playback. Keep raw audio ephemeral by default.
- Keep model selection separate from orchestration. Discuss dependencies and pretrained weights before adoption. Measure peak memory and latency on the 16 GB Mac with speech and response components together.
- Add a separate local memory store with explicit save, retrieval and deletion operations. Keep records out of logs.
- Introduce structured action proposals separately from reply text. Deny unknown actions, validate arguments against an allowlist and require explicit confirmation of the exact sensitive action before execution. Never evaluate a transcript or generated text as shell code.
- NED stays in its own project. A future experimental adapter may expose story generation through a text function. It has no authority to run commands.

English, Hindi and Hinglish need separate speech and conversation evaluations. Matching greetings does not establish language understanding.

## M3A audio format

The recognition boundary uses mono signed little-endian PCM16 at 16 kHz. A 20 ms processing block contains 320 samples or 640 bytes. A hardware callback may have a different format or length. Future adapters must convert before framing, preserve sample alignment and cap the final block at the remaining byte budget. Playback may retain a different rate.

The optional Swift test reads a temporary synthetic WAV via AVFoundation and returns PCM on standard output. It exercises file decoding only. Production microphone audio should stay in memory.

## M3B device discovery

The Python diagnostic compiles devices.swift into a temporary directory and reads its JSON snapshot over stdout. The Swift helper queries Core Audio properties only. Each device contributes one row per active direction with streams. Names may repeat. Current rates describe virtual streams, while nominal ranges are device-wide. Neither proves that every format will work during capture. A missing default marker may mean the default property was unavailable.

Run discovery on demand outside the turn loop. Recheck the default and actual format at capture time. Handle route changes and convert supported input to the recognition format before framing. Never treat an empty sandbox inventory as proof that hardware is absent.

## M3C one-shot capture

capture(seconds, consent=True, token=...) builds a temporary native helper with an embedded microphone usage description. The helper checks AVFoundation authorization before opening the default input. The tap takes channel zero from planar float buffers, clamps to signed PCM16 and trims the final buffer. On success the engine stops before writing a little-endian UInt32 rate and exactly rate × seconds × 2 PCM bytes to a private pipe. Python validates the payload and returns one native-rate AudioFrame. At 48 kHz the 30 s raw limit is 2,880,000 bytes before temporary copies. M3D will resample and frame.

The limit counts captured samples. A stalled tap has one extra second of wall-clock timeout. Python polls for cancellation every 50 ms while waiting and kills the helper on cancellation. This is a polling interval, not measured stop latency. Recompilation and permission prompts add startup time. Capture is separate from the assistant loop.

## M3D recognition input

prepare_audio accepts a complete mono clip at 16, 32, 44.1, 48, 88.2 or 96 kHz. It checks duration before conversion. At 16 kHz it preserves the bytes. For higher rates it evaluates a Blackman-windowed sinc filter with a 7.4 kHz cutoff at the output sample positions. Integer division tracks fractional positions without cumulative drift. Cached coefficients depend only on rate and phase. Boundary samples repeat outside the clip.

Output length rounds up to a whole sample. Framing preserves the final short block. Cancellation is checked every 320 converted samples and before return. This is whole-clip processing. Independently converting adjacent chunks would introduce artificial boundaries. Future streaming needs persistent filter history and phase.

## M3E playback

play(utterance, token) accepts up to 30 seconds of mono PCM16 at 8–192 kHz. The Python adapter compiles a temporary Swift helper, joins frames in order and sends audio through stdin. The player converts to float and uses AVAudioEngine's mixer at the source format. Live mode waits for dataPlayedBack. Offline mode manually renders into memory. Both modes require macOS audio components.

Capture and playback share audio_process._run. It polls cancellation during compilation and I/O, terminates the helper on timeout or cancellation and discards raw error output. Whole-clip buffering and compilation add latency. Future push-to-talk integration must pass the active cancellation token. No audio adapter runs automatically.

## M3F terminal control

peter.talk uses a terminal start prompt, then delegates stop detection to the native helper. Only interactive capture inherits terminal input. After engine startup the helper polls for Enter in 20 ms intervals. A semaphore requests completion at the next tap buffer. Invalid input, timeout or a format failure discards the clip. The sample cap still applies. Fixed-duration capture requires the exact sample count.

The Python coordinator shares a TurnToken through capture, conversion and optional playback. Ctrl-C interrupts the active operation and subprocess cleanup kills a running helper. There is one turn per invocation. No recording starts from the normal assistant CLI.

## M3G integration check

The two-second 48 kHz synthetic fixture sends a 1 kHz sine through the same Clip.append conversion and final-buffer trimming used by the microphone. The benchmark passes its output to prepare_audio and the offline renderer. It bypasses device capture, permission prompts and audible output. The original one-second 8 kHz fixture remains a capture-only boundary test.

## M4A recognition boundary

AudioUtterance → bounded 16 kHz mono PCM16 → in-memory WAV → local recognizer stdin → Transcript. Keep text untrusted and separate from terminal controls and execution. Default CLI remains text-only. Missing runtime, invalid weights or inference failure must surface without recording or online fallback. Skip digital silence. Do not infer language or confidence from an unscored string.

Evaluate English, Hindi and mixed speech separately. Record normalized word edits and exact matches per group, latency including startup and process memory. Report transliteration mismatches explicitly. Synthetic smoke tests cannot establish owner accuracy. Live evaluation needs separate consent.

## M4H language hint

The optional devanagari flag supplies a fixed bilingual example to whisper-cli as initial context. It does not force a script or rewrite output. The default passes no prompt. Keep all transcripts outside the action path. The comparison uses local synthetic clips and excludes synthesis and model integrity checks from per-phrase timing.

## M4I model selection

The transcription CLI passes an allowlisted model name through listen_once to LocalRecognizer. Preflight validates the selected local file before capture. Missing or corrupt weights fail without downloading or switching models. Both backends share the CPU command, WAV pipe and cancellation behavior. The comparison runs each model in its own Python worker so child peak memory excludes the other model and voice synthesis.

## M5B synthesis boundary

Assistant.turn → stream_reply(text, token) → bound speaker and language → backend factory → PCM iterator → consumer.

The optional callback runs only in SPEAKING. The original string callback remains the default. VoiceRouter is single-owner. Select en, hi or hinglish explicitly. No automatic language guessing or speaker substitution. A factory receives the speaker, requested language and active token. It must clean up partial loads and translate expected engine failures to AdapterError. The router closes the iterator before closing the backend on completion, cancellation or sink failure. Use one router in the assistant. No persistent model cache.

Text normalization applies NFC and collapses whitespace. The router rejects empty, control-containing or over-1,000-character replies. Model-specific number pronunciation is deferred. The pull iterator lets the consumer set the pace without a background queue. Output must remain mono PCM16 at one rate from 8 to 48 kHz. Limits are one second per chunk, 3,000 chunks and 30 seconds total. The optional deliver_clip bridge buffers at most 2,880,000 bytes of PCM payload before calling the M3 player. Copies and object overhead cost extra. Live incremental playback remains future work.

Consent is a caller attestation, not speaker authentication. Only register an authorized reference from a trusted local workflow. Profiles are in memory. Forgetting removes the router's reference and does not erase other copies. Only cancellation may cross threads. A blocking backend must check the supplied token itself. The silent mock returns two 20 ms blocks with no speech. No model downloads, voice enrollment or live output happen in M5B.

## M5C reference preparation

voice_reference.prepare accepts a file stem, language and explicit caller authorization. It limits file sizes, reads the typed transcript and mono WAV, checks levels, resamples in memory and returns a Reference plus source Levels. No reference is registered. The source is never passed through Whisper. The existing windowed-sinc filter caches coefficients by input rate, phase and target rate. The 24 kHz path has an 11.1 kHz cutoff for downsampling. Recognition retains the 16 kHz target and 7.4 kHz cutoff. Direct 24 kHz input is preserved. The longest prepared PCM payload is 480,000 bytes.

RMS is the square root of the mean squared sample amplitude. Both peak and RMS divide by 32,768 before converting to decibels. Reject constant signals before and after conversion. These checks cannot distinguish speech from noise. Enrollment and real speaker selection remain separate decisions.

## M5D · English preset diagnostic

Run peter.maya as a separate process so offline Hugging Face settings precede MLX imports. MayaPreset checks both local shards and the tokenizer against pinned sizes and SHA-256 values before loading. The preset accepts only Siddhant and English and rejects reference profiles. VoiceRouter bounds the PCM16 chunks. The engine generates a whole result before splitting, so cancellation can be delayed during inference. The measuring sink discards the clip after reporting levels and time. Offline library settings are not a network sandbox.

## M5E · In-context reference

The diagnostic requires both flags before calling prepare. MayaReference reuses
the preset lifecycle but supplies normalized PCM, exact text and English language
codes instead of a voice name. Maya2 uses the example during generation (icl).
It needs no separate speaker encoder and makes no permanent weight changes.
The router bounds output before level checks and a unique 0600 WAV write.
The normal assistant has no access to the authorization flag. Offline settings
apply to the standalone process. File permissions do not encrypt the preview.

## Fixed greetings

peter.greetings maps professional and friendly to same-named private WAVs.
It validates the file and returns an AudioUtterance for the existing player.
Only explicit --play invokes playback. Missing clips fail without substitution.
Reusing the exact audio preserves delivery without running a model. New sentences
still require synthesis and separate evaluation. The normal CLI is unchanged.

## M5E · Qwen comparison

The standalone process sets Hugging Face offline mode before loading MLX.
VoiceRouter passes an authorized English reference to QwenReference. Both
weight files must pass size and SHA-256 checks. Qwen receives normalized
PCM and the transcript in memory. Only the PCM chunk conversion helper is
shared with peter.maya. No Maya weights are loaded. The sink rejects constant
or full-scale output and matches the previous previews' peak amplitude of
4400 before saving. Peak matching does not guarantee equal perceived loudness.

## Preferred address

basic_reply uses “Boss” for supported greetings. The address is presentation only and grants no permissions.

## M5F · Offline voice trials

voice_eval renders two fixed lines with one backend, closes it, then scores the
24 kHz clips using in-memory 16 kHz conversion and Whisper Small. English
requires the optional Qwen adapter. No silent substitution occurs. Trials
write new private previews without changing the selected greetings.
For subprocess input, a worker owns one communicate call while the caller checks
the deadline and cancellation. This avoids losing pending writes on Python 3.12.

## Offline render verification

verify_offline uses the existing Swift manual renderer. Each output block is
compared at its absolute offset to the input float buffer with a tolerance of
half a PCM16 step. A mismatch fails the check. Python validates the sample count
and peak. The greeting command makes --offline and --play mutually exclusive.

## V1 voice scope

Plan only an English route for the conversational voice loop. Keep the language
interfaces and standalone diagnostics available for later evaluation. Do not
automatically change languages, speakers or engines. Retain the approved fixed
greetings as listening references for professional and friendly delivery.

## M5G · Bounded English benchmark

QwenReference.synthesize has an optional stream flag. The benchmark owns a
single model and cancellation token for three sequential prompts. It collects
up to ten seconds of PCM per prompt and records first-frame and completion
times separately. The limited profile changes the process-wide MLX cache
only in the standalone command. No background service or playback is started.
The whole-clip playback bridge still buffers until generation ends.

## M6B · Repeated English turns

voice_turn.run reuses one Assistant and one English speaker. The router factory
loads Qwen on the first reply and lends it to one ReplyVoice at a time. Each
wrapper passes the current turn token to synthesis. Closing a wrapper leaves
the shared model intact. A finally block releases model and reference bindings
when the session stops. The command exits after the configured limit.
Generation requests 320 ms chunks. The sink still checks the whole waveform
before playback. The recognizer object is shared, but whisper-cli reloads
its model for each transcription.

A terminal YES permits only one capture and one reply. Refusal, cancellation,
missing speech or failure stops the session without retries. No transcript
history is carried over. The ordinary CLI remains text-only.

## M6C · Optional incremental playback

With --stream the router hands frames to stream_player.render instead of
deliver_clip. Compile the Swift helper once into a temporary directory per
session. Start a separate helper per reply so cancellation and failure cannot
carry queued samples into the next turn. No automatic retry or fallback.

Each stdin packet begins with an unsigned little-endian 32-bit byte length.
Payloads are 24 kHz mono PCM16 up to 15,360 bytes (320 ms). Zero ends the
reply. Swift returns byte 1 for each scheduled chunk after any offline checks
and byte 2 after draining. Python polls cancellation during pipe waits and
requires a clean exit. The helper bounds the reply at 30 seconds and holds
at most three scheduled buffers. Each live completion returns a semaphore
permit. Waiting for all permits drains the queue, then the barrier releases
them before destruction.

Offline mode retains up to 1,024 samples until the next buffer is scheduled,
then checks each sample within half a PCM16 step. Python retains the input PCM
only in offline mode to check the words. The live path checks clipping per
chunk. Earlier output cannot be recalled if a later chunk fails. A late
producer can still leave gaps. Cancellation cannot interrupt blocking model
computation immediately. Whole-clip mode remains the default.

M6D estimates starvation by adding each packet duration to a simulated play
clock starting at first acknowledgement. A late packet adds the uncovered
interval to the gap estimate. It cannot measure physical device underruns.

Conversation.answer is a text-only interface with a four-exchange in-memory
window. Only repeat uses this history in rule mode. No language model is
enabled for conversation. Speech synthesis is a separate component.

Preferences uses SQLite with parameter binding and owner-only storage under
private/. Explicit recall returns one named value. Deletion removes the row,
without guaranteeing erasure of backups. No database encryption is provided.

M9 resolves installed APPL bundles from /Applications, /System/Applications
and ~/Applications without descending into bundles. It validates the manifest,
path and executable metadata again after confirmation. NSWorkspace receives
a bundle URL and checks the returned running app. The launcher does not verify
code signing. Ambiguous names and unsafe paths are rejected.

Peter.answer resolves direct application and memory intents before passing other
text to Conversation. Generated responses and memory contents never re-enter
the parser. Every disclosure, deletion, save and launch needs a new typed code.

## M11 · Shared terminal and voice entry

The default CLI and --voice each construct one Peter per session. Only direct
requests reach Peter.answer. Silent voice checks validate the greeting before
dispatch. Live YES covers one recording and reply. A separate terminal code
authorizes each app or preference operation. --apps only enumerates bundles.
Audio failure after dispatch cannot undo a completed action.

## M14 · Local generation (historical, superseded by NED)

Terminal and live voice inject LocalChat into Peter and Conversation. Ordinary
questions reach the existing generator callback after explicit commands and
local rules. A fixed loopback HTTP connection streams JSON lines. Text chunks
print immediately. Voice uses a completed short response and existing Qwen
playback. Synthetic greeting checks remain deterministic. No tool calls.
Recent context includes up to four truncated ordinary exchanges. The request
uses a 4096-token context and a five-minute model keep-alive.

## Mac panel

Tk owns the window. A single worker submits text to Peter and queues results
and approval requests back to the window. Every approval has a separate
response queue. The worker waits for a decision. Denial ends that request.
Dictation creates a draft only. A temporary empty marker from the native
capture helper signals engine startup. Playback sends at most 240 characters
to the existing voice environment over stdin. The user-local launcher relies
on absolute paths to Python and the checkout.

## NED-10M integration

Peter injects LocalChat into Conversation. LocalChat starts ned_worker.py
with the sibling project's isolated interpreter, loading only on demand.
One JSON request contains the current prompt and voice flag. The worker
loads the trusted train-100k checkpoint and verifies the expanded tokenizer.
It encodes a [1, T] input with T at most 256, samples up to 64 new tokens
(20 for live voice), and returns one decoded continuation. Reuse keeps
weights warm. Only repeat uses prior replies. Generated text is display or
speech data and never re-enters command dispatch. Missing files or invalid
output produce an error without a fallback model. No training or HTTP.
