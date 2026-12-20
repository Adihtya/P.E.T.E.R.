"""Bounded local English voice session. Synthetic input and silent rendering by default."""
import argparse
from collections.abc import Iterator
from contextlib import nullcontext
from dataclasses import dataclass
import os
import sys
from time import perf_counter

from .asr_eval import synthesize
from .asr_scores import words
from .assistant import Peter
from .local_chat import LocalChat
from .capture import capture
from .config import AssistantConfig
from .contracts import AudioFrame, AudioUtterance
from .core import Assistant, basic_reply
from .errors import AdapterError, OperationCancelled
from .playback import play, verify_offline
from .qwen import QwenReference
from .recognition import LocalRecognizer
from .resample import prepare_audio
from . import stream_player
from .synthesis import Speaker, TurnToken, VoiceRouter, deliver_clip
from .voice_reference import ROOT, levels, prepare

FIXTURE = "Hello, Peter."


def check_output(clip: AudioUtterance) -> AudioFrame:
    pcm = AudioFrame(b"".join(f.samples for f in clip.frames), clip.frames[0].sample_rate)
    if pcm.sample_rate != 24000 or levels(pcm).full_scale_samples:
        raise AdapterError("Invalid speech output.")
    return pcm


def configure_cache() -> None:
    import mlx.core as mx
    mx.set_cache_limit(256 * 1024 * 1024)


MAX_TURNS = AssistantConfig().max_session_turns


@dataclass
class ReplyVoice:
    """A single turn borrows the session model without owning its lifetime."""
    engine: QwenReference
    token: TurnToken

    def synthesize(self, text: str) -> Iterator[AudioFrame]:
        return self.engine.synthesize(text, stream=True, token=self.token)

    def close(self) -> None:
        # VoiceRouter closes the iterator. The session closes the shared engine.
        pass


def confirm(seconds: int) -> bool:
    return sys.stdin.isatty() and input(
        f"Type YES for one microphone capture (up to {seconds} seconds) and one audible reply "
        "on the default output, or Enter to stop: ") == "YES"


def run(reference: str, *, authorized: bool, live: bool = False, turns: int = 1,
        stream: bool = False, seconds: int = 3) -> None:
    if type(seconds) is not int or not 1 <= seconds <= 10:
        raise AdapterError("Invalid recording limit.")
    if type(turns) is not int or not 1 <= turns <= MAX_TURNS:
        raise AdapterError("Invalid turn count.")
    if authorized is not True:
        raise AdapterError("Reference authorization required.")
    if live and not confirm(seconds):
        raise AdapterError("Live turn cancelled.")
    os.environ.update(HF_HOME=str(ROOT.parent / "qwen-cache"), HF_HUB_OFFLINE="1",
                      HF_HUB_DISABLE_TELEMETRY="1")
    start = perf_counter()
    ref, _ = prepare(reference, "en", authorized=authorized)
    recognizer = LocalRecognizer("en")
    configure_cache()
    engine: QwenReference | None = None
    ready_start = 0.0

    def borrow(speaker: Speaker, language: str, token: TurnToken) -> ReplyVoice:
        nonlocal engine, ready_start
        ready_start = perf_counter()
        if engine is None:
            engine = QwenReference(speaker, language, token)
        return ReplyVoice(engine, token)

    model = LocalChat(voice=True) if live else None
    peter = Peter(generate=model)
    input_end = 0.0

    def listen() -> AudioUtterance:
        nonlocal input_end
        before = perf_counter()
        audio = (prepare_audio(capture(seconds, consent=True, interactive=True))
                 if live else synthesize(FIXTURE, "Samantha"))
        input_end = perf_counter()
        print(f"Input preparation {input_end-before:.3f} s.")
        return audio

    def respond(text: str) -> str:
        print(f"Recognition {perf_counter()-input_end:.3f} s.")
        if not live and words(text) != words(FIXTURE):
            raise AdapterError("Synthetic input mismatch.")
        return peter.answer(text)

    def verify_reply(pcm: AudioFrame, token: TurnToken) -> None:
        heard = recognizer.transcribe(prepare_audio(pcm, token=token))
        if words(heard.text) != words(basic_reply("hello")):
            raise AdapterError("Synthetic reply mismatch.")
        print(f"Offline greeting verified, {len(pcm.samples)/48000:.3f} s audio.")

    def send_chunks(frames: Iterator[AudioFrame], token: TurnToken) -> None:
        nonlocal completed
        setup = perf_counter() - ready_start
        result = stream_player.render(binary, frames, token, live=live)
        print(f"First player acknowledgement {setup+result.first_ack:.3f} s, "
              f"complete {setup+result.elapsed:.3f} s.")
        if not live:
            print(f"Estimated playback gap {result.estimated_gap:.3f} s.")
            verify_reply(AudioFrame(result.pcm, 24000), token)
        completed = True

    def output(clip: AudioUtterance, token: TurnToken) -> None:
        nonlocal completed
        pcm = check_output(clip)
        print(f"Reply ready in {perf_counter()-ready_start:.3f} s.")
        if live:
            play(clip, token)
        else:
            count, peak = verify_offline(clip, token)
            if not 0 < peak < 1:
                raise AdapterError("Offline rendering failed.")
            verify_reply(pcm, token)
        completed = True

    router = VoiceRouter({"en": borrow}, send_chunks if stream else deliver_clip(output))
    router.register(Speaker("local", ref))
    assistant = Assistant(listen, respond, lambda _: None, recognizer,
                          report_error=print, stream_reply=router.bind("local", "en"))
    compiled = perf_counter()
    with stream_player.compile_player() if stream else nullcontext() as binary:
        if stream:
            print(f"Player compilation {perf_counter()-compiled:.3f} s.")
        try:
            for index in range(turns):
                if index and live and not confirm(seconds):
                    break
                if index:
                    start = perf_counter()
                completed = False
                assistant.turn()
                if not completed:
                    raise AdapterError("No reply completed.")
                print(f"Turn {index+1} completed in {perf_counter()-start:.3f} s.")
        finally:
            if model is not None:
                model.close()
            if engine is not None:
                engine.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--reference", required=True)
    parser.add_argument("--authorized", required=True, action="store_true")
    parser.add_argument("--stream", action="store_true", help="Opt in to incremental playback")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--turns", type=int, choices=range(1, MAX_TURNS + 1), default=1)
    parser.add_argument("--seconds", type=int, choices=range(1, 11), default=3)
    args = parser.parse_args(argv)
    run(args.reference, authorized=args.authorized, live=args.live, turns=args.turns,
        stream=args.stream, seconds=args.seconds)


if __name__ == "__main__":
    try:
        main()
    except (AdapterError, OperationCancelled, OSError, ImportError, EOFError, KeyboardInterrupt):
        sys.exit("Turn cancelled or unavailable. Check local voice and audio setup.")
