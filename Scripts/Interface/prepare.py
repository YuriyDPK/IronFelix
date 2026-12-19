"""Generate presentation assets with UE tools. CityPlan is owned by atlas.py."""
import unreal as u
from pathlib import Path
import shutil, hashlib

root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
src=root/'Saved/Interface'
lib=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
folder='/Game/Interface'
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
main='/Game/Maps/Petrograd/Main/Petrograd_Blockout'
tests='/Game/Maps/Petrograd/Tests/'

def texture(name):
    file=src/(name+'.png')
    dest=folder+'/'+name
    digest=hashlib.sha256(file.read_bytes()).hexdigest()
    exists=lib.does_asset_exist(dest)
    if exists:
        current=lib.get_metadata_tag(lib.load_asset(dest),'IronAtlasSource')
        if current==digest:return
        if not current:raise RuntimeError('Unmanaged texture '+dest)
    task=u.AssetImportTask()
    task.filename=str(file)
    task.destination_path=folder
    task.automated=True
    task.replace_existing=exists
    task.save=False
    tools.import_asset_tasks([task])
    tex=lib.load_asset(dest)
    assert tex, task.imported_object_paths
    for axis in ['address_x','address_y']:
        tex.set_editor_property(axis,u.TextureAddress.TA_CLAMP)
    tex.set_editor_property('lod_group',u.TextureGroup.TEXTUREGROUP_UI)
    lib.set_metadata_tag(tex,'IronAtlasSource',digest)
    assert lib.save_loaded_asset(tex,False)
    print('IF_TEXTURE',dest,tex.blueprint_get_size_x())

def import_plan():
    texture('T_CityPlan')
    data=root/'Content/Cartography'
    data.mkdir(exist_ok=True)
    shutil.copyfile(src/'Atlas.json',data/'Atlas.json')

def prepare():
    for dest in [tests+'Petrograd_BeforeStreaming',tests+'Streaming_Sandbox']:
        if not lib.does_asset_exist(dest):
            assert levels.load_level(main)
            assert u.EditorLoadingAndSavingUtils.save_map(editor.get_editor_world(),dest)
            assert levels.load_level(dest)
            print('IF_BACKUP',dest,len(u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()))
    menu='/Game/Maps/IronFelix_Menu'
    if not lib.does_asset_exist(menu):
        assert levels.new_level(menu,False)
        editor.get_editor_world().get_world_settings().set_editor_property('default_game_mode',u.GameModeBase)
        assert levels.save_current_level()
        print('IF_MENU')
    if not lib.does_asset_exist(folder+'/WBP_IronScreen'):
        factory=u.WidgetBlueprintFactory()
        factory.set_editor_property('parent_class',u.IronScreen)
        bp=tools.create_asset('WBP_IronScreen',folder,u.WidgetBlueprint,factory)
        assert bp
        u.BlueprintEditorLibrary.compile_blueprint(bp)
        assert lib.save_loaded_asset(bp,False)
        print('IF_WIDGET')
    import_plan()
    if not lib.does_asset_exist(folder+'/T_Front'):
        shutil.copyfile(root/'Saved/Mikhail/Renders/PIE_Spas.png',src/'T_Front.png')
        texture('T_Front')
    print('IF_PREPARED')
if __name__=='__main__':prepare()
