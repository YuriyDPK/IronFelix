#include "empire.hpp"
#include "march.hpp"
#include "emblem.hpp"

// A strip crosses the whole gate at the cut. Its width and direction
// vary independently of the adjacent shots.
void shutter(double t, double cut, double duration, double angle, Ink ink, Ink trim)
{
    if (abs(t - cut) > duration)
        return;
    double x = ((t - cut) / duration) * 2040.;
    Layer sweep(640, 360, angle);
    rect(ink, x - 820, -1300, 1640, 2600);
    rect(trim, x + 800, -1300, 29, 2600);
    rect(ink, x + 850, -1300, 38, 2600);
    rect(trim, x - 909, -1300, 71, 2600);
    rect(ink, x - 927, -1300, 10, 2600);
}
void flythrough(double t)
{
    if (t < 6.12 || t >= 8.22)
        return;
    double v = (t - 6.12) / 2.1;
    Layer tunnel(785 - 146 * v, 347, -.36 + v * .67);
    for (int i = 0; i < 23; i++)
    {
        double d = 1.13 - v * 1.19 + i * .019;
        if (d < .02)
            continue;
        Layer wedge(0, 0, (i * 13 % 23) * tau / 23 + .31 * v, 1 / d);
        double r = 88 + ((i * 37) % 140);
        Ink k = i % 4 == 0 ? paper : i % 3 == 0 ? wine : i % 2 ? red : 0x241d1c;
        double n = out(0, .61, v);
        poly(k, {{r + 1100 * (1 - n), 0}, {1240, -182}, {1240, 188}}, n);
        if (i % 3 == 0)
            line(red, {r + 70 + 900 * (1 - n), 0}, {1150, 18}, 5, n);
    }
    if (v > .28)
    {
        double radius = 210 * out(.28, .65, v) * (1 + 2 * ease(.62, 1, v));
        ring(red, 0, 0, radius, 13);
        ring(paper, 0, 0, radius + 17, 3, ease(.28, .44, v));
        wheel(0, 0, radius * .92, 4 * v, 8, red);
    }
}
void reel(double t)
{
    if (t < 8)
        strike(t);
    else if (t < 9.43)
        printing(t);
    else if (t < 12)
        procession(t);
    else
        emblem(t);
}
void transitions(double t)
{
    // Match cut through the hub of the press, then a banner.
    if (t < 8)
        flythrough(t);
    if (abs(t - 8) < .29)
    {
        double r = 1040 * pow(1 - abs(t - 8) / .29, 2.1);
        disk(black, 640, 360, r);
        ring(red, 640, 360, r + 9, 17);
        ring(black, 640, 360, r + 30, 8);
    }
    shutter(t, 9.43, .30, -.38, wine, red);
    if (abs(t - 12) < .39)
    {
        // Fanning wedges close on the city and open behind the new sun.
        double n = ease(.39, .025, abs(t - 12));
        Layer iris(640, 342, (t - 12) * .97);
        for (int i = 0; i < 16; i++)
        {
            double a = tau * i / 16, span = (tau / 16 + .01) * n;
            poly(i % 2 ? black : wine, {{0, 0}, polar(a, 960), polar(a + span, 960)});
        }
        disk(black, 0, 0, 178 * n);
    }
    if (abs(t - 15.93) < .45)
    {
        Layer cuts(640, 360, -.62);
        for (int i = -4; i <= 4; i++)
        {
            Layer strip(0, 164 * i);
            double off = (t - 15.93) * (i % 2 ? -1 : 1) * 5200. + (i % 3) * 49;
            rect(i % 3 ? red : black, off - 901, -83, 1802, 166);
            rect(wine, off - 879, -81, 14, 164);
        }
    }
    if (abs(t - 19.96) < .31)
    {
        Layer chase(640, 360, -.62);
        double h = 751 * ease(.026, .31, abs(t - 19.96));
        rect(black, -1300, h - 2, 2600, 900);
        rect(black, -1300, -898 - h, 2600, 900);
        rect(red, -1300, h - 8, 2600, 15);
    }
}
