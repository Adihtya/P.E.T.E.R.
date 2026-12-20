# P.E.T.E.R

English V1 release candidate for Aditya’s Mac. Open questions use local Gemma 4 E4B.
Whisper Base recognizes speech and Qwen3-TTS speaks with an authorized reference.
Hindi and Hinglish are deferred. See [acceptance checks](docs/evaluation/V1.md).

## Mac control panel

Open P.E.T.E.R.app in your home Applications folder. On this configured Mac
the launcher uses the project checkout and installed Python. To create it
once, run `python3 -B -m peter.install_panel` from the project. For a direct
launch use `python3 -B -m peter.panel`.

- Start or check local chat, then type a question and press Return.
- Search installed apps by name. Select a result and review the exact path.
- Memory buttons prepare examples. Edit the draft and send to request a change.
- Dictate into an empty draft. Wait for Recording now, speak, review, then send.
- Speak reply plays one short answer with the authorized sample. Headphones
  may be active. Each recording and playback needs a new code.
- Clear chat removes visible messages and session context. Saved preferences remain.

## Terminal startup

Use the installed Ollama and gemma4:e4b model. If the dedicated service is
stopped, start it in a separate terminal and leave it running. Ctrl-C stops it.

```sh
OLLAMA_HOST=127.0.0.1:11435 OLLAMA_NO_CLOUD=1 OLLAMA_CONTEXT_LENGTH=2048 ollama serve
```

Text streams as generated. Live voice waits for a short answer before synthesis.
Try “Explain recursion” followed by “Give me an example with folders”.
The model has no web feed and can make mistakes. Local rules handle the clock,
greetings and explicit commands even when the service is unavailable.

Run `python3 -B -m peter` from the project directory. Try these requests.

- “Hello Peter”, “What time is it?”, “Repeat that”, “Clear chat”
- “Remember my favorite color is blue”, “What is my favorite color?”, “Forget my favorite color”
- “Open Calculator” or “Open Brave”. List eligible names with `python3 -B -m peter --apps`.

Review the exact path or preference in the terminal. Type the displayed code
once to approve or press Enter to cancel. Use /quit to leave text mode.
Preferences are unencrypted. Avoid secrets.

For up to five live turns on this configured Mac, use the following command
only if you have permission to use the sample.

```sh
private/maya-env/bin/python -B -m peter --voice --reference sample --authorized --turns 5 --seconds 6 --stream --live
```

## English voice sessions

With local Whisper Base, Qwen, Samantha and an authorized reference installed,
run this silent check from the project directory.

```sh
private/maya-env/bin/python -B -m peter.voice_turn --reference sample --authorized
```

One turn is the default. Add `--turns 3` for three turns in one process.
The range is 1–10. Qwen stays loaded until the session ends. The last four ordinary exchanges stay in session memory. See the [M6B measurements](docs/evaluation/M6B.md).

For a live session, append `--live` in an interactive terminal. Check your
headphones and volume before typing YES. Wait for “Recording” and say “Hello,
Peter”. Enter finishes early, Ctrl-C cancels. The microphone captures up to
three seconds by default (--seconds accepts 1–10). Each turn needs a fresh YES. At the next consent prompt,
press Enter to end the session. Each reply plays once on the default output. No live recordings
or transcripts are saved. Voice and text share the same requests and separate action prompts.

## M6C · Optional streaming

Append `--stream` to the English session command to send each generated
chunk to the player. Without `--live` it renders silently. With `--live` the
same per-turn YES is required. The player can begin before the reply is
complete, so a later error may leave a partial spoken reply. Omit `--stream`
for whole-clip validation before playback. See [measurements](docs/evaluation/M6C.md).

## Try it

From the project directory with Python 3.14 (tested on 3.14.7), run the following commands. Only the Python standard library is used.

```sh
python3 -m unittest discover -s tests -v
python3 -m peter
```

Terminal scrollback may retain typed requests and replies.

Keep future recordings, weights and databases under private/. Ignore rules are a precaution, not access control.

See [architecture](docs/ARCHITECTURE.md) and [progress](PROGRESS.md).

## Development

See [roadmap](ROADMAP.md), [requirements](REQUIREMENTS.md), [testing](TESTING.md), [security](SECURITY.md) and [handover](HANDOVER.md).

M3A verifies the audio format using synthetic samples. See [testing](TESTING.md) for the optional macOS Swift check. The terminal still uses text only.

## List audio devices

Run `python3 -B -m peter.devices` on macOS with Swift command line tools. This separate diagnostic prints input and output names, defaults, channel counts, current stream rates and advertised device rates. It opens no audio streams. Device names may be personal, so review output before sharing.

## One-shot microphone diagnostic (macOS)

Only when ready to record, run `python3 -B -m peter.capture --record 2`. This explicitly requests two seconds from the current default microphone. macOS may request permission. Use Ctrl-C to cancel. Valid durations are whole seconds from 1 to 30. The command prints only the rate, byte count and whether any samples were nonzero. It does not play or save audio. Nonzero samples do not establish speech quality. Normal assistant startup never starts capture.

## Prepare a captured block

Call `peter.resample.prepare_audio(frame)` to convert a mono PCM16 AudioFrame to a 16 kHz AudioUtterance in memory. The default block duration is 20 ms. This function does not start recording or speech recognition.

## Playback diagnostic

On macOS, `python3 -B -m peter.playback --offline` renders a test tone to memory. Apple audio components must be accessible. For audible output only, `python3 -B -m peter.playback --tone` plays one 250 ms tone on the current default output. Check headphone volume first. The diagnostic leaves system settings alone. Ctrl-C cancels.

