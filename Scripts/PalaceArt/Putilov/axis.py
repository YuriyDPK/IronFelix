"""Interpolate the industrial B street and three existing rail alignments in CI17."""

from pf_common import *


def local_en(e, n):
    return local((n + OFFSET[0]) * 100, (e + OFFSET[1]) * 100)


source = PROJECT / "Scripts/Petrograd/Nevsky/industrial_b.json"
b = read(source)
rails = [list(map(lambda v: local_en(*v), r)) for r in b["rails"][:3]]
avenue = [local_en(*v) for v in next(v[1] for v in b["roads"] if v[0] == "Петергофское шоссе")]


def line(x, a, b):
    return a[1] + (x - a[0]) * (b[1] - a[1]) / (b[0] - a[0])


def highway(y):
    return line(y, *[q[::-1] for q in (avenue[-3:-1] if y < avenue[-3][1] else avenue[-4:-2])])


def rail_y(i, x):
    return line(x, *rails[i][-2:])


def rail_yaw(i):
    return math.degrees(math.atan2(rail_y(i, 700) - rail_y(i, 200), 500))
