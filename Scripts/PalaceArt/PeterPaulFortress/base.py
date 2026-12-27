"""EN metres from the P survey. Convert once, at the FBX boundary."""

from pathlib import Path
import math, json, hashlib, sys, ast
from fabric import *
from ornament import pipe, oval

SRC = Path(__file__).resolve().parent
P = SRC.parents[1] / "Petrograd/Nevsky"
SURVEY = json.loads((SRC / "survey.json").read_text())
for file in ("peterside.json", "peterside_plan.py"):
    assert (
        hashlib.sha256((P / file).read_bytes()).hexdigest()
        == SURVEY["Scripts/Petrograd/Nevsky/" + file]
    )
CITY = json.loads((P / "peterside.json").read_text())
PLAN = {
    n.targets[0].id: ast.literal_eval(n.value)
    for n in ast.parse((P / "peterside_plan.py").read_text()).body
    if isinstance(n, ast.Assign)
    and isinstance(n.targets[0], ast.Name)
    and n.targets[0].id in ["ROADS", "GATES", "BRIDGES"]
}
LOT = {k[5:]: v["loops"] for k, v in CITY["lots"].items()}
GATES = {
    k: g
    for k, g in zip(
        ["Peter", "Neva", "Kronverk", "Nikolsky", "Vasily", "John", "Postern"],
        PLAN["GATES"]["Fort"] + PLAN["GATES"]["East"],
    )
}
GATES["Postern"] = (GATES["Postern"][1], GATES["Postern"][0], GATES["Postern"][2])


def ue(e, n, z=0):
    x, y = SURVEY["frame"]["offset"]
    return [round(100 * t, 5) for t in (n + x, e + y, z)]


def transform(row, p):
    return [a + 100 * b for a, b in zip(row["pivot_cm"], p)]


def mix(a, b, t=0.5):
    return tuple(x + t * (y - x) for x, y in zip(a, b))


def rect(w, x, y, d, e):
    return [w.p(i, j, 0)[:2] for i, j in [(x, d), (y, d), (y, e), (x, e)]]


def facing(w, x, y, a=0):
    s, c = sin(a), cos(a)
    return w.g.wall(w.p(x, y, 0)[:2], w.p(x + c, y + s, 0)[:2])


def outward(p):
    return p if area(p) > 0 else p[::-1]


def convex(p):
    return all(
        area([a, b, c]) >= -1e-5 for a, b, c in zip(p, p[1:] + p[:1], p[2:] + p[:2])
    )


def pris(g, p, b, t, m, solid=False):
    p = outward(p)
    if len(p) < 3 or area(p) < 0.0003:
        return
    n = len(p)
    v = [(*q, z) for z in (b, t) for q in p]
    if m:
        g.add(
            v,
            [list(reversed(range(n))), list(range(n, n * 2))]
            + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)],
            m,
        )
    if solid:
        if n == 4 and convex(p):
            g.hulls.append(v)
        else:
            for a, c, d in ears(p):
                # Three-point prisms have their own triangular end caps in the FBX.
                g.hulls.append([(*q, z) for z in (b, t) for q in (a, c, d)])


def ears(poly):
    p = list(outward(poly))
    while len(p) > 3:
        for i, q in enumerate(p):
            tri = [p[i - 1], q, p[(i + 1) % len(p)]]
            if area(tri) < 1e-7:
                continue
            if any(
                min(area([a, b, r]) for a, b in edges(tri)) >= -1e-7
                for r in p
                if r not in tri
            ):
                continue
            yield tri
            p.pop(i)
            break
        else:
            raise ValueError(p)
    yield p


def hip(w, l, r, d, e, b, h, m="Slate", seams=True):
    a = min((r - l) * 0.44, (e - d) * 0.48)
    y = (d + e) / 2
    w.g.add(
        [w.p(x, v, b) for x, v in [(l, d), (r, d), (r, e), (l, e)]]
        + [w.p(l + a, y, b + h), w.p(r - a, y, b + h)],
        [(0, 3, 2, 1), (0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)],
        m,
    )
    if seams:
        for i in range(1, math.ceil((r - l) / 0.92)):
            x = l + i * 0.92
            k = min(1, (x - l) / a, (r - x) / a)
            for v in [d, e]:
                pipe(w, [(x, v, b), (x, v + (y - v) * k, b + h * k)], 0.026, m, 4)
        pipe(w, [(l + a, y, b + h), (r - a, y, b + h)], 0.085, m)


def column(w, x, y, z, h, r, m="Chalk", n=14):
    w.lathe(
        x,
        y,
        [
            (z + h * a, r * b)
            for a, b in [
                (0, 1.35),
                (0.04, 1.35),
                (0.05, 1.12),
                (0.063, 1.25),
                (0.08, 1.21),
                (0.087, 1),
                (0.34, 1),
                (0.86, 0.86),
                (0.87, 1),
                (0.88, 0.9),
                (0.945, 1.3),
                (0.96, 1.3),
            ]
        ],
        m,
        n,
    )
    w.box(
        x - r * 1.41, x + r * 1.41, y - r * 1.41, y + r * 1.41, z + h * 0.96, z + h, m
    )


def canopy(w, x, r, b, h, d, m="Chalk"):
    w.box(x - r, x + r, -d, 0.05, b, b + 0.26, m)
    w.box(x - r - 0.17, x + r + 0.17, -d - 0.17, 0.04, b + 0.26, b + 0.42, m)
    for i in (-1, 1):
        for j in (r * 0.38, r * 0.84):
            column(w, x + i * j, -d + 0.49, 0.18, b - 0.18, 0.35, m)
    w.prism([(x - r, b + 0.4), (x + r, b + 0.4), (x, b + 0.4 + h)], -d, 0.05, "Ochre")
    for i in (-1, 1):
        w.rod(
            x + i * (r + 0.18), b + 0.38, x, b + h + 0.46, -d - 0.11, 0.14, m, d + 0.25
        )


def gateframe(g, k):
    a, b, _ = GATES[k]
    u = g.wall(b, a)
    # Local positive depth points into the fortress.
    return facing(u, 0, 0, -pi / 2), u.w


class Site:
    def __init__(self):
        self.rows, self.models = {}, {}

    def put(self, key, g, section, ref="", far=False):
        if not g.v:
            return
        assert key not in self.models
        e, n = [round((min(t) + max(t)) * 0.5, 2) for t in list(zip(*g.v))[:2]]

        def cv(v):
            return [(round(y - n, 6), round(x - e, 6), round(z, 6)) for x, y, z in v]

        g.v = cv(g.v)
        g.f = [tuple(reversed(f)) for f in g.f]
        g.hulls = [cv(h[: len(h) // 2][::-1] + h[len(h) // 2 :][::-1]) for h in g.hulls]
        g.groups = {
            k: [
                [round(y - n, 6), round(x - e, 6), z, 90 - yaw, sx, sy, sz]
                for x, y, z, yaw, sx, sy, sz in vs
            ]
            for k, vs in g.groups.items()
        }
        self.models[key] = g
        self.rows[key] = dict(
            pivot_cm=ue(e, n),
            yaw=0,
            model=key,
            section=section,
            ref=ref,
            far=far,
            groups=g.groups,
        )

    def module(self, key, g):
        assert not g.hulls and not g.groups
        g.v = [(x, -y, z) for x, y, z in g.v]
        g.f = [tuple(reversed(f)) for f in g.f]
        self.models[key] = g
