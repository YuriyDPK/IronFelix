"""Stage A. Compare real export surfaces with OSM references. No imports into the game."""

import csv, hashlib, json, math, re
from collections import Counter, defaultdict
from xml.etree import ElementTree as ET
from coverage_grid import ROOT, WORK, DOC, WEST, SOUTH, EAST, NORTH, W, H, DX, DY, cell, spans
from survey import HERE, ATTR
from geography import assemble, local, ORIGIN
from plan_geometry import inside

# Survey windows, not property boundaries. North is positive. Key sites can cross windows.
ZONES = {
    "K": ("Замок и Инженерная", 1190, 15, EAST, 550, "B"),
    "L": ("Летний сад и Фонтанка", 1190, 550, EAST, NORTH, "C"),
    "M": ("Марсово поле и Мойка", 775, 445, 1190, NORTH, "C"),
    "P": ("Дворцовая и Миллионная", WEST, 90, 775, NORTH, "D"),
    "I": ("Исаакиевская и Морская", WEST, SOUTH, 80, 90, "D"),
    "N": ("Невский и Конюшенные", 80, -320, 775, 90, "D"),
    "T": ("Спас и Михайловская площадь", 775, 15, 1190, 445, "D"),
    "R": ("Садовая и Невский", 775, -320, EAST, 15, "D"),
    "S": ("Казанский собор и южная кромка", 80, SOUTH, EAST, -320, "D"),
}
SNAPSHOTS = (
    "Nevsky/map",
    "Palace/map",
    "East/map",
    "Expansion/isaac",
    "Expansion/mikhail",
    "Completion/north",
    "Completion/se",
)
ROAD = {
    "motorway",
    "trunk",
    "primary",
    "secondary",
    "tertiary",
    "residential",
    "living_street",
    "unclassified",
    "road",
    "pedestrian",
    "service",
    "track",
    "footway",
    "path",
    "steps",
    "cycleway",
    "bridleway",
}
REF = json.loads((DOC / "Expansion_register.json").read_text())["sites"]
NOTES = {
    "r15750440": "no_channel",
    "r15750441": "retain_2engineer",
    "w568786519": "buried",
    "r3289866": "exclude_2winter",
    "r5519281": "hold_2garden",
    "r5518584": "historic_michael",
    "r5517944": "metal_1914",
    "r4162600": "exclude_pond",
    "w89083040": "burials",
}
SITES = {r["osm"]: k for k, r in REF.items()}


def zone(e, n):
    for k, (_, a, b, c, d, _) in ZONES.items():
        if a <= e < c and b < n <= d:
            return k
    raise ValueError((e, n))


def extract():
    nodes, ways, rels, sources = {}, {}, {}, {}
    for src in (
        *SNAPSHOTS,
        *("Completion/relations/" + p.stem for p in sorted((WORK / "relations").glob("*.osm"))),
    ):
        path = ROOT / "Saved" / (src + ".osm")
        doc = ET.parse(path)
        bounds = doc.find("bounds")
        if bounds is None:
            endpoint = "relation/" + path.stem + "/full"
        else:
            endpoint = "map?bbox=" + ",".join(
                bounds.get(k) for k in ("minlon", "minlat", "maxlon", "maxlat")
            )
        sources[src] = dict(
            url="https://api.openstreetmap.org/api/0.6/" + endpoint,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        )
        for obj in doc.getroot():
            if obj.tag == "bounds":
                continue
            key = obj.tag[0] + obj.get("id")
            ver = int(obj.get("version"))
            target = {"n": nodes, "w": ways, "r": rels}[key[0]]
            if key in target and target[key][0] >= ver:
                continue
            if key[0] == "n":
                target[key] = ver, (float(obj.get("lon")), float(obj.get("lat")))
                continue
            tags = {t.get("k"): t.get("v") for t in obj.findall("tag")}
            if key[0] == "w":
                children = ["n" + e.get("ref") for e in obj.findall("nd")]
            else:
                children = [
                    (e.get("role") or "outer", "w" + e.get("ref"))
                    for e in obj.findall("member")
                    if e.get("type") == "way"
                ]
            target[key] = ver, children, tags
        del doc
    return {k: v[1] for k, v in nodes.items()}, ways, rels, sources


def areas(tags):
    if tags.get("building") not in (None, "no"):
        return "building"
    if tags.get("man_made") == "bridge":
        return "bridge"
    if tags.get("leisure") in {"park", "garden"}:
        return "park"
    if tags.get("natural") == "water" or tags.get("waterway") == "riverbank":
        return "water"


