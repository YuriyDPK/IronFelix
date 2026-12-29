"""Cross-check street ties against the as-delivered NG17 manifest and Nevsky_1917.md."""

import json
import math
import os
from pathlib import Path

NG17 = "Docs/Historical/Gates/NG17.json"


def audit(project, plan):
    gate = json.loads((project / NG17).read_text())
    assert gate["frame"]["CI17_sha256"] == plan["frame"]["CI17_sha256"]
    lots = plan["lots"]
    models = plan["models"]
    assert sum(
        len(m["places"]) for k, m in models.items() if k in ("Portal", "Door")
    ) == len(lots["entries"])
    for entry in lots["entries"].values():
        assert any(
            math.dist(entry["ue_cm"], pose[:3]) < 0.01
            and abs(math.remainder(entry["normal_yaw_deg"] - pose[3] - 90, 360)) < 0.001
            for pose in models[entry["mesh"]]["places"]
        )
    assert len(models["WA"]["places"]) == 13 and len(models["WB"]["places"]) == 26
    assert all(len(models["Muse" + str(i)]["places"]) == 1 for i in range(4))
    joints = {}
    for new, old in [("03", "01"), ("04", "02")]:
        residual, position = min(
            (math.dist(p[:2], q[:2]), p)
            for p in lots["joins"][new]
            for q in gate["seams"]["frontages_ue_cm"][old]
        )
        assert residual < 0.01
        joints[old + "-" + new] = dict(tie_ue_cm=position, plan_residual_cm=residual)
    # This rotation is used only to sample the existing plan's six cross-sections.
    angle = math.radians(13.3)
    s, c = math.sin(angle), math.cos(angle)
    fronts = {
        r["address"]: (r["start"], r["end"]) for r in lots["fronts"] if not r["index"]
    }
    fronts["02"] = gate["lots"]["survey"]["02"][3:5]
    checks = []
    for station, even, odd, expected in [
        (35, "02", "03", 26.7),
        (75, "04", "05", 26.3),
        (125, "06", "07-09", 25.8),
        (200, "12", "11", 25.7),
        (270, "16", "13", 25.4),
        (350, "18", "15", 25.0),
    ]:
        ys = []
        for key in [even, odd]:
            (a, b), (p, q) = [(e * c - n * s, -e * s - n * c) for n, e in fronts[key]]
            assert min(a, p) < station < max(a, p)
            ys.append(b + (q - b) * (station - a) / (p - a))
        width = ys[1] - ys[0]
        assert abs(width - expected) < 0.15, (station, width, expected)
        checks.append(
            dict(
                plan_station_m=station,
                even=even,
                odd=odd,
                model_m=round(width, 3),
                reference_m=expected,
            )
        )
    assert (
        len(models["IronBay"]["places"]) == 8 and models["IronBay"]["triangles"] < 125
    )
    return dict(
        preceding_package=gate["level"],
        joints=joints,
        sections=checks,
        corners_ue_cm={
            name: {k: lots["joins"][k][i] for k, i in row}
            for name, row in [
                ("Gogol", [("07-09", 0), ("11", 1)]),
                ("Morskaya", [("13", 0), ("15", 1), ("16", 1), ("18", 0)]),
                ("PoliceBridge", [("15", 0), ("18", 1)]),
            ]
        },
    )


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[3] / "Saved/NevskyWest"
    print(
        audit(
            Path(os.environ["NW17_PROJECT"]),
            json.loads((out / "layout.json").read_text()),
        )
    )
