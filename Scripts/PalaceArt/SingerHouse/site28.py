from math import *
from fabric import span


def ue(p, z=0):
    x, y = p[0] - 200, p[1] - 26
    a = radians(13.3)
    return [100 * (-sin(a) * x - cos(a) * y), 100 * (cos(a) * x - sin(a) * y), 100 * z]


def site(a, b):
    angle = atan2(b[1] - a[1], b[0] - a[0])
    c, s = cos(angle), sin(angle)

    def local(p):
        x, y = p[0] - a[0], p[1] - a[1]
        return (x * c + y * s, -x * s + y * c)

    return (
        dict(
            pivot_cm=ue(a),
            yaw=degrees(angle) + 103.3,
            edge_cm=[ue(a), ue(b)],
            width_m=span(a, b),
        ),
        local,
    )


def transform(row, p):
    a = radians(row["yaw"])
    x, y, z = p
    return [
        b + 100 * v
        for b, v in zip(
            row["pivot_cm"], [x * cos(a) - y * sin(a), x * sin(a) + y * cos(a), z]
        )
    ]
