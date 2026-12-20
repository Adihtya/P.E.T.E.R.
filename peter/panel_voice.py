"""Short playback helper for the panel's approved, in-memory reply."""
import os
import sys

from .voice_turn import (ROOT, QwenReference, Speaker, TurnToken, VoiceRouter,
                         check_output, configure_cache, deliver_clip, play, prepare)


def main() -> None:
    if sys.argv[1:] != ["--authorized", "--play-once"] or sys.stdin.isatty():
        raise SystemExit(2)
    text = sys.stdin.read(241)
    if not text.strip() or len(text) > 240:
        raise SystemExit(2)
    os.environ.update(HF_HOME=str(ROOT.parent / "qwen-cache"), HF_HUB_OFFLINE="1",
                      HF_HUB_DISABLE_TELEMETRY="1")
    ref, _ = prepare("sample", "en", authorized=True)
    configure_cache()

    def output(clip, token):
        check_output(clip)
        play(clip, token)

    router = VoiceRouter({"en": QwenReference}, deliver_clip(output))
    router.register(Speaker("local", ref))
    router.bind("local", "en")(text, TurnToken())


if __name__ == "__main__":
    main()
