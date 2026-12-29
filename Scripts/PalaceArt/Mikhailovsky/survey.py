"""Freeze the shared sheet and ownership lines. Never touch the city."""

import sys
from mp_common import *

directory = PROJECT / "Scripts/Petrograd/Nevsky"
sys.path.insert(0, str(directory))
from mikhail_data import survey

d = survey()
anchors = dict(
    C02=[0, 0],
    C03=[-13, -133],
    C04=[1, 171],
    C05=[32, -250],
    CCourt=[0, 92],
    CFr54363=[-55.593, 31.126],
    CFw235984453=[118.256, 17.966],
)
keys = [*anchors, "CTrees"]
old = read(PROJECT / "Saved/Mikhail/Build/imported.json")
rings = {
    k: [[[round(x - 1053, 4), round(y + 416, 4)] for x, y in a] for a in d[k]]
    for k in [*anchors, "CPond"]
    if k in d
}
write(
    DOC / "survey.json",
    dict(
        anchors=anchors,
        legacy={k: old[k] for k in keys},
        sha256=sha(directory / "mikhail_data.py"),
        rings=rings,
    ),
)
frame = validate_frame()
line = rings["C03"][0][19:53]
write(
    DOC / "seam.json",
    dict(
        frame=frame,
        units="UE cm",
        edge_range="C03[0] 19..51 inclusive",
        Spas=["C01", "C06", "west fence and gates", "exterior trees"],
        MP17=keys,
        exclude_west_tree_centres_m=6,
        points=[world(*q, 0.165) for q in line],
        gate=world(*[(x + y) / 2 for x, y in zip(line[14], line[15])], 0.165),
        operation="replace whole legacy C03 including its fence only with both sectors ready. CTrees requires spatial filter.",
    ),
)
print(frame, world(0, 0), read(DOC / "seam.json")["gate"])
