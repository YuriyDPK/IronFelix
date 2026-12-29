"""Sample a finite, oriented service by buffer position on a surveyed straight track.
World poses in UE centimetres. Wheel and rod pitch are local about UE +Y.
"""

from math import *
from layout import track, point, ANGLE, paths

# Nose-to-nose pitch (m), offsets of axles from the mesh origin
cars = {
    "H2": (10.0, [-3.1, -1.29, 0.52, 2.53, 3.98]),
    "Tender": (6.32, [-2, -0.55, 1.93]),
    "SecondD": (12.54, [-3.62, 3.62]),
    "ThirdE": (11.66, [-3.43, 3.43]),
    "BaggageGe": (9.86, [-2.84, 2.84]),
    "BoxGa": (8.7, [-2.45, 2.45]),
    "OpenWagon": (8.0, [-2.33, 2.33]),
    "TimberFlat": (8.9, [-2.59, 2.59]),
}
trains = {
    "Passenger": (
        0,
        40.0,
        ["H2", "Tender", "BaggageGe", "SecondD", "ThirdE", "ThirdE", "ThirdE"],
    ),
    "Goods": (
        3,
        62.0,
        ["BoxGa", "BoxGa", "OpenWagon", "TimberFlat", "OpenWagon", "BoxGa"],
    ),
}
radii = {"Driver": 0.7875, "Pilot": 0.433, "Axle": 0.475}


def wheel(k, n):
    return ("Driver" if n < 3 else "Pilot") if k == "H2" else "Axle"


def service(name, shift=0):
    line, stop, seq = trains[name]
    start, v, end = track(line)
    head = stop + shift
    if head > end or head - sum(cars[k][0] for k in seq) < start:
        raise ValueError("outside FS17")
    for j, k in enumerate(seq):
        pitch, offsets = cars[k]
        u = head - pitch / 2
        head -= pitch
        tag = f"{name}.{j:02d}.{k}"

        def pose(model, sub, x=0, y=0, z=0, a=0):
            return dict(
                mesh=model,
                key=tag + "." + sub,
                origin=(u + x, v + y, 0.065 + z),
                cm=point(u + x, v + y, 0.065 + z),
                yaw=ANGLE,
                pitch=degrees(a),
            )

        yield pose(k, "Body")
        for n, x in enumerate(offsets):
            m = wheel(k, n)
            r = radii[m]
            yield pose(m, "Axle" + str(n), x, 0, r, -shift / r)
        if k == "H2":
            for side in (-1, 1):
                label = "L" if side < 0 else "R"
                phase = -shift / radii["Driver"] + side * pi / 4
                dx, dz = 0.305 * cos(phase), 0.305 * sin(phase)
                h = radii["Driver"] + dz
                yield pose("Link", label + ".Coupling", offsets[0] + dx, side * 0.95, h)
                phi = asin(-dz / 2.98)
                yield pose(
                    "Rod", label + ".Main", offsets[1] + dx, side * 1.065, h, phi
                )
                yield pose(
                    "Slide",
                    label + ".Crosshead",
                    offsets[1] + dx + 2.98 * cos(phi),
                    side * 1.065,
                    radii["Driver"],
                )


def approach(t):
    """T1. Constant approach, linear braking from -105 m, then dwell."""
    if t < 0:
        raise ValueError(t)
    speed = 8.0
    lead = 15 / speed
    duration = 290 / speed
    return (
        min(0, -160 + t * speed)
        if t < lead
        else -145 * max(0, 1 - (t - lead) / duration) ** 2
    )


def payload():
    return dict(
        axes=paths(),
        cars=cars,
        radii_m=radii,
        trains=trains,
        events_sec={"T1.Brake": 15 / 8, "T1.Arrival": 305 / 8},
        poses=[row for t in trains for row in service(t)],
    )
