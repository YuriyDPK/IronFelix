"""Approved stage C, all coordinates in metres on the original Nevsky drawing."""

from geography import load
from plan import drawing
from east_data import survey as east_survey


def survey():
    data = load("expansion/survey.geojson")["features"]
    d = {
        f["id"]: [list(map(drawing, r[:-1])) for r in f["geometry"]["coordinates"]]
        for f in data + load("mikhail_fronts.geojson")["features"]
        if f["id"].startswith("C") and f["geometry"]["type"] == "Polygon"
    }
    banks = {
        f["id"][5:]: list(map(drawing, f["geometry"]["coordinates"]))
        for f in data
        if f["properties"]["layer"] == "bank"
    }

    def join(*ids):
        result = []
        for i in ids:
            line = banks["w" + str(abs(i))][:: 1 if i > 0 else -1]
            if result:
                if line[-1] == result[-1]:
                    line = line[::-1]
                assert line[0] == result[-1], i
            result += line[bool(result) :]
        return result

    e = east_survey()
    d["left"] = join(-372374357, -372154973, -372154970, 372154978, -52016651)
    d["right"] = join(372374356, -1164101334, -372374351, -1164101333, 372154979, -372154965, 372154975)
    for k in ("left", "right"):
        assert d[k][0] == e[k][0]
    d["west"] = join(1164402345, 1165228005, 1164402344, 102270878)
    d["east"] = join(-1164093991, 371683371, 371683370, 371631992)
    d["mouth"] = join(-243947065)
    d["far"] = join(
        1164402348, 1164402351, 1164402350, 372154969, 372154966, 628871367, 371683363, 1164078202, 1007824330
    )

    def across(p, q):
        t = (-480 - p[1]) / (q[1] - p[1])
        assert 0 < t < 1
        return p[0] + t * (q[0] - p[0]), -480

    d["deck"] = [across(*d["left"][1:3]), across(*d["right"][2:4])]
    d["footbridge"] = [(1153, -495), (1208, -495)]
    return d
