"""One offline language comparison per process. No device access."""
import argparse
from contextlib import closing
import os
import sys
from time import perf_counter

from .asr_scores import score
from .errors import AdapterError
from .maya import MayaReference, save_preview
from .recognition import LocalRecognizer
from .resample import prepare_audio
from .synthesis import AudioFrame, Speaker, TurnToken
from .voice_reference import ROOT, levels, prepare

CASES = {
    "en": ("Boss, shall we review today's schedule?",
           "Nice work, Boss! Ready for a short break?"),
    "hi": ("बॉस, क्या हम आज की योजना देख लें?",
           "बहुत बढ़िया, बॉस! थोड़ा आराम करें?"),
    "hinglish": ("Boss, आज का schedule review करें?",
                 "Great work, Boss! अब एक छोटा break लें?"),
}


class MayaTrial(MayaReference):
    @staticmethod
    def parameters(speaker: Speaker, language: str) -> dict:
        if language not in ("hi", "hinglish"):
            raise AdapterError("Select Hindi or mixed speech.")
        options = MayaReference.parameters(speaker, "en")
        return dict(options, lang_code="hi", max_tokens=100)


def render(backend, text: str, token: TurnToken) -> AudioFrame:
    data = bytearray()
    with closing(backend.synthesize(text)) as stream:
        for frame in stream:
            token.checkpoint()
            if (frame.sample_rate != 24000 or frame.channels != 1
                    or len(data) + len(frame.samples) > 480000):
                raise AdapterError("Invalid trial format or duration.")
            data.extend(frame.samples)
    if not data:
        raise AdapterError("Empty speech.")
    clip = AudioFrame(bytes(data), 24000)
    if levels(clip).full_scale_samples:
        raise AdapterError("Clipped speech.")
    return clip


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("language", choices=CASES)
    parser.add_argument("--reference", required=True)
    parser.add_argument("--authorized", required=True, action="store_true")
    args = parser.parse_args(argv)
    lang = args.language
    engine = "qwen" if lang == "en" else "maya"
    os.environ.update(HF_HOME=str(ROOT.parent / (engine + "-cache")),
                      HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
    factory = MayaTrial
    if lang == "en":
        try:
            from .qwen import QwenReference
        except ModuleNotFoundError as exc:
            raise AdapterError("English requires the optional Qwen adapter.") from exc
        factory = QwenReference
    token = TurnToken()
    ref, _ = prepare(args.reference, "en", authorized=args.authorized)
    recognizer = LocalRecognizer("en" if lang == "en" else "hi", model="small")
    clips = []
    with closing(factory(Speaker("local", ref), lang, token)) as backend:
        for text in CASES[lang]:
            start = perf_counter()
            clip = render(backend, text, token)
            clips.append((text, clip, perf_counter() - start))
    for style, (text, clip, seconds) in zip(("professional", "friendly"), clips):
        path = save_preview(clip.samples)
        result = recognizer.transcribe(prepare_audio(clip))
        edits, count = score(text, result.text)
        print(lang, style, path.name, f"audio={len(clip.samples)/48000:.3f}s",
              f"render={seconds:.3f}s edits={edits}/{count}")


if __name__ == "__main__":
    try:
        main()
    except (AdapterError, OSError, ImportError) as exc:
        sys.exit(str(exc))
