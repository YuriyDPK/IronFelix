"""Incremental offline preparation of the current infill package. Never edits the UE world."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from dev_cache import digest

if not __debug__:
    raise RuntimeError("Enable validation assertions")

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
SAVED = PROJECT / "Saved"
STAGE = os.environ.get("NEV_ADDITION", "X")
if STAGE not in ("BC", "Z", "L", "T", "P", "V", "W", "S", "X"):
    raise ValueError(f"No development recipe for {STAGE!r}")
WORK = SAVED / "Continuous" / STAGE
BUILD = WORK / "Build"
ATLAS = HERE.parents[1] / "Interface/atlas.py"
HISTORY = PROJECT / "Docs/Historical"
BLENDER = Path(os.environ.get("BLENDER", "/Applications/Blender.app/Contents/MacOS/Blender"))


def fingerprint(files):
    inputs = [(str(p), digest(p)) for p in sorted(set(files))]
    return hashlib.sha256(json.dumps(inputs).encode()).hexdigest()


def run(name, inputs, outputs, commands, extra_outputs=lambda: []):
    stamp = WORK / (name + ".stamp")
    started = time.monotonic()
    key = fingerprint(inputs)
    try:
        saved = json.loads(stamp.read_text())
        if saved["inputs"] == key and saved["outputs"] == fingerprint(outputs + extra_outputs()):
            print("CITY_REUSED", name)
            return dict(seconds=round(time.monotonic() - started, 3), reused=True)
    except (FileNotFoundError, ValueError, TypeError, KeyError):
        pass
    with (WORK / (name + ".log")).open("w") as stream:
        for cmd in commands:
            subprocess.run(
                cmd,
                check=True,
                stdout=stream,
                stderr=subprocess.STDOUT,
                cwd=HERE,
                env=dict(os.environ, NEV_ADDITION=STAGE, PYTHONDONTWRITEBYTECODE="1"),
            )
    if key != fingerprint(inputs):
        raise RuntimeError(f"Inputs changed during {name}")
    stamp.write_text(json.dumps(dict(inputs=key, outputs=fingerprint(outputs + extra_outputs()))))
    result = dict(seconds=round(time.monotonic() - started, 3), reused=False)
    print("CITY_PREPARED", name, result)
    return result


def fbx_files():
    rows = json.loads((BUILD / "manifest.json").read_text())["assets"]
    return [BUILD / (r["mesh"] + ".fbx") for r in rows.values() if not r.get("shared")]


def prepare():
    WORK.mkdir(exist_ok=True, parents=True)
    # Local historical data and model recipes. No web access during regeneration.
    inputs = [p for p in HERE.iterdir() if p.suffix in (".geojson", ".json", ".tsv")]
    inputs += [HERE / "expansion/survey.geojson", HISTORY / "Completion_A.geojson"]
    inputs += [
        HERE / (n + ".py")
        for n in (
            "geography",
            "north_plan",
            "north_surfaces",
            "north",
            "castle",
            "castle_terrain",
            "plan",
            "plan_geometry",
            "modules",
            "continuous",
            "continuous_plan",
            "continuous_landmarks",
            "infill",
            "infill_plan",
            "instances",
            "isaac",
            "isaac_landmarks",
            "palace_forms",
            "architecture",
        )
    ]
    if STAGE in ("Z", "L", "T", "P", "V", "W", "S", "X"):
        inputs.extend([HERE / "znamenskaya_plan.py", HERE / "parcel_plan.py"])
    else:
        inputs.remove(HERE / "znamenskaya.json")
    architecture = [HERE / "znamenskaya.py"] if STAGE in ("Z", "L", "T", "P", "V", "W", "S", "X") else []
    if STAGE in ("L", "T", "P", "V", "W", "S", "X"):
        inputs.append(HERE / "liteiny_plan.py")
        architecture.append(HERE / "liteiny.py")
    else:
        inputs.remove(HERE / "liteiny.json")
    if STAGE in ("T", "P", "V", "W", "S", "X"):
        inputs.extend([HERE / "taurida_plan.py", HISTORY / "Taurida_preparation.geojson"])
        architecture.extend([
            HERE / "taurida.py", HERE / "taurida_landmarks.py", HERE / "east_landmarks.py",
            SAVED / "Continuous/BC/Build/manifest.json",
        ])
    else:
        inputs.remove(HERE / "taurida.json")
    if STAGE in ("P", "V", "W", "S", "X"):
        inputs.append(HERE / "peterside_plan.py")
        architecture.extend([HERE / "peterside.py", HERE / "peterside_landmarks.py"])
    else:
        inputs.remove(HERE / "peterside.json")
    if STAGE in ("V", "W", "S", "X"):
        inputs.extend([HERE / "vasilyevsky_plan.py", HISTORY / "Vasilyevsky_preparation.geojson"])
        architecture.extend(HERE / (name + ".py") for name in (
            "vasilyevsky", "vasilyevsky_forms", "palace", "palace_data"
        ))
    else:
        inputs.remove(HERE / "vasilyevsky.json")
    if STAGE in ("W", "S", "X"):
        inputs.append(HERE / "density_plan.py")
        architecture.extend([HERE / "density.py", HERE / "density_forms.py"])
    else:
        inputs.remove(HERE / "density.json")
    if STAGE == "X":
        inputs.append(HERE / "industrial_plan.py")
        architecture.extend([HERE / "industrial.py", HERE / "industrial_forms.py"])
    else:
        inputs = [p for p in inputs if not p.name.startswith("industrial_")]
    if STAGE in ("S","X"):
        inputs.append(HERE / "southwest_plan.py")
        architecture.extend([HERE / "southwest.py", HERE / "southwest_forms.py"])
    else:
        inputs.remove(HERE / "southwest.json")
    generated = [BUILD / "manifest.json", BUILD / "cache.json"]
    plans = [SAVED / "Interface/Atlas.json", SAVED / "Interface/T_CityPlan.png"]
    py = [sys.executable, "-B"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        mesh = pool.submit(
            run,
            "geometry",
            inputs + architecture + [
                HERE / "dev_cache.py", HERE / "build.py", HERE / "check_mesh.py",
                HERE / "fbx_frames.py", BLENDER,
            ],
            generated,
            [
                [
                    BLENDER,
                    "-b",
                    "-t",
                    "6",
                    "--factory-startup",
                    "--python-exit-code",
                    "1",
                    "-P",
                    HERE / "build.py",
                    "--",
                    "infill",
                    "extend=" + STAGE,
                ]
            ],
            fbx_files,
        )
        maps = run(
            "atlas",
            inputs
            + [
                ATLAS,
                HISTORY / "Expansion_register.json",
                HERE / "mikhail_data.py",
                HERE / "isaac_data.py",
            ],
            plans,
            [py + [ATLAS]],
        )
        results = dict(geometry=mesh.result(), atlas=maps)
    if STAGE in ("Z", "L", "T", "P", "V", "W", "S", "X"):
        tests = {
            "Z": ["test_znamenskaya"],
            "L": ["test_liteiny", "test_znamenskaya.ZnamenskayaTests.test_vaults"],
            "T": ["test_taurida", "test_liteiny.LiteinyTests.test_atlas"],
            "X": ["test_industrial"],
            "S": ["test_southwest", "test_density.DensityTests.test_atlas"],
            "W": ["test_density", "test_island.IslandTests.test_atlas"],
            "V": ["test_island", "test_peterside.PetrogradSideTests.test_atlas"],
            "P": ["test_peterside", "test_taurida.TauridaTests.test_atlas"],
        }[STAGE]
        test_inputs = [HERE / (name.split(".")[0] + ".py") for name in tests]
        if STAGE == "S":
            test_inputs.extend([HERE / "southwest_checks.py", SAVED / "Continuous/W/Full/imported.json"])
        if STAGE == "T":
            test_inputs.append(SAVED / "Continuous/L/Full/imported.json")
        if STAGE in ("V", "W", "S", "X"):
            test_inputs.extend([
                SAVED / "Continuous/P/Full/imported.json", SAVED / "Palace/Build/imported.json"
            ])
        if STAGE == "P":
            test_inputs.extend([
                SAVED / "Continuous/T/Full/imported.json", SAVED / "Castle/Build/imported.json"
            ])
        # The previous coverage raster stops at the Fontanka. Test the new
        # survey directly in EN instead of clipping it to that rectangle.
        results["checks"] = run(
            "checks",
            inputs + architecture + plans + generated + test_inputs + [
                HERE / "test_znamenskaya.py", HERE / "test_continuous.py",
                HERE / "continuous_install.py", HERE / "expansion/coverage_grid.py",
            ],
            [],
            [py + ["-m", "unittest", *tests, "test_continuous.ContinuousTests.test_current_atlas"]],
        )
        (WORK / "prepare.json").write_text(json.dumps(results, indent=2))
        return
    masks = [SAVED / "Completion" / (k + ".bin") for k in ("built", "ground", "water", "green")]
    records = [HISTORY / "Continuous.geojson", HISTORY / "Continuous_audit.json"]
    results["registry"] = run(
        "registry",
        inputs + masks + [HERE / "continuous_audit.py", HERE / "expansion/coverage_grid.py"],
        records,
        [py + ["continuous_plan.py"], py + ["continuous_audit.py"]],
    )
    delivery = [p for p in (WORK / "Full").glob("*.json")]
    results["checks"] = run(
        "checks",
        inputs
        + records
        + masks
        + plans
        + generated
        + delivery
        + [
            HERE / "test_continuous.py",
            HERE / "continuous_install.py",
            HERE / "dev_cache.py",
            HERE / "expansion/coverage_grid.py",
        ],
        [],
        [py + ["-m", "unittest", "test_continuous"]],
    )
    (WORK / "prepare.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    prepare()
