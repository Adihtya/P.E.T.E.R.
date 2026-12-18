"""Local-only checks for the approved multilingual models."""
import argparse
import hashlib
from pathlib import Path
import shutil
import sys

from .errors import AdapterError

MODEL = Path(__file__).resolve().parents[1] / "private/models/ggml-base.bin"
SIZE = 147951465
SHA256 = "60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe"


def preflight(model: str = "base") -> tuple[str, Path]:
    if model == "base":
        path, size, checksum = MODEL, SIZE, SHA256
    elif model == "small":
        path = MODEL.with_name("ggml-small.bin")
        size = 487601967
        checksum = "1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b"
    else:
        raise ValueError("Select base or small")
    executable = shutil.which("whisper-cli")
    if not executable:
        raise AdapterError("Missing whisper-cli. No installation attempted.")
    try:
        if not path.is_file() or path.stat().st_size != size:
            raise AdapterError(f"Missing or incomplete private/models/{path.name}")
        with path.open("rb") as weights:
            digest = hashlib.file_digest(weights, "sha256").hexdigest()
    except OSError as exc:
        raise AdapterError("Could not read local recognition weights.") from exc
    if digest != checksum:
        raise AdapterError("Recognition model checksum mismatch.")
    return executable, path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=("base", "small"), default="base")
    args = parser.parse_args()
    try:
        preflight(args.model)
    except AdapterError as exc:
        sys.exit(str(exc))
    print(f"whisper-cli found. Multilingual {args.model} SHA-256 matches.")
