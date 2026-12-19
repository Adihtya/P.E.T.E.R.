# Decisions

- ADR-001. Use one local Python process and injected adapters to keep the control flow easy to test. Revisit isolation when adding heavy models.
- ADR-002. Keep NED independent. Its story completion evaluation provides no basis for granting execution authority.
- ADR-003. Require offline custom voice in V1. Audio libraries, pretrained weights, storage backend and runtime changes remain undecided.
- ADR-004. Use frozen data objects and structural protocols for adapter boundaries. Keep existing string callbacks compatible.
- ADR-005. Use one cancellation event per synchronous turn. This isolates later turns from old signals. Revisit interruptible I/O in M3.
- ADR-006. Evaluate a native macOS helper first for M3B. The installed Apple toolchain can decode our PCM fixture without adding Python packages. This trades portability and a build step for native integration. A sounddevice/PortAudio adapter would keep more code in Python but would add third-party dependencies requiring compatibility and license review. No production backend selected or installed.

## M4A · Offline recognition candidates

Prefer the installed whisper.cpp 1.9.6 CLI for an isolated trial. It accepts a local model, avoids Python ML packages and can run CPU-only. A process per turn reloads weights. Measure that cost before considering a persistent worker. OpenAI's Python implementation would add a PyTorch environment. Training from scratch would first require licensed multilingual speech, transcripts, compute and a separate evaluation project.

[Upstream estimates](https://github.com/ggml-org/whisper.cpp#memory-usage) for multilingual base are 142 MiB storage and about 388 MB memory. Small increases these to 466 MiB and about 852 MB. Neither figure measures this Mac. Start with base, compare larger models only after separate approval. [OpenAI licenses the weights under MIT](https://github.com/openai/whisper#license). The English-only variants cannot serve the multilingual target.

Candidate [converted weights](https://huggingface.co/ggerganov/whisper.cpp/blob/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-base.bin) have 147951465 bytes and SHA-256 60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe from publisher metadata. No automatic download or redistribution.

## M4D · Selected backend

Use the existing MIT whisper.cpp 1.9.6 CLI and approved multilingual Base in CPU mode. Explicit text stdout is required with stdin input on this installation.

## M4H · Keep script prompting experimental

Retain the original defaults. A fixed prompt improved Hindi word edits but degraded held-out mixed speech. Compare multilingual Small only after separate approval, using the same audio across candidates and additional unseen phrases. Include script-aware review and measured latency before considering adoption.

## M4I · Multilingual Small trial

Aditya approved the [Small conversion](https://huggingface.co/ggerganov/whisper.cpp/blob/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-small.bin) at the same revision as Base. Local verification requires 487601967 bytes and SHA-256 1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b. Both files remain under ignored private/models. No redistribution.

Keep Base as the default. Small reduced Hindi and Hinglish word edits but took over five and eight seconds respectively at the median on fresh CPU trials. It tied Base in English. Offer Small explicitly for reviewed transcription. Neither model has command authority.

## M5B · One backend per turn

Prefer a single multilingual voice candidate before splitting English and Hindi across engines. Maya2 Native is a research candidate only. See the [license and resource review](docs/research/M5A-TTS-Comparison.md). No dependency or weight approval is implied. Prioritize a stable speaker across languages, graceful cancellation and no network access. Compare peak RSS and system pressure, cold and warm latency to first chunk, generated duration and real-time factor before enabling model reuse.
