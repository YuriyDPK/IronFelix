#include "print.hpp"
#include "portrait.hpp"
#include "title.hpp"
#include "reel.hpp"

int main(int argc, char **argv)
{
    if (argc != 4)
        return 2;
    W = stoi(argv[1]);
    H = W * 9 / 16;
    px = W / 1280.;
    Blocks blocks;
    art = &blocks;
    Stock stock;
    for (int f = stoi(argv[2]); f < stoi(argv[3]); f++)
    {
        Plate frame(W, H);
        // A 150 degree shutter on fast actions. Average before adding print grain.
        bool quick = (f >= 112 && f < 150) || (f >= 182 && f < 252) || (f >= 273 && f < 294) ||
                     (f >= 345 && f < 423) || (f >= 466 && f < 508) || (f >= 584 && f < 620);
        int samples = quick ? 3 : 1;
        for (int n = 0; n < samples; n++)
        {
            Plate sub(W, H);
            c = cairo_create(sub.surface);
            cairo_scale(c, px, px);
            double t = (f + ((n + .5) / samples - .5) * 150 / 360) / 30.;
            if (t >= 19.96)
                title(t);
            else if (t >= 15.93)
                portrait(t);
            else
                reel(t);
            transitions(t);
            if (cairo_status(c))
                throw runtime_error(cairo_status_to_string(cairo_status(c)));
            cairo_destroy(c);
            auto acc = cairo_create(frame.surface);
            cairo_set_source_surface(acc, sub.surface, 0, 0);
            cairo_paint_with_alpha(acc, 1. / (n + 1));
            cairo_destroy(acc);
        }
        cairo_surface_flush(frame.surface);
        stock.expose(frame, f);
        if (fwrite(frame.data(), 4, W * H, stdout) != size_t(W * H))
            return 1;
    }
}
