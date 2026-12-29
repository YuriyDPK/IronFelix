"""Run a single FS17 editor pass using the local project with a clean Entry world."""

from reservation import session, editor, root, out
import subprocess, sys
from pathlib import Path

src = Path(__file__).parent.resolve()
assert (
    subprocess.check_output(
        ["git", "branch", "--show-current"], cwd=root, text=True
    ).strip()
    == "feat/finland-station"
)
assert (root / "Binaries/Mac/libUnrealEditor-IronFelix.dylib").is_file()
assert (root / "Config/DefaultEngine.ini").is_file()
subprocess.run([sys.executable, "-B", str(src / "preflight.py")], check=True)
subprocess.run([sys.executable, "-B", str(src / "motion_check.py")], check=True)
args = [
    str(editor),
    str(root / "IronFelix.uproject"),
    "/Engine/Maps/Entry",
    "-ExecutePythonScript=" + str(src / "install.py"),
    "-EnablePlugins=PythonScriptPlugin",
    "-RenderOffScreen",
    "-unattended",
    "-NoSound",
    "-nop4",
    "-nosplash",
    "-NoLiveCoding",
    "-ModelContextProtocolPort=18931",
    "-culture=en",
    "-GameUserSettingsIni=" + str(out / "User.ini"),
    "-abslog=" + str(out / "editor.log"),
]
with session() as lock, (out / "editor.stdout").open("wb") as stream:
    subprocess.run(["df", "-h", "."], cwd=root, check=True)
    subprocess.run(args, cwd=root, stdout=stream, stderr=subprocess.STDOUT, check=True)
    log = (out / "editor.log").read_text(errors="replace")
    if "FS17 FINISH" not in log:
        print(
            "\n".join(l[:400] for l in log.splitlines() if "LogPython: Error" in l)[
                -1900:
            ]
        )
        raise RuntimeError("FS17 Editor validation failed")
    print([l for l in log.splitlines() if "FS17 FINISH" in l][-1])
    if "all" in sys.argv:
        from capture import capture_reserved

        capture_reserved(lock)
