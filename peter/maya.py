"""Standalone offline Maya2 speech diagnostic. No playback or voice enrollment."""
import argparse
from array import array
import tempfile
import wave
from contextlib import closing
from hashlib import file_digest
from math import isfinite
import os
from pathlib import Path
import sys
from time import perf_counter

from .errors import AdapterError
from .synthesis import AudioFrame, Speaker, TurnToken, VoiceRouter
from .voice_reference import ROOT, levels, prepare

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
        self.options = self.parameters(speaker, language)
        token.checkpoint()
        verify()
        token.checkpoint()
        from mlx_audio.tts.utils import load
        self.model = load(str(MODEL))
        self.token = token

    @staticmethod
    def parameters(speaker: Speaker, language: str) -> dict:
        if speaker != Speaker("Siddhant") or language != "en":
            raise AdapterError("Only the explicit English diagnostic preset is available.")
        return {"voice": "Siddhant", "lang_code": "en"}

    def synthesize(self, text):
        self.token.checkpoint()
        with closing(self.model.generate(text, **self.options)) as results:
            for result in results:
                if result.sample_rate != 24000 or result.audio.ndim != 1:
                    raise AdapterError("Unexpected Maya2 audio format")
                yield from frames(result.audio.tolist(), self.token)

    def close(self):
        self.model = None
        self.options.clear()


class MayaReference(MayaPreset):
    @staticmethod
    def parameters(speaker: Speaker, language: str) -> dict:
        ref = speaker.reference
        if language != "en" or ref is None or ref.language != "en" or ref.authorized is not True:
            raise AdapterError("Authorized English reference required.")
        samples = array("h", ref.audio.samples)
        return dict(conditioning="icl", lang_code="en", ref_lang="en",
                    ref_text=ref.transcript, ref_audio=[x / 32768 for x in samples])


def save_preview(data: bytes) -> Path:
    if ROOT.is_symlink() or ROOT.parent.is_symlink():
        raise AdapterError("Invalid preview directory.")
    with tempfile.NamedTemporaryFile(dir=ROOT, prefix="preview-", suffix=".wav",
                                     delete=False) as out:
        try:
            with wave.open(out, "wb") as wav:
                wav.setparams((1, 2, 24000, 0, "NONE", ""))
                wav.writeframes(data)
        except Exception:
            Path(out.name).unlink(missing_ok=True)
            raise
        return Path(out.name)


def select(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--reference")
    parser.add_argument("--authorized", action="store_true")
    args = parser.parse_args(argv)
    if (args.reference is not None) != args.authorized:
        parser.error("--reference and --authorized must be used together")
    if args.reference is None:
        return MayaPreset, Speaker("Siddhant")
    ref, _ = prepare(args.reference, "en", authorized=args.authorized)
    return MayaReference, Speaker("local", ref)


def main():
    os.environ.update(HF_HOME=str(PRIVATE / "maya-cache"), HF_HUB_OFFLINE="1",
                      HF_HUB_DISABLE_TELEMETRY="1")
    backend, speaker = select(sys.argv[1:])
    start = perf_counter()

    def measure(stream, token):
        data = b"".join(frame.samples for frame in stream)
        stats = levels(AudioFrame(data, 24000))
        print(f"{len(data)/48000:.3f} s audio, {stats.peak_dbfs:.1f} dBFS peak, "
              f"{perf_counter()-start:.3f} s including verification and loading")

        if speaker.reference is not None:
            token.checkpoint()
            print("Private preview:", save_preview(data).name)

    router = VoiceRouter({"en": backend}, measure)
    router.register(speaker)
    router.bind(speaker.name, "en")("Hello, I am Peter. How can I help you?", TurnToken())


if __name__ == "__main__":
    try:
        main()
    except (AdapterError, ImportError, OSError) as exc:
        sys.exit(str(exc))
