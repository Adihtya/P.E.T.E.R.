"""Resolve app names only. Never interpret a command line, document or URL."""
from collections.abc import Callable, Iterator
import os
from pathlib import Path
import plistlib
import secrets
import subprocess
import sys
import unicodedata

from .errors import AdapterError

ROOTS = (Path("/Applications"), Path("/System/Applications"), Path.home() / "Applications")
ALIASES = {"vs code": "visual studio code", "vscode": "visual studio code",
           "brave": "brave browser", "text edit": "textedit", "whats app": "whatsapp"}


def confirm(description: str) -> bool:
    if not sys.stdin.isatty() or not description.isprintable():
        return False
    code = secrets.token_hex(3)
    return input(f"{description}\nType {code} to confirm once or Enter to cancel: ").strip() == code


def normalize(name: str) -> str:
    return " ".join(unicodedata.normalize("NFC", name).casefold().split())


def installed(roots=ROOTS) -> Iterator[Path]:
    for root in roots:
        if root.is_symlink():
            continue
        for folder, dirs, _ in os.walk(root, followlinks=False):
            for name in dirs.copy():
                if name.startswith(".") or not name.isprintable():
                    dirs.remove(name)
                    continue
                if not name.casefold().endswith(".app"):
                    continue
                dirs.remove(name)
                path = Path(folder) / name
                if path.is_symlink() and path != Path("/Applications/Safari.app"):
                    continue
                try:
                    with (path / "Contents/Info.plist").open("rb") as src:
                        info = plistlib.load(src)
                    if info.get("CFBundlePackageType") == "APPL" and info.get("CFBundleIdentifier"):
                        yield path
                except (OSError, ValueError, plistlib.InvalidFileException, AttributeError):
                    continue


def resolve(name: str) -> Path:
    key = normalize(name)
    apps = list(installed())
    matches = {p for p in apps if normalize(p.stem) == key}
    if not matches and key in ALIASES:
        matches = {p for p in apps if normalize(p.stem) == ALIASES[key]}
    if len(matches) != 1:
        raise AdapterError("No unique installed app matches that name.")
    return matches.pop()


def identity(path: Path) -> tuple:
    manifest = path / "Contents/Info.plist"
    with manifest.open("rb") as src:
        executable = plistlib.load(src).get("CFBundleExecutable")
    if not isinstance(executable, str) or not executable or "/" in executable or executable in (".", ".."):
        raise AdapterError("Invalid app executable.")
    binary = path / "Contents/MacOS" / executable
    if not binary.is_file() or not binary.resolve().is_relative_to(path.resolve()):
        raise AdapterError("Invalid app location.")
    return tuple((st.st_dev, st.st_ino, st.st_mtime_ns) for st in
                 (path.stat(), manifest.stat(), binary.stat()))


def launch(name: str, approve: Callable[[str], bool] = confirm) -> str:
    path = resolve(name)
    before = identity(path)
    if approve(f"Open {path}?") is not True:
        return "Cancelled, Boss."
    if resolve(name) != path or identity(path) != before:
        raise AdapterError("The app changed. Please ask again.")
    try:
        result = subprocess.run(["/usr/bin/swift", str(Path(__file__).with_suffix(".swift")), str(path)],
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise AdapterError("Could not verify the app launch.") from exc
    if result.returncode or result.stdout.strip() != b"verified":
        raise AdapterError("Could not verify the app launch.")
    return "The app is open, Boss."
