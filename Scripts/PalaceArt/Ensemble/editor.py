"""UE Editor Python. Called under integrate.py's lock. Only main-map operations."""

import json
import os
import runpy
import sys
import time
from pathlib import Path

import unreal as u

src = Path(__file__).resolve().parent
project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
out = Path(os.environ["ENSEMBLE_OUT"])
action = os.environ["ENSEMBLE_ACTION"]
lock = project / "Saved/Architecture/Integration.lock"
assert __debug__ and lock.read_text() == os.environ["AD17_OWNER"]
assert (
    json.loads(lock.read_text())["pid"] == os.getppid() and (project / ".git").is_dir()
)
sys.path[:0] = [str(src), str(src.parent), str(project / "Scripts/Petrograd/Nevsky")]
import cluster_meshes
import place
from materials import asset, lib

st = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
start = time.monotonic()


def record(*item):
    print("ENSEMBLE", round(time.monotonic() - start, 2), *item)


def clustered(context):
    """Separate immutable clustered variants. Preserve author LODs, UVs and hulls."""
    chosen = {}
    for k, m in context["data"]["models"].items():
        mesh = context["meshes"][k]
        weight = len(m["places"]) * m["triangles"]
        if not (m["collision"] or weight >= 110000 or m["triangles"] >= 20000):
            continue
        if st.get_nanite_settings(mesh).enabled:
            continue
        name = mesh.get_path_name().split(".")[0]
        dest = name.replace("/Meshes/", "/Meshes/Clusters1/")
        assert name != dest and dest.startswith("/Game/Environment/PalaceArt/")
        v = asset(dest) or lib.duplicate_asset(name, dest)
        assert v and v != mesh
        cluster_meshes.enable_clusters(st, v)
        assert st.get_convex_collision_count(v) == m["collision"], k
        assert (
            v.get_num_triangles(0) == mesh.get_num_triangles(0)
            and v.get_num_lods() == mesh.get_num_lods()
        ), k
        assert all(
            v.get_material(i) == mesh.get_material(i) for i in range(len(m["slots"]))
        )
        context["meshes"][k] = v
        chosen[k] = v.get_path_name()
    record("NANITE", list(chosen))
    return chosen


def as_text(value):
    # UE 5.9 str(Guid) embeds a process address. Scope this to the handoff.
    return value.export_text() if isinstance(value, u.Guid) else str(value)


def hits_component(hit, anchor):
    # UE 5.9 does not export UGameplayStatics::BreakHitResult to Python.
    # Compare the exact blocking component path, including the owning actor.
    component = anchor.static_mesh_component
    details = hit.export_text()
    expected = "Component=\"/Script/Engine.StaticMeshComponent'" + component.get_path_name() + "'\""
    return "bBlockingHit=True" in details and expected in details


def install_museum(path, context):
    # Keep the checked handoff and its manifest byte-for-byte intact.
    script = path.read_text()
    api = "u.GameplayStatics.break_hit_result(result)[9] == anchor"
    assert script.count(api) == 1
    namespace = {k: context[k] for k in ("data", "history", "meshes", "old")}
    namespace.update(__file__=str(path), __name__="__main__", mode="place",
                     str=as_text, hits_component=hits_component)
    exec(compile(script.replace(api, "hits_component(result, anchor)"), str(path), "exec"), namespace)


if action == "union":
    ic = src.parent / "IsaacCathedral"
    nh = src.parent / "NewHermitage"
    record("IMPORT_IC")
    I = runpy.run_path(str(ic / "install.py"))
    record("IMPORT_NH")
    N = runpy.run_path(str(nh / "install.py"))
    assert not place.save.get_dirty_map_packages()
    assert not place.save.get_dirty_content_packages()
    apply = runpy.run_path(str(ic / "assemble.py"))["apply"]
    record("PREFLIGHT")
    apply(I["data"], I["meshes"], "check")
    record("NH_MAP")
    install_museum(nh / "assemble.py", N)
    record("IC_MAP")
    apply(I["data"], I["meshes"], "place")
    assert not place.save.get_dirty_content_packages()
    assert not place.save.get_dirty_map_packages()
    record("SAVED")
elif action == "unionreview":
    runpy.run_path(str(src / "city_review.py"), init_globals=dict(out=out, project=project))
elif action in ("motion","refresh"):
    runpy.run_path(str(src.parent / "Refresh" / (action + ".py")), init_globals=dict(project=project,out=out))
elif action == "place":
    ad = src.parent / "Admiralty"
    gs = src.parent / "GeneralStaff"
    record("IMPORT_AD")
    A = runpy.run_path(str(ad / "install.py"))
    record("IMPORT_GS")
    G = runpy.run_path(str(gs / "install.py"))
    # Phase boundary: no changes to any actor until both imports have passed.
    variants = {"GeneralStaff": clustered(G), "Admiralty": clustered(A)}
    (out / "variants.json").write_text(json.dumps(variants, indent=2))
    assert (
        not place.save.get_dirty_content_packages()
        and not place.save.get_dirty_map_packages()
    )
    from assemble import apply

    assert Path(sys.modules["assemble"].__file__).resolve() == gs / "assemble.py"
    record("PREFLIGHT")
    apply(G["data"], G["meshes"], "check")
    record("AD_MAP")

    runpy.run_path(
        str(ad / "assemble.py"),
        init_globals={
            **{k: A[k] for k in ("data", "history", "meshes", "old")},
            "mode": "place",
            "str": as_text,
        },
    )
    record("GS_MAP")
    apply(G["data"], G["meshes"], "place")
    assert (
        not place.save.get_dirty_content_packages()
        and not place.save.get_dirty_map_packages()
    )
    record("SAVED")
else:
    runpy.run_path(str(src / "review.py"), init_globals=dict(out=out, project=project))
print("ENSEMBLE_OK", action)
