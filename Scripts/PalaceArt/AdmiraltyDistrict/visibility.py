"""Camera and LOD estimates on the actual district transforms. Not a game frame-time test."""

import math, json
from pathlib import Path
from statistics import median

out = Path(__file__).resolve().parents[3] / "Saved/AdmiraltyDistrict"


def estimate():
    plan = json.loads((out / "layout.json").read_text())
    report = json.loads((out / "integration.json").read_text())
    assert set(plan["models"]) == set(report["models"])
    all_bounds = []
    for key, m in plan["models"].items():
        a, b = m["bounds_m"]
        center = [(x + y) * 0.5 for x, y in zip(a, b)]
        levels = report["models"][key]["lod_triangles"]
        lods = (
            [0, 0.183, 0.092, 0.04]
            if key.startswith("Shell")
            else [0, 0.14, 0.064, 0.023]
        )
        for x, y, z, yaw, sx, sy, sz in m["places"]:
            u, v, h = [t * s for t, s in zip(center, (sx, sy, sz))]
            radius = math.sqrt(
                sum(
                    ((upper - lower) * 0.5 * s) ** 2
                    for upper, lower, s in zip(b, a, (sx, sy, sz))
                )
            )
            c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
            ox, oy = plan["frame"]["offset"]
            all_bounds.append(
                (
                    key,
                    y / 100 - oy + u * s + v * c,
                    x / 100 - ox + u * c - v * s,
                    z / 100 + h,
                    radius,
                    lods,
                    levels,
                )
            )

    def view(p, q):
        vx, vy = q[0] - p[0], q[1] - p[1]
        lens = math.hypot(vx, vy)
        vx, vy = vx / lens, vy / lens
        tris = visible = 0
        counts = [0] * 4
        for key, x, y, z, r, thresholds, levels in all_bounds:
            x -= p[0]
            y -= p[1]
            z -= 1.77
            dot = x * vx + y * vy
            # Ninety degree horizontal field and 16:9 aspect, no occlusion.
            if (
                dot + r < 0
                or abs(x * vy - y * vx) > dot + r * math.sqrt(2)
                or abs(z) > 0.5625 * dot + 1.148 * r
            ):
                continue
            depth = max(0.01, math.sqrt(x * x + y * y + z * z))
            if (
                not key.startswith("Shell")
                and key not in ("Horseman", "JusticePiety", "Corinthian", "Tuscan")
                and depth > 670
            ):
                continue
            size = r / depth
            level = sum(size < t for t in thresholds[1:]) if len(levels) > 1 else 0
            counts[level] += 1
            visible += 1
            tris += levels[level]
        return dict(eye_en=p, aim_en=q, visible=visible, triangles=tris, LOD=counts)

    samples = []
    for road in ("AdmiraltyQuay", "Senate", "IsaacW"):
        pts = report["seams"]["roads"][road]["axis"]
        if road == "AdmiraltyQuay":
            pts = pts[::-1]
        for a, b in zip(pts, pts[1:]):
            n = math.ceil(math.dist(a, b) / 8)
            for j in range(n):
                p = [x + (y - x) * j / n for x, y in zip(a, b)]
                samples.append(dict(road=road, **view(p, b)))
    tris = sorted(p["triangles"] for p in samples)
    stats = dict(
        views=len(tris),
        median=median(tris),
        p95=tris[math.ceil(0.95 * len(tris)) - 1],
        maximum=max(tris),
    )
    (out / "visibility.json").write_text(
        json.dumps(dict(estimate=stats, samples=samples), indent=2)
    )
    print(stats)


if __name__ == "__main__":
    estimate()
