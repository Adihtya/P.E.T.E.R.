"""Compare two verified local models on paired, synthetic macOS speech."""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import resource
from time import perf_counter

from .asr_compare import Result, report
from .asr_eval import CASES, synthesize
from .asr_scores import score
from .contracts import AudioUtterance
from .errors import AdapterError
from .recognition import LocalRecognizer

FRESH = {
    "English": ("Please switch off the lights", "Read the next page aloud",
                "How far is the nearest station", "Start a new conversation",
                "Set an alarm for seven tomorrow"),
    "Hindi": ("मुझे एक कहानी सुनाओ", "आज बाहर कितनी गर्मी है",
              "किताब का पहला पन्ना पढ़ो", "शाम को दूध लाना है", "अगली ट्रेन कब आएगी"),
    "Hinglish": ("मेरी playlist चालू करो", "इस message को पढ़ो",
                 "आज का weather कैसा है", "एक नया folder बनाओ", "कल की flight कितने बजे है"),
}


@lru_cache(maxsize=6)
def backend(model: str, language: str) -> LocalRecognizer:
    return LocalRecognizer(language, model=model)


def measure(model: str, language: str, phrase: str, audio: AudioUtterance) -> tuple[Result, int]:
    engine = backend(model, language)
    start = perf_counter()
    try:
        text = engine.transcribe(audio).text
    except AdapterError as error:
        if not isinstance(error.__cause__, UnicodeDecodeError):
            raise
        text = ""
    elapsed = (perf_counter() - start) * 1000
    peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return Result(phrase, text or "— no usable text —", elapsed, *score(phrase, text)), peak


def main() -> None:
    print("# M4I · Multilingual Base and Small on macOS\n")
    print("CPU whisper.cpp 1.9.6, no script prompt. Both models receive identical PCM. "
          "Each pair runs sequentially, alternating the first model. Timing includes "
          "CLI launch and model reload, excluding synthesis, worker transfer and checksum checks. "
          "WER counts script changes. Exact matches ignore punctuation and case. "
          "These synthetic voices cannot predict accuracy on personal speech. "
          "Invalid UTF-8 or empty output counts as a full deletion and is marked no usable text.")
    peaks = {}
    with ProcessPoolExecutor(1) as base, ProcessPoolExecutor(1) as small:
        workers = {"base": base, "small": small}
        for split in ("Regression", "Fresh"):
            print(f"\n## {split}")
            for group, (voice, language, original) in CASES.items():
                rows = {key: [] for key in workers}
                phrases = original if split == "Regression" else FRESH[group]
                for i, phrase in enumerate(phrases):
                    clip = synthesize(phrase, voice)
                    for key in (list(workers) if i % 2 == 0 else list(reversed(workers))):
                        row, peak = workers[key].submit(measure, key, language, phrase, clip).result()
                        rows[key].append(row)
                        peaks[key] = max(peaks.get(key, 0), peak)
                report(f"{group} · {voice} · {language}", rows)
    print("\n## Peak recognizer RSS\n")
    for key, peak in peaks.items():
        print(f"- {key} — {peak / 1048576:.1f} MiB")
    print("\nEach worker launches only its assigned recognizer. macOS child RSS excludes the "
          "Python parent and synthetic voice generation.")


if __name__ == "__main__":
    main()
