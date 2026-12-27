"""Coordinate with other worktrees via an exclusive file, never evict another owner."""

import sys, os, time, json, secrets, subprocess
from contextlib import contextmanager
from pathlib import Path

src = Path(__file__).resolve().parent
repo = src.parents[2]
lock = repo / "Saved/Architecture/Integration.lock"


@contextmanager
def lease(task):
    polling = time.monotonic()
    while True:
        if time.monotonic() - polling > 7200:
            raise TimeoutError("No free editor window")
        if not lock.exists() and all(
            subprocess.call(["pgrep", "-x", app], stdout=subprocess.DEVNULL) == 1
            for app in ("UnrealEditor", "UnrealEditor-Cmd")
        ):
            try:
                stream = lock.open("x")
            except FileExistsError:
                continue
            break
        time.sleep(0.15 if lock.exists() else 0.6)
    with stream:
        rec = dict(
            pid=os.getpid(),
            start=time.time(),
            task=task,
            owner="FullCity",
            token=secrets.token_hex(18),
        )
        data = json.dumps(rec)
        stream.write(data)
        stream.flush()
        try:
            yield rec
        finally:
            if lock.exists() and lock.read_text() == data:
                lock.unlink()


if __name__ == "__main__":
    task = (
        "walk"
        if "--walk" in sys.argv
        else "panoramas"
        if "--panoramas" in sys.argv
        else "profile"
    )
    with lease(task) as rec:
        code = subprocess.call(
            [sys.executable, "-B", str(src / (task + ".py")), sys.argv[1]],
            env=dict(os.environ, CITY_OWNER=rec["token"]),
        )
        if code:
            sys.exit(code)

        if task == "profile" and "--then-panorama" in sys.argv:
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(src / "panoramas.py"),
                    sys.argv[sys.argv.index("--then-panorama") + 1],
                ],
                env=dict(os.environ, CITY_OWNER=rec["token"]),
                check=True,
            )
