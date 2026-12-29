#pragma once
#include "print.hpp"

void cubic(Path &pts, P b, P c, P d)
{
    auto a = pts.back();
    for (int i = 1; i <= 35; i++)
    {
        double t = i / 35., s = 1 - t;
        pts.push_back(a * (s * s * s) + b * (3 * s * s * t) + c * (3 * s * t * t) + d * (t * t * t));
    }
}

Path sickle()
{
    Path p = {{-66, -275}};
    cubic(p, {208, -205}, {279, 50}, {135, 181});
    cubic(p, {32, 275}, {-75, 221}, {-121, 188});
    p.insert(p.end(), {{-144, 205},
                       {-153, 200},
                       {-218, 267},
                       {-251, 238},
                       {-182, 166},
                       {-185, 155},
                       {-163, 132},
                       {-211, 63},
                       {-181, 39}});
    cubic(p, {-57, 186}, {53, 171}, {114, 81});
    cubic(p, {179, -23}, {112, -198}, {-66, -275});
    return p;
}
const Path hammer = {{-230, -83}, {-81, -232}, {20, -211},  {-75, -115},
                     {245, 194},  {193, 247},  {-119, -70}, {-176, -13}};

struct Camera
{
    double yaw, pitch, roll, scale, shake;
    P project(P p, double z)
    {
        double x = p.x * cos(yaw) + sin(yaw) * z, d = z * cos(yaw) - sin(yaw) * p.x;
        double y = p.y * cos(pitch) - d * sin(pitch);
        d = d * cos(pitch) + p.y * sin(pitch);
        return P{640, 341 + shake} + P{x, y}.rot(roll) * (scale * 1240 / (1240 - d));
    }
    Path face(const Path &pts, double depth)
    {
        Path v;
        for (auto p : pts)
            v.push_back(project(p, depth));
        return v;
    }
    void relief(const Path &contour, P offset, double spin, double z, double light)
    {
        Path plane;
        for (P p : contour)
            plane.push_back(p.rot(spin) + offset);
        auto front = face(plane, z), rear = face(plane, z - 47);
        poly(black, rear);
        for (size_t i = 0; i < front.size(); i++)
        {
            int j = (i + 1) % front.size();
            P n = front[j] - front[i];
            double strength = .5 + .5 * (n.x - .6 * n.y) / max(1., hypot(n.x, n.y));
            path({front[i], front[j], rear[j], rear[i]});
            auto k = mix(0x26171a, 0x96402b, sat(strength));
            color(k);
            cairo_fill_preserve(c);
            stroke(k, .8);
        }
        path(front);
        color(mix(0xd0a47a, 0xf6e6c6, light));
        cairo_fill_preserve(c);
        stroke(black, 3.8);
        Layer cut;
        path(front);
        cairo_clip(c);
        // Hard edge of a strip light travelling across the two castings.
        Layer slit(640, 350, -.63);
        double x = -690 + 1500 * light;
        rect(paper, x - 150, -810, 192, 1620, .52);
        for (int i = 0; i < 18; i++)
            rect(wine, x - 140 + i * 6, -810, 1, 1620, .18);
    }
};
void emblem(double t)
{
    static auto blade = sickle();
    double u = ramp(12, 16, t), p = ease(12.1, 14.06, t), q = max(0., t - 14.);
    Camera cam{-.88 + 1.23 * out(12, 15.87, t), .27 - .42 * u, -.31 * (1 - p) + .035 * sin(4 * q),
               .79 + .15 * u + .105 * out(13.89, 14.26, t) + .53 * ease(15.42, 16.18, t),
               11 * sin(41 * q) * exp(-9 * q)};
    paint(wine);
    for (int i = 0; i < 30; i++)
    {
        double a = i * tau / 30 + .42 * u - .51 * (1 - p);
        Path ray = {{0, 0}, polar(a, 2050), polar(a + .158, 2050)};
        poly(i % 2 ? red : 0x9b1920, cam.face(ray, -340));
        if (i % 3 == 0)
            line(paper, cam.project({0, 0}, -340), cam.project(polar(a + .184, 2100), -340), 1.5, .57);
    }
    auto circle = [&](double radius, double z, Ink k, double w)
    {
        Path pts;
        for (int j = 0; j < 180; j++)
            pts.push_back(polar(j * tau / 180, radius));
        path(cam.face(pts, z));
        if (w)
            stroke(k, w);
        else
            fill(k);
    };
    circle(355, -152, black, 0);
    circle(345, -152, red, 4);
    circle(369, -164, paper, 3);
    circle(401, -195, black, 8);
    for (int i = 0; i < 80; i++)
    {
        double a = i * tau / 80 - .82 * u;
        line(paper, cam.project(polar(a, 382), -190), cam.project(polar(a, i % 5 ? 389 : 410), -190), 1.6,
             .81);
    }
    for (int i = 0; i < 3; i++)
    {
        double phase = (q - .06 * i) * 1.6;
        if (phase > 0 && phase < 1)
            circle(310 + 450 * phase, -123, i ? black : paper, 12 * (1 - phase));
    }
    art->city.show(-60 - 147 * u, 141 + 72 * u, 1590, .92);
    double h = 1 - ease(11.69, 14, t), s = 1 - ease(11.89, 14, t);
    double arc = sin(h * pi);
    cam.relief(hammer, {638 * h - 38 * arc, -186 * h - 26 * arc}, 1.7 * h - arc * .36, -22 + 240 * arc,
               ease(13, 14.78, t));
    cam.relief(blade, {-745 * s + 140 * arc, 180 * s + 72 * arc}, -2 * s + .34 * arc, 34 + 274 * arc,
               ease(13.45, 15.38, t));
}
