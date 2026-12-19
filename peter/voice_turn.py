"""One local English greeting. Synthetic input and silent rendering by default."""
import argparse
import os
import sys
from time import perf_counter

from .asr_eval import synthesize
from .asr_scores import words
from .capture import capture
from .contracts import AudioFrame, AudioUtterance
from .core import Assistant, basic_reply
from .errors import AdapterError, OperationCancelled
from .playback import _render, play
from .qwen import QwenReference
from .recognition import LocalRecognizer
from .resample import prepare_audio
from .synthesis import Speaker, TurnToken, VoiceRouter, deliver_clip
from .voice_reference import ROOT, levels, prepare

FIXTURE = "Hello, Peter."


def reply(text: str) -> str:
    tokens = words(text)
    if tokens and tokens[0] in ("hello", "hi", "hey") and tokens[1:] in ([], ["peter"]):
        return basic_reply("hello")
    return basic_reply("unsupported")


def check_output(clip: AudioUtterance) -> AudioFrame:
    pcm = AudioFrame(b"".join(f.samples for f in clip.frames), clip.frames[0].sample_rate)
    if pcm.sample_rate != 24000 or levels(pcm).full_scale_samples:
        raise AdapterError("Invalid speech output.")
    return pcm


def configure_cache() -> None:
    import mlx.core as mx
    mx.set_cache_limit(256 * 1024 * 1024)


def run(reference: str, *, authorized: bool, live: bool = False) -> None:
    if authorized is not True:
        raise AdapterError("Reference authorization required.")
    if live and (not sys.stdin.isatty() or input(
            "Type YES for one microphone capture (up to 3 seconds) and one audible reply "
            "on the default output: ") != "YES"):
        raise AdapterError("Live turn cancelled.")
    os.environ.update(HF_HOME=str(ROOT.parent / "qwen-cache"), HF_HUB_OFFLINE="1",
                      HF_HUB_DISABLE_TELEMETRY="1")
    start = perf_counter()
    ref, _ = prepare(reference, "en", authorized=authorized)
    recognizer = LocalRecognizer("en")
    configure_cache()
    completed = False

    def listen() -> AudioUtterance:
        if not live:
            return synthesize(FIXTURE, "Samantha")
        return prepare_audio(capture(3, consent=True, interactive=True))

    def respond(text: str) -> str:
        if not live and words(text) != words(FIXTURE):
            raise AdapterError("Synthetic input mismatch.")
        return reply(text)

    def output(clip: AudioUtterance, token: TurnToken) -> None:
        nonlocal completed
        pcm = check_output(clip)
        if live:
            play(clip, token)
        else:
            count, peak = _render(clip, token, offline=True).split()
            if int(count) != len(pcm.samples) // 2 or not 0 < float(peak) < 1:
                raise AdapterError("Offline rendering failed.")
            heard = recognizer.transcribe(prepare_audio(pcm, token=token))
            if words(heard.text) != words(basic_reply("hello")):
                raise AdapterError("Synthetic reply mismatch.")
            print(f"Offline greeting verified, {int(count)/24000:.3f} s audio.")
        completed = True

    router = VoiceRouter({"en": QwenReference}, deliver_clip(output))
    router.register(Speaker("local", ref))
    assistant = Assistant(listen, respond, lambda _: None, recognizer,
                          report_error=print, stream_reply=router.bind("local", "en"))
    assistant.turn()
    if not completed:
        raise AdapterError("No reply completed.")
    print(f"One turn completed in {perf_counter()-start:.3f} s.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--reference", required=True)
    parser.add_argument("--authorized", required=True, action="store_true")
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args(argv)
    run(args.reference, authorized=args.authorized, live=args.live)


if __name__ == "__main__":
    try:
        main()
    except (AdapterError, OperationCancelled, OSError, ImportError, EOFError, KeyboardInterrupt):
        sys.exit("Turn cancelled or unavailable. Check local voice and audio setup.")
