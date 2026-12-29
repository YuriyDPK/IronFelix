from grounds import *
from parts import fixtures
import cathedral


def generate():
    site = Site()
    fixtures(site)
    building(site)
    cathedral.make(site)
    cloister(site)
    promenade(site)
    from interiors import rooms

    rooms(site)
    used = {v for r in site.rows.values() for v in r["groups"]} | set(site.rows)
    assert used <= set(site.models)
    return site.rows, {k: g for k, g in site.models.items() if k in used}
