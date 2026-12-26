"""Optional Blender look development using the shared, licensed PalaceArt tiles."""

from pathlib import Path
import json
import runpy
import hashlib
import bpy

used = {}
palette = {}
means = {}


def configure(root):
    global palette, means, cache
    cache = root / "Saved/Art"
    source = root / "Scripts/PalaceArt/palette.py"
    if source.is_file() and (cache / "means.json").is_file():
        palette = runpy.run_path(str(source))["palette"]
        means = json.loads((cache / "means.json").read_text())
        for f in (source, cache / "means.json"):
            used[f.name] = hashlib.sha256(f.read_bytes()).hexdigest()


def apply(mat, bs, finish):
    if not palette:
        return
    template, rgb, rough, metal, strength = finish
    tile, _, metres, *_ = palette[template]
    n = mat.node_tree.nodes
    link = mat.node_tree.links.new
    # Smooth the transitions between projections on the carved granite. Local
    # metre coordinates keep the grain fixed as a piece is moved or rotated.
    polished = template == "Column"
    if polished:
        import granite

        local = Path(__file__).resolve().parents[3] / "Saved/NewHermitage/Tiles"
        if "T_NH17_Polished_C.png" not in used:
            granite.write(local)
        tile = "Polished"
        means[tile] = [128] * 3
    uv = n.new("ShaderNodeTexCoord" if polished else "ShaderNodeUVMap")
    uv.location = (-1190, -600)
    scale = n.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    scale.location = (-980, -600)
    link(uv.outputs["Object"] if polished else uv.outputs[0], scale.inputs[0])
    scale.inputs["Scale"].default_value = 1 / metres

    def texture(suffix, y):
        path = (
            local / f"T_NH17_Polished_{suffix}.png"
            if polished
            else cache / "Tiles" / f"T_PA_{tile}_{suffix}.png"
        )
        if path.name not in used:
            used[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        img = bpy.data.images.load(str(path), check_existing=True)
        if suffix != "C":
            img.colorspace_settings.name = "Non-Color"
        if not img.packed_file:
            img.pack()
        t = n.new("ShaderNodeTexImage")
        t.location = (-765, y)
        t.image = img
        if polished:
            t.projection = "BOX"
            t.projection_blend = 0.46
        link(scale.outputs[0], t.inputs["Vector"])
        return t.outputs[0]

    def mathnode(op, x, y, v):
        t = n.new("ShaderNodeMath")
        t.location = (x, y)
        t.operation = op
        t.inputs[1].default_value = v
        return t

    tint = n.new("ShaderNodeVectorMath")
    tint.operation = "MULTIPLY"
    tint.inputs[1].default_value = [
        (int(rgb[i * 2 : i * 2 + 2], 16) / v) ** 2.2 for i, v in enumerate(means[tile])
    ]
    tint.location = (-380, 390)
    tile_color = texture("C", 390)
    link(tile_color, tint.inputs[0])
    if template in ("Limestone", "Pavilion", "OldLime", "Museum"):
        fade = n.new("ShaderNodeMixRGB")
        fade.location = (-178, 370)
        fade.inputs[0].default_value = 0.28 if template == "Museum" else 0.41
        link(bs.inputs["Base Color"].links[0].from_socket, fade.inputs[1])
        link(tint.outputs[0], fade.inputs[2])
        link(fade.outputs[0], bs.inputs["Base Color"])
    else:
        link(tint.outputs[0], bs.inputs["Base Color"])
    # Stored normals use the Unreal DirectX convention.
    flip = n.new("ShaderNodeVectorMath")
    flip.operation = "MULTIPLY_ADD"
    flip.location = (-470, -619)
    flip.inputs[1].default_value = (1, -1, 1)
    flip.inputs[2].default_value = (0, 1, 0)
    link(texture("N", -611), flip.inputs[0])
    normal = n.new("ShaderNodeNormalMap")
    normal.inputs["Strength"].default_value = strength
    normal.location = (-204, -610)
    link(flip.outputs[0], normal.inputs["Color"])
    if polished:
        # A fine isotropic stone has no preferred tangent. A scalar microrelief
        # removes the normal discontinuity where a tangent chart turns through 90°.
        bump = n.new("ShaderNodeBump")
        bump.location = (-125, -412)
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = 0.002
        link(tile_color, bump.inputs["Height"])
        link(bump.outputs["Normal"], bs.inputs["Normal"])
    else:
        link(normal.outputs[0], bs.inputs["Normal"])
    channels = n.new("ShaderNodeSeparateXYZ")
    channels.location = (-460, -997)
    link(texture("ORM", -995), channels.inputs[0])
    coeff = mathnode("MULTIPLY", -261, -980, 0.38)
    bias = mathnode("ADD", -71, -969, rough - 0.266)
    link(channels.outputs[1], coeff.inputs[0])
    link(coeff.outputs[0], bias.inputs[0])
    link(bias.outputs[0], bs.inputs["Roughness"])
    # AO is left for indirect lighting in Cycles. Shared tile metallic masks are zero.
    mat["T_PA"] = tile
