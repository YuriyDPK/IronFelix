"""Lost lettering, gilt rays, sculptural studies and removable northern gates."""

from math import sin, cos, pi, tau
import lettering as letters
from casting import Cast, relief, figure, head, arm, EDGE, PAT
from kit import place, module, models, turned, tube, Wall, O, R, I, S


def framed(name, c, stone=False):
    models[name] = c
    if stone:
        c.slots = [R] * len(c.slots)
    return Wall(c, (0, 0), (1, 0))


def writing():
    # Extend the shared project lettering vocabulary in memory only.
    letters._CHARS.update(
        {
            "Б": [letters._stem(13), letters._bowl(13, 2), letters._bar(7, 70, 95)],
            "Ш": [letters._stem(x) for x in (11, 51, 91)] + [letters._bar(8, 94, 5)],
            "Ж": [letters._stem(54)]
            + [[(x, z, 14), (54, 50, 10)] for x in (6, 102) for z in (4, 96)],
        }
    )
    phrases = {
        "North": "БЛАГОСЛОВЕН ГРЯДЫЙ ВО ИМЯ ГОСПОДНЕ",
        "South": "СЛАВА В ВЫШНИХ БОГУ И НА ЗЕМЛИ МИР",
        "West": "МИЛОСЕРДИЯ ДВЕРИ ОТВЕРЗИ НАМ",
        "Water": "ДОСТОЙНО ЕСТЬ ЯКО ВОИСТИНУ БЛАЖИТИ ТЯ БОГОРОДИЦУ",
        "Serpent": "ПРИСНОБЛАЖЕННУЮ И ПРЕНЕПОРОЧНУЮ И МАТЕРЬ БОГА НАШЕГО",
    }
    verses = {
        "North": [
            "ДУХ СВЯТЫЙ НАЙДЕТ НА ТЯ И СИЛА ВЫШНЕГО ОСЕНИТ ТЯ",
            "РАДУЙСЯ БЛАГОДАТНАЯ ГОСПОДЬ С ТОБОЙ",
            "БЛАГОСЛОВЕННА ТЫ В ЖЕНАХ И БЛАГОСЛОВЕН ПЛОД ЧРЕВА ТВОЕГО",
        ],
        "West": [
            "В ЦЕРКВАХ БЛАГОСЛОВИТЕ БОГА ГОСПОДА",
            "СИЯ ВРАТА ГОСПОДНИ ПРАВЕДНЫЕ ВНИДУТ В НЯ",
            "ДИВЕН БОГ ВО СВЯТЫХ СВОИХ БОГ ИЗРАИЛЕВ",
        ],
        "South": [
            "СВЕТ ИСТИННЫЙ ПРОСВЕЩАЕТ ВСЯКОГО ЧЕЛОВЕКА ГРЯДУЩЕГО В МИР",
            "ВНИДИТЕ ВО ВРАТА ЕГО ВО ИСПОВЕДАНИИ ВО ДВОРЦЫ ЕГО В ПЕНИИ",
            "ВОСПОЙТЕ ГОСПОДЕВИ ПЕСНЬ НОВУ ЯКО ДИВНА СОТВОРИ ГОСПОДЬ",
            "ВОСПОЙТЕ ХВАЛЕНИЕ ЕГО ЦЕРКВИ ПРЕПОДОБНЫХ",
            "И ВИДЕХОМ СЛАВУ ЕГО ЯКО ЕДИНОРОДНОГО ОТ ОТЦА",
        ],
    }

    def word(c, text, width, h, z):
        letters.TEXT = [text]
        letters.WIDTH = [width]
        c.stamp(letters.inscription(0), (0, 0, z), (1, h * 1.35, h * 1.48))

    for key, text in phrases.items():
        c = Cast()
        word(
            c,
            text,
            14.2 if key in ["Water", "Serpent"] else 19.8,
            0.34 if len(text) > 38 else 0.49,
            0,
        )
        framed("Frieze" + key, c)
    for k, lines in verses.items():
        for j, text in enumerate(lines):
            words = text.split()
            rows = []
            for token in words:
                if rows and len(rows[-1]) + len(token) < 13:
                    rows[-1] += " " + token
                else:
                    rows.append(token)
            c = Cast()
            for i, line in enumerate(rows):
                word(
                    c,
                    line,
                    min(1.81, len(line) * 0.158),
                    0.164,
                    ((len(rows) - 1) * 0.5 - i) * 0.25,
                )
            framed("Verse" + k + str(j * 2 + int(k != "South")), c)


