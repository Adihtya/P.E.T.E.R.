# Handover · M5A complete

Read AGENTS.md and SECURITY.md. Base and Small are verified under private/models. See docs/evaluation/M4I.md and TESTING.md. Base remains the default. Small is optional for reviewed transcription. Neither is reliable enough for unattended commands. The normal CLI stays text-only. No live consent remains.

M5A research complete: docs/research/M5A-TTS-Comparison.md compares 8 TTS candidates. Top recommendation: MLX-Audio multi-model stack (Qwen3-TTS for English streaming/cloning, Maya2 for Hindi/Hinglish streaming/cloning, Kokoro for preset fallback). All Apache 2.0 / MIT licensed. Combined RAM ~1.6 GB with Whisper Base. No model weights downloaded. Piper (ONNX) and F5-TTS (MPS) documented as fallbacks. XTTS-v2 excluded (no MPS). OpenVoice V2 cross-lingual only for Hindi.

Next is M5B architecture: replaceable SpeechSynthesizer protocol, multi-model routing, speaker profiles, streaming buffer, model lifecycle, integration with turn loop. Keep samples private. Obtain approval before new weights. Keep NED separate and verify each phase push.
