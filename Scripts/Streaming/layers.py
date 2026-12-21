"""One-time migration through UE. Run with updated Editor, never on a partial actor list."""

from pathlib import Path
import os, collections
import unreal as u

lv = u.get_editor_subsystem(u.LevelEditorSubsystem)
ed = u.get_editor_subsystem(u.UnrealEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
wp = u.WorldPartitionBlueprintLibrary
lib = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
save = u.EditorLoadingAndSavingUtils
main = "/Game/Maps/Petrograd/Main/Petrograd_Blockout"
out = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir())) / "Streaming"
folder = "/Game/Environment/Streaming"
skyline = {"PAdmiralty", "PWinter", "EKazan", "EColonnade", "I01", "C01", "C02"}
roads = {"Shore", "IRoad", "IMoika", "ECanal", "EEast", "EWest", "CEast", "CWest", "CWater", "PQuay"}
bridges = {"FExtBBridge", "FExtCBridge", "Bridge", "I04", "I12", "C12", "C13", "C14"}
parks = {"FExtTGarden", "PGarden", "I06", "C03", "C04", "CCourt"}
monuments = {
    "07-09",
    "18",
    "PArch",
    "PAlexander",
    "FExtTPalace", "FExtTCathedral", "FExtTInstitute", "FExtTConvent",
    "FExtTTower", "FExtTGuards", "FExtTKikin", "FExtTArakcheev", "FExtTSorrow", "FExtTSign",
    "FExtLArsenal", "FExtLCourt", "FExtLTransfiguration", "FExtLHospital",
    "FExtLSimeon", "FExtLSergius", "FExtLAnnenkirche", "FExtLYusupova",
    "FExtLMuruzi", "FExtLOfficers", "FExtLAppanages", "FExtLPel",
    "FExtLMarble", "FExtLNaryshkin",
    "FExtZStation",
    "FExtZChurch",
    "FExtZHotel",
    "FExtZMonument",
    "FExtZYusupova",
    "PStaffWest",
    "PStaffEast",
    "PNew",
    "PSmall",
    "POld",
    "E28",
    "E35",
    "ECatholic",
    "EPeter",
    "EArmenian",
    "C05",
    "C06",
    "C08",
    "I02",
    "I03",
    "I05",
    "I08",
}


petrograd_monuments = {
    "FExtPArsenal",
    "FExtPBoat",
    "FExtPBrandt",
    "FExtPCabin",
    "FExtPCathedral",
    "FExtPChapel",
    "FExtPCommandant",
    "FExtPCrypt",
    "FExtPEast",
    "FExtPEngineers",
    "FExtPFort",
    "FExtPKshesinskaya",
    "FExtPMint",
    "FExtPMosque",
    "FExtPPeople",
    "FExtPTrinity",
    "FExtPWest",
}


def category(key):
    if key.startswith("FExtX") and key[5:] in {
        "Sampson","Bell","Academy","Ericsson","Finland","Lessner","Tea",
        "FactoryChurch","Works","ParkPalace","Customs","Epiphany","Wharf","Towers","Narva"
    }:
        return "monuments"
    if key.startswith("FExtS") and key[5:] in {
        "Saviour","Yusupov","Fontanka","Mariinsky","Nicholas","Belfry","Guard",
        "Rows","Pokrov","Synagogue","Conservatory"
    }:
        return "monuments"
    if key.startswith(("FExtPBridge", "FExtVBridge")):
        return "bridges"
    if key.startswith("FExtW") and key[5:] in {"Palace","Basin","Greek","Sands","Guards","Lourdes"}:
        return "monuments"
    if key.startswith("FExtV") and key[5:] in {
        "Spit", "Exchange", "Kunstkamera", "Collegia", "Menshikov", "Academy", "Art",
        "WarehouseSouth", "WarehouseNorth", "Customs", "Market", "Cathedral", "Three"
    }:
        return "monuments"
    if key in petrograd_monuments:
        return "monuments"
    if key in {"FExtBTheatre","FExtBLibrary","FExtBAnichkov","FExtBEliseev","FExtBBeloselsky","FExtCSheremetev","FExtCShuvalov"}:
        return "monuments"
    if key in {"FExtASenate","FExtASynod","FExtAArch","FExtAPages","FExtABank","FChoir","FGuards","FPost09","FMil27","FKon08D"}:
        return "monuments"
    if key.startswith(("DGround", "DWater", "DApproach", "FStreet", "FVolynGround", "FPad")):
        return "waterfront"
    if key in {"D15", "D16", "D17", "D18", "D19", "D20"}:
        return "bridges"
    if key in {"D01", "D06", "D10", "DCircus", "DMarble", "DChurch", "D13"}:
        return "monuments"
    if key in skyline:
        return "skyline"
    if key in roads:
        return "waterfront"
    if key in bridges:
        return "bridges"
    if key in parks or key.startswith(("DField", "DGarden")) and not key.endswith("Trees"):
        return "parks"
    if key.endswith("Trees"):
        return "vegetation"
    if key == "EGallery":
        return "modules"
    if key in monuments:
        return "monuments"
    if key in ("PGuard", "C11"):
        return "details"
    return "blocks"


