"""Orthographic outline from authored mesh vertices. No image sources or lighting."""

from PIL import Image, ImageDraw, ImageFont
from layout import *
from stone import models, placements
import church, crowns


def draw():
    church.generate()
    crowns.generate()
    res = 2
    im = Image.new("RGB", (1500 * res, 1040 * res), "#fcf9f1")
    pen = ImageDraw.Draw(im)

    def xy(x, y):
        return round(res * x), round(res * y)

    def label(x, y, t, size=17, ink="#233447"):
        font = ImageFont.truetype(
            "/System/Library/Fonts/Supplemental/Arial.ttf", size * res
        )
        pen.text(xy(x, y), t, font=font, fill=ink)

    def line(x, y, l, h, col="#d8d1c5", width=1):
        pen.line([xy(x, y), xy(l, h)], fill=col, width=width * res)

    label(52, 36, "Спас на Крови  ·  Силуэт и отметки", 32)
    label(
        52,
        86,
        "Южная и западная проекции собраны из вершин модели в едином масштабе. Высоты даны от уровня мостовой.",
        19,
    )
    for z in range(0, 81, 10):
        y = 917 - z * 9
        line(64, y, 1444, y)
        label(27, y - 10, str(z))
    for center, west in [(458, False), (1132, True)]:

        def transform(row, v):
            zone, k, x, y, z, a, sx = row
            i, j, t = v
            return (x + cos(a) * i - sin(a) * j, y + sin(a) * i + cos(a) * j, z + t)

        polys = []
        for row in placements:
            zone, key = row[:2]
            if zone != "C01":
                continue
            obj = models[key]
            coords = [transform(row, v) for v in obj["v"]]
            points = [
                xy(center + 9 * (-y if west else x), 917 - 9 * z) for x, y, z in coords
            ]
            for f, m in zip(obj["f"], obj["finish"]):
                c = obj["slots"][m]
                col = {
                    "Gilt": "#bb8838",
                    "Marble": "#c3c0ae",
                    "Brick": "#904d3b",
                    "Roof": "#29626d",
                    "Granite": "#85837b",
                    "Copper": "#40615e",
                    "RedStone": "#78392b",
                    "Frieze": "#ba9148",
                    "Glass": "#213f4d",
                    "Smalt": "#b28b4d",
                    "Azure": "#21789a",
                    "Amber": "#daa538",
                    "Ivory": "#e0d9c5",
                    "Jade": "#61804d",
                }.get(c, "#373535")
                depth = sum(coords[i][0 if west else 1] for i in f) / len(f)
                polys.append((depth, [points[i] for i in f], col))
        for _, p, c in sorted(polys, key=lambda v: -v[0]):
            pen.polygon(p, fill=c)
    for name, value in [("Crown", 81), ("Bells", 63), ("Braid", 51.35)]:
        z = max(v[2] for v in models[name]["v"])
        assert abs(z - value) < 0.021, (name, z)
        y = 917 - z * 9
        start = {"Crown": 458, "Bells": 285, "Braid": 373}[name]
        line(87, y, start, y, "#bd833a")
        label(86, y - 25, ("%g м" % value).replace(".", ","), 17, "#915122")
    label(348, 938, "Юг  /  от Невского", 22)
    label(995, 938, "Запад  /  со стороны канала", 22)
    label(
        52,
        992,
        "Условные заливки без перспективы, фактур и теней. Проектная отметка 81 м спорна. Обоснование и допуски приведены в источниках.",
        16,
    )
    im.resize((1500, 1040), Image.Resampling.LANCZOS).save(DOC / "elevations.png")


if __name__ == "__main__":
    draw()