def roads(tags):
    h = tags.get("highway", "").removesuffix("_link")
    if h not in ROAD or tags.get("area") == "yes":
        return
    if h in {"footway", "path", "steps", "cycleway", "bridleway"}:
        return "path"
    if h in {"track", "service"}:
        return "passage" if tags.get("tunnel") == "building_passage" else "service"
    return "street"


def identifiers(index):
    matches = defaultdict(list)
    for name in ("modern", "palace", "east", "isaac_fronts", "mikhail_fronts"):
        for feature in json.loads((HERE.parent / (name + ".geojson")).read_text())["features"]:
            osm = feature["properties"]["osm"]
            k = feature["id"].removeprefix("NEV-")
            if k not in index:
                continue
            for key in osm if isinstance(osm, list) else [osm]:
                matches[key].append(k)
    for key, k in SITES.items():
        if k in index:
            matches[key].append(k)
    return matches


def ratios(hit, total):
    return round(hit / total, 4) if total else None


def measure(rings, mask):
    counts = Counter()
    for a, b in spans(rings):
        counts.update(mask[a:b])
    total = sum(counts.values())
    missing = counts.pop(0, 0)
    return total, ratios(total - missing, total), counts


def status(total, ratio):
    if total < 12:
        return "small"
    if ratio <= 0.10:
        return "gap"
    if ratio < 0.65:
        return "partial"
    return "overlap"


def route(line, ground, built, islands):
    # Clip per metre, with sub-metre midpoint spacing. Keep disconnected gaps disjoint.
    total = void = blocked = longest = run = inland = land_void = 0
    byzone = Counter()
    for (x, y), (u, v) in zip(line, line[1:]):
        length = math.hypot(u - x, v - y)
        steps = max(1, math.ceil(length))
        step = length / steps
        for i in range(steps):
            t = (i + 0.5) / steps
            e, n = x + (u - x) * t, y + (v - y) * t
            p = cell(e, n)
            if p is None:
                run = 0
                continue
            total += step
            byzone[zone(e, n)] += step
            if islands[p]:
                inland += step
                if not ground[p]:
                    land_void += step
            if built[p]:
                blocked += step
            if not ground[p]:
                void += step
                run += step
                longest = max(longest, run)
            else:
                run = 0
    return dict(
        m=round(total, 1),
        central_m=round(inland, 1),
        central_void_m=round(land_void, 1),
        no_surface_m=round(void, 1),
        max_break_m=round(longest, 1),
        under_roof_m=round(blocked, 1),
        sector=byzone.most_common(1)[0][0] if byzone else None,
    )


def diagnostics(index):
    pages = defaultdict(list)
    logs = {}
    for name in ("Capture", "Residency", "StreamVerified"):
        log = (ROOT / "Saved/Streaming" / (name + ".out")).read_text(errors="replace")
        obs = re.findall(r"Non-Nanite VSM page overlap performance Warning, (\d+), ([^,\n]+),", log)
        logs[name] = dict(
            overflows=log.count("Non-Nanite Marking Job Queue overflow"), lines=len(obs)
        )
        for value, key in obs:
            pages[key.removeprefix("NEV_")].append(int(value))
    for k, values in pages.items():
        if k in index:
            index[k]["vsm"] = dict(peak=max(values), lines=len(values))
    return dict(logs=logs, unmatched={k: len(v) for k, v in pages.items() if k not in index})


