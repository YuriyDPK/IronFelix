"""Reproducible, untextured daylight survey views of the Blender FBX source."""

import bpy, sys, math
from pathlib import Path
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from plan import drawing, load, read_features

palace = "palace" in sys.argv
castle = "castle" in sys.argv
isaac = "isaac" in sys.argv
east = "east" in sys.argv
root = HERE.parents[2] / (
    "Saved/Infill" if "infill" in sys.argv else "Saved/Castle"
    if castle
    else "Saved/Mikhail"
    if "mikhail" in sys.argv
    else "Saved/Isaac" if isaac else "Saved/Palace" if palace else "Saved/East" if east else "Saved/Nevsky"
)
extension=next((v.split("=")[1] for v in sys.argv if v.startswith("extend=")), None)
if extension:
    root=HERE.parents[2] / "Saved/Continuous" / extension
bpy.ops.wm.open_mainfile(filepath=str(root / ("Preview/Nevsky.blend" if "preview" in sys.argv else "Build/Nevsky.blend")))
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 6
scene.cycles.max_bounces = 2
scene.cycles.use_denoising = True
scene.render.image_settings.file_format = "PNG"
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new("Overcast")
scene.world.use_nodes = True
world = scene.world.node_tree
nodes = world.nodes
bg = nodes.get("Background")
bg.inputs[0].default_value = (0.68, 0.78, 0.92, 1)
bg.inputs[1].default_value = 0.73
scene.view_settings.exposure = -0.25
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"


def xyz(x, y, z):
    a = math.radians(13.3)
    return Vector(
        (
            -math.sin(a) * (x - 200) - math.cos(a) * (y - 26),
            -math.cos(a) * (x - 200) + math.sin(a) * (y - 26),
            z,
        )
    )


bpy.ops.object.light_add(type="SUN")
sun = bpy.context.object
sun.data.energy = 3.0
sun.data.color = (1, 0.92, 0.82)
sun.data.angle = math.radians(6)
bpy.ops.object.camera_add()
cam = bpy.context.object
scene.camera = cam
save = root / "Renders"
save.mkdir(exist_ok=True)


def shoot(name, eye, aim, lens, width=1550, height=930, ortho=False, flip=False):
    cam.location = xyz(*eye)
    cam.rotation_euler = (xyz(*aim) - cam.location).to_track_quat("-Z", "Y").to_euler()
    if name == "Overview":
        cam.rotation_euler = (0, 0, math.radians(-103.3))
    cam.data.type = "ORTHO" if ortho else "PERSP"
    cam.data.clip_end = 3500 if castle else 1600
    cam.data.clip_start = 0.08
    if ortho:
        cam.data.ortho_scale = lens
    else:
        cam.data.lens = lens
    sun.rotation_euler = (
        (xyz(180, 26 if not ortho else (16 if flip else 36), 0) - xyz(240, -22 if not flip else 96, 65))
        .to_track_quat("-Z", "Y")
        .to_euler()
    )
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.filepath = str(save / (name + ".png"))
    print("NEV_VIEW", name, flush=True)
    bpy.ops.render.render(write_still=True)


profiles = load("profiles.json")
fs = read_features(load("modern.geojson"))
args = sys.argv[sys.argv.index("--") + 1 :]
if extension:
    from north_plan import point
    scene.cycles.samples = 4
    cam.data.clip_end = 3300
    shots = {
        'A': [('Market',(734,-1002,352),(932,-741,0),25), ('Arch',(-517,-146,12),(-590,-192,12),31),
              ('Bank',(912,-787,36),(802,-690,5),27), ('Rows',(738,-795,5),(839,-710,15),26)]
    }
    for label,eye,aim,lens in shots[extension]:
        shoot(label, (*point(*eye[:2]), eye[2]), (*point(*aim[:2]),aim[2]),lens,1450,879)
