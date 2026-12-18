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
