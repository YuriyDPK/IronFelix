"""PF17 two-pass generation. Run without inner districts for river silhouette review."""

from base import *
import parts, island, cathedral, rampart, precinct


def generate(exterior=False):
    site = Site()
    parts.fixtures(site)
    island.ground(site)
    for far in [False, True]:
        island.bridge(site, far)
        rampart.build(site, far)
        cathedral.build(site, far)
        if not exterior:
            precinct.build(site, far)
    g = Body()
    pris(g, island.bench(site, True), -4, 0.13, "Earth")
    site.put("FarIsland", g, "Ground", "r1576188", True)
    return site.rows, site.models
