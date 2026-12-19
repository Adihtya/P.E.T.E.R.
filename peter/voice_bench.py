"""Offline English Qwen benchmark. No playback or microphone access."""
import argparse
from contextlib import closing
import os
import sys
from time import perf_counter

from .errors import AdapterError
from .qwen import QwenReference, ROOT, Speaker, TurnToken, prepare, preview

LINES = (
    "Good morning, Boss. What would you like to focus on today?",
    "Boss, shall we start with the most important task?",
    "Nice work, Boss. Let's take a minute before we move on.",
)


def measure(backend, text: str, stream: bool):
    start = perf_counter()
    frames = []
    size = 0
    with closing(backend.synthesize(text, stream=stream)) as source:
        for frame in source:
            if not frames:
                first = perf_counter() - start
            size += len(frame.samples)
            if frame.sample_rate != 24000 or frame.channels != 1 or size > 480000:
                raise AdapterError("Invalid benchmark audio.")
            frames.append(frame)
    if not frames:
        raise AdapterError("Empty benchmark output.")
    return frames, first, perf_counter() - start


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("mode", choices=("whole", "stream", "limited"))
    parser.add_argument("--reference", required=True)
    parser.add_argument("--authorized", required=True, action="store_true")
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args(argv)
    os.environ.update(HF_HOME=str(ROOT.parent / "qwen-cache"), HF_HUB_OFFLINE="1",
                      HF_HUB_DISABLE_TELEMETRY="1")
    start = perf_counter()
    ref, _ = prepare(args.reference, "en", authorized=args.authorized)
    import mlx.core as mx
    if args.mode == "limited":
        mx.set_cache_limit(256 * 1024 * 1024)
    token = TurnToken()
    with closing(QwenReference(Speaker("local", ref), "en", token)) as backend:
        print(f"Setup {perf_counter()-start:.3f}s")
        for index, line in enumerate(LINES, 1):
            mx.random.seed(42 + index)
            frames, first, elapsed = measure(backend, line, args.mode != "whole")
            duration = sum(len(f.samples) for f in frames) / 48000
            print(f"{index} first={first:.3f}s total={elapsed:.3f}s "
                  f"duration={duration:.3f}s frames={len(frames)}")
            if args.save:
                preview(iter(frames), token)


if __name__ == "__main__":
    try:
        main()
    except (AdapterError, ImportError, OSError) as exc:
        sys.exit(str(exc))
