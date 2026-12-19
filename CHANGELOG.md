# Changes

## Unreleased

- M2A established the documentation and verification workflow.
- M1 introduced the offline greeting loop.
- M2B–G added contracts, configuration validation, state transitions, cancellation, adapter error recovery and synthetic integration tests. No dependency changes.
- M3A added a raw audio byte budget and optional Python-to-AVFoundation compatibility check.
- M3B added a read-only macOS endpoint inventory with a separate diagnostic command.
- M3C added an explicit macOS microphone diagnostic with in-memory PCM, duration limits and cancellation. Live verification pending.
- M3D added bounded mono conversion to 16 kHz with anti-alias filtering and lossless framing of partial tails.
- M3E added explicit macOS playback, a ramped diagnostic tone, offline rendering and shared cancellable helper I/O.
- M3F added an interactive Enter-to-start and Enter-to-finish command with optional replay and a 30-second ceiling.
- M3G added a synthetic native pipeline benchmark and regression checks for silent and truncated output.
- M4 added optional CPU-only local transcription, verified Base weights, synthetic language scoring and an explicit microphone command. Hindi and Hinglish remain experimental.
- M4H added optional Devanagari context and paired Hindi and Hinglish evaluation with held-out cases.
- M4I added checksum-verified optional multilingual Small and a paired CPU comparison. Base remains the default.
- M5B added optional single-backend voice routing, in-memory profiles, bounded synthesis chunks, cancellation and test-only silent output. Corrected M5A model and licensing assumptions.
- M5C added a private, opt-in WAV and transcript checker with 24 kHz in-memory reference preparation.
