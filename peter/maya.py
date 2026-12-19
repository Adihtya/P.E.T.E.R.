"""Standalone offline Maya2 preset diagnostic. No playback or voice enrollment."""
from array import array
from contextlib import closing
from hashlib import file_digest
from math import isfinite
import os
from pathlib import Path
import sys
from time import perf_counter

from .errors import AdapterError
from .synthesis import AudioFrame, Speaker, TurnToken, VoiceRouter
from .voice_reference import levels

PRIVATE = Path(__file__).resolve().parents[1] / "private"
MODEL = PRIVATE / "models" / "maya2-native"
FILES = {
    "model-00001-of-00002.safetensors": (5000017272, "a6f3488abb925ec758a3e6908ffa105f4b2db93662e1471be6819111196c7f8c"),
    "model-00002-of-00002.safetensors": (4862496, "5e3bfab00767a3035a93f527c6021e7ab01988d63ddf137ccbf1edb13e4d75d2"),
    "backbone/tokenizer.json": (16103051, "26c51f9b772f9084ed6bdeabc44b7c15397c12966bfa3e1c09b025e82f4fdbaf"),
}


def verify(root=MODEL):
    for name, (size, digest) in FILES.items():
        path = root / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size != size:
            raise AdapterError(f"Missing or incomplete {name}")
        with path.open("rb") as source:
            if file_digest(source, "sha256").hexdigest() != digest:
                raise AdapterError(f"Checksum mismatch for {name}")


def frames(samples, token):
    pcm = array("h")
    for value in samples:
        if not isfinite(value):
            raise AdapterError("Invalid speech sample")
        pcm.append(round(max(-1, min(1, value)) * 32767))
        if len(pcm) == 24000:
            token.checkpoint()
            yield AudioFrame(pcm.tobytes(), 24000)
            pcm = array("h")
    if pcm:
        token.checkpoint()
        yield AudioFrame(pcm.tobytes(), 24000)


class MayaPreset:
    def __init__(self, speaker: Speaker, language: str, token: TurnToken):
        if speaker != Speaker("Siddhant") or language != "en":
            raise AdapterError("Only the explicit English diagnostic preset is available.")
        token.checkpoint()
        verify()
        token.checkpoint()
        from mlx_audio.tts.utils import load
        self.model = load(str(MODEL))
        self.token = token

    def synthesize(self, text):
        self.token.checkpoint()
        with closing(self.model.generate(text, voice="Siddhant", lang_code="en")) as results:
            for result in results:
                if result.sample_rate != 24000 or result.audio.ndim != 1:
                    raise AdapterError("Unexpected Maya2 audio format")
                yield from frames(result.audio.tolist(), self.token)

    def close(self):
        self.model = None


def main():
    os.environ.update(HF_HOME=str(PRIVATE / "maya-cache"), HF_HUB_OFFLINE="1",
                      HF_HUB_DISABLE_TELEMETRY="1")
    start = perf_counter()

    def measure(stream, token):
        data = b"".join(frame.samples for frame in stream)
        stats = levels(AudioFrame(data, 24000))
        print(f"{len(data)/48000:.3f} s audio, {stats.peak_dbfs:.1f} dBFS peak, "
              f"{perf_counter()-start:.3f} s including verification and loading")

    router = VoiceRouter({"en": MayaPreset}, measure)
    router.register(Speaker("Siddhant"))
    router.bind("Siddhant", "en")("Hello, I am Peter. How can I help you?", TurnToken())


if __name__ == "__main__":
    try:
        main()
    except (AdapterError, ImportError, OSError) as exc:
        sys.exit(str(exc))
