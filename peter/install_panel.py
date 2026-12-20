"""Create a user-local Finder launcher without replacing existing files."""
from pathlib import Path
import plistlib
import shlex
import sys


def install(destination: Path) -> None:
    destination.mkdir(mode=0o700)
    contents = destination / "Contents"
    binaries = contents / "MacOS"
    binaries.mkdir(parents=True)
    with (contents / "Info.plist").open("xb") as stream:
        plistlib.dump(dict(CFBundleIdentifier="local.peter.controlpanel",
                          CFBundleExecutable="Peter", CFBundleName="P.E.T.E.R",
                          CFBundlePackageType="APPL", CFBundleVersion="1",
                          NSMicrophoneUsageDescription="Dictate a draft only after one-time approval."),
                      stream)
    program = binaries / "Peter"
    project = shlex.quote(str(Path(__file__).resolve().parents[1]))
    python = shlex.quote(sys.executable)
    program.write_text(f"""#!/bin/sh
export PATH=/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin
unset PYTHONHOME PYTHONPATH
cd {project} || exit 1
exec {python} -B -m peter.panel
""")
    program.chmod(0o700)


if __name__ == "__main__":
    directory = Path.home() / "Applications"
    directory.mkdir(exist_ok=True)
    install(directory / "P.E.T.E.R.app")
