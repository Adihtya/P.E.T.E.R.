# Handover · M5B complete

Read AGENTS.md and SECURITY.md. Base and Small remain local. The default CLI is text-only. M5B has a silent mock and a synthetic test suite. The full 101-test run passed. No TTS backend installed. See docs/ARCHITECTURE.md and docs/research/M5A-TTS-Comparison.md.

Next is M5C. Establish speaker authorization and the intended local reference source first. For a Maya2 trial target a clean 3–10 second single-speaker clip, exact transcript and reference language. Prepare mono 24 kHz PCM16 separately from the 16 kHz ASR path. Do not record, play audio, install ML packages, download weights or train without approval. Keep NED independent.

M5D should test one local engine offline before conditioning in M5E. M5F should evaluate perceived identity and pronunciation on matched English, Hindi and mixed-language prompts. M5G should profile streaming, cancellation and memory. M5H should review acceptance with the owner.
