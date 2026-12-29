#pragma once
#include "print.hpp"

void guilloche(double t)
{
    Layer coin(640, 334, -.027 * t, .93 + t * .025);
    for (int i = 0; i < 180; i++)
    {
        double a = i * tau / 180;
        line(wine, polar(a, 249), polar(a, i % 5 ? 495 : 900), i % 5 ? .7 : 1.9, i % 5 ? .18 : .24);
    }
    for (int i = 0; i < 11; i++)
    {
        for (int j = 0; j <= 1280; j++)
        {
            double a = tau * j / 1280;
            P p = polar(a, 295 + 23 * sin(42 * a + i * .36 + t * .24) + 5 * cos(84 * a));
            if (!j)
                cairo_move_to(c, p.x, p.y);
            else
                cairo_line_to(c, p.x, p.y);
        }
        stroke(wine, .72, .44);
    }
    for (double r : {255, 259, 266, 326, 328, 336})
        ring(wine, 0, 0, r, r == 259 ? 3 : 1, .55);
    for (int i = 0; i < 120; i++)
    {
        P p = polar(tau * i / 120, 332);
        disk(wine, p.x, p.y, i % 3 ? 1 : 2, .62);
    }
}

void silhouettes(double t)
{
    for (int side : {-1, 1})
    {
        Layer edge(640 + side * (600 - 100 * ease(2.4, 4, t)), 726, .18 * side, .88);
        cairo_scale(c, -side, 1);
        for (int j = 0; j < 2; j++)
        {
            Layer man(-128 + j * 138, 0, -.08 + j * .14, 1.35 - j * .39);
            poly(black, {{-118, 0},
                         {-93, -124},
                         {-35, -157},
                         {-38, -227},
                         {31, -230},
                         {36, -195},
                         {51, -178},
                         {37, -177},
                         {35, -143},
                         {12, -140},
                         {22, -128},
                         {73, -95},
                         {107, 0}});
            rect(black, -65, -233, 125, 11);
            poly(black, {{-37, -231}, {-50, -315}, {44, -315}, {32, -231}});
            poly(paper, {{-17, -146}, {25, -124}, {32, -66}});
            line(paper, {-43, -244}, {34, -244}, 2);
        }
    }
}

using Cracks = vector<Path>;
Cracks fractures()
{
    mt19937 gen(1905);
    Cracks splits(23);
    for (int i = 0; i < int(splits.size()); i++)
    {
        auto &vein = splits[i];
        double a = (i + (gen() % 81) * .006) * tau / splits.size();
        vein.push_back({640, 352});
        for (int j = 1; j <= 15; j++)
        {
            double r = j * j * 3.9 + 10 * j;
            vein.push_back(vein[0] + polar(a + (int(gen() % 101) - 50) * .0014, r));
        }
    }
    return splits;
}
const auto cracks = fractures();

void empire(double t)
{
    paint(mix(grey, paper, ease(0, 2.7, t)));
    guilloche(t);
    double width = 1285 + 27 * t, base = 593 + 6 * t;
    double left = 640 - width / 2, scale = width / art->city.w;
    // The shore and its reflection separate as the lens pushes in.
    {
        Layer shore(left, base - 696 * scale);
        cairo_rectangle(c, 0, 0, width, 696 * scale);
        cairo_clip(c);
        art->city.show(0, 0, width, .74 * ease(.32, 1.94, t));
    }
    {
        Layer water(0, base);
        rect(wine, 0, 0, 1280, 220, .15);
        for (int i = 0; i < 22; i++)
        {
            Layer slice;
            cairo_rectangle(c, 0, 6 * i, 1280, 6.1);
            cairo_clip(c);
            art->city.show(left + sin(2.8 * t + i * 1.25) * i * 1.26, -696 * 1.45, width, .7,
                           art->city.h * 1.45);
        }
    }
    double size = 634 + 44 * t + 41 * ease(2.8, 4, t);
    {
        Layer medal(640, 332);
        disk(paper, 0, 0, size * .312, .95);
        ring(wine, 0, 0, size * .312, 2, .56);
        art->eagle.show(-size * .5, -size / 3, size, ease(.28, 1.52, t));
    }
    if (t > 2.42)
    {
        Layer l(0, 321 * (1 - ease(2.42, 4, t)));
        silhouettes(t);
    }
    for (size_t i = 0; i < cracks.size(); i++)
    {
        const auto &vein = cracks[i];
        double phase = (i * 17 % 23) / 23.;
        double time = ramp(2.45 + phase * 1.39, 3.8 + phase * .31, t);
        double n = time * (i % 3 ? 6 : 14);
        for (int j = 1; j <= ceil(n); j++)
        {
            P a = vein[j - 1], b = a + (vein[j] - a) * sat(n - j + 1);
            double w = (.6 + time * 3.4) * (1 - j * .055) * (i % 3 ? .55 : 1.);
            line(paper, a, b, w + 1, .88);
            line(i % 2 ? wine : red, a, b, w);
        }
    }
}

