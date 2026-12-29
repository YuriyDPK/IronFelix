#pragma once
#include "print.hpp"

void title(double t)
{
    paint(0x141414);
    double u = ramp(20, 24, t);
    {
        Layer orbit(640, 336, -.52, .98 + .08 * u);
        for (int i = 0; i < 18; i++)
            ring(0x75614e, 0, 0, 385 + i * 4, 1, .15);
        ring(red, 0, 0, 379, 2, .27);
        rect(0x211c1a, -1300, -1090 + u * 50, 2600, 1000);
        rect(red, -1300, -88 + u * 50, 2600, 2, .35);
    }
    {
        Layer skyline(640, 694, 0, 1 + .05 * u);
        color(0x83705b, .24);
        cairo_scale(c, .72, .72);
        cairo_mask_surface(c, art->city.surface, -992, -696);
    }
    Layer lockup(640, 339, 0, 1.015 + .043 * u + .12 * (1 - out(20, 20.58, t)));
    int cuts[] = {0, 57, 195, 326, 466, 593, 705, 808, 868, 1000};
    for (int i = 0; i < 9; i++)
    {
        double dt = abs(4 - i) * .048;
        double p = out(19.84 + dt, 20.46 + dt, t);
        double d = (1 - p) * (i % 2 ? 460 : -460);
        Layer sort(-500 + d * .51, -145 + d);
        if (i == 4 || i == 5)
        {
            Path edge = {{593, 98}, {625, 0}, {705, 0}, {705, 240}, {593, 240}};
            if (i == 4)
                edge = {{466, 0}, {624, 0}, {593, 98}, {593, 240}, {466, 240}};
            path(edge);
        }
        else
            cairo_rectangle(c, cuts[i], 0, cuts[i + 1] - cuts[i], 240);
        cairo_clip(c);
        art->logo.show(0, 0, 1000, p);
    }
    double p = out(20.37, 21.04, t);
    if (p > 0)
    {
        Layer clip;
        cairo_rectangle(c, -500 * p, 116, 1000 * p, 60);
        cairo_clip(c);
        label("PETROGRAD · 1917–1920", 0, 147 + 34 * (1 - p), 23, paper, 8.5);
        rect(red, -500, 136, 208, 4);
        rect(red, 292, 136, 208, 4);
    }
}
