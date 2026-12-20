"""One atlas for offline review. Images from the game stay in Saved/."""

import base64, json, struct, zlib
from html import escape
from completion import DOC, WEST, NORTH, W, H, WORK, HERE, REF, ZONES, local

INK = "#143a40"
RED = "#a23d2b"


def chunk(t, b):
    return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))


def png(rows):
    palette = "f2efe5 e3e6dc c6d6c1 70a9bd 184b50 eae4d3".split()
    raw = b"".join(b"\0" + rows[i : i + W] for i in range(0, len(rows), W))
    data = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 3, 0, 0, 0))
        + chunk(b"PLTE", bytes.fromhex("".join(palette)))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )
    return "data:image/png;base64," + base64.b64encode(data).decode()


def shape(g):
    line = g["type"] == "LineString"

    def point(p):
        e, n = local(p)
        return f"{e-WEST:.1f} {NORTH-n:.1f}"

    return "".join(
        "M" + " ".join(map(point, r)) + ("" if line else "Z")
        for r in ([g["coordinates"]] if line else g["coordinates"])
    )


def feature_path(f):
    p = f["properties"]
    kind = p["kind"]
    if not p["central"] and kind not in ("water", "bridge"):
        return ""
    css = kind + " " + p.get("state", "")
    if p.get("review") in {
        "hold",
        "hold_2garden",
        "exclude_2winter",
        "no_channel",
        "buried",
        "exclude_pond",
    }:
        css += " hold"
    if kind == "street":
        css += " void" if p["no_surface_m"] > 10 else " ok"
    return f'<path class="{css}" data-key="{f["id"]}" d="{shape(f["geometry"])}"/>'


