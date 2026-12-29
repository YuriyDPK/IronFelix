"""Probe the actual streamed supports. Record other city geometry at the same time."""

import re


def probe(p):
    x, y, z = p
    t = u.SystemLibrary.line_trace_single(
        world,
        V(x, y, z + 47),
        V(x, y, z - 69),
        u.TraceTypeQuery.ECC_VISIBILITY,
        False,
        [],
        u.DrawDebugTrace.NONE,
        False,
    )
    if not t:
        return None
    raw = t.export_text()
    m = re.search(r"ImpactPoint=\(X=[^,]+,Y=[^,]+,Z=([-+.\d]+)", raw)
    name = re.search(r"Component=.*?PersistentLevel\.([^.]+)\.", raw)
    return [round(float(m[1]), 2) if m else 0, name[1] if name else "?"]


spots = {
    "Portico": [107677, 446376, 10],
    "Cathedral": [136852, 433198, 10],
    "Lobby": [107535, 451726, 149],
    "Assembly": [97670, 451440, 628],
    "Office": [117097, 448073, 1165],
    "Station": [219600, 219800, 5],
    "Bank": [1251, -1685, 12],
    "Nevsky": [3481, -14665, 12],
}
spots.update(pf["seams_cm"])
fs = read(repo / "Docs/Historical/FinlandStation/interfaces.json")
for i, pos in enumerate(fs["gates_cm"]):
    spots["FSgate" + str(i)] = pos
outcomes = {k: probe(p) for k, p in spots.items()}
dump("floor", outcomes)
print("DS17_FLOORS", len(outcomes), [k for k, v in outcomes.items() if not v])
print("DS17_SAMPLE", list(outcomes.items())[:5])
for k in (
    "Portico",
    "Cathedral",
    "Lobby",
    "Assembly",
    "Office",
    "Station",
    "Bank",
    "Nevsky",
    "MainGate",
    "CanalNorth",
    "CanalSouth",
):
    assert outcomes[k], k
