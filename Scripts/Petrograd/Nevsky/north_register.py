"""Reproducible, source-labelled geographic register, independent of Unreal and Blender."""

from pathlib import Path
import json
from geography import load
from north_plan import HOUSES, PASSAGES, survey, source, BRIDGES, outline

DOC = Path(__file__).resolve().parents[3] / "Docs" / "Historical"
CREDITS = "© OpenStreetMap contributors · ODbL 1.0 · https://www.openstreetmap.org/copyright"
REFERENCES = {
    "Castle": "https://app.rusmuseum.ru/mikhailovsky-castle/history/",
    "South": "https://igardens.ru/mikhailovsky_castle/",
    "Portico": "https://www.viktur.ru/excursion/saint-petersburg/mihailov-castle-1706-309.html",
    "Pavilions": "https://www.culture.ru/institutes/12063/ansambl-mikhailovskogo-zamka",
    "Burials": "https://www.prlib.ru/item/680147",
    "Grille": "https://igardens.ru/meeting_at_charleman/",
    "Barracks": "https://www.spbin.ru/encyclopedia/architecture/paulsquarters.htm",
    "Adamini": "https://sankt_peterburg.academic.ru/21/Адамини_дом",
    "Marble": "https://rusmuseum.ru/museums/marble-palace/",
    "Service": "https://www.ilovepetersburg.ru/content/sluzhebnyi-korpus-mramornogo-dvortsa",
    "Betskoy": "https://peterburg.center/story/dom-beckogo-dvorec-princa-oldenburgskogo-institut-kultury-v-sankt-peterburge.html",
    "Market": "https://walkspb.ru/istoriya-peterburga/zd/moyka3",
    "CourtStables": "https://visit-petersburg.ru/leisure/places/tp-196904-konyushennaya-ploshchad/",
    "Pestel5": "https://prawdom.ru/dom.php?hm=Pestelja+spb_5",
    "Pestel7": "https://prawdom.ru/dom.php?hm=Pestelja+spb_7",
    "Church": "https://toponimika.spb.ru/cat/gangutskaya-ul.html",
    "Stieglitz": "https://www.march.technology/stieglitz",
    "Salt": "https://petersburg24.ru/place/solyanoj-gorodok",
    "Law": "https://walkspb.ru/istoriya-peterburga/zd/fontanka6",
    "NewMichael": "https://xn--c1acndtdamdoc1ib.xn--p1ai/kuda-shodit/mesta/novo-mikhaylovskiy-dvorets/",
    "Millionnaya": "https://ru.wikipedia.org/wiki/Миллионная_улица_(Санкт-Петербург)",
    "Quay": "https://walkspb.ru/istoriya-peterburga/zd/dvortsovaya12-16",
    "Petrov": "https://visit-petersburg.ru/leisure/tp-14dopolnitelnye-obekty/tp-199001-dom-kuptsov-petrovykh-millionnaya-12/",
}
SPECIAL = {
    "D01": ["Castle", "South", "Portico"],
    "D02": ["Burials"],
    "D03": ["Grille"],
    "D11": ["Pavilions"],
    "D12": ["Pavilions"],
    "D13": ["Barracks"],
    "D14": ["Adamini"],
    "D21": ["Burials"],
    "DSaltSchool": ["Salt"],
    "DMil12": ["Petrov"],
    "DMil11Quay": ["Quay"],
    "DMil13": ["Quay"],
}
B_CONTEXT = {
    "DEngineer6": ("r1502550", "Инженерная, 6", [4.6, 4.3, 4.0]),
    "DKlenovaya2": ("w28691689", "Кленовая, 2", [4.5, 4.1]),
    "DStables": ("w105218767", "Михайловские конюшни", [4.5, 4.1]),
    "DFokin": ("r1025845", "Дом Фокина", [4.4, 4.2, 3.9, 3.8, 3.7]),
    "DCircus": ("w28691685", "Цирк Чинизелли", None),
}


def catalog():
    old = load("../../../Docs/Historical/Expansion_register.json")
    original = {x["id"]: x for x in load("expansion/survey.geojson")["features"]}
    features = []
    refs = dict(REFERENCES)
    for code, r in old["references"].items():
        refs[code] = r["url"]
    configs = {
        key: (ref, title, levels, spacing, style, rise)
        for key, ref, title, levels, spacing, style, rise in HOUSES
    }
    for k, (ref, title, levels) in B_CONTEXT.items():
        configs[k] = (ref, title, levels, 3 if levels else None, "castle.py", 2.2 if levels else None)
    for k in ("D01", "D11", "D12"):
        configs[k] = (
            k,
            old["sites"][k]["title"],
            [5.85, 5.6, 4.6, 3.1] if k == "D01" else [4.6, 4.8, 4.0],
            3 if k == "D01" else 3.2,
            "castle.py",
            3 if k == "D01" else 2.1,
        )
    for k in sorted(set(configs) | set(survey())):
        ref, title, levels, spacing, style, rise = configs.get(k, (k, None, None, None, None, None))
        links = list(SPECIAL.get(k, []))
        if ref.startswith("D"):
            item = old["sites"][ref]
            title = title or item["title"]
            osm, addr = item["osm"], item["modern_address"]
            geo = original[ref]["geometry"]
            links += item["sources"].split()
            xy = item["reference_ue_xy_cm"]
        else:
            row = source()[ref]
            osm, addr, geo, xy = (
                ref,
                row["properties"]["address"],
                row["geometry"],
                row["properties"]["ue_cm"],
            )
            if k.startswith("DMil") or k in ("DSaltykov", "DBetskoy"):
                links.append("Millionnaya")
            if k[1:] in refs:
                links.append(k[1:])
            links.append("S")
        status = "blockout"
        if k == "D22":
            status = "excluded"
        if k == "D21":
            status = "reference_only"
        if k in ("D09", "D10", "D23"):
            status = "silhouette"
        if k in BRIDGES:
            title = BRIDGES[k][2]
        cfg = dict(
            id=k,
            osm=osm,
            title=title,
            modern_address=addr or None,
            ue_xy_cm=xy,
            status=status,
            sources=sorted(set(links)),
            confidence="plan only, elevation provisional",
            storeys_model=len(levels) if levels else None,
            floor_heights_m=levels,
            spacing_m=spacing,
            roof_rise_m=rise,
            style=style,
            exception={
                "DMil21": "4th level on rear wings only",
                "DMil14": "Two levels and mansard",
                "D21": "Only indicative earthworks",
                "D22": "No pond in game",
            }.get(k),
            passages=["w" + str(i) for i in PASSAGES.get(k, ())],
        )
        assert all(t in refs for t in links), (k, links)
        features.append(dict(type="Feature", id=k, properties=cfg, geometry=geo))
    return dict(
        type="FeatureCollection",
        epoch=old["epoch"],
        attribution=CREDITS,
        note="Source footprints in WGS84. Reference shapes are not measurements of the 1917 elevations. D21 is a locator only. D22 is omitted.",
        sources=refs,
        features=features,
    )


if __name__ == "__main__":
    result = catalog()
    (DOC / "North_register.geojson").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n")
    print(
        "NORTH_REGISTER", len(result["features"]), len(HOUSES), sum(len(outline(x[1])) - 1 for x in HOUSES)
    )
