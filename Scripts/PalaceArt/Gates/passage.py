"""Second pass over suspect curb/party-wall contacts. Test a *connected* strip across each footprint."""

from walk import routes


def find_passage(chain):
    points = []
    for p, q in zip(chain, chain[1:]):
        a, b = [coords(layout, t) for t in (p, q)]
        vx, vy = b[0] - a[0], b[1] - a[1]
        l = math.hypot(vx, vy)
        if l < 0.01:
            continue
        n = math.ceil(l / 30)
        for i in range(n):
            points.append((a[0] + vx * i / n, a[1] + vy * i / n, -vy / l, vx / l))
    points.append((b[0], b[1], -vy / l, vx / l))
    for delta in [0, 48, -48, 90, -90, 132, -132, 175, -175, 215, -215]:
        prev = None
        maxrise = 0
        ok = True
        for x, y, nx, ny in points:
            x += delta * nx
            y += delta * ny
            floor = trace(x, y, 48, -32)
            if not floor:
                ok = False
                break
            z, who = hit_info(floor)
            if z >= 35 or who.startswith("NG17_"):
                ok = False
                break
            cur = [x, y, z]
            if prev is None:
                prev = cur
            maxrise = max(maxrise, abs(z - prev[2]))
            if maxrise > 20:
                ok = False
                break
            # Standing capsule and short sweep raised for a single 20 cm kerb.
            height = max(z, prev[2]) + 111
            if sweep([*prev[:2], height], [x, y, height]):
                ok = False
                break
            prev = cur
        if ok:
            return dict(offset_cm=delta, max_step_cm=maxrise, probes=len(points))
    return None


walks = routes()
# The isolated handoff also probed both property lines inside the neighbouring
# houses. Preserve those results, but never treat a party wall as a public footway.
lotdata = json.loads((repo / "Docs/Historical/FullCity/CI17.json").read_text())["parcels"]
walls = {}
for edge, neighbour in ((2, "I05"), (3, "I15")):
    a, b = lotdata["NEV-01"][0][edge : edge + 2]
    ring = lotdata[neighbour][0]
    assert any(
        {tuple(p), tuple(q)} == {tuple(a), tuple(b)} for p, q in zip(ring, ring[1:] + ring[:1])
    )
    walls[neighbour] = dict(
        boundary=[a, b], isolated_result=find_passage(walks.pop("01_" + str(edge)))
    )
dump("partywalls", walls)
passages = {k: find_passage(c) for k, c in walks.items()}
dump("passages", passages)
print("GATES_PASSAGES", len(passages), [k for k, v in passages.items() if not v])
