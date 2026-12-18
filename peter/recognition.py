"""One offline multilingual transcription per process."""
from io import BytesIO
import wave

from .asr_model import preflight
from .audio_process import _run
from .cancellation import TurnToken
from .contracts import AudioUtterance, Transcript
from .errors import AdapterError


def wav_bytes(audio: AudioUtterance) -> bytes:
    first = audio.frames[0]
    if first.sample_rate != 16000 or first.channels != 1:
        raise ValueError("Recognition requires 16 kHz mono PCM16")
    if sum(len(frame.samples) for frame in audio.frames) > 960000:
        raise ValueError("Recognition accepts at most 30 seconds")
    stream = BytesIO()
    with wave.open(stream, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "NONE"))
        for frame in audio.frames:
            wav.writeframesraw(frame.samples)
    return stream.getvalue()


SCRIPT_PROMPT = "नमस्कार। हम हिंदी में बात कर रहे हैं। English words भी इस्तेमाल होते हैं।"


class LocalRecognizer:
    def __init__(self, language: str = "auto", token: TurnToken | None = None,
                 *, devanagari: bool = False, model: str = "base"):
        if language not in ("auto", "en", "hi"):
            raise ValueError("Select auto, en or hi")
        self.devanagari = devanagari
        self.language = language
        self.token = token or TurnToken()
        self.executable, self.model = preflight(model)

    def transcribe(self, audio: AudioUtterance) -> Transcript:
        self.token.checkpoint()
        data = wav_bytes(audio)
        if not any(any(f.samples) for f in audio.frames):
            return Transcript("")
        command = [self.executable, "-m", str(self.model), "-l", self.language,
                   "-ng", "-nt", "-np", "-otxt", "-of", "-", "-f", "-"]
        if self.devanagari:
            command[1:1] = ["--prompt", SCRIPT_PROMPT]
        try:
            raw = _run(command, 90, self.token, data)
            text = raw.decode("utf-8")
        except (OSError, UnicodeError, AdapterError) as exc:
            raise AdapterError("Offline recognition failed.") from exc
        clean = " ".join("".join(c if c.isprintable() else " " for c in text).split())
        return Transcript(clean)
