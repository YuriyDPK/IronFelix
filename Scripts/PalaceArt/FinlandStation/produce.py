"""Source, editor, game and local handoff under the shared editor lease."""

from pathlib import Path
import subprocess, sys, os
from reservation import session, root

src = Path(__file__).resolve().parent


def run(*cmd):
    subprocess.run(cmd, check=True, cwd=root)


def py(f, *args):
    run(sys.executable, "-B", str(src / f), *args)


if __name__ == "__main__":
    assert not {"--editor-only", "--source-only"}.issubset(sys.argv)
    if "--editor-only" not in sys.argv:
        os.environ["PYTHON"] = sys.executable
        with session():
            run("bash", str(src / "build.sh"), "--reserved-source")
    if "--source-only" not in sys.argv:
        py(
            "run_editor.py",
            "all",
            "--wait-idle",
            (
                sys.argv[sys.argv.index("--wait-idle") + 1]
                if "--wait-idle" in sys.argv
                else "3600"
            ),
        )
        py("measure.py")
        py("handoff.py")
        py("integrate.py")