void smash(double t)
{
    // Split the actual final impression along its veins. Inner and outer
    // wedges have independent spin, distance to camera and ballistic fall.
    static Plate plate(W, H);
    static bool ready = false;
    if (!ready)
    {
        auto old = c;
        c = cairo_create(plate.surface);
        cairo_scale(c, px, px);
        empire(4);
        cairo_destroy(c);
        c = old;
        ready = true;
    }
    double v = t - 4;
    for (int row = 1; row >= 0; row--)
        for (unsigned i = 0; i < cracks.size(); i++)
        {
            auto &a = cracks[i];
            auto &b = cracks[(i + 1) % cracks.size()];
            double speed = .66 + (17 * i % 13) * .062 + row * .16;
            double m = out(0, 1.74, v) * speed;
            double z = 1. / max(.17, 1 - v * (.31 + .048 * (i % 7)));
            int first = row ? 7 : 0, last = row ? 15 : 7;
            Path shape;
            for (int j = first; j <= last; j++)
                shape.push_back(a[j]);
            for (int j = last; j >= first; j--)
                shape.push_back(b[j]);
            P origin = {640, 352}, pivot = (a[row ? 10 : 4] + b[row ? 10 : 4]) * .5;
            P disp = (pivot - origin) * (m * (row ? 1.4 : 2.55));
            P p = origin + (pivot + disp - origin) * z;
            p.y += v * v * 142 - v * 105;
            Layer shard(p.x, p.y, v * (i % 2 ? -1 : 1) * (.16 + .11 * (i % 5)), z);
            cairo_scale(c, cos(v * (i % 6 + 1) * .83) + .001, 1);
            cairo_translate(c, -pivot.x, -pivot.y);
            path(shape);
            cairo_clip(c);
            plate.show(0, 0, 1280);
            paint(i % 4 ? red : black, ease(.21 + .08 * (i % 5), 1.2, v) * .96);
        }
}

void strike(double t)
{
    double v = t - 4, push = ease(5.34, 7.99, t);
    if (v >= 0)
    {
        paint(black);
        Layer camera(640 + sin(52 * v) * 23 * exp(-6 * v), 352 + cos(61 * v) * 20 * exp(-7 * v),
                     .072 * sin(21 * v) * exp(-4 * v) - push * .39, 1 + .07 * v + push * 2.7);
        // Alternating wedges open from the same vanishing point as the fist.
        for (int i = 0; i < 31; i++)
        {
            double a = i * tau / 31 + .16 * push;
            auto edge = [&](double r, double u) { return polar(a + u, r); };
            double d = 18 + 70 * (i % 4);
            Ink k = i % 4 == 0 ? paper : i % 3 == 0 ? wine : i % 2 ? red : 0x282425;
            poly(k, {edge(d, .08), edge(1300, 0), edge(1300, .196)}, .93);
            if (i % 3 == 1)
                line(paper, edge(268, .14), edge(1200, .132), 2.2);
        }
        disk(black, 0, 0, 259 + 28 * v);
        ring(paper, 0, 0, 270 + 28 * v, 3);
        ring(red, 0, 0, 295 + 28 * v, 14);
        cairo_translate(c, -640, -352);
        if (v < 1.92)
            smash(t);
    }
    else
        empire(t);
    if (t >= 3.76)
    {
        double enter = ramp(3.76, 4.07, t);
        double glide = out(4.05, 5.4, t);
        double drift = ease(5.6, 7.74, t);
        double h = 875 * (1 - enter * enter) + 70 + sin(18 * v) * 38 * exp(-max(0., v) * 4) + 38 * glide;
        double x = 595 + .55 * h - 85 * glide - 1040 * drift;
        Layer arm(x, h - 620 * drift, -.5 + .13 * glide - .46 * drift, .58 + .075 * glide + drift * 1.55);
        color(paper);
        cairo_mask_surface(c, art->fist.surface, -528, -9);
        art->fist.show(-512, 0, 1024);
    }
    if (v >= 0 && v < .17)
        paint(paper, .78 * (1 - ramp(0, .17, v)));
}
