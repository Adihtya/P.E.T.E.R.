# M5G · English Qwen3-TTS

On the 16 GB M5 MacBook Air, six separate Python 3.12 processes used MLX-Audio
0.6.12, local BF16 Base 0.6B and the same authorized English reference.
Each loaded once and rendered the same three lines in order with MLX seeds
43, 44 and 45. See peter/voice_bench.py. Times in seconds. Each triple follows
prompt order. Footprint is macOS time -l peak memory footprint in decimal GB.

| Mode | Setup | First PCM | Complete PCM | Peak GB |
|---|---:|---|---|---:|
| Whole | 3.686 | 2.819 / 1.776 / 1.718 | 2.907 / 1.797 / 1.737 | 11.539 |
| Stream | 3.282 | 0.605 / 0.304 / 0.301 | 1.982 / 1.456 / 1.392 | 6.162 |
| Limited | 2.916 | 0.375 / 0.319 / 0.303 | 1.768 / 1.444 / 1.402 | 4.349 |
| Limited | 2.802 | 0.433 / 0.313 / 0.323 | 1.813 / 1.458 / 1.492 | 4.350 |
| Stream | 2.885 | 0.394 / 0.318 / 0.317 | 1.745 / 1.393 / 1.457 | 6.173 |
| Whole | 2.980 | 2.262 / 1.819 / 1.775 | 2.347 / 1.846 / 1.798 | 11.544 |

Setup includes reference preparation, imports inside main, verification and
load. First PCM starts at the synthesis call and ends at the first returned
frame. Whole decodes the complete clip before yielding its first frame.
Stream requests 320 ms chunks. Limited also caps the MLX free cache at
256 MiB. This limit applies only to reusable allocations in that process.

First pass saved private peak-matched WAVs after timing. Durations were
2.80, 2.32 and 2.40 s in all runs. Both streaming modes yielded identical
saved PCM for each prompt. Whisper Small matched all six distinct saved
waveforms after normalization. Second pass reversed mode order without
saving. No audible playback. Streaming is a candidate for M5H. Listen for
seams and pacing before choosing a default. Short trials do not establish
sustained performance. No time to audible output was measured.

Transformers warned of a model-type mismatch. Local metadata identifies
qwen3_tts Base, Qwen2Tokenizer and the 12 Hz speech tokenizer. MLX-Audio
uses AutoTokenizer on the model directory. The cause is unresolved. Keep
the warning visible and retest before upgrading the runtime.
