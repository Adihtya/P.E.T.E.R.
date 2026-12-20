# M6B · Repeated English greetings

Two fresh Python 3.12 processes on the M5 MacBook Air. Each synthetic turn
used Samantha, Whisper Base, a deterministic greeting rule, Qwen3-TTS Base
with 320 ms streaming and a 256 MiB MLX free cache, native offline rendering
and a second Whisper Base check. All six input and output phrases matched
after normalization. No microphones, speakers or new downloads were used.

| Session | Turn | Reply ready (s) | Full check (s) | Audio (s) |
|---|---:|---:|---:|---:|
| A | 1 | 5.423 | 29.550 | 0.960 |
| A | 2 | 0.914 | 4.041 | 1.200 |
| A | 3 | 0.749 | 3.640 | 0.960 |
| B | 1 | 4.104 | 7.217 | 0.800 |
| B | 2 | 0.715 | 4.086 | 0.960 |
| B | 3 | 0.709 | 3.597 | 0.960 |

Peak process footprints from macOS time -l were 4.315 GB and 4.126 GB.
Session A checked the native report inline. Session B used verify_offline
from M5H. Both used the same native offline renderer.

Reply timing begins at the router factory and ends after whole-clip validation.
It includes model verification and load on turn one. Median follow-up preparation
was 0.732 s. Full timing also includes fixture creation, both recognition passes,
native compilation and rendering, plus setup on turn one. The slow first check
in A was not isolated. These small samples do not estimate live latency.
The Transformers model-type warning persisted. Recognition, live consent and
acoustic conditions need separate testing before wider use.
