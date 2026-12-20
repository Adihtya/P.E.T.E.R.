"""Offline English Qwen3-TTS comparison with an explicitly authorized reference."""
import argparse
from array import array
from contextlib import closing
from hashlib import file_digest
import os
from pathlib import Path
import sys
import tempfile
from time import perf_counter
import wave

from .errors import AdapterError
from .maya import frames
from .synthesis import AudioFrame, Speaker, TurnToken, VoiceRouter
from .voice_reference import ROOT, levels, prepare

MODEL = ROOT.parent / "models" / "qwen3-tts-base"
PROMPT = "Hey, I'm Peter! What are we working on today?"
WEIGHTS = {
    "model.safetensors": (1829344448, "d7c7ed3e3464e3e59de0f955b3755891fa8319ff061c3f0307fe2e1343bc122d"),
    "speech_tokenizer/model.safetensors": (682293092, "836b7b357f5ea43e889936a3709af68dfe3751881acefe4ecf0dbd30ba571258"),
}


def verify(root: Path = MODEL) -> None:
    for name, (size, expected) in WEIGHTS.items():
        path = root / name
        if (root.is_symlink() or path.parent.is_symlink() or path.is_symlink()
                or not path.is_file() or path.stat().st_size != size):
            raise AdapterError(f"Missing or incomplete {name}")
        with path.open("rb") as source:
            if file_digest(source, "sha256").hexdigest() != expected:
                raise AdapterError(f"Checksum mismatch for {name}")


class QwenReference:
    def __init__(self, speaker: Speaker, language: str, token: TurnToken):
        ref = speaker.reference
        if not ref or not ref.authorized or ref.language != "en" or language != "en":
            raise AdapterError("Authorized English reference required.")
        token.checkpoint()
        verify()
        token.checkpoint()
        import mlx.core as mx
        from mlx_audio.tts.utils import load_model
        self.model = load_model(str(MODEL))
        self.token = token
        self.audio = mx.array(array("h", ref.audio.samples).tolist(), dtype=mx.float32) / 32768
        self.transcript = ref.transcript

    def synthesize(self, text: str, *, stream: bool = False,
                   token: TurnToken | None = None):
        if self.model is None:
            raise AdapterError("Qwen backend closed.")
        token = token or self.token
        token.checkpoint()
        with closing(self.model.generate(
            stream=stream, streaming_interval=0.32,
            text=text, lang_code="english", max_tokens=100,
            ref_audio=self.audio, ref_text=self.transcript, verbose=False,
        )) as results:
            for result in results:
                token.checkpoint()
                if result.sample_rate != 24000 or result.audio.ndim != 1:
                    raise AdapterError("Unexpected Qwen audio format.")
                yield from frames(result.audio.tolist(), token)

    def close(self):
        self.model = self.audio = self.transcript = None


def preview(stream, token: TurnToken) -> None:
    data = b"".join(frame.samples for frame in stream)
    stats = levels(AudioFrame(data, 24000))
    if stats.full_scale_samples or ROOT.is_symlink() or ROOT.parent.is_symlink():
        raise AdapterError("Clipped audio or unsafe output directory.")
    # Match the peak of the previous comparison clips without altering timing.
    pcm = array("h", data)
    peak = max(map(abs, pcm))
    matched = array("h", (round(x * 4400 / peak) for x in pcm))
    token.checkpoint()
    with tempfile.NamedTemporaryFile(dir=ROOT, prefix="qwen-", suffix=".wav",
                                     delete=False) as out:
        try:
            with wave.open(out, "wb") as wav:
                wav.setparams((1, 2, 24000, 0, "NONE", ""))
                wav.writeframes(matched.tobytes())
        except Exception:
            Path(out.name).unlink(missing_ok=True)
            raise
    print(f"{len(data)/48000:.3f} s, original peak {stats.peak_dbfs:.1f} dBFS")
    print("Private preview:", Path(out.name).name)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--reference", required=True)
    parser.add_argument("--authorized", action="store_true", required=True)
    args = parser.parse_args(argv)
    os.environ.update(HF_HOME=str(ROOT.parent / "qwen-cache"), HF_HUB_OFFLINE="1",
                      HF_HUB_DISABLE_TELEMETRY="1")
    start = perf_counter()
    ref, _ = prepare(args.reference, "en", authorized=args.authorized)
    router = VoiceRouter({"en": QwenReference}, preview)
    router.register(Speaker("local", ref))
    router.bind("local", "en")(PROMPT, TurnToken())
    print(f"{perf_counter()-start:.3f} s including verification, load and write")


if __name__ == "__main__":
    try:
        main()
    except (AdapterError, ImportError, OSError) as exc:
        sys.exit(str(exc))