elif "infill" in args:
    from north_plan import point
    for label,eye,aim,lens in [
        ("Infill", (687,-200,534),(544,362,0),30),
        ("Moika", (343,411,102),(503,336,5),32),
        ("Guards", (628,167,10),(588,103,19),27),
        ("Yards", (510,446,86),(600,323,4),33),
        ("Canal", (745,-381,107),(610,-510,2),33),
        ("Post", (-503,-450,88),(-607,-541,6),30),
    ]:
        if len(set(args)-{"preview"})==1 or label in args:
            shoot(label, (*point(*eye[:2]), eye[2]), (*point(*aim[:2]),aim[2]),lens,1480,930)
if castle:
    from north_plan import point
    def view(title,eye,aim,lens):
        shoot(title, (*point(*eye[:2]), eye[2]), (*point(*aim[:2]),aim[2]),lens,1300,810)
    view("SouthClose",(1455,249,3.8),(1441,291,10),28)
    view("Saltykov",(1064,918,3),(1050,949,7),26)
    shoot("NorthOverview", (*point(1100,-157),1450), (*point(1100,650),0),1900,1920,1520,True)
    view("NorthField",(926,536,148),(1100,759,0),31)
    view("NorthGarden",(1115,916,132),(1300,876,0),28)
    view("NorthMillion",(862,839,73),(653,704,4),32)
    view("NorthIsland",(1536,272,169),(1330,590,0),26)
    shoot("CastleSouth", (1460, -430, 8), (1308, -664, 14), 30, 1200, 720)
    shoot("CastleNorth", (1255, -790, 18), (1308, -664, 12), 34, 1200, 720)
    shoot("CastleAerial", (1445, -505, 170), (1308, -664, 5), 35, 1200, 720)
if "views" in args:
    shoot("Wawelberg", (181, 16, 2.6), (155, 45, 10), 22)
    shoot("Kotomin", (431, 30, 2.2), (391, 10, 8), 31)
    shoot("Admiralty", (302, 34, 6.8), (184, 24, 7), 35)
    shoot("Bridge", (148, 22, 1.67), (316, 27, 15), 23)
    shoot("Moika", (400, -30, 3), (430, 25, 1.3), 35)
    shoot("Overview", (208, 17, 460), (208, 17, 0), 541, 2450, 1280, True)
if "fronts" in args:
    for key, cfg in profiles.items():
        even = int(key[:2]) % 2 == 0
        ring = list(map(drawing, fs["NEV-" + key]["geometry"]["coordinates"][0]))
        i, j = cfg.get("front", [1, 4])
        x, y = map(lambda a, b: (a + b) * 0.5, ring[i], ring[j])
        w = math.dist(ring[i], ring[j])
        h = sum(cfg.get("storeys", [16])) + cfg.get("roof", 0)
        eye = (x, y + (20 if even else -20), h / 2)
        shoot("Nev_" + key, eye, (x, y, h / 2), max(w * 1.14, (h + 5) * 1.8), 1440, 800, True, not even)
if "compare" in args:
    # Approximate viewpoints, not calibrated cameras.
    for key, eye, aim, lens in [
        ("05", (111, 15, 2), (87, 40, 8.5), 30),
        ("08", (142, 36, 6), (154, 13, 8), 36),
        ("10", (158, 36, 2.1), (174, 13, 8), 35),
        ("11", (156, 15, 2.6), (185, 40, 10), 28),
        ("13", (322, 16, 2.4), (296, 42, 9), 23),
        ("15", (416, 15, 2.1), (392, 44, 9), 25),
        ("16", (322, 37, 2.2), (296, 12, 10), 28),
        ("18", (309, 28, 2.4), (325, 10, 7.6), 22),
    ]:
        shoot("Match_" + key, eye, aim, lens, 1250, 850)