def insignia():
    for name, m in [("Glory", "Gold"), ("StoneGlory", R)]:
        c = Cast()
        w = framed(name, c)
        for j in range(108):
            a = tau * j / 108
            r = min(
                1.32 / max(0.02, -sin(a)),
                2.47 / (max(0.03, sin(a) + 0.371 * abs(cos(a)))),
                6.0,
            )
            r *= 0.89 + 0.10 * sin(j * 5.61)
            c.loft(
                [
                    (0.41 * cos(a), 0.04, 0.41 * sin(a), 0.029),
                    (0.68 * r * cos(a), 0.064, 0.68 * r * sin(a), 0.057),
                    (r * cos(a), 0.048, r * sin(a), 0.009),
                ],
                m,
                5,
            )
        tri = [(-1.28, 0.15, -0.61), (0, 0.15, 1.18), (1.28, 0.15, -0.61)]
        w.plane(tri, m)
        tube(w, tri + tri[:1], 0.078, m, 8)
        for s in (-1, 1):
            tube(
                w,
                [
                    (i * 0.06, 0.188, s * 0.205 * (1 - (i / 10) ** 2))
                    for i in range(-10, 11)
                ],
                0.043,
                R if m == R else EDGE,
            )
        c.boss(0, 0.202, 0, 0.148, 0.06, 0.147, I)
    for key in ["Wreath", "Palmette"]:
        w = module(key)
        for i in range(16):
            a = i * tau / 16
            if key == "Wreath":
                tube(
                    w,
                    [
                        (0.45 * cos(a + t), 0.089, 0.45 * sin(a + t))
                        for t in (0, 0.18, 0.39)
                    ],
                    [0.032, 0.094, 0.031],
                    O,
                    6,
                )
            else:
                tube(
                    w,
                    [
                        (0.02, 0.04, -0.29),
                        (0.34 * cos(a), 0.1, 0.04),
                        (0.38 * cos(a), 0.12, 0.32 * sin(a)),
                    ],
                    [0.03, 0.095, 0.025],
                    R,
                    6,
                )


def bronze():
    for j, (name, a, b) in enumerate(
        [
            ("Vladimir", (-0.69, 0.36, 2.52), (0.56, 0.39, 1.79)),
            ("Andrew", (-0.42, 0.51, 2.29), (0.59, 0.38, 2.71)),
            ("John", (-0.76, 0.46, 3.54), (0.54, 0.42, 2.28)),
            ("Nevsky", (-0.54, 0.48, 2.19), (0.76, 0.11, 1.61)),
        ]
    ):
        c = figure(
            a,
            b,
            detail=True,
            yaw=0.22 * (1 if j < 2 else -1),
            beard=j != 3,
            royal=j in (0, 3),
        )
        if j == 1:
            for s in (-1, 1):
                c.line(
                    [(s * 0.81, -0.15, 0.06), (-s * 0.81, -0.21, 3.65)], 0.073, EDGE, 8
                )
        if j in (0, 2):
            x, y, z = a if not j else b
            c.line([(x, y, 0.0), (x, y, 4.01)], 0.042, EDGE)
            c.line([(x - 0.32, y, 3.5), (x + 0.32, y, 3.5)], 0.044, EDGE)
        if j in (0, 3):
            x, y, z = b if not j else a
            c.line([(x, y, 0.07), (x, y, z + 0.23)], 0.055, EDGE)
            c.line([(x - 0.24, y, z - 0.19), (x + 0.24, y, z - 0.19)], 0.043, EDGE)
        if j == 3:
            c.boss(0.72, 0.24, 0.867, 0.543, 0.164, 0.867, PAT, 20)
            c.boss(0.72, 0.397, 0.87, 0.161, 0.064, 0.161, EDGE)
        framed(name, c)


