"""Diagram from generated collision hulls at two cutting heights. No conjectural assignments."""

from blocks import generate
from routes import *
from html import escape


def render():
    rows, models = generate()
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1460" height="1160" viewBox="0 0 1460 1160" font-family="Helvetica Neue,Arial,sans-serif" fill="#192d39"><rect width="1460" height="1160" fill="#f3f0e9"/>'
    ]

    def label(x, y, t, size=16, c="#1e3843", bold=False):
        out.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" font-weight="{600 if bold else 400}">{escape(t)}</text>'
        )

    label(44, 52, "Смольный институт     /     Игровая геометрия", 32, bold=True)
    label(
        44,
        83,
        "Декабрь 1917    ·    Разрезы по коллизиям игровых моделей    ·    Размеры и поперечные перегородки оценочные",
        18,
    )
    label(1295, 53, "SMI17", 23, "#9b613d", True)

    def plan(k, title, x, y, l, r, d, e, h, points, legend):
        s = 17.22
        label(x, y - 22, title, 21, bold=True)
        W = (e - d) * s
        H = (r - l) * s
        out.append(
            f'<defs><clipPath id="crop{k}"><rect x="{x}" y="{y}" width="{W}" height="{H}"/></clipPath></defs><g clip-path="url(#crop{k})"><rect x="{x}" y="{y}" width="{W}" height="{H}" fill="#fefdf9"/>'
        )

        def xy(a, b):
            return x + (b - d) * s, y + (a - l) * s

        def local(a, b, z):
            X, Y, _ = SURVEY["frame"]["offset"] + [0]
            de, dn = b / 100 - Y - I.x, a / 100 - X - I.y
            return xy(I.c * de + I.s * dn, -I.s * de + I.c * dn)

        for key, row in rows.items():
            if row["section"] not in ["Institute", "Interior"]:
                continue
            for hull in models[key].hulls:
                low, high = hull[0][2], hull[-1][2]
                if not low < h + 1.12 or high < h + 0.2:
                    continue
                fill = "#284552" if high > h + 1.51 else "#bc9f77"
                if high - low < 0.47 and high - h > 0.92:
                    fill = "#b9ccce"
                verts = [local(*transform(row, p)) for p in hull[:4]]
                coords = " ".join(f"{u:.2f},{v:.2f}" for u, v in verts)
                out.append(
                    f'<polygon fill="{fill}" points="{coords}"><title>{key}</title></polygon>'
                )
        for i, (a, b) in enumerate(points):
            u, v = xy(a, b)
            out.append(
                f'<circle cx="{u}" cy="{v}" r="11.5" fill="#a24b2e"><title>{escape(legend[i])}</title></circle>'
            )
            label(u - 4.05 * len(str(i + 1)), v + 5, str(i + 1), 14, "white", True)
        out.append("</g>")
        for i, t in enumerate(legend):
            a = x + W + 25
            label(a, y + 23 + i * 27, str(i + 1), 15, "#a24b2e", True)
            label(a + 28, y + 23 + i * 27, t, 16)

    plan(
        1,
        "03     Северное крыло    ·    Совнарком",
        44,
        150,
        -111.1,
        -85.38,
        -40.2,
        14.4,
        F3,
        [
            (-92, -36.95),
            (-92, -30.46),
            (-92, -23.48),
            (-91, -16.3),
            (-92.2, 1.3),
            (-98.23, -25.5),
            (-101.31, -34.42),
            (-103, -28.3),
            (-102.63, -22.99),
            (-102.55, -14.5),
            (-105.71, -4.7),
            (-103.13, 1.36),
            (-104.51, 7.63),
        ],
        [
            "Кабинет Ленина",
            "Коммутатор и пост",
            "Секретариат",
            "Малая приёмная",
            "Общая приёмная",
            "Малый коридор",
            "Северная лестница и решётка лифта",
            "Аппаратная",
            "Комната докладчиков",
            "Красный зал",
            "Столовая",
            "Кабинет наркома¹",
            "Кабинет наркома¹",
        ],
    )
    plan(
        2,
        "02     Южное крыло    ·    Белый зал",
        44,
        657,
        84.6,
        113.1,
        -40.6,
        14.4,
        F2,
        [(98.79, 11.9), (98.79, 0.16), (92.46, -6.11), (98.79, -33.5)],
        [
            "Ход из большого коридора",
            "Центральный проход",
            "Два ряда колонн",
            "Кафедра и президиум",
        ],
    )
    label(1016, 842, "¹ Точные границы комнат неизвестны.", 15)
    label(1016, 873, "VRC и Guard показаны отдельно.", 15)
    label(1016, 898, "Их места на плане не установлены.", 15)
    label(1016, 943, "Север вверху, запад слева.", 15)
    label(1016, 966, "Ориентация по осям корпуса.", 15)
    label(1016, 1011, "План построен из игровых мешей.", 15)
    label(1016, 1035, "Это не архивный чертёж.", 15)
    out.append('<path d="M1016 1090h172.2" stroke="#284552" stroke-width="5"/>')
    label(1016, 1116, "0", 14)
    label(1162, 1116, "10 м", 14)
    out.append("</svg>")
    (SRC.parents[2] / "Docs/Historical/SmolnyDistrict/Plans.svg").write_text(
        "\n".join(out) + "\n"
    )


if __name__ == "__main__":
    render()
