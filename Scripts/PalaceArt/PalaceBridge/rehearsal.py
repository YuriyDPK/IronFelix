"""Build the legacy overlap groups only in memory on a disposable study session."""

from integrate import validate_legacy, hide_legacy
from place import *


def rehearse(data):
    assert es.get_editor_world().get_path_name().startswith(MAP + ".")
    old = read(DOC / "legacy.json")
    group = lib.load_blueprint_class("/Game/Environment/Nevsky/BP_NevskyInstances")
    fixtures = {}
    for name, row in old.items():
        many = "instances" in row
        a = spawn(
            group if many else u.StaticMeshActor, name, row["instances"][0][:3] if many else row["pos"]
        )
        c = a.get_component_by_class(u.InstancedStaticMeshComponent) if many else a.static_mesh_component
        c.set_static_mesh(load(row["mesh"]))
        c.set_collision_profile_name("NoCollision" if "Splice" in name else "BlockAll")
        if many:
            values = []
            for x, y, h, yaw, sx, sy, sz in row["instances"]:
                t = u.Transform()
                t.translation = u.Vector(x, y, h)
                t.rotation = u.Rotator(yaw=yaw).quaternion()
                t.scale3d = u.Vector(sx, sy, sz)
                values.append(t)
            c.add_instances(values, False, True, True)
        a.tags = [u.Name(row["tag"])]
        fixtures[name] = a
    owners = validate_legacy(old, fixtures, False)
    # Changing the protected identity must reject the entire selection.
    current = list(owners[0][0].tags)
    try:
        owners[0][0].tags = []
        try:
            validate_legacy(old, fixtures, False)
        except AssertionError:
            pass
        else:
            raise RuntimeError("A changed owner was accepted")
    finally:
        owners[0][0].tags = current
    hide_legacy(owners)
    assert len(validate_legacy(old, fixtures, True)) == 4
    verify(data)
    print("PB17_REHEARSAL_OK", len(owners))