## One terminal voice turn

Run `python3 -B -m peter.talk --limit 5` in a macOS terminal. Press Enter to authorize one recording, or type q and Enter to quit. Wait for “Recording” before speaking. Press Enter again to finish early. The default limit is 30 seconds. Ctrl-C discards the turn. The command reports duration and frame count, then exits.

Add `--play` only if you want the processed voice replayed once on the default output. Check the output and headphone level first. Audio stays in memory. This is a two-press control, with no global shortcut or speech recognition.

## Verify the audio pipeline

Run `python3 -B -m peter.audio_check` on macOS with Swift tools and audio engine access. This generates two seconds of synthetic audio, converts it to 16 kHz and renders to memory. No recording or audible output. See [M3G results](PROGRESS.md) for the separate one-time live test. Speech recognition remains pending.

## Recognition readiness

Run `python3 -B -m peter.asr_model` to check the CLI and pinned local model file. It does not download anything or use the microphone. See [candidate rationale](DECISIONS.md).

## Transcribe one spoken phrase

With verified Base weights, run `python3 -B -m peter.transcribe --language en --limit 5` in a Mac terminal. Use hi for Hindi or auto for automatic detection. Press Enter to confirm recording, wait for the prompt and press Enter again to finish early. Ctrl-C cancels. Text stays in terminal scrollback. No automatic actions. Mixed-language results can be unreliable.

[Multilingual evaluation](docs/evaluation/M4G.md) found frequent script and meaning errors in Hindi and Hinglish. The English sample is small. Treat every transcript as unverified.

For experimental Hindi input, add `--language hi --devanagari` to the transcription command. [M4H results](docs/evaluation/M4H.md) show fewer Hindi word errors but worse held-out Hinglish results. No default changed. The hint can introduce words that were never spoken.

## Compare local recognition models

Base remains the default. To check the optional Small weights without recording, run `python3 -B -m peter.asr_model --model small`. For an explicit trial, run `python3 -B -m peter.transcribe --model small --language hi --limit 5` and press Enter only when ready. See [paired synthetic results](docs/evaluation/M4I.md). Neither profile authorizes commands.

## Voice synthesis architecture

M5B adds an optional [voice router](peter/synthesis.py) and silent test backend. No custom speech is generated yet. The normal CLI remains text-only. See [architecture](docs/ARCHITECTURE.md) and the [reviewed candidate comparison](docs/research/M5A-TTS-Comparison.md).

## Optional voice reference check

Skip this step for a preset or original synthetic voice. For an authorized speaker, place a clean 3–10 second single-speaker mono PCM16 WAV and its exact UTF-8 transcript under ignored `private/voices/` with the same stem, such as `sample.wav` and `sample.txt`. Use English (en) or Hindi (hi) and a source rate of 24, 32, 44.1, 48, 88.2 or 96 kHz. Use only a voice you have permission to synthesize.

Run `python3 -B -m peter.voice_reference sample --language en --authorized` only when authorized. The command reports duration and source levels. Full-scale samples can suggest clipping. The checker cannot establish identity, permission, speech quality or transcript accuracy. It leaves the original files in place and discards the converted copy on exit. No enrollment, recording or playback occurs.

## M5D · Offline Maya2 preset check

The optional preset diagnostic uses Python 3.12 and mlx-audio 0.6.12 in an isolated environment. After provisioning, run `private/maya-env/bin/python -B -m peter.maya`. It measures one English greeting in memory. It does not play sound, read a reference or enable speech in the normal CLI. See TESTING.md for prerequisites.

## M5E · Private English preview

With the M5D setup and permission for the specific speaker, run
`private/maya-env/bin/python -B -m peter.maya --reference sample --authorized`.
This uses the local WAV and matching text described above. Each run saves a new
owner-only preview under private/voices. It persists until removed. No playback
or enrollment occurs. Omitting both flags runs the preset diagnostic.

## Verify English greetings silently

Run `python3 -B -m peter.greetings professional --offline` or replace professional
with friendly. This checks native rendering in memory. See the
[M5H results](docs/evaluation/M5H.md).

## Approved greetings

Use `python3 -B -m peter.greetings professional` for the morning greeting or
`python3 -B -m peter.greetings friendly` for the welcome back greeting.
Both commands check the file silently. Add `--play` to play once on the default
output. The local files under private/voices/greetings are excluded from Git.

## Qwen3-TTS English comparison

After [local setup](TESTING.md), use only with the speaker's permission.

```
private/maya-env/bin/python -B -m peter.qwen --reference sample --authorized
```

The diagnostic reads the prepared English WAV and transcript, then saves one
new owner-only WAV under private/voices. It uses the shared MLX environment.
No playback, enrollment or change to the default assistant occurs.

The default greeting addresses the owner as “Boss”.

## M5F · Multilingual voice evaluation

See the [six private preview trials](docs/evaluation/M5F.md) and TESTING.md.
This diagnostic leaves the CLI and approved greetings unchanged. English uses the included Qwen adapter. Hindi and Hinglish use the installed Maya2 engine.

## M5G · English streaming

The [English benchmark](docs/evaluation/M5G.md) compares whole clips and
streaming without playback. See TESTING.md for the opt-in command. The CLI
remains text-only.

### Checking local time

Ask “What's the time?” or “What time is it, Peter?” For a user-timed test,
use the live command above with `--turns 1`. Wait for Recording in Terminal
before speaking and press Enter when finished. Live time recognition
remains unverified. See [M13 results](docs/evaluation/V1.md).
