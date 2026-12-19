# M5F · English, Hindi and Hinglish

Two new lines per language use the same authorized English reference. Professional
and friendly describe the writing. Delivery has not been judged. See CASES in
peter/voice_eval.py. Each language used a fresh process with one backend.
The English adapter came from PR #3 commit 9903872, verified byte-for-byte
against the local evaluation copy. Transformers repeated its model-type warning.
Maya2 used reference-only conditioning and the Hindi language setting for both
Hindi and mixed speech. There were no device operations or new model downloads.

| Language | Engine | Style | Clip seconds | Render seconds | Word edits / words |
|---|---|---|---:|---:|---:|
| English | Qwen | Professional | 2.000 | 1.977 | 0/7 |
| English | Qwen | Friendly | 2.240 | 1.781 | 0/8 |
| Hindi | Maya2 | Professional | 2.800 | 2.965 | 3/8 |
| Hindi | Maya2 | Friendly | 3.040 | 2.878 | 5/6 |
| Hinglish | Maya2 | Professional | 1.920 | 2.453 | 6/6 |
| Hinglish | Maya2 | Friendly | 2.960 | 2.863 | 6/8 |

Render time includes generation, conversion and level checks, excluding model load,
file output and recognition. One stochastic take per line cannot establish typical
latency. An initial Hindi recognition timeout left an extra private preview. Both
Hindi lines were regenerated after fixing interrupted pipe writes on Python 3.12.

Whisper Small used English for English and Hindi for both other cases.
The score counts word insertions, deletions and substitutions after punctuation
and case normalization. Alternate scripts count as edits. Rechecking the same
Hinglish files with the Devanagari prompt yielded 5/6 and 8/8. Keep the hint off.
These numbers measure the complete round trip. Listen for pronunciation,
speaker continuity and warmth before choosing a multilingual engine.
