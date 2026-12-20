# M6C · Streaming playback

One final synthetic three-turn session on the M5 MacBook Air with the M6B
fixture, Whisper Base, Qwen and offline Swift player. All times in seconds.
The native player compiled once in 0.281 s. Peak footprint was 4.128 GB.

| Turn | Synthetic input | Recognition | First acknowledgement | Player complete | Audio | Full turn |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 0.666 | 0.860 | 3.503 | 4.058 | 1.280 | 6.878 |
| 2 | 0.731 | 0.879 | 0.337 | 0.721 | 0.960 | 3.227 |
| 3 | 0.730 | 0.881 | 0.338 | 0.781 | 1.040 | 3.304 |

The two player columns start at the router factory after recognition and include
generation, helper launch, and model setup on turn one. They overlap and must
not be added. First acknowledgement means the helper accepted a packet and
rendered all but the reserved tail offline. Full turn includes the second
recognition pass. Both greeting checks passed on all turns. The Transformers
model-type warning persisted. No live capture timing was collected.

## Boundary and shutdown checks

Draining the offline player between packets initially caused intermittent
sample mismatches. Keeping up to 1,024 samples queued fixed the reproducer.
35 synthetic checks passed using a 7,680-sample packet followed by tails
of 1, 2, 128, 960, 1,024, 1,920 and 7,680 samples, repeated five times.

The first authorized output-only preview acknowledged completion but crashed
during semaphore destruction. The drain barrier now releases its permits.
A separate approved replay of the same 2.400 s saved preview passed cleanly.
All 57,600 samples were submitted in eight packets. First scheduling acknowledgement
took 0.164 s and completion including exit took 2.694 s. No microphone or
volume change. Both permissions are spent. The saved preview was immediately
available, so this does not establish live Qwen playback quality, the absence
of underruns or time to first audible sound.
