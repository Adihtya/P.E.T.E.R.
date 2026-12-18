"""Local synthetic speech fixtures. No microphone, playback or saved transcripts."""
from pathlib import Path
import subprocess
import tempfile
import wave

from .contracts import AudioFrame, AudioUtterance
from .errors import AdapterError
from .resample import prepare_audio


def synthesize(text: str, voice: str) -> AudioUtterance:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "fixture.wav"
        subprocess.run(["/usr/bin/say", "-v", voice, "-o", str(path),
                        "--data-format=LEI16@16000", text], check=True, timeout=30)
        with wave.open(str(path)) as wav:
            if wav.getparams()[:3] != (1, 2, 16000):
                raise AdapterError("Unexpected synthetic format")
            pcm = wav.readframes(wav.getnframes())
    if not any(pcm):
        raise AdapterError("Empty synthetic speech. Check local voice availability.")
    return prepare_audio(AudioFrame(pcm))


CASES = {
    "English": ("Samantha", "en", (
        "Hello Peter, open the calendar.",
        "What time is it now?",
        "Please remember my favorite color is blue.",
        "Show me my notes for today.",
        "Stop talking now.",
    )),
    "Hindi": ("Lekha", "hi", (
        "नमस्ते पीटर आज कौन सा दिन है",
        "अभी कितने बजे हैं",
        "मेरा नाम आदित्य है",
        "मुझे कल सुबह याद दिलाना",
        "कृपया बोलना बंद करो",
    )),
    "Hinglish": ("Lekha", "auto", (
        "Peter मेरा calendar खोलो",
        "आज की meeting कब है",
        "मेरे notes दिखाओ",
        "मुझे एक reminder लगाना है",
        "music बंद करो",
    )),
}


def benchmark() -> None:
    import resource
    from statistics import median
    from time import perf_counter

    from .asr_scores import score
    from .recognition import LocalRecognizer

    print("# M4G · Synthetic speech results\n")
    print("CPU, multilingual Base, whisper.cpp 1.9.6. Each CLI invocation reloads the model.")
    print("Latency includes WAV encoding and CLI startup, excluding voice generation and preflight.")
    print("Exact matches ignore punctuation and case. Script differences count as errors.")
    print("Five synthetic examples per group cannot estimate personal accuracy.\n")
    for group, (voice, language, phrases) in CASES.items():
        backend = LocalRecognizer(language)
        edits = total = matches = 0
        times = []
        print(f"## {group} · {voice} · {language}\n")
        print("| Reference | Transcript | Edits | ms |")
        print("|---|---|---:|---:|")
        for phrase in phrases:
            audio = synthesize(phrase, voice)
            start = perf_counter()
            text = backend.transcribe(audio).text
            times.append((perf_counter() - start) * 1000)
            errors, count = score(phrase, text)
            edits += errors
            total += count
            matches += errors == 0
            print(f"| {phrase} | {text.replace('|', '&#124;')} | {errors} | {times[-1]:.0f} |")
        print(f"\n{matches}/{len(phrases)} exact, {edits}/{total} word edits "
              f"({edits/total:.1%} WER), median {median(times):.0f} ms.\n")
    rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    print(f"macOS child-process peak RSS including voice tools: {rss/1048576:.1f} MiB.")


if __name__ == "__main__":
    benchmark()
