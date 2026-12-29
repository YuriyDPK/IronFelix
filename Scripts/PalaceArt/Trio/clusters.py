"""Build reversible Nanite variants for high-cost city modules in the UE editor."""

import hashlib
from pathlib import Path
import runpy
import unreal as u

# Include large surfaces that generate many VSM page jobs as well as recurrent draws.
groups = {
    # ShadowCut01: retain the same shells and cast shadows through the virtualized path.
    "STG17": (
        "ShellNevsky ShellMoika ShellWings ShellCarriageway ShellCourtyard ShellRoof "
        "WinterCrown0 WinterCrown1 GardenMask GateL GateR Lobby Sphinx StreetDoor "
        "Court Rustic Salon RiverSalon Composite Mezzanine InnerSalon Attic "
        "Filigree Pediment Canopy Chimney French Axial"
    ).split(),
    # The Duma seats are already virtualized. Move the surrounding shadow casters.
    "TP17": (
        "I_Vestibule I_Corridors I_Catherine I_Duma I_Rotunda I_Ionic I_Balcony "
        "I_SideRooms I_Presidium I_Staircases Gallery Pavilion Corps MainRoof "
        "EastRange WestRange Clerestory GalleryApsis GardenRoofs CopperDome "
        "Ministerial ServiceWindow LindenOak0 LindenOak1 LindenOak2 LindenOak3 LindenOak4 "
        "Lantern Doric CourtDoric Propylaea SidePorch GuardPylon Gate"
    ).split(),
    "MP17": (
        "MikhailBay Ethnography Freilina Service Doric Corinthian Loggia Arcade "
        "LindenOak0 LindenOak1 LindenOak2 LindenOak3 LindenOak4 SpearGrille "
        "EthnographicRoof FreilinaRoof GardenBridge GardenSnow Parterre Alleys Drift "
        "MuseumPortico BelEtage RossiTeaHouse Vaults Tympanum"
    ).split(),
    "KC17": (
        "Corinthian DrumOrder ShellArcade ShellSanctuary ShellDome ShellCross "
        "ShellKutuzov ShellBarclay FenceGrille FencePier Railing Coffer Baluster "
        "FriezeNorth FriezeSouth FriezeWest Chain Procession GardenBed"
    ).split(),
    "SB17": (
        "Pier Winkler Porch Apsidiole Bells Sanctuary Nave SideDrum Lantern UpperLight "
        "LowerLight Memorial Iveron"
    ).split(),
}
selected = {
    "SM_" + prefix + "_" + name for prefix, names in groups.items() for name in names
}
api = u.EditorAssetLibrary
st = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
repo = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
enable = runpy.run_path(str(repo / "Scripts/Petrograd/Nevsky/cluster_meshes.py"))[
    "request_clusters"
]


def slots(m):
    return [
        s.get_editor_property("material_interface")
        for s in m.get_editor_property("static_materials")
    ]


def prepare(rows, can_create):
    variants = {}
    pending = []
    for path in sorted({r["mesh"] for r in rows.values()}):
        name = path.split("/")[-1]
        if name not in selected:
            continue
        src = api.load_asset(path)
        mats = slots(src)
        if not all(
            m
            and m.get_base_material().get_editor_property("blend_mode")
            == u.BlendMode.BLEND_OPAQUE
            for m in mats
        ):
            print("TRIO_NONOPAQUE", name)
            continue
        digest = hashlib.sha256(
            (repo / "Content" / (path[len("/Game/") :] + ".uasset")).read_bytes()
        ).hexdigest()
        owner = "Union" if name.startswith(("SM_TP17_", "SM_STG17_")) else "Trio"
        dest = (
            f"/Game/Environment/PalaceArt/{owner}/Clusters1/"
            + digest[:14]
            + "/"
            + name
            + "_N"
        )
        if api.does_asset_exist(dest):
            obj = api.load_asset(dest)
            assert api.get_metadata_tag(obj, "TrioSource") == digest, dest
        else:
            assert can_create, dest
            obj = api.duplicate_asset(path, dest)
            assert obj and obj != src, dest
            api.set_metadata_tag(obj, "TrioSource", digest)
            enable(st, obj)
            pending.append(obj)
        cfg = st.get_nanite_settings(obj)
        assert (
            cfg.enabled
            and cfg.keep_percent_triangles == cfg.fallback_percent_triangles == 1
        )
        assert cfg.trim_relative_error == cfg.fallback_relative_error == 0
        assert st.get_convex_collision_count(src) == st.get_convex_collision_count(obj)
        assert slots(obj) == mats and src.get_num_lods() == obj.get_num_lods()
        assert obj.get_num_triangles(0) == src.get_num_triangles(0), name
        variants[path] = dest
    if pending:
        assert u.get_editor_subsystem(u.EditorAssetSubsystem).save_loaded_assets(
            pending, False
        )
    print("TRIO_CLUSTERS", len(variants), len(pending))
    return variants


def bind(rows, variants, actors, installed, mode, component, marker):
    for name, row in rows.items():
        path = row["mesh"]
        if path not in variants:
            continue
        dst = variants[path]
        if installed:
            actor = actors[name]
            c = component(actor)
            current = c.static_mesh.get_path_name().split(".")[0]
            if current != dst:
                assert current == path and mode in ("rehearse", "apply"), name
                assert marker in map(str, actor.tags)
                actor.modify()
                c.modify()
                assert c.set_static_mesh(api.load_asset(dst)), name
        row["mesh"] = dst
