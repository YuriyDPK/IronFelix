"""Approved sector B. Convert the stage A survey to the existing drawing frame."""

from geography import load
from plan import drawing


def survey():
    data = load("expansion/survey.geojson")["features"]
    shapes = {}
    banks = []
    for f in data:
        g = f["geometry"]
        props = f["properties"]
        if f["id"].startswith("I"):
            shapes[f["id"]] = (
                [list(map(drawing, r[:-1])) for r in g["coordinates"]]
                if g["type"] == "Polygon"
                else drawing(g["coordinates"])
            )
        if props["layer"] == "bank" and props["name"] == "Мойка":
            banks.append(list(map(drawing, g["coordinates"])))
    seam = next(f for f in load("modern.geojson")["features"] if f["id"] == "moika")

    def follow(start, end):
        p = drawing(start)
        (line,) = [b for b in banks if p in b]
        points = line[line.index(p) :] if line[-1][1] > line[0][1] else line[: line.index(p) + 1][::-1]
        while points[-1][0] > end:
            parts = [b if b[0] == points[-1] else b[::-1] for b in banks if points[-1] in (b[0], b[-1])]
            (other,) = [b for b in parts if b[1] not in points]
            points.extend(other[1:])
        limit = next(i for i, v in enumerate(points) if v[0] <= end)
        return points[: limit + 1]

    a, b = seam["geometry"]["coordinates"][0][:2]
    shapes["west"] = follow(a, -208)
    shapes["east"] = follow(b, -182)
    for f in load("isaac_fronts.geojson")["features"]:
        shapes[f["id"]] = [list(map(drawing, r[:-1])) for r in f["geometry"]["coordinates"]]
    return shapes
