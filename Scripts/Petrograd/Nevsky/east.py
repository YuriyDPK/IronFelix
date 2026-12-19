"""East sector, reusing the west sector's Blender export, walls and UE pipeline."""

from east_data import load, survey
from east_landmarks import enrich, singer, cathedral, market, rows
from east_street import terrain
from instances import repeat_mesh


def generate(export, roof, slab, xyz):

    data = survey()
    manifest = {}

    def put(k, batch, origin):
        manifest[k] = export(k, batch, origin)

    def repeat(k, batch, locations):
        manifest[k] = repeat_mesh(export, xyz, k, batch, locations)

    for k, c in load("east.json").items():
        rings = data[k]
        if k == "EKazan":
            model, col, pts = cathedral(data, slab)
            repeat("EColonnade", col, pts)
        elif k == "E35":
            model, bay, pts = market(data, slab)
            repeat("EGallery", bay, pts)
        elif k == "E28":
            model = singer(c, rings, roof)
        elif k == "ERows":
            model = rows(data)
        else:
            model = enrich(k, c, rings, roof)
        put(k, model, rings[0][c.get("pivot", c["front"][0])])
    for k, batch, origin in zip(
        ["EWest", "EEast", "ECanal"], terrain(data, slab), [(644, 50), (1050, 50), (815, 42)]
    ):
        put(k, batch, origin)
    return manifest