def scene(name, index, count, width, h, bronze=False):
    c = Cast()
    for j in range(count):
        k = j - count // 2
        x = k * width / count
        a = sin(index * 1.17 + j * 1.32)
        angel = index == 0 and j == 0
        man = figure(
            (-0.63, 0.35, 2.28 + a),
            (0.72, 0.37, 2.46 + cos(j - index)),
            yaw=0.32 * a,
            beard=j % 2 == 0,
            kneel=(k != 0 and (j + index) % 3 == 0),
            angel=angel,
        )
        relief(
            c,
            man,
            x,
            h * (0.96 if not k else 0.74 + 0.16 * a),
            turn=0.34 * (-1 if k < 0 else 1),
            lean=0.12 * a,
            depth=0.104 if bronze else 0.24,
            back=-0.011,
        )
    if count > 10:
        c.line([(0.4, 0.13, 0.06), (0.56, 0.13, 1.32)], 0.031)
        if index == 2:
            c.line(
                [
                    (
                        0.53 + 0.09 * cos(j * 0.45),
                        0.15 + 0.054 * sin(j * 0.45),
                        0.67 + 0.015 * j,
                    )
                    for j in range(39)
                ],
                0.024,
            )
        if index == 0:
            for i in range(6):
                c.line(
                    [
                        (-0.42, 0.17, 0.89),
                        (-0.58 - i * 0.05, 0.18, 0.52),
                        (-0.51 - i * 0.1, 0.19, 0.04),
                    ],
                    0.032,
                )
        if index == 1:
            for i in range(9):
                c.line(
                    [
                        (-0.45, 0.16, 0.02),
                        (-0.43 - 0.065 * i, 0.17, 0.62),
                        (-0.5 - 0.085 * i, 0.18, 0.92 + 0.21 * cos(i)),
                    ],
                    0.041,
                )
        if index == 3:
            for s in (-1, 1):
                c.boss(s * 0.49, 0.14, 0.71, 0.24, 0.081, 0.39)
    framed(name, c, not bronze)


def gates():
    for key in ("Leaf", "Paradise"):
        w = module(key)
        w.block(
            -1.56, 1.56, -0.32, 0, 0, 5.69, PAT if key == "Paradise" else "Oak", True
        )
        for s in (-1, 1):
            for j in range(5):
                x, z = s * 0.78, 0.59 + j * 1.127
                for i in range(3):
                    r = 0.578 + 0.061 * i
                    for k in (-1, 1):
                        a = x + k * r
                        w.block(
                            a - 0.028,
                            a + 0.028,
                            0,
                            0.074 + i * 0.024,
                            z - 0.56,
                            z + 0.56,
                            EDGE,
                        )
                        b = z + (0.45 + i * 0.042) * k
                        w.block(
                            x - r,
                            x + r,
                            0,
                            0.069 + i * 0.021,
                            b - 0.025,
                            b + 0.025,
                            EDGE,
                        )
                if key == "Paradise":
                    w.block(x - 0.551, x + 0.551, 0.001, 0.04, z - 0.408, z + 0.408, I)
                    place(
                        "GateStory" + str(2 * j + int(s > 0)),
                        frame_at_door,
                        x,
                        -0.24,
                        z + 0.78,
                    )
                else:
                    w.block(
                        x - 0.51, x + 0.51, 0.001, 0.08, z - 0.392, z + 0.392, "Frame"
                    )
            for k in range(6):
                for x in (s * 0.097, s * 1.48):
                    turned(
                        w,
                        x,
                        0.08,
                        [
                            (k * 1.125, 0.058),
                            (k * 1.125 + 0.055, 0.087),
                            (k * 1.125 + 0.098, 0.054),
                        ],
                        EDGE,
                        12,
                    )
            tube(
                w,
                [
                    (s * 0.174, 0.12, 1.7),
                    (s * 0.174, 0.24, 1.81),
                    (s * 0.174, 0.24, 2.02),
                    (s * 0.174, 0.12, 2.09),
                ],
                0.031,
                EDGE,
            )
    for j in range(10):
        scene("GateStory" + str(j), j + 3, 3, 1.04, 0.78, True)


def make():
    global frame_at_door
    frame_at_door = Wall(Cast(), (0, 28.35), (1, 28.35))
    writing()
    insignia()
    gates()
    bronze()
    eastern_image()
    portal_details()
    for j in range(12):
        scene("Panel" + str(j), j, 3, 2.51, 2.44)
    for j in range(4):
        scene("Moses" + str(j), j, 19, 14.68, 1.36)
    scene("Procession", 6, 5, 3.81, 2.35)


