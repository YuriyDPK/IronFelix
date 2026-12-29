"""Identify the actual B lots and shared block actors. Never edit the live city."""

from axis import *
from paths import shops, sites, homes, routes, office_routes, basins, crossings
import sys
from xml.sax.saxutils import escape

limits = [-218, -41, 732, 454]


def inside(x, y):
    return limits[0] <= x <= limits[2] and limits[1] <= y <= limits[3]


def prior():
    sys.path.insert(0, str(source.parent))
    import industrial_plan as i

    cluster = i.clusters()
    paths = PROJECT / "Saved/Continuous/X/Build/imported.json"
    actors = read(paths) if paths.exists() else {}
    old = read(DOC / "Existing.json") if (DOC / "Existing.json").exists() else {}
    mark = {}
    for key, items in cluster.items():
        review = {}
        for lot in items:
            pts = [local_en(*pt) for pt in i.LOTS[lot]["loops"][0]]
            x, y = zip(*pts)
            if max(x) < limits[0] or min(x) > limits[2] or max(y) < limits[1] or min(y) > limits[3]:
                continue
            review[lot] = dict(
                source=i.LOTS[lot]["ref"], drawing_xy_m=[[round(x, 3), round(y, 3)] for x, y in pts]
            )
        if not review:
            continue
        a = actors.get(key) or old.get("blocks", {}).get(key, {}).get("record", {})
        mark[key] = dict(
            record={k: a[k] for k in ("path", "hash", "location", "bounds") if k in a},
            intersects=review,
            keep_in_block=[k for k in items if k not in review],
            action="protect" if key == "FExtXFactoryChurch" else "review_only",
        )
    sheet = read(PROJECT / "Docs/Historical/FullCity/CI17.json")
    assert sheet["schema"] == validate_frame()
    corners = [world(x, y) for x, y in [(-218, -41), (732, -41), (732, 454), (-218, 454)]]
    rec = dict(
        source=sha(source),
        ci=sha(PROJECT / "Docs/Historical/FullCity/CI17.json"),
        schema=sheet["schema"],
        industrial_import_sha256=sha(paths) if actors else old["industrial_import_sha256"],
        attribution=b["source"],
        bounds_xy_m=limits,
        plot_corners_cm=corners,
        blocks=mark,
        seams_cm={
            k: world(*v)
            for k, v in dict(
                MainGate=(14, 82, 0.12),
                NorthGate=(14, 205, 0.12),
                HwyN=(highway(454), 454, 0.12),
                HwyS=(highway(-41), -41, 0.12),
                Junction=(0, 0, 0.12),
                WestRoad=(492, 0, 0.12),
                Machine=(108, 82, 0.18),
                Smith=(108, 164, 0.18),
                Foundry=(114, 250, 0.18),
                CanalSouth=(487, 166, 0.12),
                CanalNorth=(487, 260, 0.12),
            ).items()
        },
        tracks=[
            dict(
                rail=i,
                source_en=b["rails"][i][-2:],
                western_joint_cm=world(732, rail_y(i, 732), 0.24),
                first_survey_control_cm=world(*r[-1], 0.24),
                eastern_extension_cm=world(-218, rail_y(i, -218), 0.24),
            )
            for i, r in enumerate(rails)
        ],
    )
    write(DOC / "Existing.json", rec)
    print(
        "PF17_PARCELS",
        len(mark),
        sum(len(d["intersects"]) for d in mark.values()),
        sum(len(d["keep_in_block"]) for d in mark.values()),
    )
    return rec


