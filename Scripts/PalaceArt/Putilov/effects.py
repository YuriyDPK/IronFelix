"""Local animated surface and sheet materials. A single time input, no actor Tick."""

from pf_common import *
import unreal as u

plume = """
float y=saturate(1.0-Tex.y);
float t=Seconds*RATE + dot(Seed.xy,float2(.0013,.0008));
float p=6*y-t, q=Tex.x*6;
float x=2*Tex.x-1+(.09*sin(2*p)+.064*cos(p*4+q))*y;
float haze=.59+.13*sin(p*3.+q)+.095*cos(6*p-3*q)+.07*sin(8*q+5*p+cos(q*4-p));
float radius=.246+.99*sqrt(y)*haze;
float mask=saturate(1.-abs(x)/radius);
return min(.68,mask*haze*(1.-smoothstep(.19,.984,y))*smoothstep(0,.044,y)*DENSITY);
"""
spark = """
float2 pt=float2(Tex.x-.5,1.-Tex.y);
float energy=0.;
[unroll] for(int i=1;i<=13;i++){
 float a=frac(Seconds*(1.+.037*i)+i*.381+Seed.x*.0021);
 float2 p=float2(.34*sin(i*25.17+2.6)*a, a*(2.14+.79*cos(96.*i)-2.51*a));
 float2 delta=(pt-p)*float2(245,66);
 energy+=saturate(1.-dot(delta,delta))*(1.-a);
}
return saturate(energy);
"""
spec = {
    "Fume": ("float3(.034,.033,.031)", plume.replace("RATE", ".73").replace("DENSITY", "1.83")),
    "Mist": ("float3(.74,.798,.83)", plume.replace("RATE", "2.11").replace("DENSITY", ".839")),
    "Spark": ("float3(43,9,.5)", spark),
    "Hot": ("float3(12,1.15,.064)*(.76+.18*sin(8*Seconds+Tex.x*71)+.09*cos(Seconds*21-Tex.y*92))", None),
    "Glow": ("float3(6,4.2,2.1)", None),
    "Window": (
        "float3(.241,.283,.302)*(.77+.089*cos(Tex.x*11.+3.*sin(Tex.y*4.))+.047*cos(233*Tex.x+126*Tex.y))",
        None,
    ),
    "Strap": (
        "float3(.091,.046,.023)*(.76+.53*step(.959,frac(Tex.y*1.07-Seconds*1.42))+.07*sin(243*Tex.x))",
        None,
    ),
}


def build_effects(stage, asset, save):
    edit = u.MaterialEditingLibrary
    out = {}
    for name, (color, opacity) in spec.items():
        key = hashlib.sha256((color + str(opacity) + "PF17.2").encode()).hexdigest()[:10]
        folder = BASE + "/Materials"
        path = "M_PF17_" + name + "_" + key
        m = asset(folder + "/" + path)
        if not m:
            assert stage != "verify", name
            m = u.AssetToolsHelpers.get_asset_tools().create_asset(
                path, folder, u.Material, u.MaterialFactoryNew()
            )
            if opacity:
                m.set_editor_property("blend_mode", u.BlendMode.BLEND_TRANSLUCENT)
                m.set_editor_property("two_sided", True)
            m.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)
            pins = {"Tex": "TextureCoordinate", "Seconds": "Time", "Seed": "ObjectPositionWS"}
            nodes = {
                k: edit.create_material_expression(m, getattr(u, "MaterialExpression" + t), -810, j * 182)
                for j, (k, t) in enumerate(pins.items())
            }
            for j, body in enumerate(["return " + color + ";", opacity]):
                if not body:
                    continue
                expr = edit.create_material_expression(m, u.MaterialExpressionCustom, -427, 284 * j)
                typ = u.CustomMaterialOutputType
                expr.set_editor_property("output_type", typ.CMOT_FLOAT1 if j else typ.CMOT_FLOAT3)
                args = []
                for k in nodes:
                    pin = u.CustomInput()
                    pin.set_editor_property("input_name", k)
                    args.append(pin)
                expr.set_editor_property("inputs", args)
                expr.set_editor_property("code", body)
                for k, node in nodes.items():
                    assert edit.connect_material_expressions(node, "", expr, k)
                assert edit.connect_material_property(
                    expr, "", u.MaterialProperty.MP_OPACITY if j else u.MaterialProperty.MP_EMISSIVE_COLOR
                )
            edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
            if not opacity:
                edit.set_material_usage(m, u.MaterialUsage.MATUSAGE_NANITE)
            edit.recompile_material(m)
            save(m)
        out[name] = m
    return out
