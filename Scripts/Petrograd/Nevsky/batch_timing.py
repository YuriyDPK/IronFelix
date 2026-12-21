"""Read local UE logs from one contiguous extension without starting the editor."""

from collections import Counter
import json
from pathlib import Path
import re
import sys

SAVED = Path(__file__).resolve().parents[3] / "Saved"


def measure(work, name, stage):
    log = work / (name + ".log")
    if not log.is_file():
        log = SAVED / "Logs" / log.name
    text = log.read_text(errors="replace")
    revised = set()
    if stage == "X":
        import industrial_plan
        revised = {"SM_Nev_" + k for k in industrial_plan.replacements()}
    if stage == "S":
        import southwest_plan
        revised = {"SM_Nev_" + k for k in southwest_plan.replacements()}
    matches = re.findall(
        r"Built static mesh .*?/(SM_Nev_(?:F\w+|DGround7_[78]|PQuay))\.", text
    )
    district = re.compile(r"SM_Nev_F(?:Pad|Street)?Ext" + re.escape(stage))

    def belongs(name):
        return district.match(name) or name in revised or (
            stage == "V" and name in {"SM_Nev_PQuay", "SM_Nev_FPadExtPN2_4"}
        ) or (
            stage == "P" and name in {"SM_Nev_DGround7_7", "SM_Nev_DGround7_8"}
        )

    meshes = {m for m in matches if belongs(m)}
    fields = re.findall(
        r"Finished distance field build in [\d.]+s .*?, (SM_Nev_(?:F\w+|DGround7_[78]|PQuay))",
        text,
    )
    fields = [m for m in fields if belongs(m)]
    data = {
        "meshes_built": len(meshes),
        "fields": len(fields),
        "extra_field_runs": len(fields) - len(set(fields)),
        "nanite_builds": text.count("LogStaticMesh: NaniteBuild ["),
    }
    warnings = {
        mesh for mesh in re.findall(r"FBXImport: Warning: (SM_Nev_\w+)", text)
        if belongs(mesh)
    }
    if warnings:
        report = work / (name + "_fbx_warnings.txt")
        report.write_text("\n".join(sorted(warnings)) + "\n")
        data["meshes_with_fbx_warnings"] = len(warnings)
    start, end = [work / (name + "." + marker) for marker in ("start", "end")]
    if start.exists() and end.exists():
        data["process_s"] = int(end.read_text()) - int(start.read_text())
    for key, value in re.findall(r"CITY_STEP_SECONDS (\w+) ([\d.]+)", text):
        data[key + "_s"] = float(value)
    imported = re.search(r"CITY_IMPORT_TIMING (\d+) (\d+) ([\d.]+)", text)
    if imported:
        new, reused, elapsed = imported.groups()
        data.update(imported=int(new), reused=int(reused), import_s=float(elapsed))
    waiting = re.search(r"NEV_BUILD_PATHS ([\d.]+)", text)
    if waiting:
        data["lock_wait_s"] = float(waiting[1])
        during = text.partition("CITY_STEP_SECONDS apply")[2].partition(
            "NEV_BUILD_PATHS"
        )[0]
        data["fields_during_wait"] = during.count("Finished distance field build")
    nav = re.search(r"Build total execution time: ([\d.]+)s", text)
    if nav:
        data["nav_s"] = float(nav[1])
        nav_log = text.partition("NEV_BUILD_PATHS")[2]
        data["nav_limited"] = "Navmesh bounds are too large!" in nav_log
    paths = re.findall(r"(?:SOUTHWEST|X)_PATH (.+?) (True|False)", text)
    if paths:
        data["path_checks"] = {key: result == "True" for key, result in paths}
    if "NEV_VERIFIED " in text:
        data["verified"] = True
    if "=== Critical error: ===" in text:
        data["critical_error"] = True
    decisions = Counter(re.findall(r"final decision: (\w+Rebuild)", text))
    if decisions:
        data["hlod"] = dict(decisions)
    return data, meshes, set(fields)


def report(stage):
    work = SAVED / "Continuous" / stage
    stats = {}
    seen_meshes, seen_fields = set(), set()
    tasks = ["Main", "HLOD"]
    if (work / ("City" + stage + "Walks.start")).exists():
        tasks.insert(1, "Walks")
    for task in ("Nav", "NavOnly"):
        if (work / ("City" + stage + task + ".log")).is_file():
            tasks.insert(-1, task)
    for task in tasks:
        item, meshes, fields = measure(work, "City" + stage + task, stage)
        if task == "HLOD":
            item["repeat_meshes"] = len(meshes & seen_meshes)
            item["repeat_fields"] = len(fields & seen_fields)
        seen_meshes.update(meshes)
        seen_fields.update(fields)
        stats[task] = item
    if all("process_s" in item for item in stats.values()):
        stats["total_s"] = sum(item["process_s"] for item in stats.values())
    (work / "editor_timing.json").write_text(json.dumps(stats, indent=2) + "\n")
    return stats


if __name__ == "__main__":
    for key in sys.argv[1:] or ["X"]:
        if key not in {"L", "T", "P", "V", "W", "S", "X"}:
            sys.exit("Expected L, T, P, V, W, S or X")
        print(key, json.dumps(report(key)))