def main():
    index = json.loads((WORK / "inventory.json").read_text())
    metrics = diagnostics(index)
    keys = {v["index"]: k for k, v in index.items()}
    matches = identifiers(index)
    masks = {k: (WORK / (k + ".bin")).read_bytes() for k in ("built", "ground", "water", "green")}
    assert all(len(m) == W * H for m in masks.values())
    built = masks["built"]
    ground = bytes(a or b for a, b in zip(masks["ground"], masks["green"]))
    nodes, ways, rels, sources = extract()
    dossiers = {
        k: v
        for filename in ("Isaac_register", "Mikhail_register")
        for k, v in json.loads((DOC / (filename + ".json")).read_text())["positions"].items()
    }
    coords = {k: local(v) for k, v in nodes.items()}
    islands = bytearray(W * H)
    for num, isle in enumerate(("r3298110", "r3298216", "r3298123", "r3298305"), 1):
        for ring in assemble([ways[w][1] for role, w in rels[isle][1] if role == "outer"]):
            for a, b in spans([[coords[k] for k in ring]]):
                islands[a:b] = bytes([num]) * (b - a)
    (WORK / "islands.bin").write_bytes(islands)
    features = []
    missing = {}
    used = set()

    def add(key, kind, ver, tags, rings, poly=True, source=None):
        xy = [[coords[v] for v in r] for r in rings]
        xs, ys = zip(*xy[0])
        if max(xs) < WEST or min(xs) >= EAST or max(ys) <= SOUTH or min(ys) > NORTH:
            return
        x = (max(WEST, min(xs)) + min(EAST, max(xs))) / 2
        y = (max(SOUTH, min(ys)) + min(NORTH, max(ys))) / 2
        osm = source or key
        site = SITES.get(osm)
        rec = REF.get(site, {})
        props = dict(
            kind=kind,
            osm=osm,
            version=ver,
            sector=zone(x, y),
            name=tags.get("name"),
            ref=site,
            xy_m=[round(x, 2), round(y, 2)],
            ue_cm=[round((y + DY) * 100), round((x - DX) * 100)],
        )
        if poly:
            layer = {
                "building": built,
                "yard": built,
                "bridge": ground,
                "park": masks["green"],
                "water": masks["water"],
            }[kind]
            count, ratio, hits = measure(xy, layer)
            if not count and not any(cell(*p) != None for p in xy[0]):
                return
            on_islands = measure(xy, islands)[1]
            props["central"] = (
                bool((on_islands or 0) >= 0.5) if count else bool(islands[cell(x, y)])
            )
            if kind == "building":
                props.update(
                    address=" ".join(
                        tags.get(k, "") for k in ("addr:street", "addr:housenumber")
                    ).strip()
                    or None,
                    modern_levels=tags.get("building:levels"),
                    modern_height=tags.get("height"),
                    use=tags.get("building"),
                    start_date_hint=tags.get("start_date"),
                    historical_title=(
                        rec.get("title") if rec.get("kind") in {"landmark", "building"} else None
                    ),
                    historical_levels=rec.get("historical_levels"),
                    historical_height=rec.get("historical_height_m"),
                    architecture=None,
                    confidence=rec.get("confidence", "unverified"),
                    sources=rec.get("sources", "").split(),
                    accepted_ids=matches.get(osm, []),
                )
                for actor_id in props["accepted_ids"]:
                    if actor_id in dossiers:
                        model = dossiers[actor_id]
                        props["architecture"] = {
                            key: model.get(key)
                            for key in ("model_profile", "model_bounds_cm", "model_openings")
                        }
                        break
            props.update(
                cells=count,
                coverage=ratio,
                state=status(count, ratio),
                actors={keys[n]: v for n, v in hits.most_common()},
                edge=min(xs) < WEST or max(xs) >= EAST or min(ys) < SOUTH or max(ys) >= NORTH,
            )
            if kind == "yard":
                props["parent"] = key.split("/")[0]
            if kind == "building" and count:
                for r in rings[1:]:
                    add(key + "/inner-" + min(r), "yard", ver, tags, [r], source=osm)
        else:
            props.update(route(xy[0], ground, built, islands))
            if not props["m"]:
                return
            props["central"] = props["central_m"] > 0
            props.update(
                highway=tags["highway"],
                bridge=tags.get("bridge"),
                tunnel=tags.get("tunnel"),
                access=tags.get("access"),
                width=tags.get("width"),
            )
        props["review"] = NOTES.get(osm)
        if kind == "yard":
            props["state"] = "open" if ratio is not None and ratio <= 0.10 else "check"
            props["ground"] = measure(xy, ground)[1]
        if kind == "building" and props["accepted_ids"]:
            props["review"] = "protect"
        if kind == "building" and not props["accepted_ids"]:
            props["review"] = props["review"] or ("source" if site else "verify")
            date = re.match(r"^(\d{4})", props["start_date_hint"] or "")
            if date and int(date.group(1)) > 1917:
                props["review"] = "late_hint"
        geo = [[nodes[v] for v in r] for r in rings]
        features.append(
            dict(
                type="Feature",
                id=key,
                geometry=dict(
                    type="Polygon" if poly else "LineString", coordinates=geo if poly else geo[0]
                ),
                properties=props,
            )
        )

    for k, (v, members, t) in sorted(rels.items()):
        kind = areas(t)
        if not kind or t.get("type") != "multipolygon":
            continue
        try:
            outer, inner = [
                assemble([ways[w][1] for role, w in members if role == side])
                for side in ("outer", "inner")
            ]
            if not outer:
                raise ValueError("no outer")
            groups = [[r] for r in outer]
            for hole in inner:
                candidates = [
                    g for g in groups if inside(coords[hole[0]], [coords[node] for node in g[0]])
                ]
                if len(candidates) != 1:
                    raise ValueError("ambiguous courtyard")
                candidates[0].append(hole)
            for g in groups:
                # Multipart features keep distinct keys independent of XML order.
                add(k if len(groups) == 1 else k + "-" + min(g[0]), kind, v, t, g, source=k)
            used.update((w, kind) for role, w in members if role == "outer")
        except (KeyError, ValueError) as err:
            missing[k] = [kind, t.get("name"), str(err)]
    for k, (v, ids, t) in sorted(ways.items()):
        typ = areas(t)
        if typ and (k, typ) not in used:
            if len(ids) > 3 and ids[0] == ids[-1]:
                add(k, typ, v, t, [ids])
            else:
                missing[k] = [typ, t.get("name"), "open"]
        if roads(t):
            add(k, roads(t), v, t, [ids], False)
    assert len({f["id"] for f in features}) == len(features)
    assert {"r1201708", "r1201709", "r3298111", "r1114249", "r238571", "r5518584"} <= {
        f["properties"]["osm"] for f in features
    }
    table = Counter(f["properties"]["kind"] for f in features)
    print(table, "unresolved", Counter(e[0] for e in missing.values()))
    if missing:
        raise ValueError(f"Incomplete relation coverage: {list(missing)[:8]}")
    print(
        "missing references",
        [
            (k, v["title"])
            for k, v in REF.items()
            if v["kind"] in {"landmark", "building", "bridge", "park", "water"}
            and v["osm"] not in {f["properties"]["osm"] for f in features}
        ],
    )
    for f in features:
        p = f["properties"]
        if p["kind"] == "building" and p["ref"] and REF[p["ref"]]["kind"] == "hold":
            p["review"] = "hold"
    notes = list(
        csv.DictReader((HERE / "completion_notes.tsv").read_text().splitlines(), delimiter="\t")
    )
    # Carry the historical constraint onto the matching road axis as well as the deck.
    bridge_refs = {
        p["name"]: p["ref"] or p["osm"]
        for p in (f["properties"] for f in features)
        if p["kind"] == "bridge" and p["name"]
    }
    roads_by_name = defaultdict(Counter)
    sector_totals = defaultdict(Counter)
    for f in features:
        p = f["properties"]
        note_key = p["ref"] or p["osm"]
        if "highway" in p and p.get("bridge"):
            note_key = bridge_refs.get(p["name"], note_key)
        p["notes"] = [r["id"] for r in notes if note_key in r["ref"].split()]
        if not p["central"]:
            continue
        totals = sector_totals[p["sector"]]
        totals[p["kind"]] += 1
        if p["kind"] == "building":
            totals[p["state"]] += 1
            if p["state"] == "gap":
                totals["edge_gaps"] += int(p["edge"])
                totals["addressed_gaps"] += int(bool(p.get("address")))
        if p["kind"] == "street" and p["name"]:
            road = roads_by_name[p["name"]]
            road["segments"] += 1
            for key in ("central_m", "central_void_m"):
                road[key] = round(road[key] + p[key], 1)
    for name, data in [
        (
            "Completion_A.geojson",
            dict(type="FeatureCollection", attribution=ATTR, features=features),
        ),
        (
            "Completion_index.json",
            dict(
                origin=ORIGIN,
                extent=[WEST, SOUTH, EAST, NORTH],
                attribution=ATTR,
                zones=ZONES,
                totals=sector_totals,
                roads=roads_by_name,
                notes=notes,
                extracts=sources,
                unresolved=missing,
                actors=index,
                vsm=metrics,
                counts=table,
            ),
        ),
    ]:
        if name.endswith(".geojson"):
            rows = ",\n".join(
                json.dumps(f, ensure_ascii=False, separators=(",", ":")) for f in data["features"]
            )
            text = (
                '{"type":"FeatureCollection","attribution":'
                + json.dumps(ATTR, ensure_ascii=False)
                + ',"features":[\n'
                + rows
                + "\n]}"
            )
        else:
            text = json.dumps(data, ensure_ascii=False, indent=2)
        (DOC / name).write_text(text + "\n")


if __name__ == "__main__":
    main()
