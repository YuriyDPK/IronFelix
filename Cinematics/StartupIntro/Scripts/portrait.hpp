#pragma once
#include "print.hpp"

struct Bust
{
    struct Vertex
    {
        float x, y, z, nx, ny, nz, u, v;
    };
    using Triangle = array<Vertex, 3>;
    vector<Triangle> triangles;
    Plate albedo{
        "RawAssets/Characters/Dzerzhinsky/Meshy_AI_The_Iron_Commissar_20261218_animate.fbm/texture_0.png"};
    Bust()
    {
        ifstream file(string(cache) + "bust.bin", ios::binary);
        Triangle tri;
        while (file.read(reinterpret_cast<char *>(&tri), sizeof(tri)))
            triangles.push_back(tri);
        if (triangles.empty())
            throw runtime_error("Run bust.py in Blender first");
    }
    void render(Plate &layer, double t)
    {
        // Camera orbit, perspective-correct UVs and a depth buffer, with
        // stepped shadow plates and a diagonal engraving screen.
        double u = ramp(15.85, 20.13, t), yaw = -.61 + .56 * out(0, 1.3, u);
        double cs = cos(yaw), sn = sin(yaw), focal = px * 2050;
        double distance = 1.24 - .48 * u - .21 * ease(.76, 1, u);
        double cx = px * (711 - 70 * u), cy = px * (304 + 43 * u);
        vector<float> depth(W * H, 0);
        auto dst = layer.data(), tex = albedo.data();
        for (auto tri : triangles)
        {
            for (auto &v : tri)
            {
                double x = v.x, y = v.y + .065, nx = v.nx;
                double h = v.z;
                v.z = 1. / (distance + x * sn + y * cs);
                v.x = cx + (x * cs - y * sn) * focal * v.z;
                v.y = cy - (h - 1.752) * focal * v.z;
                v.u *= v.z;
                v.v *= v.z;
                v.nx = cs * nx - sn * v.ny;
                v.ny = sn * nx + cs * v.ny;
            }
            auto [a, b, d] = tri;
            int x0 = max(0, int(min({a.x, b.x, d.x}))), x1 = min(W - 1, int(max({a.x, b.x, d.x})));
            int y0 = max(0, int(min({a.y, b.y, d.y}))), y1 = min(H - 1, int(max({a.y, b.y, d.y})));
            double det = (b.x - a.x) * (d.y - a.y) - (b.y - a.y) * (d.x - a.x);
            if (abs(det) < 1e-6)
                continue;
            for (int y = y0; y <= y1; y++)
                for (int x = x0; x <= x1; x++)
                {
                    double dx = x + .5 - a.x, dy = y + .5 - a.y;
                    float j = (dx * (d.y - a.y) - dy * (d.x - a.x)) / det;
                    float k = (dy * (b.x - a.x) - dx * (b.y - a.y)) / det, i = 1 - j - k;
                    if (min({i, j, k}) < 0)
                        continue;
                    int idx = y * W + x;
                    float z = i * a.z + j * b.z + k * d.z;
                    if (z <= depth[idx])
                        continue;
                    depth[idx] = z;
                    int tx = clamp(int((i * a.u + j * b.u + k * d.u) / z * albedo.w), 0, albedo.w - 1);
                    int ty = clamp(int((1 - (i * a.v + j * b.v + k * d.v) / z) * albedo.h), 0, albedo.h - 1);
                    Ink p = tex[ty * albedo.w + tx];
                    double base = ((p >> 16 & 255) * .45 + (p >> 8 & 255) * .44 + (p & 255) * .11) / 255.;
                    double nx = i * a.nx + j * b.nx + k * d.nx, ny = i * a.ny + j * b.ny + k * d.ny,
                           nz = i * a.nz + j * b.nz + k * d.nz;
                    double key = -.67 * nx - .5 * ny + .55 * nz;
                    double rim = .95 * nx + .32 * ny + .16 * nz;
                    double level =
                        base * (.46 + .76 * max(0., key)) + .17 * max(0., key) + .33 * ease(.66, 1, rim);
                    double hatch = sin((x * .84 + y * .56) * 1.54 / px) * .074;
                    double val = level + hatch;
                    Ink ink = mix(0x111112, 0x842124, ease(.28, .35, val));
                    ink = mix(ink, 0xc58a68, ease(.43, .48, val));
                    ink = mix(ink, 0xf2deb3, ease(.58, .65, val));
                    dst[idx] = ink | 0xff000000;
                }
        }
        cairo_surface_mark_dirty(layer.surface);
    }
};

void portrait(double t)
{
    static Bust model;
    Plate image(W, H);
    model.render(image, t);
    double u = ramp(15.8, 20.1, t);
    paint(black);
    {
        Layer l(640, 360, -.62);
        rect(wine, -1200, -620, 2400, 600);
        rect(paper, -1200, -360 + 120 * u, 2400, 330);
        for (int i = 0; i < 32; i++)
            line(black, {-1200., -356. + i * 5.5 + 120 * u}, {1200., -356. + i * 5.5 + 120 * u}, 1, .46);
        rect(red, -1200, 12, 2400, 38);
    }
    double r = 290 + 125 * u;
    disk(red, 690 - u * 90, 319, r);
    ring(paper, 690 - u * 90, 319, r + 9, 1.5, .9);
    ring(black, 690 - u * 90, 319, r - 13, 1.5, .6);
    {
        Layer l(145 - u * 95, 341);
        art->city.show(-200, -82, 1590, .76);
    }
    // The ink is printed in five diagonally cut passes, with a red underlay.
    for (int pass = 0; pass < 2; pass++)
    {
        Layer sweep;
        cairo_translate(c, 640, 360);
        cairo_rotate(c, -.62);
        for (int i = -3; i <= 3; i++)
        {
            double q = out(15.95 + .13 * (abs(i) + pass), 17.02 + .18 * (abs(i) + pass), t);
            double off = (1 - q) * 1700 * (i % 2 ? -1 : 1);
            cairo_rectangle(c, -850 + off, i * 165. - 83, 1700, 167);
        }
        cairo_clip(c);
        cairo_rotate(c, .62);
        cairo_translate(c, -640, -360);
        if (!pass)
        {
            color(0xcd2724);
            cairo_scale(c, 1 / px, 1 / px);
            cairo_mask_surface(c, image.surface, (-22 + 18 * u) * px, 3 * px);
        }
        else
            image.show(0, 0, 1280);
    }
    {
        Layer l(640, 360, -.62);
        rect(black, -1300, 360 - 65 * u, 2600, 580);
        rect(red, -1300, 350 - 65 * u, 2600, 7);
        rect(paper, -1300, 384 - 65 * u, 2600, 3, .8);
        rect(black, -1300, -940, 2600, 580 + 55 * u);
        rect(red, -1300, -374 + 55 * u, 2600, 24);
    }
}