if east:
    from east_data import survey

    data = survey()
    for name, eye, aim, lens in [
        ("Kazan", (761, 18, 3), (750, 145, 27), 24),
        ("Singer", (830, 38, 3), (778, 2, 15), 27),
        ("Gostiny", (1297, 26, 3), (1194, 67, 8), 37),
        ("Stroganov", (455, 11, 3), (494, 45, 7), 24),
        ("Gallery", (1126, 49, 2), (1178, 66, 8), 30),
        ("Square", (716, 42, 18), (810, 127, 7), 23),
        ("Peter", (645, 34, 4), (644, -74, 9), 32),
        ("Duma", (1087, 27, 3), (1015, 66, 15), 30),
        ("Canal", (805, -69, 4), (816, 22, 6), 24),
        ("Mertens", (575, 11, 4), (575, 44, 9), 30),
        ("Passage", (1258, 47, 3), (1258, 10, 9), 31),
    ]:
        if "all" in args or name in args:
            shoot(name, eye, aim, lens, 1344, 814)
    if "all" in args or "Overview" in args:
        shoot("Overview", (884, 108, 790), (884, 108, 0), 955, 2112, 1408, True)

if palace:
    for name, eye, aim, lens in [
        ("Winter", (92, -181, 3), (66, -301, 10), 27),
        ("Arch", (197, -194, 2.4), (247, -150, 13), 34),
        ("Admiralty", (-68, 32, 8), (-202, 28, 30), 29),
        ("Square", (181, -94, 32), (104, -250, 10), 18),
        ("Alexander", (92, -191, 3), (148, -235, 22), 25),
        ("Canal", (215, -549, 3), (135, -622, 9), 28),
        ("Hermitage", (-113, -639, 16), (28, -509, 10), 23),
        ("Atlas", (212, -463, 2), (188, -492, 8), 27),
        ("Fountain", (-107, 108, 3), (-168, 58, 14), 23),
        ("Gate", (95, -279, 2), (70, -301, 8), 29),
        ("Court", (-4, -358, 3), (46, -316, 9), 22),
        ("Through", (259, -137, 2), (147, -235, 20), 26),
    ]:
        if "all" in args or name in args:
            shoot(name, eye, aim, lens, 1344, 814)
    if "all" in args or "Overview" in args:
        shoot("Overview", (-95, -179, 845), (-95, -179, 0), 1660, 2100, 1630, True)

if isaac:
    frames = [
        ("Dome",(-50,661,14),(-238,433,44),52),
        ("Mariinsky",(-112,680,3),(8,713,12),42),
        ("Horse",(-93,590,1.67),(-76.3,612.2,8.5),31),
        ("Cathedral",(-128,413,3.8),(-248,425,42),22),
        ("Gorokh",(-104,118,1.67),(-44,101,9),27),
        ("Side",(-113,622,1.67),(-76.3,612.2,8.2),42),
        ("Portico",(-175,378,4.7),(-245,476,14),34),
        ("Perspective",(-82,559,2.1),(-209,389,41),36),
        ("Plaza",(-36,682,13),(-239,438,34),41),
        ("Entrance",(-76,694,3.8),(2,713,12),59),
        ("Blue",(-149,710,4),(-51,654,3),32),
        ("Square",(-385,278,192),(-78,606,0),31),
    ]
    for name,eye,aim,lens in frames:
        if len(args)==1 or name in args:
            shoot(name,eye,aim,lens,1440,940)
    if len(args)==1 or "Overview" in args:
        shoot("Overview",(-65,458,1010),(-65,458,0),1220,2140,1660,True)

if "mikhail" in args:
    for name, eye, aim, lens in [
        ("Temple", (804, -204, 2.1), (820, -515, 35), 66),
        ("North", (792, -704, 4), (818, -505, 35), 43),
        ("Domes", (797, -431, 28), (830, -512, 35), 25),
        ("Museum", (1099, -297, 2), (1036, -387, 10), 36),
        ("Court", (1053, -323, 1.67), (1053, -385, 11), 19),
        ("Garden", (1054, -543, 5), (1054, -437, 11), 32),
        ("Pavilion", (1082, -640, 2), (1084, -665, 4), 29),
        ("Square", (919, -142, 143), (1054, -307, 1), 30),
        ("Canal", (785, -635, 88), (824, -426, 13), 24),
    ]:
        if len(args) == 1 or name in args:
            shoot(name, eye, aim, lens, 1420, 918)
    if len(args) == 1 or "Overview" in args:
        shoot("Overview", (965, -389, 930), (965, -389, 0), 998, 1930, 1570, True)
