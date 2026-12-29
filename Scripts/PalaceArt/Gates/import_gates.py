"""Invoke the unmodified signed coordinator handoff. UE macOS quotes argv with spaces itself."""

from pathlib import Path
import sys

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src.parent / "NevskyGates"))
import integrate

run = integrate.subprocess.run


def macos(argv, *args, **kw):
    if isinstance(argv, list) and "-run=pythonscript" in argv:
        argv = ["-script=" + arg[9:-1] if arg.startswith('-script="') else arg for arg in argv]
    return run(argv, *args, **kw)


integrate.subprocess.run = macos
integrate.import_review(src.parents[2])
