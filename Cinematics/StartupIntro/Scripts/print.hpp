#pragma once
#include <cairo.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

using namespace std;
using Ink = unsigned;
constexpr Ink black = 0x141414, red = 0xb51d24, wine = 0x671519, paper = 0xe5d5b5, grey = 0x77736d;
constexpr double pi = M_PI, tau = 2 * pi;
constexpr auto cache = "Saved/StartupIntro/";
const string assets = "Cinematics/StartupIntro/Assets/Graphics/";
int W = 1280, H = 720;
double px = 1;
cairo_t *c;
double sat(double u)
{
    return clamp(u, 0., 1.);
}
double ramp(double a, double b, double t)
{
    return sat((t - a) / (b - a));
}
double ease(double a, double b, double t)
{
    double u = ramp(a, b, t);
    return u * u * (3 - 2 * u);
}
double out(double a, double b, double t)
{
    return 1 - pow(1 - ramp(a, b, t), 3);
}
Ink mix(Ink a, Ink b, double t)
{
    auto chan = [&](int i) { return int(((a >> i) & 255) * (1 - t) + ((b >> i) & 255) * t + .5) << i; };
    return chan(16) | chan(8) | chan(0);
}
struct P
{
    double x, y;
    P operator+(P b) const { return {x + b.x, y + b.y}; }
    P operator-(P b) const { return {x - b.x, y - b.y}; }
    P operator*(double k) const { return {x * k, y * k}; }
    P rot(double a) const { return {cos(a) * x - sin(a) * y, sin(a) * x + cos(a) * y}; }
};
using Path = vector<P>;
P polar(double a, double r)
{
    return {r * cos(a), r * sin(a)};
}
struct Layer
{
    Layer(double x = 0, double y = 0, double a = 0, double s = 1)
    {
        cairo_save(c);
        cairo_translate(c, x, y);
        cairo_rotate(c, a);
        cairo_scale(c, s, s);
    }
    ~Layer() { cairo_restore(c); }
};
void color(Ink k, double alpha = 1)
{
    cairo_set_source_rgba(c, ((k >> 16) & 255) / 255., ((k >> 8) & 255) / 255., (k & 255) / 255., sat(alpha));
}
void fill(Ink k, double a = 1)
{
    color(k, a);
    cairo_fill(c);
}
void stroke(Ink k, double w, double a = 1)
{
    color(k, a);
    cairo_set_line_width(c, w);
    cairo_stroke(c);
}
void path(const Path &pts)
{
    cairo_move_to(c, pts.front().x, pts.front().y);
    for (size_t i = 1; i < pts.size(); i++)
        cairo_line_to(c, pts[i].x, pts[i].y);
    cairo_close_path(c);
}
void poly(Ink k, const Path &pts, double a = 1)
{
    path(pts);
    fill(k, a);
}
void line(Ink k, P p, P q, double w = 1, double a = 1)
{
    cairo_move_to(c, p.x, p.y);
    cairo_line_to(c, q.x, q.y);
    stroke(k, w, a);
}
void rect(Ink k, double x, double y, double w, double h, double a = 1)
{
    cairo_rectangle(c, x, y, w, h);
    fill(k, a);
}
void disk(Ink k, double x, double y, double r, double a = 1)
{
    cairo_arc(c, x, y, r, 0, tau);
    fill(k, a);
}
void ring(Ink k, double x, double y, double r, double w = 1, double a = 1)
{
    cairo_arc(c, x, y, r, 0, tau);
    stroke(k, w, a);
}
void paint(Ink k, double a = 1)
{
    color(k, a);
    cairo_paint(c);
}
void label(string s, double x, double y, double size, Ink k, double spacing = 0,
           string face = "Helvetica Neue")
{
    cairo_select_font_face(c, face.c_str(), CAIRO_FONT_SLANT_NORMAL, CAIRO_FONT_WEIGHT_BOLD);
    cairo_set_font_size(c, size);
    color(k);
    if (!spacing)
    {
        cairo_move_to(c, x, y);
        cairo_show_text(c, s.c_str());
        return;
    }
    // Track by Unicode code point, including the middle dot and en dash.
    vector<string> chars;
    double width = -spacing;
    for (size_t i = 0; i < s.size();)
    {
        auto start = i++;
        while (i < s.size() && (s[i] & 192) == 128)
            i++;
        auto &ch = chars.emplace_back(s.substr(start, i - start));
        cairo_text_extents_t ext;
        cairo_text_extents(c, ch.c_str(), &ext);
        width += ext.x_advance + spacing;
    }
    cairo_move_to(c, x - width * .5, y);
    for (auto &ch : chars)
    {
        cairo_show_text(c, ch.c_str());
        cairo_rel_move_to(c, spacing, 0);
    }
}
struct Plate
{
    cairo_surface_t *surface = nullptr;
    int w = 0, h = 0;
    Plate() = default;
    explicit Plate(string file)
    {
        surface = cairo_image_surface_create_from_png(file.c_str());
        if (cairo_surface_status(surface) != CAIRO_STATUS_SUCCESS)
            throw runtime_error("Missing or unreadable " + file);
        w = cairo_image_surface_get_width(surface);
        h = cairo_image_surface_get_height(surface);
    }
    Plate(int width, int height) : w(width), h(height)
    {
        surface = cairo_image_surface_create(CAIRO_FORMAT_ARGB32, w, h);
    }
    Plate(const Plate &) = delete;
    ~Plate()
    {
        if (surface)
            cairo_surface_destroy(surface);
    }
    Ink *data() { return reinterpret_cast<Ink *>(cairo_image_surface_get_data(surface)); }
    void show(double x, double y, double width, double alpha = 1, double height = 0)
    {
        Layer l(x, y);
        cairo_scale(c, width / w, height ? height / h : width / w);
        cairo_set_source_surface(c, surface, 0, 0);
        cairo_pattern_set_filter(cairo_get_source(c), CAIRO_FILTER_GOOD);
        cairo_paint_with_alpha(c, sat(alpha));
    }
    // Read a printing plate as ink coverage. Keep the unprinted interior of
    // opaque blocks on paper, while allowing scenery outside them to show.
    void separate(Ink low, Ink high, bool solid = false, bool cinnabar = false)
    {
        auto buf = data();
        vector<uint8_t> outside(w * h);
        vector<int> todo;
        auto visit = [&](int i)
        {
            if (!outside[i] && (buf[i] & 255) > 210)
            {
                outside[i] = 1;
                todo.push_back(i);
            }
        };
        if (solid)
        {
            for (int i = 0; i < w; i++)
            {
                visit(i);
                visit(w * (h - 1) + i);
            }
            for (int j = 0; j < h; j++)
            {
                visit(w * j);
                visit(w * j + w - 1);
            }
            while (!todo.empty())
            {
                int i = todo.back();
                todo.pop_back();
                if (i % w)
                    visit(i - 1);
                if (i % w < w - 1)
                    visit(i + 1);
                if (i >= w)
                    visit(i - w);
                if (i < w * h - w)
                    visit(i + w);
            }
        }
        // PNG decoders may return RGB24. Recreate as ARGB32 for cut-out masks.
        auto masked = cairo_image_surface_create(CAIRO_FORMAT_ARGB32, w, h);
        auto dst = reinterpret_cast<Ink *>(cairo_image_surface_get_data(masked));
        for (int i = 0; i < w * h; i++)
        {
            int b = buf[i] & 255, r = buf[i] >> 16 & 255;
            double v = ramp(12, 245, b);
            Ink k = cinnabar ? mix(mix(low, 0xc62020, ramp(20, 225, r)), high, v) : mix(low, high, v);
            if (!solid)
                dst[i] = (int((1 - v) * 255) << 24) | mix(low, 0, v);
            else
                dst[i] = outside[i] ? 0 : 0xff000000 | k;
        }
        cairo_surface_destroy(surface);
        surface = masked;
        cairo_surface_mark_dirty(surface);
    }
};
struct Blocks
{
    Plate eagle{assets + "eagle.png"}, city{assets + "city.png"}, fist{assets + "fist.png"},
        press{assets + "press.png"}, crowd{assets + "march.png"}, logo{string(cache) + "logo.png"};
    Blocks()
    {
        eagle.separate(black, paper, true);
        city.separate(black, paper);
        fist.separate(black, paper, true, true);
        press.separate(black, paper, true);
        crowd.separate(black, paper, true);
    }
};
Blocks *art;

