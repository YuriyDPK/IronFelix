"""Prepare a stage B worklist from the accepted read-only survey."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
DOC = ROOT / "Docs/Historical"


def build():
    collection = json.loads((DOC / "Completion_A.geojson").read_text())
    selected = []
    for item in collection["features"]:
        p = item["properties"]
        if p["sector"] != "K" or not p["central"]:
            continue
        if p["kind"] not in {"building", "yard", "bridge", "street", "passage"}:
            continue
        selected.append({"id": item["id"], "geometry": item["geometry"], **p})
    selected.sort(key=lambda item: (item["kind"], item["id"]))
    result = {
        "epoch": "Конец декабря 1917 года, старый стиль",
        "map": "/Game/Maps/Petrograd/Main/Petrograd_Blockout",
        "status": "research_and_draft",
        "notice": "Modern OSM features are candidates. Historical status and dimensions require evidence.",
        "attribution": collection["attribution"],
        "sources": [
            "https://igardens.ru/mikhailovsky_castle/",
            "https://www.culture.ru/institutes/12063/ansambl-mikhailovskogo-zamka",
            "https://mostotrest-spb.ru/bridges/2-j-inzhenernyj",
            "https://mostotrest-spb.ru/bridges/1-j-sadovyj",
            "https://mostotrest-spb.ru/bridges/pantelejmonovskij",
            "https://commons.wikimedia.org/wiki/File:Plan_Petrograd_Mayak_1917.jpg",
        ],
        "objects": selected,
    }
    (DOC / "Castle_B_register.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print("CASTLE_REGISTER", len(selected), "features")


if __name__ == "__main__":
    build()
