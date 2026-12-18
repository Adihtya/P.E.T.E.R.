"""On-demand macOS device inventory. Does not enter the assistant loop."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from .errors import AdapterError


def describe(rows: list[dict]) -> list[str]:
    lines = []
    for row in rows:
        name = "".join(c if c.isprintable() else "?" for c in row["name"])
        current = ", ".join(f"{rate:g}" for rate in row["current"]) or "unknown"
        rates = ", ".join(f"{lo:g}" if lo == hi else f"{lo:g}-{hi:g}"
                          for lo, hi in row["ranges"]) or "unknown"
        label = " (default)" if row["default"] else ""
        lines.append(f"{row['direction']}{label}: {name} | {row['channels']} ch | "
                     f"current {current} Hz | device rates {rates} Hz")
    return lines or ["No audio endpoints visible. Check device connections and sandbox access."]


def discover() -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp) / "devices"
        source = Path(__file__).with_suffix(".swift")
        try:
            subprocess.run(["/usr/bin/swiftc", source, "-o", binary],
                           check=True, timeout=120, capture_output=True)
        except (OSError, subprocess.SubprocessError) as exc:
            raise AdapterError("Could not build probe. Check macOS Swift tools.") from exc
        try:
            data = subprocess.run([binary], check=True, timeout=10, capture_output=True)
            return describe(json.loads(data.stdout))
        except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError) as exc:
            raise AdapterError("Audio inventory unavailable. Check devices and retry.") from exc


if __name__ == "__main__":
    try:
        print(*discover(), sep="\n")
    except AdapterError as error:
        sys.exit(str(error))