def label(x, y, t, size, fill=INK, bold=400, anchor="start"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-weight="{bold}" font-size="{size}" fill="{fill}">{escape(str(t))}</text>'


def atlas(fs):
    masks = [
        (WORK / (k + ".bin")).read_bytes() for k in ("built", "green", "ground", "water", "islands")
    ]
    base = bytes(
        4 if a else 2 if b else 1 if c else 3 if d else 5 if e else 0
        for a, b, c, d, e in zip(*masks)
    )
    src = png(base)
    layers = [f'<image width="{W}" height="{H}" xlink:href="{src}"/>']
    for k in (
        "water",
        "park",
        "street",
        "bridge",
        "building",
        "yard",
        "passage",
        "path",
        "service",
    ):
        paths = "".join(feature_path(f) for f in fs if f["properties"]["kind"] == k)
        layers.append(f'<g id="layer-{k}">{paths}</g>')
    layers.append('<g id="zones" pointer-events="none">')
    for k, (_, a, b, c, d, _) in ZONES.items():
        x, y = a - WEST, NORTH - d
        layers.append(
            f'<rect x="{x}" y="{y}" width="{c-a}" height="{d-b}" fill="none" stroke="#516a6b" stroke-dasharray="9 10" stroke-width="2.6"/>'
        )
        layers.append(f'<rect x="{x+11}" y="{y+12}" width="60" height="55" rx="8" fill="#16383e"/>')
        layers.append(label(x + 41, y + 53, k, 39, "white", 700, "middle"))
    layers.append('</g><g id="pins" pointer-events="none">')
    for i, k in enumerate(("D01", "D02", "D03", "C01", "I01"), 1):
        n, e = REF[k]["reference_local_ne_cm"]
        x, y = round(e / 100 - WEST), round(NORTH - n / 100)
        layers.append(
            f'<circle cx="{x}" cy="{y}" r="32" fill="#fffdf7" stroke="{INK}" stroke-width="5"/>'
        )
        layers.append(label(x, y + 13, i, 37, INK, 700, "middle"))
    layers.append("</g>")
    return "".join(layers)


STYLE = """
text{font-family:Arial,sans-serif}
path{fill-rule:evenodd;stroke-linejoin:round}
.water{fill:#94bdce;fill-opacity:.5;stroke:#77a2b3;stroke-width:1}
.park{fill:#b5cda6;fill-opacity:.46;stroke:#799a73;stroke-width:1.6}
.street{fill:none;stroke-width:3}.street.ok{stroke:#99aa9e}.street.void{stroke:#a24a35;stroke-dasharray:6 5}
.building{stroke:#f6f2e7;stroke-width:1.25;fill:#c8674b}
.building.overlap{fill:none;stroke:#275951;stroke-width:1.25}.building.partial{fill:#e3a244;fill-opacity:.78}
.building.small{fill:#999e94}
.bridge{fill:#fff9e9;stroke:#4e8389;stroke-width:2}.bridge.gap,.bridge.partial{fill:#efb15a;stroke:#a0612d}
.hold{fill:#a796b7;stroke:#594c6d;stroke-width:3;stroke-dasharray:6 3}
.yard{fill:none;stroke:#fffaf0;stroke-width:1}.yard.check{stroke:#bd8e42;stroke-width:3}
.passage,.path,.service{fill:none;stroke:#835692;stroke-width:3}.path{stroke:#4f8854;stroke-width:2}.service{stroke:#665a69;stroke-width:2}
#layer-path,#layer-service,#layer-passage{display:none}
"""


def sheet(data, body):
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1720" height="1210" viewBox="0 0 1720 1210">',
        f'<style>{STYLE}</style><rect width="1720" height="1210" fill="#faf8f0"/>',
        label(
            40,
            44,
            "IRONFELIX     /     ИСТОРИЧЕСКАЯ РЕКОНСТРУКЦИЯ      •      ЭТАП A",
            16,
            RED,
            700,
        ),
        label(38, 99, "Петроград  /  покрытие застройки", 48, INK, 700),
        label(1680, 55, "КОНЕЦ ДЕКАБРЯ 1917   •   СТ. СТ.", 18, INK, 700, "end"),
        label(1680, 91, "Рамка обследования  2 570 × 2 220 м    /    Север ↑", 19, INK, 400, "end"),
        f'<svg x="40" y="130" width="1182.2" height="1021.2" viewBox="0 0 {W} {H}" overflow="hidden">{body}</svg>',
        '<path d="M56 1100h230v38H56Z" fill="#fffdf7"/>',
        f'<path d="M65 1116h115" stroke="{INK}" stroke-width="6"/>',
        label(196, 1124, "250 м", 18),
    ]
    x = 1262
    totals = data["totals"]
    count = lambda s: sum(r.get(s, 0) for r in totals.values())
    out += [
        label(x, 153, "Сопоставление контуров", 26, INK, 700),
        label(x, 190, f'{count("building"):,}  на четырёх островах'.replace(",", " "), 23),
    ]
    for i, (color, name) in enumerate(
        [
            ("#184b50", "Проекция городской модели"),
            ("#c8674b", f'{count("gap")}   Совпадение до 10%'),
            ("#e3a244", f'{count("partial")}   Частично, до 65%'),
            ("#b5cda6", "Сады и открытые парки"),
            ("#94bdce", "Акватория для сверки"),
            ("#a796b7", "Историческая поправка"),
        ]
    ):
        y = 221 + 34 * i
        out += [
            f'<rect x="{x}" y="{y-15}" width="22" height="17" rx="2" fill="{color}"/>',
            label(x + 36, y, name, 19),
        ]
    out += [
        label(x, 432, "Секторы", 25, INK, 700),
        label(1678, 432, "≤ 10% / все", 17, RED, 700, "end"),
    ]
    for i, (k, (name, *_)) in enumerate(ZONES.items()):
        y = 472 + i * 37
        short = {"S": "Казанский и южная кромка", "T": "Спас и Михайловская пл."}
        out += [
            label(x, y, k, 20, INK, 700),
            label(x + 33, y, short.get(k, name), 18),
            label(
                1678,
                y,
                str(totals[k]["gap"]) + " / " + str(totals[k]["building"]),
                19,
                RED,
                700,
                "end",
            ),
        ]
    out += [label(x, 830, "Ориентиры", 25, INK, 700)]
    for i, t in enumerate(
        ("Инженерный замок", "Марсово поле", "Летний сад", "Спас на Крови", "Исаакиевский собор"), 1
    ):
        out.extend(
            [label(x, 837 + i * 33, str(i), 19, INK, 700), label(x + 34, 837 + i * 33, t, 19)]
        )
    for i, t in enumerate(
        (
            "Контуры OSM требуют проверки по",
            "источникам 1917 года. Пунктир отмечает",
            "участки улиц с пробелами поверхности.",
            "Внешние берега даны для ориентира.",
        )
    ):
        out.append(label(x, 1050 + 27 * i, t, 18, "#596760"))
    out.extend(
        [
            label(
                40,
                1187,
                "UE 5.9   /   Petrograd_Blockout     •     Проекция на сетке 1 м     •     © OpenStreetMap contributors   /   ODbL 1.0",
                16,
            ),
            label(1680, 1187, "A   /   01", 16, INK, 700, "end"),
            "</svg>",
        ]
    )
    return "".join(out)


def main():
    fs = json.loads((DOC / "Completion_A.geojson").read_text())["features"]
    data = json.loads((DOC / "Completion_index.json").read_text())
    body = atlas(fs)
    static = body[: body.index('<g id="layer-passage"')] + body[body.index('<g id="zones"') :]
    (DOC / "Completion_A.svg").write_text(sheet(data, static))
    data["list"] = {
        f["id"]: f["properties"]
        for f in fs
        if f["properties"]["central"] or f["properties"]["kind"] in ("bridge", "water")
    }
    data["labels"] = {k: r["title"] for k, r in REF.items()}
    text = (HERE / "completion_view.html").read_text()
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    (DOC / "Completion_A.html").write_text(
        text.replace("@STYLE@", STYLE).replace("@MAP@", body).replace("@DATA@", encoded)
    )


if __name__ == "__main__":
    main()