def marshal(name):
    k = name == "Kutuzov"
    c = Cast()
    # A stride in boots, a double-breasted coat and a folded mantle
    for s in (-1, 1):
        x = (0.25 if k else 0.212) * s
        y = s * 0.39 if k else -0.293 * s
        c.loft(
            [
                (x, y, 0.1, 0.132, 0.179),
                (x, y, 0.254, 0.123, 0.14),
                (x, y * 0.986, 0.288, 0.144, 0.151),
                (x, y, 0.323, 0.124, 0.141),
                (x, y * 0.978, 0.473, 0.138, 0.152),
                (x, y * 0.91, 0.76, 0.168, 0.181),
                (x, y * 0.68, 1.03, 0.157),
                (x, y * 0.49, 1.16, 0.172),
                (s * 0.22, 0, 1.89, 0.224),
            ],
            PAT,
            12,
        )
        c.boss(x, y + 0.135, 0.14, 0.167, 0.33, 0.13, PAT, 15)
        c.loft(
            [
                (x, y * 0.84, 0.84, 0.184),
                (x, y * 0.79, 0.94, 0.201),
                (x, y * 0.77, 0.99, 0.182),
            ],
            EDGE,
        )
    c.loft(
        [
            (0, 0, 1.43, 0.51, 0.34),
            (0, 0, 1.64, 0.52, 0.396),
            (0, 0, 2.16, 0.42, 0.327),
            (0, 0.03, 2.51, 0.472, 0.365),
            (0, 0.05, 2.86, 0.556, 0.388),
            (0, 0.054, 3.04, 0.473, 0.315),
            (0, 0.06, 3.21, 0.205, 0.216),
            (0, 0.06, 3.41, 0.165, 0.158),
        ],
        PAT,
        24,
    )
    c.stamp(
        head(False, True),
        (0, 0.106, 3.477),
        (1.24 if k else 1, 1, 1.16),
        turn=-0.28 if k else 0.32,
        pitch=0.04 if k else 0.32,
    )
    for s in (-1, 1):
        c.boss(0.466 * s, 0.039, 2.975, 0.227, 0.294, 0.083, EDGE, 16)
        for i in range(9):
            t = i * pi / 8
            c.line(
                [
                    (s * (0.47 + 0.216 * sin(t)), 0.28 * cos(t), 2.95),
                    (s * (0.49 + 0.21 * sin(t)), 0.26 * cos(t), 2.81),
                ],
                0.024,
                EDGE,
                5,
            )
        for i in range(6):
            c.boss(
                0.144 * s, 0.354 + i * 0.012, 2.25 + i * 0.12, 0.028, 0.03, 0.028, EDGE
            )
    for i in range(4):
        c.boss(0.19 + 0.066 * i, 0.419 - 0.023 * i, 2.838, 0.061, 0.041, 0.092, EDGE)
    for z in (2.05, 2.12):
        c.line(
            [(0.457 * cos(t * 0.16), 0.354 * sin(t * 0.16), z) for t in range(41)],
            0.061,
            EDGE,
        )
    hand = (-0.619, 0.376, 1.958) if k else (-0.554, 0.457, 1.906)
    other = (0.864, 1.04, 3.313) if k else (0.589, 0.542, 1.931)
    for s, h in [(-1, hand), (1, other)]:
        arm(c, s, (s * 0.467, 0, 2.93), h, True, 0.073)
    x, y, z = other
    delta = (0.052, 0.19, 0.495) if k else (0.52, 0.153, -0.086)

    def baton(t):
        return x + t * delta[0], y + t * delta[1], z + t * delta[2]

    c.loft(
        [
            (*baton(f), r)
            for f, r in [
                (-0.72, 0.067),
                (-0.68, 0.084),
                (-0.63, 0.085),
                (-0.59, 0.061),
                (0.911, 0.060),
                (0.948, 0.077),
                (1.02, 0.079),
                (1.04, 0.062),
            ]
        ],
        PAT,
        16,
    )
    x, y, z = hand
    c.line([(x - 0.096, y, 0.028), (x, y, z + 0.279)], 0.047, EDGE)
    c.line([(x - 0.26, y, z - 0.158), (x + 0.26, y, z - 0.158)], 0.049, EDGE)
    # Drapery follows the advancing knee. A closed section returns on the
    # underside of each fold. The high corner is over Kutuzov's left shoulder.
    from math import exp

    def drape(fn, count=72, height=48):
        rows = []
        for j in range(height + 1):
            t = j / height
            front = [fn(2 * i / count - 1, t) for i in range(count + 1)]
            rows.append(
                front + [(x, y - 0.032, z + 0.006) for x, y, z in reversed(front)]
            )
        c.skin(rows, PAT)
        c.line(rows[0][: count + 1], 0.016, PAT, 6)
        c.line(rows[-1][: count + 1], 0.019, PAT, 7)

    def cloth(u, t):
        crest = 1 - u * u
        if k:
            x = (0.607 + 0.09 * t) * u - 0.117 * t
            apex = 2.57 + 0.56 * u + 0.125 * u * u
            hem = 0.107 + 1.6 / (1 + exp(-5.3 * (u - 0.43))) + 0.09 * (1 - u)
            knee = exp(-(((u - 0.61) / 0.46) ** 2))
            line = t + 0.10 * sin(pi * t) * (crest - 0.39 * u)
            d = 0.40 * crest + 0.125 + 0.078 * u + (0.34 * knee + 0.09) * t
            angle = 10 * tau * line + 1.3 * u
            pleat = (sin(angle) + 0.39 * sin(2 * angle + 0.9)) * 0.05
            fan = 0.086 * cos(17 * u + 4.5 * sin(t * 3) + 2 * t)
            shift = 0.47
        else:
            x = (0.548 + 0.125 * t) * u + 0.028 * t
            apex = 2.089 + 0.198 * u + 0.125 * u * u
            hem = 0.081 + 0.93 / (1 + exp(5 * (u + 0.19))) + 0.08 * (1 + u)
            knee = exp(-(((u + 0.42) / 0.44) ** 2))
            line = t + 0.12 * abs(u - 0.2) * sin(pi * t)
            d = 0.395 * crest + 0.132 + 0.10 * u + (0.26 * knee + 0.033) * t
            angle = 6 * tau * line + 0.54 * u
            pleat = 0.058 * (sin(angle) + 0.34 * sin(2 * angle))
            fan = 0.061 * cos(16 * u - 3.1 * sin(3 * t) + 1.4 * t)
            shift = 0.316
        weight = 1 / (1 + exp(-11 * (t - shift + 0.1 * u)))
        z = apex + (hem - apex) * t + 0.041 * sin(13 * u + 2.7 * t) * t
        y = d + 0.115 * sin(pi * t) + pleat * (1 - weight) + fan * weight
        return x + 0.042 * sin(16 * u + 1.3 * t) * t, y, z

    drape(cloth)
    if k:

        def drop(u, t):
            x = 0.457 + 0.31 * (u + 1) + 0.143 * t + 0.056 * sin(8 * u - 1.6 * t)
            z = (
                3.186
                - 0.26 * (u + 1.0) * 0.5
                - t * (1.34 + 0.38 * u + 0.07 * cos(9 * u))
            )
            return x, 0.272 + 0.158 * u - 0.18 * t + 0.093 * sin(12 * u + 4 * t), z

        drape(drop, 38, 25)
    else:

        def shoulder(u, t):
            return (
                -0.488 + 0.105 * u - 0.156 * t,
                0.214 + 0.11 * cos(u * 3) - 0.22 * t + 0.044 * sin(7 * u + t),
                3.124 - 1.83 * t + 0.08 * u * t,
            )

        drape(shoulder, 28, 21)
    # The ceremonial collar, seams, ribbed waist and cuffs follow the coat.
    c.loft(
        [
            (0, 0.051, 3.019, 0.348, 0.281),
            (0, 0.063, 3.214, 0.238, 0.242),
            (0, 0.066, 3.264, 0.232, 0.228),
        ],
        PAT,
        24,
    )
    for i in range(5):
        c.line(
            [
                (
                    0.488 * cos(t * 0.084),
                    0.372 * sin(t * 0.084) + 0.054,
                    2.218 + 0.071 * i + 0.07 * cos(2 * t * 0.084 + i * 0.87),
                )
                for t in range(37)
            ],
            0.024,
            PAT,
        )
    for sx, sy, sz in (hand, other):
        c.boss(sx, sy, sz, 0.114, 0.122, 0.129, PAT, 17)

    # Groundward rear mantle with flared edges and a gathered neck.
    def back(u, t):
        return (
            0.55 * u + (0.17 * u - 0.079) * t,
            -0.197
            - (1 - u * u) * (0.16 + 0.27 * t)
            - 0.075 * sin(17 * u + 2 * t)
            + 0.024 * sin(28 * u - 3 * t),
            3.12 - t * (2.92 - 0.35 * abs(u) + 0.085 * sin(7 * u)) - 0.24 * u * u,
        )

    drape(back, 58, 29)
    # Bronze with worn highlights, not applied gold epaulettes.
    c.slots = [PAT if m == EDGE else m for m in c.slots]
    for i in range(12):
        c.line(
            [
                (-0.88, -0.36 + i * 0.05, 0.09),
                (-0.31, -0.42 + i * 0.05, 0.164),
                (0.69, -0.512 + i * 0.041, 0.076),
            ],
            0.079,
            PAT,
        )
    a, b = [f(q[2] for q in c.verts) for f in (min, max)]
    f = 4.1 / (b - a)
    c.verts = [(x * f, y * f, (z - a) * f) for x, y, z in c.verts]
    framed(name, c)


