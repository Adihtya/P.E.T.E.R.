"""M4H paired offline comparison on synthetic speech."""
from dataclasses import dataclass
from statistics import median
from time import perf_counter

from .asr_eval import CASES, synthesize
from .asr_scores import score
from .recognition import LocalRecognizer, SCRIPT_PROMPT

HELD_OUT = {
    "Hindi": (
        "आज मौसम कैसा है",
        "मुझे पानी पीने की याद दिलाओ",
        "मेरी अगली छुट्टी कब है",
        "आवाज़ थोड़ी कम कर दो",
        "कल रात कितनी बारिश हुई",
    ),
    "Hinglish": (
        "मेरी email पढ़ो",
        "दस मिनट का timer लगाओ",
        "इस file का नाम बदलो",
        "आज का schedule बताओ",
        "नया project शुरू करें",
    ),
}


@dataclass(frozen=True)
class Result:
    reference: str
    text: str
    ms: float
    edits: int
    words: int


def rank(rows: list[Result]) -> tuple[int, int, float]:
    # Same reference words across candidates, so total edits rank by pooled WER.
    return (sum(r.edits for r in rows), -sum(r.edits == 0 for r in rows),
            median(r.ms for r in rows))


def evaluate(phrases, engines):
    results = {name: [] for name in engines}
    for phrase in phrases:
        audio = synthesize(phrase, "Lekha")
        for name, engine in engines.items():
            start = perf_counter()
            text = engine.transcribe(audio).text
            ms = (perf_counter() - start) * 1000
            results[name].append(Result(phrase, text, ms, *score(phrase, text)))
    return results


def report(title, results):
    print(f"\n### {title}\n")
    print("| Setting | Edits / words | WER | Exact | Median ms |")
    print("|---|---:|---:|---:|---:|")
    for name, rows in results.items():
        edits, negative_exact, ms = rank(rows)
        words = sum(r.words for r in rows)
        print(f"| {name} | {edits}/{words} | {edits/words:.1%} | "
              f"{-negative_exact}/{len(rows)} | {ms:.0f} |")
    print("\n| Reference | Setting | Transcript | Edits | ms |\n|---|---|---|---:|---:|")
    for name, rows in results.items():
        for r in rows:
            text = r.text.replace("|", "&#124;")
            print(f"| {r.reference} | {name} | {text} | {r.edits} | {r.ms:.0f} |")


def main():
    print("# M4H · Hindi and Hinglish prompt comparison\n")
    print("Whisper Base CPU, whisper.cpp 1.9.6, one synthetic Lekha voice. "
          "Each phrase uses the same audio for all settings. Times include model reload. "
          "Script differences count as word errors. No transliteration or semantic scoring.")
    print(f"\nFixed prompt — {SCRIPT_PROMPT}")
    print("\nSelection minimizes development edits, then favors exact matches and lower median time. "
          "Only compare the selected setting and M4G baseline on fresh phrases. "
          "These samples cannot establish real speaker accuracy.")
    engines = {language + (" + prompt" if hint else ""):
               LocalRecognizer(language, devanagari=hint)
               for language in ("hi", "auto") for hint in (False, True)}
    for group, fresh in HELD_OUT.items():
        _, baseline, development = CASES[group]
        print(f"\n## {group}")
        results = evaluate(development, engines)
        report("Development", results)
        winner = min(results, key=lambda name: rank(results[name]))
        print(f"\nSelected **{winner}**. Baseline **{baseline}**.")
        report("Held out", evaluate(fresh, {k: engines[k] for k in (baseline, winner)}))


if __name__ == "__main__":
    main()
