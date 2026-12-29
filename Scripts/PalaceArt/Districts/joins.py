"""Small revisioned city meshes. Retain the original pivots, shells and support outside each overlap."""

from pathlib import Path
import sys
import industrial as x
from industrial import s, forms, append, point, TILE, Batch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Putilov"))
from pf_common import local, OFFSET
from paths import basins


def xy(p):
    e, n = point(*p[:2])
    return local(100 * (n + OFFSET[0]), 100 * (e + OFFSET[1]))


def split(poly, axis, c, sign):
    keep, other = [], []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        d = (xy(a)[axis] - c) * sign
        e = (xy(b)[axis] - c) * sign
        if d * e < 0:
            q = tuple(u + (v - u) * d / (d - e) for u, v in zip(a, b))
            keep.append(q)
            other.append(q)
        (keep if e >= 0 else other).append(b)
    return keep, other


def pieces(poly, box):
    a, b, c, d = box
    uv = list(map(xy, poly))
    if (
        max(p[0] for p in uv) <= a
        or min(p[0] for p in uv) >= c
        or max(p[1] for p in uv) <= b
        or min(p[1] for p in uv) >= d
    ):
        return [poly], False
    r = poly
    bits = []
    for args in [(0, a, 1), (0, c, -1), (1, b, 1), (1, d, -1)]:
        r, q = split(r, *args)
        if len(q) >= 3:
            bits.append(q)
        if len(r) < 3:
            return [poly], False
    return bits, True


def area(row):
    return (
        abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(row, row[1:] + row[:1])))
        * 0.5
    )


def cuts(batch):
    # The city base sits 4.3 cm below grade. Cut only the two recessed channels
    # and keep a lower safety floor below the streaming ice, including at tile seams.
    changed = False
    for box in basins:
        dst = Batch()
        for f, slot in zip(batch.faces, batch.slots):
            pts = [batch.verts[i] for i in f]
            bits, cut = pieces(pts, box)
            changed |= cut
            for part in bits:
                if (
                    not cut
                    or area(part) > 0.0005
                    or max(v[2] for v in part) - min(v[2] for v in part) > 0.01
                ):
                    dst.face(part, slot)
        for h in batch.hulls:
            assert len(h) == 6
            bits, cut = pieces(h[3:], box)
            if not cut:
                dst.hulls.append(h)
                continue
            for r in bits:
                for i in range(1, len(r) - 1):
                    t = [r[0], r[i], r[i + 1]]
                    if area(t) > 0.001:
                        dst.hulls.append([(a, b, h[0][2]) for a, b, _ in t] + t)
            dst.hulls.append(
                [(a, b, -1.28) for a, b, _ in h[:3]]
                + [(a, b, -0.88) for a, b, _ in h[3:]]
            )
        batch = dst
    return batch if changed else None


def generate(export, roof, slab):
    out = {}
    for key, remove, n in [
        ("FExtXBlock10_9", "FExtXTrainHall0", 17),
        ("FExtXBlockN16_N25", "FExtXRail", 3),
        ("FExtXBlockN16_N27", "FExtXSmithy", 2),
    ]:
        group = s.clusters()[key]
        assert remove in group and len(group) == n + 1
        b = Batch()
        for k in group:
            if k != remove:
                append(
                    b,
                    forms.lot(
                        k,
                        roof,
                        slab,
                        [i for i in range(len(s.rings(k)[0])) if s.blocked(k, i)],
                    ),
                )
        out[key] = export(key + "_DS17", b, point(*s.rings(group[0])[0][0]))
    rails = s.RAILS
    try:
        # Keep the second segment of all six tracks to the north.
        s.RAILS = [r[1:] if j < 6 else r for j, r in enumerate(rails)]
        pads = x.surfaces(slab)
    finally:
        s.RAILS = rails
    for q, b in pads.items():
        key = s.surface_name(q)
        if q in ((-7, -12), (-7, -11), (-6, -12), (-6, -11)):
            b = cuts(b)
            if not b:
                continue
        elif q != (4, 4):
            continue
        out[key] = export(key + "_DS17", b, point(*[(4 * i + 2) * TILE for i in q]))
    assert len(out) >= 5
    return out