def eastern_image():
    """Separate pre-museum aedicule, interpreted from the historical plate published in 2016."""
    from cathedral import site

    c = Cast()
    w = framed("Tyurin", c)
    place("Tyurin", site, -31.005, 0, 0, rot=90)
    w.block(-1.32, 1.32, -0.34, 0.27, 4.0, 10.64, O)
    w.block(-1.26, 1.26, 0.27, 0.39, 4.34, 10.21, EDGE)
    w.block(-1.15, 1.15, 0.39, 0.412, 6.11, 9.98, "Gold")
    w.block(-1.02, 1.02, 0.413, 0.427, 6.29, 9.78, "Marble")

    # Polychrome inlay. The full-scale painting does not survive in the studied sources.
    def oval(x, z, a, h, m, y):
        c.boss(x, y, z, a, 0.008, h, m, 28)

    for x, z, h, k in [(-0.288, 8.52, 0.88, 0), (0.386, 7.86, 0.52, 1)]:
        y = 0.448 + k * 0.096
        oval(x, z, h * 0.78, h * 0.78, "Gold", y)
        oval(x, z - 0.066, h * 0.655, h * 0.68, "Oak", y + 0.012)
        if not k:
            w.plane(
                [
                    (-0.983, y + 0.013, 6.31),
                    (-0.95, y + 0.013, 8.4),
                    (-0.07, y + 0.013, 8.11),
                    (0.83, y + 0.013, 6.31),
                ],
                "Red",
            )
        else:
            w.block(0.041, 0.81, y, y + 0.014, 6.34, 7.65, S)
        oval(x, z - 0.124, h * 0.411, h * 0.535, "Step", y + 0.024)
        for side in (-1, 1):
            oval(x + side * 0.158 * h, z - 0.135, h * 0.085, h * 0.032, I, y + 0.04)
            tube(
                w,
                [
                    (x + side * h * a, y + 0.05, z - 0.04 + h * b)
                    for a, b in [(0.048, 0), (0.14, 0.013), (0.235, -0.01)]
                ],
                0.013,
                "Oak",
                6,
            )
        tube(
            w,
            [
                (x - h * 0.069, y + 0.049, z - 0.118),
                (x - 0.043, y + 0.062, z - 0.269 * h - 0.117),
                (x + h * 0.04, y + 0.062, z - 0.24 * h - 0.12),
            ],
            0.012,
            "Oak",
        )
        oval(x, z - 0.117 - 0.325 * h, h * 0.115, 0.019, "Red", y + 0.053)
    for i in (-1, 1):
        for x in (0.731, 1.153):
            w.block(i * x - 0.019, i * x + 0.019, 0.59, 0.63, 6.1, 10.19, EDGE)
        for z in (6.84, 8.97):
            w.block(-1.17, 1.17, 0.59, 0.63, z - 0.017, z + 0.017, EDGE)
        tube(
            w,
            [
                (i * 1.39, 0.24, 10.33),
                (i * 1.6, 0.59, 9.74),
                (i * 1.76, 1.08, 9.22),
                (i * 1.76, 1.08, 8.73),
            ],
            0.052,
            I,
        )
        c.boss(i * 1.76, 1.08, 8.535, 0.192, 0.192, 0.23, "Marble", 14)
        turned(w, i * 1.76, 1.08, [(8.71, 0.155), (8.766, 0.196), (8.84, 0.096)], I)
    for j in range(32):
        a, b = pi * j / 32, pi * (j + 1) / 32
        p = [
            (1.69 * cos(t), d, 10.19 + 1.52 * sin(t))
            for t, d in [(a, 0), (a, 1.42), (b, 1.42), (b, 0)]
        ]
        for q in (p, p[::-1]):
            w.plane(q, I)
    tube(
        w,
        [
            (1.7 * cos(t * pi / 32), 1.43, 10.18 + 1.52 * sin(t * pi / 32))
            for t in range(33)
        ],
        0.057,
        EDGE,
    )
    for i in range(16):
        t = (i + 0.5) * pi / 16
        tube(
            w,
            [
                (
                    1.51 * cos(t) + 0.15 * cos(j * 0.31),
                    1.41,
                    10.17 + 1.347 * sin(t) + 0.145 * sin(j * 0.31),
                )
                for j in range(21)
            ],
            0.024,
            "Gold",
            6,
        )
    c.line([(0, 1.1, 11.55), (0, 1.1, 7.41)], 0.014, EDGE)
    turned(w, 0, 1.1, [(7.24, 0.022), (7.32, 0.111), (7.49, 0.18), (7.54, 0.12)], EDGE)
    for i in range(36):
        a = i * tau / 36
        c.loft(
            [
                (0.13 * cos(a), 0.24, 12.88 + 0.13 * sin(a), 0.037),
                (0.86 * cos(a), 0.22, 12.88 + 0.82 * sin(a), 0.012),
            ],
            "Gold",
            5,
        )
    w.block(-1.023, 1.023, 0.39, 0.44, 4.5, 5.92, I)
    for i, text in enumerate(
        [
            "ВСЕ УПОВАНИЕ МОЕ",
            "НА ТЯ ВОЗЛАГАЮ",
            "МАТИ БОЖИЯ СОХРАНИ МЯ",
            "ПОД КРОВОМ ТВОИМ",
        ]
    ):
        letters.TEXT = [text]
        letters.WIDTH = [min(0.097 * len(text), 1.92)]
        c.stamp(letters.inscription(0), (0, 0.445, 5.55 - 0.24 * i), (1, 0.159, 0.158))
    w.block(-2.51, 2.51, -0.08, 2.67, -0.115, 0.137, "Step", True)
    for s in (-1, 1):
        for z in (0.24, 1.04):
            w.block(s * 2.35 - 0.056, s * 2.35 + 0.056, -0.05, 2.65, z, z + 0.08, I)
        for i in range(15):
            turned(
                w,
                s * 2.35,
                i * 0.185,
                [(0.18, 0.023), (1.1, 0.023), (1.16, 0.045), (1.254, 0.006)],
                I,
                7,
            )
        w.block(2.35 * s - 0.048, 2.35 * s + 0.048, 0, 2.66, 0.08, 1.17, I, True, False)