policy = {
    "blocks": "Blocks",
    "monuments": "Monuments",
    "modules": "Instances",
    "vegetation": "Instances",
    "details": "Blocks",
    "parks": "Blocks",
    "bridges": "Monuments",
    "waterfront": None,
    "skyline": None,
}


def layer(label):
    name = "HLOD_" + label
    if lib.does_asset_exist(folder + "/" + name):
        asset = lib.load_asset(folder + "/" + name)
        assert lib.get_metadata_tag(asset, "IronCity") == "1", name
        return asset
    asset = tools.create_asset(name, folder, u.HLODLayer, u.HLODLayerFactory())
    assert asset
    if label == "Instances":
        asset.set_editor_property("layer_type", u.HLODLayerType.INSTANCING)
    else:
        asset.set_editor_property("layer_type", u.HLODLayerType.MESH_MERGE)
        settings = asset.get_editor_property("hlod_builder_settings")
        print("IF_SETTINGS", settings)
        merge = settings.get_editor_property("mesh_merge_settings")
        for k, v in [
            ("merge_materials", False),
            ("merge_physics_data", False),
            ("generate_light_map_uv", False),
            ("lod_selection_type", u.MeshLODSelectionType.LOWEST_DETAIL_LOD),
        ]:
            merge.set_editor_property(k, v)
        settings.set_editor_property("mesh_merge_settings", merge)
    lib.set_metadata_tag(asset, "IronCity", "1")
    assert lib.save_loaded_asset(asset, False)
    print("IF_LAYER", label, asset.get_editor_property("layer_type"))
    return asset


def load_all():
    assert lv.load_level(main)
    wp.load_actors([a.guid for a in wp.get_actor_descs()])
    db = {}
    for a in actors.get_all_level_actors():
        for tag in a.tags:
            if str(tag).startswith("NEV_ID_"):
                key = str(tag)[7:]
                assert key not in db
                db[key] = a
    assert len(db) == 231, len(db)
    return db


def setup():
    assert not save.get_dirty_map_packages() and not save.get_dirty_content_packages()
    db = load_all()
    backup = "/Game/Maps/Petrograd/Tests/Petrograd_BeforeHLOD"
    if not lib.does_asset_exist(backup):
        assert save.save_map(ed.get_editor_world(), backup)
        db = load_all()
    assets = {name: layer(name) for name in ("Blocks", "Monuments", "Instances")}
    world = ed.get_editor_world()
    size = int(os.environ.get("CITY_SIZE", "128"))
    radius = int(os.environ.get("CITY_RADIUS", "200"))
    assert size in (64, 128, 256) and radius in (200, 300, 440)
    run = u.SystemLibrary.execute_console_command
    run(world, f"IronFelix.CityGrid Apply {size} {radius}")
    run(world, "IronFelix.CityGrid Layers")
    assert sum(not a.get_editor_property("is_spatially_loaded") for a in db.values()) == len(skyline)
    for key, a in db.items():
        name = policy[category(key)]
        assert a.get_editor_property("is_spatially_loaded") == (key not in skyline), key
        if name and a.get_editor_property("hlod_layer") != assets[name]:
            a.set_editor_property("hlod_layer", assets[name])
        if a.get_editor_property("enable_auto_lod_generation") != bool(name):
            a.set_editor_property("enable_auto_lod_generation", bool(name))
    assert save.save_dirty_packages(True, True)
    assert lv.save_current_level()
    assert lv.load_level("/Game/Maps/IronFelix_Menu")
    db = load_all()
    for key, a in db.items():
        name = policy[category(key)]
        assert a.get_editor_property("enable_auto_lod_generation") == bool(name), key
        if name:
            assert a.get_editor_property("hlod_layer") == assets[name], key
    print("IF_POLICY", collections.Counter(category(k) for k in db))
    run(ed.get_editor_world(), "IronFelix.CityGrid Inspect")
    print("IF_READY", len(db))


if __name__ == "__main__":
    setup()
