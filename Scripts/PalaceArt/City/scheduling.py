"""Per-process M4 tests. Never vary scalability, draw distances or shadow coverage."""

from pathlib import Path

_prefix = "-ini:Engine:[ConsoleVariables]:"
_launch = Path(__file__).resolve().parents[2] / "Petrograd/M4Streaming.args"
choices = {
    "--prioritize": _prefix + "Editor.AsyncStaticMeshPlayInEditorMode=1",
    "--compact": _prefix + "mi.MemoryResetDelay=500",
    # Keep the 16 GB profile. Wait on nearby collision before resuming the game,
    # letting the editor prepare distant meshes asynchronously.
    "--nearby": _launch.read_text().strip(),
    "--reuse": _prefix + "rhi.Metal.ResourcePurgeInPool=1",
}


def options(argv):
    args = [value for key, value in choices.items() if key in argv]
    if len(args) > 1:
        raise ValueError("Isolate one scheduling change per run")
    return args