def portal_details():
    c = Cast()
    framed("PortalAngels", c)
    place("PortalAngels", frame_at_door, 0, 0.15, 9.96)
    for s in (-1, 1):
        a = figure(
            (-0.576, 0.44, 2.65),
            (0.563, 0.41, 2.65),
            beard=False,
            angel=True,
            yaw=0.4 * s,
        )
        relief(c, a, 0.86 * s, 1.32, turn=0.52 * s, lean=0.36 * s, depth=0.35)
    for s, rows in [
        (
            -1,
            [
                "ВЕЛИЧИТ ДУША МОЯ",
                "ГОСПОДА И ВОЗРАДОВАЛСЯ",
                "ДУХ МОЙ О БОЗЕ",
                "СПАСЕ МОЕМ",
            ],
        ),
        (1, ["СЕЙ БУДЕТ ВЕЛИКИЙ", "И СЫН ВЫШНЕГО", "НАРЕЧЕТСЯ"]),
    ]:
        c = Cast()
        key = "VerseFlank" + str(s + 1)
        w = framed(key, c)
        place(key, frame_at_door, s * 11.96, 0, 8.69)
        w.block(-1.097, 1.097, 0, 0.078, -0.68, 0.68, I)
        for i, text in enumerate(rows):
            letters.TEXT = [text]
            letters.WIDTH = [min(len(text) * 0.115, 2.06)]
            c.stamp(
                letters.inscription(0),
                (0, 0.08, (len(rows) * 0.5 - 0.5 - i) * 0.248),
                (1, 0.16, 0.17),
            )
