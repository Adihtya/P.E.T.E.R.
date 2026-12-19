# M5H · English offline rendering

The owner indicated readiness to proceed after the M5G previews. Keep both
delivery styles and the preferred address “Boss”. No formal listening scores
were collected. The following checks used local files without device playback.

| Clip | Samples at 24 kHz | Seconds |
|---|---:|---:|
| Professional greeting | 67,200 | 2.80 |
| Friendly greeting | 80,640 | 3.36 |
| Optimized morning | 67,200 | 2.80 |
| Optimized planning | 55,680 | 2.32 |
| Optimized encouragement | 57,600 | 2.40 |

All five clips passed. Their peaks were 0.13428 of full scale. The three
optimized WAVs were split into 7,680-sample frames with a shorter tail before
the whole-clip bridge. Across 328,320 samples the native offline engine stayed
within half a PCM16 step of the input. A synthetic 2,049-sample case exercised
both PCM extremes, an uneven frame boundary and a one-sample final render block.

This covers saved audio and offline rendering. It cannot detect unnatural prosody
already present in the input, live device latency or underruns. Cancellation was
tested before launch. The physical output and microphone remained off.
Next, evaluate a bounded playback queue before integrating live voice turns.
