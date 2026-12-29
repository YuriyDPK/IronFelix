#pragma once
#include "print.hpp"

void wheel(double x, double y, double r, double angle, int spokes, Ink ink)
{
    Layer shaft(x, y, angle);
    ring(ink, 0, 0, r, r * .12);
    ring(paper, 0, 0, r * .98, r * .015);
    for (int i = 0; i < spokes; i++)
    {
        double a = i * tau / spokes;
        line(ink, {0, 0}, polar(a, r * .96), r * .098);
        line(paper, polar(a - .06, r * .55), polar(a - .04, r * .91), r * .012, .6);
    }
    disk(ink, 0, 0, r * .24);
    ring(paper, 0, 0, r * .21, 2.1);
    disk(paper, 0, 0, r * .077);
    disk(black, 0, 0, r * .045);
}
void newspaper()
{
    // Each column is a rhythm of short strokes. Only the display type is set.
    rect(black, 10, 15, 638, 824, .65);
    rect(paper, 0, 0, 635, 824);
    rect(black, 25, 24, 585, 3);
    label("ИЗВѢСТІЯ", 317, 112, 102, black, 4, "Times New Roman");
    rect(black, 25, 127, 585, 6);
    label("ПЕТРОГРАДЪ", 317, 161, 22, black, 7, "Times New Roman");
    label("1917", 28, 161, 23, black, 0, "Times New Roman");
    rect(black, 25, 174, 585, 2);
    label("РЕВОЛЮЦІЯ", 317, 254, 80, black, 2, "Times New Roman");
    mt19937 gen(913);
    for (int col = 0; col < 4; col++)
    {
        int dx = 25 + 149 * col;
        if (col)
            rect(black, dx - 8, 280, 1, 508);
        for (int j = 0; j < 68; j++)
        {
            if (col == 1 && j < 21)
                continue;
            double y = 280 + j * 7.5;
            if (j % 18 == 0)
                rect(black, dx, y, 136, 6);
            else
                for (int i = 0; i < 33; i++)
                {
                    if (gen() % 9 == 0)
                        continue;
                    rect(black, dx + 4 * i, y + (gen() % 3) * .65, 3 + gen() % 2, 2.4 + gen() % 3, .91);
                }
        }
    }
    disk(red, 241, 354, 66);
    art->eagle.show(157, 309, 170);
}
void printing(double t)
{
    double u = t - 8;
    paint(red);
    Layer press(598, 360, -.14 + .09 * u, 1 + .07 * u);
    for (int i = 0; i < 8; i++)
    {
        Layer l(-510 + i * 224, 0, .54);
        rect(i % 2 ? wine : black, -94, -1200, 137, 2400);
    }
    disk(paper, -160, -30, 482);
    ring(paper, -160, -30, 496, 3);
    {
        Layer machine(-682, -204, 0, .98);
        cairo_rectangle(c, 0, 0, 1122, 720);
        cairo_clip(c);
        art->press.show(0, -698, 1122);
    }
    {
        Layer background(-527, 181);
        cairo_scale(c, .61, 1);
        disk(paper, 0, 0, 226);
        wheel(0, 0, 226, -u * 3.1, 6, black);
    }
    {
        Layer sheet(488 - 412 * out(7.86, 8.74, t), 470 - 695 * out(7.84, 8.86, t) - 92 * u, .52 - .17 * u,
                    .97);
        newspaper();
    }
    {
        Layer crank(-405, 237);
        cairo_scale(c, .88, 1);
        double a = 1.86 * u;
        for (int i = 0; i < 26; i++)
        {
            Layer tooth(0, 0, a + i * tau / 26);
            rect(black, 288, -23, 54, 46);
        }
        wheel(0, 0, 278, a, 8, black);
        ring(red, 0, 0, 246, 7);
        ring(paper, 0, 0, 286, 2);
    }
}
void banner(double x, double y, double scale, double angle, double t, Ink k)
{
    Layer staff(x, y, angle, scale);
    rect(black, -7, -12, 14, 850);
    rect(paper, -5, -10, 2, 830);
    poly(black, {{0, -36}, {-12, -11}, {12, -11}});
    auto fabric = [&](double u, double v)
    {
        double phase = u * 8.6 - t * 5 + v * .63;
        double lift = sin(phase) + .36 * sin(phase * 1.7);
        return P{-u * 446 + u * 18 * sin(phase), v * (193 - 22 * u) + u * (lift * 32 - 44)};
    };
    for (int j = 0; j < 72; j++)
    {
        double a = j / 72., b = (j + 1.24) / 72.;
        Ink shade = mix(k, black, .15 * (1 + sin(a * 8.6 - t * 5 + .5)));
        poly(shade, {fabric(a, 0), fabric(b, 0), fabric(b, 1), fabric(a, 1)});
        if (j > 2)
            line(paper, fabric(a, .945), fabric(b, .945), 1, .48);
    }
}
void smokestacks(double t)
{
    for (int i = 0; i < 10; i++)
    {
        double h = 135 + (i * 61) % 235;
        Layer tower(i * 192 - 290 - (t - 9) * 38, 537);
        poly(black, {{-24, 0}, {-12, -h}, {11, -h}, {23, 0}});
        rect(black, -16, -h - 9, 32, 14);
        rect(wine, -9, -h + 6, 5, h - 10);
        for (int j = 1; j <= 6; j++)
            rect(paper, -11, -h + 12 * j, 21, 2, .75);
        double run = 290 + 28 * sin(i + t * 2);
        poly(black, {{-8, -h - 14}, {-run, -h - 100}, {-run - 160, -h - 190}, {3, -h - 21}}, .24);
        for (int j = 0; j < 3; j++)
        {
            Layer bay(-70 + 64 * j, -60);
            poly(black, {{0, 0}, {65, -31}, {65, 250}, {0, 250}});
            for (int q = 0; q < 5; q++)
                rect(paper, 6 + 12 * q, 3, 7, 23, .68);
        }
    }
}
void procession(double t)
{
    double u = t - 9;
    paint(paper);
    {
        Layer far(640, 350, -.08);
        for (int i = -3; i <= 4; i++)
        {
            Layer ray(260, 30, -.34 + i * .31 + .045 * u);
            poly(i % 2 ? red : wine, {{0, 0}, {-1340, -410}, {-1340, -158}}, i % 2 ? .94 : .8);
        }
    }
    art->city.show(-34 - 18 * u, -20, 1500, .52);
    smokestacks(t);
    banner(665 + 44 * u, 155, .63, -.18, t + .3, wine);
    banner(285 + 88 * u, 110, .97, -.24, t + .8, red);
    banner(647 + 111 * u, 68, 1.14, -.27, t, red);
    banner(1107 + 59 * u, 250, .66, -.32, t + 1.4, wine);
    {
        Layer band(0, 562, -.09);
        rect(red, -40, 0, 1500, 300);
        rect(paper, -40, 13, 1500, 7);
    }
    {
        Layer crowd(-447 + 40 * u, 135 - 22 * u + .9 * cos(u * 9), -.045, .70 + .013 * u);
        art->crowd.show(0, 0, 1536);
    }
    {
        Layer road(0, 684, -.1);
        rect(black, -50, -15, 1560, 350);
        rect(red, 0, -12, 1600, 12);
        rect(red, 0, 45, 1600, 4);
        rect(paper, 0, 20, 1600, 7);
        double progress = out(9.71, 12.58, t);
        double x = -714 + 1475 * progress;
        Layer car(x, -329 + 1.9 * sin(u * 31), 0, .475);
        cairo_rectangle(c, 0, 0, 1122, 690);
        cairo_clip(c);
        art->press.show(0, 0, 1122);
        for (double center : {198, 854})
        {
            Layer hub(center, 554);
            cairo_scale(c, .94, 1);
            disk(paper, 0, 0, 77);
            wheel(0, 0, 77, x / (.475 * 107), 12, black);
        }
    }
}
