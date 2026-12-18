"""Local-only checks for the proposed multilingual base backend."""
import hashlib
from pathlib import Path
import shutil
import sys

from .errors import AdapterError

MODEL = Path(__file__).resolve().parents[1] / "private/models/ggml-base.bin"
SIZE = 147951465
SHA256 = "60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe"


def preflight() -> tuple[str, Path]:
    executable = shutil.which("whisper-cli")
    if not executable:
        raise AdapterError("Missing whisper-cli. No installation attempted.")
    try:
        if not MODEL.is_file() or MODEL.stat().st_size != SIZE:
            raise AdapterError("Missing or incomplete private/models/ggml-base.bin")
        with MODEL.open("rb") as weights:
            digest = hashlib.file_digest(weights, "sha256").hexdigest()
    except OSError as exc:
        raise AdapterError("Could not read local recognition weights.") from exc
    if digest != SHA256:
        raise AdapterError("Recognition model checksum mismatch.")
    return executable, MODEL


if __name__ == "__main__":
    try:
        preflight()
    except AdapterError as exc:
        sys.exit(str(exc))
    print("whisper-cli found. Multilingual base SHA-256 matches.")