def draw():
    data = read(DOC / "layout.json")["models"]
    boxes = []
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1660" height="1060" viewBox="0 0 1660 1060"><rect width="100%" height="100%" fill="#f3efe3"/>'
    ]

    def pt(x, y):
        return (round(44 + (732 - x) * 1.65, 2), round(147 + (454 - y) * 1.65, 2))

    def text(x, y, t, size=16, color="#273635", font="Arial", anchor="start"):
        out.append(
            f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{escape(t)}</text>'
        )

    def polygon(pts, mat, line="none"):
        p = " ".join("%s,%s" % pt(x, y) for x, y in pts)
        out.append(f'<polygon points="{p}" fill="{mat}" stroke="{line}" stroke-width="1"/>')

    def box(x, y, a, b, mat, line="none"):
        polygon([(x, y), (a, y), (a, b), (x, b)], mat, line)

    def stroke(pts, mat, w=1):
        p = " ".join("%s,%s" % pt(x, y) for x, y in pts)
        out.append(f'<polyline points="{p}" fill="none" stroke="{mat}" stroke-width="{w}"/>')

    def dot(x, y, r, mat):
        u, v = pt(x, y)
        out.append(f'<circle cx="{u}" cy="{v}" r="{r}" fill="{mat}"/>')

    text(44, 55, "Путиловский завод и рабочая окраина", 42, "#263934", "Georgia")
    text(
        46, 94, "ПЕТРОГРАД     /     ДЕКАБРЬ 1917     •     ПЛАН ИГРОВОЙ МОДЕЛИ     /     PF17", 17, "#974533"
    )
    text(1606, 56, "CI17.1    /    950 × 495 м", 19, anchor="end")
    text(1606, 93, "К станции Пущино ↑     •     к гавани ←", 17, anchor="end")
    box(*limits, "#e6e1d3", "#87877b")
    box(14, 9, 722, 410, "#dcd5c3")
    for x in range(-200, 732, 50):
        stroke([(x, -41), (x, 454)], "#cfc9b9", 0.64)
    for y in range(0, 454, 50):
        stroke([(-218, y), (732, y)], "#cfc9b9", 0.64)
    for x, y, a, b in basins:
        box(x, y, a, b, "#84aab5")
        for xx, aa in crossings:
            box(xx, y, aa, b, "#b4b1a3")
    for y in (0, 82, 127, 170, 209, 247, 330, 379):
        stroke([(-218, y), (-9, y)], "#faf7ed", 10)
    for x in (-79, -145, -205):
        stroke([(x, -22), (x, 238)], "#faf7ed", 9)
    stroke([(highway(y), y) for y in (-41, 169.4, 454)], "#faf7ed", 22)
    for a, b in [
        ((0, 0), (492, 0)),
        ((0, 82), (108, 82)),
        ((97, 0), (97, 373)),
        ((33, 51), (33, 302)),
        ((33, 164), (108, 164)),
        ((33, 250), (114, 250)),
        ((257, 12), (257, 396)),
        ((14, 205), (720, 205)),
        ((411, 159), (411, 269)),
        ((487, 31), (487, 410)),
        ((85, 116), (443, 116)),
        ((111, 308), (311, 308)),
    ]:
        stroke([a, b], "#c0b59e", 10)
    for name in ["Track", "Stockade", "W_Pale"]:
        for a, b, z, yaw, _, scale in data[name]["places"]:
            x, y = local(a, b)
            t = math.radians(yaw - YAW)
            v = (3 if name == "Track" else 2.5) * scale
            stroke(
                [(x + d * v * math.cos(t), y + d * v * math.sin(t)) for d in [-1, 1]],
                "#4e504e" if name == "Track" else "#996551",
                1.8,
            )
    for k, x, y, n, w, *_ in sites + shops:
        opened = k in ("Smith", "Foundry", "Machine")
        box(x, y - w / 2, x + 6 * n, y + w / 2, "#ac5032" if opened else "#827567", "#514638")
        boxes.append((k, x, y, n, w))
    for name in ["Office", "Keeper", "Clockhouse", "W_Tavern", *["W_House" + str(i) for i in range(4)]]:
        row = data[name]
        for a, b, z, yaw, _, s in row["places"]:
            x, y = local(a, b)
            c = math.radians(yaw - YAW)
            w, h = [v / 100 for v in row["bounds_cm"][1][:2]]
            polygon(
                [
                    (x + i * math.cos(c) - j * math.sin(c), y + i * math.sin(c) + j * math.cos(c))
                    for i, j in [(-w, -h), (w, -h), (w, h), (-w, h)]
                ],
                "#ac5032" if name == "Office" else "#bd8961" if name.startswith("W_") else "#827567",
                "#805a41",
            )
    for a, b, *_ in data["Chimney"]["places"]:
        dot(*local(a, b), 5.4, "#312f2d")
    for a, b, *_ in data["W_Counter"]["places"]:
        x, y = local(a, b)
        box(x - 1, y - 2, x + 1, y + 2, "#a05937")
    for k, x, y, a, b in routes + office_routes:
        stroke([(x, y), (a, b)], "#177668", 2.45)
    for s in read(DOC / "Stations.json"):
        x, y = local(*s["pavement"][0][:2])
        dot(x, y, 3, "#e7c856")
    for k, x, y, n, w in boxes:
        if k in ("Machine", "Smith", "Foundry", "Boiler", "Roll", "Wagon", "Dispatch", "Steel"):
            v = {
                "Machine": "Механический",
                "Smith": "Кузница",
                "Foundry": "Литейный",
                "Boiler": "Котельная",
                "Roll": "Прокатный",
                "Wagon": "Вагонная",
                "Dispatch": "Экспедиция",
                "Steel": "Металлургия",
            }[k]
            u, b = pt(x + 3 * n, y + 3)
            text(u, b, v, 15, "#fff8e6", anchor="middle")
    for x, y, t in [
        (48, 49, "Контора"),
        (8, 68, "Вход"),
        (-128, 267, "Церковь¹"),
        (463, 248, "Канал"),
        (-100, 438, "Рабочие дворы"),
        (172, 439, "Станционные пути"),
    ]:
        text(*pt(x, y), t, 15, "#473930", anchor="middle")
    for i, (label, c) in enumerate(
        [
            ("Доступные здания", "#ac5032"),
            ("Закрытые корпуса", "#827567"),
            ("Жилая застройка", "#bd8961"),
            ("Проходы в игре", "#177668"),
            ("Позиции NPC", "#e7c856"),
        ]
    ):
        x = 48 + 248 * i
        out.append(f'<rect x="{x}" y="986" height="14" width="23" fill="{c}"/>')
        text(x + 33, 1000, label)
    text(
        44,
        1037,
        "¹ Участок церкви исключён. Оси по данным проекта и OSM © OpenStreetMap contributors. Детали размещены приближённо. См. Sources.md.",
        15,
    )
    out.append('<path d="M1420 989v12h165v-12 M1502 1001v-8" stroke="#29332f" stroke-width="3" fill="none"/>')
    text(1503, 1032, "100 м", 17, anchor="middle")
    out.append("</svg>")
    (DOC / "Plan.svg").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    prior()
    draw()
