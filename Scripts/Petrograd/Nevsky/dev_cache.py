"""Local, validated FBX cache. Never trust a manifest on its own."""

import hashlib
import json
from time import perf_counter
from pathlib import Path


def digest(path):
    with path.open("rb") as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


class Cache:
    def __init__(self, folder, version):
        self.start = perf_counter()
        self.path = folder / "cache.json"
        self.folder = folder
        self.hits = 0
        self.timings = {}
        self.files = {}
        try:
            self.files = json.loads(self.path.read_text())
        except (FileNotFoundError, ValueError):
            pass
        self.revision = (
            version,
            [
                digest(Path(__file__).with_name(k + ".py"))
                for k in (
                    "build",
                    "modules",
                    "isaac",
                    "north",
                    "north_surfaces",
                    "isaac_landmarks",
                    "palace_forms",
                    "continuous",
                    "continuous_landmarks",
                    "instances",
                    "infill",
                    "check_mesh",
                )
            ],
        )

    def asset(self, key, inputs, generate):
        start = perf_counter()
        signature = hashlib.sha256(repr((self.revision, inputs)).encode()).hexdigest()
        fbx = self.folder / ("SM_Nev_" + key + ".fbx")
        old = self.files.get(key, {})
        hit = old.get("input") == signature and fbx.is_file() and old.get("sha256") == digest(fbx)
        if hit:
            info = old["info"]
            self.hits += 1
        else:
            info = generate()
            if info.get("tangents") and not info.get("shared"):
                from fbx_frames import fix_export
                fix_export(fbx)
            self.files[key] = dict(input=signature, info=info, sha256=digest(fbx))
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.files, sort_keys=True))
            tmp.replace(self.path)
        self.timings[key] = dict(hit=hit, seconds=round(perf_counter() - start, 4))
        return info

    def wrap(self, export):
        def cached(key, batch, origin):
            return self.asset(
                key,
                (origin, batch.verts, batch.faces, batch.slots, batch.hulls),
                lambda: export(key, batch, origin),
            )

        return cached

    def finish(self):
        summary = dict(
            seconds=round(perf_counter() - self.start, 3), hits=self.hits, total=len(self.timings)
        )
        print("CITY_CACHE", summary, flush=True)
        (self.folder / "timings.json").write_text(json.dumps(dict(**summary, items=self.timings), indent=2))