// Fixed tooth of the paper, low-frequency stains and very fine moving grain.
struct Stock
{
    vector<float> density;
    explicit Stock() : density(W * H)
    {
        mt19937 gen(1917);
        for (auto [cell, amp] :
             vector<pair<double, double>>{{1, 7.8}, {2.5, 4.0}, {6, 2.4}, {20, 3.8}, {85, 5.5}, {210, 6}})
        {
            double step = max(1., cell * px);
            int nx = 2 + W / step, ny = 2 + H / step;
            vector<float> n(nx * ny);
            normal_distribution<float> d(0, amp);
            for (auto &k : n)
                k = d(gen);
            for (int y = 0; y < H; y++)
                for (int x = 0; x < W; x++)
                {
                    int i = x / step, j = y / step;
                    double u = x / step - i, v = y / step - j;
                    float *a = &n[j * nx + i];
                    density[y * W + x] +=
                        (1 - v) * (a[0] * (1 - u) + a[1] * u) + v * (a[nx] * (1 - u) + a[nx + 1] * u);
                }
        }
        for (int i = 0; i < 9500; i++)
        {
            int x = gen() % W, y = gen() % H, len = px * (1 + gen() % 4);
            float mark = gen() % 3 ? -24 : 62;
            for (int j = 0; j < len && x + j < W; j++)
                density[y * W + x + j] += mark;
        }
        for (int y = 0; y < H; y++)
            for (int x = 0; x < W; x++)
            {
                double r = pow(2. * x / W - 1, 2) + pow(2. * y / H - 1, 2);
                density[y * W + x] -= 8 * r * r;
            }
    }
    void expose(Plate &frame, int f)
    {
        double t = f / 30., fade = ease(.03, 1.64, t) * (1 - ease(23.48, 24.93, t));
        auto b = frame.data();
        uint32_t g = f + 312497;
        for (int i = 0; i < W * H; i++)
        {
            g = g * 1664525u + 1013904223u;
            double n = density[i] + (int(g >> 24) - 128) * .039;
            auto tone = [&](int ch)
            {
                int v = (b[i] >> ch) & 255;
                return int(fade * clamp(v + n * (.67 + .0016 * v), 0., 255.) + .5) << ch;
            };
            b[i] = 0xff000000 | tone(0) | tone(8) | tone(16);
        }
        cairo_surface_mark_dirty(frame.surface);
    }
};
