"""Sweep the T1 loading gauge, then test buffer, axle and crank constraints at 24 Hz."""

from math import *
from dispatch import service, trains, approach, wheel, radii, cars, payload
from layout import local, track, point, OUT
import json


def run():
    from preflight import items, source, transform
    from layout import ANGLE

    ctr = track(0)[1]
    frames = 0
    last = -161
    rest = [p for p in items if p["zone"] == "Stock"]
    data = payload()
    assert len(rest) == len(data["poses"])
    for p, q in zip(rest, data["poses"]):
        assert p["at"] == q["cm"] and p["pitch"] == q["pitch"] and p["id"] == q["mesh"]
    for service_name in trains:
        for obj in service(service_name):
            assert dist(local(*obj["cm"]), obj["origin"]) < 1e-6
    for s in [-400, 400]:
        try:
            list(service("Passenger", s))
        except ValueError:
            pass
        else:
            raise ValueError("unchecked boundary")
    for frame in range(24 * 40 + 1):
        d = approach(frame / 24)
        assert last <= d <= 0
        last = d
        poses = list(service("Passenger", d))
        assert len({p["key"] for p in poses}) == len(poses)
        bodies = [p for p in poses if p["key"].endswith(".Body")]
        for i, (l, r) in enumerate(zip(bodies, bodies[1:])):
            assert (
                abs(
                    l["origin"][0]
                    - r["origin"][0]
                    - 0.5 * (cars[l["mesh"]][0] + cars[r["mesh"]][0])
                )
                < 1e-7
            )
        for p in poses:
            if p["mesh"] in radii:
                r = radii[p["mesh"]]
                assert (
                    abs(p["origin"][2] - r - 0.065) < 1e-7
                    and abs(d + r * radians(p["pitch"])) < 1e-7
                )
            assert abs(ctr - p["origin"][1]) < 1.2
        for j in ("L", "R"):

            def find(sub):
                return next(p for p in poses if p["key"].endswith("." + j + "." + sub))

            a, b = find("Main"), find("Crosshead")
            x, y, z = a["origin"]
            phi = radians(a["pitch"])
            assert (
                dist((x + 2.98 * cos(phi), y, z + 2.98 * sin(phi)), b["origin"]) < 1e-6
            )
            assert (
                abs(hypot(x - poses[2]["origin"][0], z - poses[2]["origin"][2]) - 0.305)
                < 1e-6
            )
        frames += 1
    assert last == 0 and approach(305 / 8) == 0
    lo = -120 - sum(cars[k][0] for k in trains["Passenger"][2])
    # Swept rectangular envelope of visible meshes, including flanges and cab roof.
    width = max(
        abs(p["origin"][1] - ctr + side[1] * 0.01)
        for p in service("Passenger")
        for side in source[p["mesh"]]["bounds"]
    )
    assert 1.4 < width < 1.65
    gap = 10
    for p in items:
        if p["zone"] == "Stock":
            continue
        for x, y, z, w, d, h, n, angle, rise in source[p["id"]]["ucx"]:
            z += p["at"][2] * 0.01
            if z + (h + abs(rise)) * 0.5 < 0.063 or z - (h + abs(rise)) * 0.5 > 4.5:
                continue
            u, v = transform(p, x, y)
            a = radians(ANGLE - p["yaw"]) + angle
            uhalf = (abs(w * p["scale"][0] * cos(a)) + abs(d * sin(a))) * 0.5
            if u - uhalf > 40 or u + uhalf < lo:
                continue
            vhalf = (abs(w * p["scale"][0] * sin(a)) + abs(d * cos(a))) * 0.5
            gap = min(gap, abs(v - ctr) - vhalf - width)
            assert gap > 0.10, (p["id"], gap, u, v)
    report = dict(
        frames=frames,
        metres=160,
        arrival_sec=305 / 8,
        envelope_m=[lo, 40, 2 * width, 4.5],
        minimum_lateral_gap_m=gap,
    )
    print(report)
    (OUT / "motion.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    run()
