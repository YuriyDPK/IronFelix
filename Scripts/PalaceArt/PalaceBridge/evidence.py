"""Publish measured numeric results and unretouched game screenshots. Keep raw logs in Saved."""

from bridge import *
import struct, sys, shutil, re


def publish(check, bench, cross, back):
    folder = DOC / "Views"
    folder.mkdir(exist_ok=True)
    stats = read(bench / "perf.json")
    route = read(cross / "route.json")
    collision = read(check / "collision.json")
    assert not collision["failures"] and collision == read(check / "Staged/collision.json")
    assert collision["support"] == collision["heights"] and collision["max_deck_delta_cm"] < 3.0
    a = route["samples"]
    assert len(a) == 51 and a[0][0] < -END and a[-1][0] > END and all(p[-1] == "MOVE_Walking" for p in a)
    assert all(0 < q[0] - p[0] < 6 for p, q in zip(a, a[1:]))
    reverse = read(back / "route.json")
    b = reverse["samples"]
    assert len(b) == 51 and b[0][0] > END and b[-1][0] < -END and all(p[-1] == "MOVE_Walking" for p in b)
    assert all(0 < p[0] - q[0] < 6 for p, q in zip(b, b[1:]))
    proof = {}
    for run in (check, bench, cross, back):
        log = (run / "ue.log").read_text(errors="replace")
        assert "Apple M4" in log and "Fatal error:" not in log and MAP in log
        record = dict(log_sha256=sha(run / "ue.log"))
        if run == check:
            for marker in ("PB17_OK verify", "PB17_REHEARSAL_OK 4", "PB17_PIVOT_OK 2"):
                assert marker in log, marker
        else:
            assert "CSV finalize time" in log
            assert "IronFelix_M4_Development" in log
            assert ("-UseFixedTimeStep" in log) == (run in (cross, back))
            mem = read(run / "memory.json")["elapsed_ue_count_rss_kb"]
            record.update(
                peak_rss_kb=max(r[-1] for r in mem),
                parallel_editor_samples=sum(r[1] > 1 for r in mem),
                csv_sha256=sha(run / "results.csv"),
                settings_sha256=sha(run / "GameUserSettings.ini"),
            )
        proof[run.name] = record
    assert proof[bench.name]["parallel_editor_samples"] == 0
    shots = {}
    for name in ["Overview", "Plan", "Profile", "Deck", "FromSpit", "Bearing", "Midstream", "Crossing"]:
        p = (cross if name in ("Midstream", "Crossing") else bench) / (name + ".png")
        dimensions = struct.unpack(">II", p.read_bytes()[16:24])
        assert dimensions[0] >= 1280 and dimensions[1] >= 720
        to = folder / p.name
        if not to.exists():
            shutil.copy2(p, to)
        assert sha(p) == sha(to)
        shots[p.name] = sha(p)
    source = back / "Midstream.png"
    to = folder / "Pavement.png"
    if not to.exists():
        shutil.copy2(source, to)
    assert sha(source) == sha(to)
    shots[to.name] = sha(to)
    write(
        DOC / "measurements.json",
        dict(
            runs=proof,
            level_sha256=sha(ROOT / "Content" / (MAP[6:] + ".umap")),
            engine_module_sha256=sha(PROJECT / "Binaries/Mac/libUnrealEditor-IronFelix.dylib"),
            profile_sha256=sha(PROJECT / "Config/DefaultDeviceProfiles.ini"),
            collisions=collision,
            route=route,
            return_route=reverse,
            performance=stats,
            views=shots,
        ),
    )
    print(proof)


if __name__ == "__main__":
    publish(*(OUT / name for name in sys.argv[1:]))
