"""One uncapped game process. Isolate real streamed actors, no engine feature toggles."""

from play import *
import re

# Three-position A/B/A comparisons. Do not unload the ground under a pawn.
zones = [
    ("Chimneys", (-70, 24, 97, 278, 147, 21), "Effects"),
    ("Sparks", (115.2, 165.92, 1.42, 119, 169.8, 1.8), "Effects"),
    ("Transmission", (112, 81.4, 1.43, 134, 79, 3.54), "Motion"),
    ("Workers", (113, 81.1, 1.43, 121, 78.65, 1.55), "People"),
    ("Skyline", (-279, -265, 306, 321, 200, 9), "Sheds"),
]


def protocol_load():
    commands = {28: "DisableAllScreenMessages", 46: "Editor.AsyncTextureCompilationFinishAll"}
    captures = []
    windows = []
    f = 138
    for name, p, layer in zones:
        for j, state in enumerate(("Before", "Out", "Back")):
            if j == 0:
                commands[f] = pose(*p)
            else:
                commands[f] = ("StreamLevelOut " if j == 1 else "StreamLevelIn ") + LEVELS[layer]
                if layer == "Sheds":
                    commands[f + 1] = ("StreamLevelIn " if j == 1 else "StreamLevelOut ") + LEVELS["HLOD"]
            commands[f + 75] = "getall Actor Role"
            commands[f + 80] = "getall CharacterMovementComponent LastUpdateLocation"
            windows.append((name, state, layer, f))
            if (j == 0 and name in ("Workers", "Sparks", "Skyline")) or (j == 1 and layer == "Sheds"):
                commands[f + 228] = "shot"
                captures.append(name + state)
            f += 241
    seq = ",".join(str(k) + ":" + commands[k] for k in sorted(commands))
    return f, seq, captures, windows


def analyse(folder, windows):
    log = (folder / "ue.log").read_text(errors="replace")
    chunks = re.split('CSVEvent "CsvExecCommand : getall Actor Role"', log)[1:]
    assert len(chunks) == len(windows), len(chunks)
    csv.field_size_limit(2**25)
    with (folder / "results.csv").open() as f:
        rows = list(csv.DictReader(f))
    tests = {}
    for chunk, (k, s, layer, first) in zip(chunks, windows):
        state = chunk.split(
            'CSVEvent "CsvExecCommand : getall CharacterMovementComponent LastUpdateLocation"'
        )[0]
        names = re.findall(r"L_PF17_(\w+?)_1917(?:_R\d+)?\:PersistentLevel\.([^\.\s]+)\.Role = ", state)
        counts = {tag: len({a for t, a in names if tag == t and a != "WorldSettings"}) for tag in LEVELS}
        print(k, s, counts)
        assert counts["Works"] > 0 and counts["Admin"] > 0 and counts["Shops"] > 0, counts
        for tag in ("Sheds", "People", "Motion", "Effects"):
            assert (counts[tag] > 0) == (tag != layer or s != "Out"), (k, s, counts)
        assert bool(counts["HLOD"]) == (layer == "Sheds" and s == "Out"), counts
        subset = rows[first + 98 : first + 218]
        assert len(subset) == 120 and all("CsvExecCommand" not in r["EVENTS"] for r in subset)
        fields = (
            "FrameTime",
            "GameThreadTime",
            "RenderThreadTime",
            "GPUTime",
            "PhysicalUsedMB",
            "GPU/Translucency",
            "GPU/GPUSkinCache",
            "GPU/RenderVelocities",
            "GPU/ShadowDepths",
            "GPU/NaniteVisBuffer",
            "GPU/Lights",
        )
        rec = {}
        for field in fields:
            if field not in subset[0]:
                continue
            val = sorted(float(r[field]) for r in subset)
            rec[field] = [
                round(statistics.mean(val), 3),
                round(statistics.median(val), 3),
                round(val[113], 3),
            ]
        rec["actors"] = counts
        measured = re.findall(r"LastUpdateLocation = \(X=([-\d.]+),Y=([-\d.]+),Z=([-\d.]+)", chunk)
        assert len(measured) == 1, k
        rec["position_cm"] = [float(q) for q in measured[0]]
        expected = world(*next(pt[:3] for tag, pt, _ in zones if tag == k))
        assert math.dist(expected, rec["position_cm"]) < 0.25, (k, rec["position_cm"])
        rec["stream_frame_peak_ms"] = max(float(r["FrameTime"]) for r in rows[first - 1 : first + 80])
        tests.setdefault(k, dict(layer=layer))[s] = rec
    # Preserve the exact comparison windows without the large editor trace.
    with (DOC / "load_frames.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        header = [k for k in fields if k in rows[0]]
        writer.writerow(["View", "State", "Frame", *header])
        for k, s, _, first in windows:
            for i in range(first + 98, first + 218):
                writer.writerow([k, s, i + 1, *[rows[i][q] for q in header]])
    for k, t in tests.items():
        assert all(t[s]["position_cm"] == t["Before"]["position_cm"] for s in ("Out", "Back")), k
        for key in ("FrameTime", "GPUTime", "GameThreadTime", "PhysicalUsedMB"):
            a, b, c = [t[s][key][1] for s in ("Before", "Out", "Back")]
            t[key + "_delta"] = round((a + c) * 0.5 - b, 3)
            t[key + "_drift"] = round(c - a, 3)
    mem = read(folder / "memory.json")["elapsed_ue_count_rss_kb"]
    proof = {}
    for name in protocol_load()[2]:
        shot = folder / (name + ".png")
        dest = DOC / "Views" / ("Load_" + shot.name)
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(shot, dest)
        proof[dest.name] = sha(dest)
    write(
        DOC / "Loads.json",
        dict(
            level=PREVIEW_LEVEL,
            csv=sha(folder / "results.csv"),
            log=sha(folder / "ue.log"),
            concurrentUE=max(q[1] for q in mem),
            peakRSS_MiB=max(q[2] for q in mem) / 1024,
            comparison="Mean of loaded medians minus alternate median. Drift = return minus initial median.",
            fields="mean,median,p95 over 120 frames",
            capture_sha256=sha(DOC / "load_frames.csv"),
            zones=tests,
            images=proof,
        ),
    )


def run(key, active=None):
    n, seq, names, windows = protocol_load()
    args = [
        "-AsyncTextureCompilation=0",
        "-csvGpuStats",
        "-csvCaptureFrames=" + str(n),
        "-csvExecCmds=" + seq,
    ]
    folder = OUT / key
    if "--report" not in sys.argv:
        launch("game", key, args, waitgame, active)
    collect(folder, names)
    analyse(folder, windows)


if __name__ == "__main__":
    run(sys.argv[1])
