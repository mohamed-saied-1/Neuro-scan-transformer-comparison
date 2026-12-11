"""Generates the decorative neural-network artwork in assets/ (run once: python tools/make_artwork.py).

Purely decorative images: a glowing mesh brain for the hero, a small outlined brain for the sidebar logo
and a flowing wave strip. They contain no data.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from scipy.spatial import Delaunay

OUT = Path(__file__).resolve().parents[1] / "assets"
CYAN, BLUE, VIOLET = np.array([0, 212, 255]), np.array([71, 123, 255]), np.array([139, 92, 246])


def lerp_color(t: float) -> tuple[int, int, int]:
    """cyan -> blue -> violet along t in [0, 1]."""
    t = min(max(t, 0.0), 1.0)
    c = CYAN + (BLUE - CYAN) * (t / 0.5) if t < 0.5 else BLUE + (VIOLET - BLUE) * ((t - 0.5) / 0.5)
    return tuple(int(v) for v in c)


def catmull_rom(points, samples=24):
    pts = np.array(points + points[:3], dtype=float)
    out = []
    for i in range(1, len(points) + 1):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for t in np.linspace(0, 1, samples, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t**2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t**3))
    return np.array(out)


# Side-view brain, front at the left. Coordinates in [0, 1].
CEREBRUM = [(0.05, 0.56), (0.03, 0.42), (0.09, 0.27), (0.21, 0.14), (0.38, 0.06), (0.56, 0.04), (0.74, 0.09), (0.88, 0.20),
            (0.96, 0.36), (0.96, 0.52), (0.89, 0.62), (0.76, 0.64), (0.64, 0.66), (0.55, 0.74), (0.44, 0.80), (0.32, 0.79),
            (0.24, 0.71), (0.15, 0.66), (0.08, 0.62)]
CEREBELLUM = [(0.70, 0.66), (0.80, 0.63), (0.90, 0.67), (0.92, 0.76), (0.84, 0.84), (0.74, 0.82), (0.68, 0.74)]
STEM = [(0.50, 0.74), (0.58, 0.72), (0.64, 0.86), (0.62, 0.98), (0.54, 0.97), (0.51, 0.85)]


def brain_mask(size, scale=1.0):
    w, h = size
    mask = Image.new("L", size, 0)
    d = ImageDraw.Draw(mask)
    for shape in (CEREBRUM, CEREBELLUM, STEM):
        d.polygon([(x * w, y * h) for x, y in catmull_rom(shape)], fill=255)
    return mask


def poisson_points(mask: Image.Image, min_dist: float, rng, tries=9000):
    arr = np.array(mask) > 128
    h, w = arr.shape
    pts: list[tuple[float, float]] = []
    for _ in range(tries):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        if not arr[int(y), int(x)]:
            continue
        if all((x - px) ** 2 + (y - py) ** 2 >= min_dist**2 for px, py in pts):
            pts.append((x, y))
    # extra points along the outline so the silhouette reads clearly
    edge = np.array(mask.filter(ImageFilter.FIND_EDGES)) > 100
    ys, xs = np.nonzero(edge)
    for i in rng.permutation(len(xs))[: int(len(xs) * 0.12)]:
        x, y = float(xs[i]), float(ys[i])
        if all((x - px) ** 2 + (y - py) ** 2 >= (min_dist * 0.8) ** 2 for px, py in pts):
            pts.append((x, y))
    return np.array(pts)


def glow(layer: Image.Image, radii=(3, 9, 22), weights=(1.5, 1.2, 1.0)) -> Image.Image:
    out = layer.copy()
    for r, wgt in zip(radii, weights):
        blurred = layer.filter(ImageFilter.GaussianBlur(r))
        blurred = Image.eval(blurred, lambda v, wgt=wgt: min(255, int(v * wgt)))
        out = ImageChops.add(out, blurred)
    return out


def render_brain(size, min_dist, seed, line_alpha=120, node_scale=1.0, outline=False, fade_right=True, ss=2):
    rng = np.random.default_rng(seed)
    W, H = size[0] * ss, size[1] * ss
    brain_w = int(W * 0.78) if fade_right else W
    mask = brain_mask((brain_w, H))
    pts = poisson_points(mask, min_dist * ss, rng)
    tri = Delaunay(pts)
    arr = np.array(mask) > 128
    edges = set()
    for simplex in tri.simplices:
        for a, b in ((0, 1), (1, 2), (0, 2)):
            i, j = sorted((simplex[a], simplex[b]))
            edges.add((i, j))
    lines, nodes = Image.new("RGBA", (W, H), (0, 0, 0, 0)), Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld, nd = ImageDraw.Draw(lines), ImageDraw.Draw(nodes)
    for i, j in edges:
        (x1, y1), (x2, y2) = pts[i], pts[j]
        length = math.hypot(x2 - x1, y2 - y1)
        mx, my = int((x1 + x2) / 2), int((y1 + y2) / 2)
        if length > min_dist * ss * 2.4 or not arr[min(my, H - 1), min(mx, brain_w - 1)]:
            continue
        t = (x1 + x2) / 2 / brain_w
        ld.line([(x1, y1), (x2, y2)], fill=lerp_color(t) + (line_alpha,), width=max(1, ss))
    for (x, y) in pts:
        t = x / brain_w
        r = rng.uniform(1.8, 4.2) * ss * node_scale * (1.8 if rng.random() < 0.10 else 1.0)
        nd.ellipse([x - r, y - r, x + r, y + r], fill=lerp_color(t) + (255,))
    if outline:
        contour = brain_mask((brain_w, H)).filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
        rim = Image.new("RGBA", (brain_w, H), (0, 0, 0, 0))
        rim.putalpha(contour)
        gradient = Image.new("RGBA", (brain_w, H))
        gp = gradient.load()
        for x in range(brain_w):
            c = lerp_color(x / brain_w) + (255,)
            for y in range(H):
                gp[x, y] = c
        rim = Image.composite(gradient, rim, contour)
        lines.alpha_composite(rim.convert("RGBA"), (0, 0))
    base = lines.copy()
    base.alpha_composite(nodes)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow_layer = glow(base.convert("RGBA"))
    out.alpha_composite(glow_layer)
    out.alpha_composite(base)
    if fade_right:  # long streaks flowing off the back of the brain, like the reference
        streaks = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(streaks)
        x_start = brain_w * 0.55
        for k in range(22):
            y0 = H * rng.uniform(0.30, 0.80)
            amp, phase = rng.uniform(0.03, 0.10) * H, rng.uniform(0, 6.28)
            drop = rng.uniform(0.05, 0.40) * H
            xs = np.linspace(x_start, W, 160)
            u = (xs - x_start) / (W - x_start)
            ys = y0 + amp * np.sin(u * rng.uniform(3, 7) + phase) + drop * u**1.6
            base_alpha = rng.uniform(60, 150)
            for a, b, ua in zip(zip(xs[:-1], ys[:-1]), zip(xs[1:], ys[1:]), u[:-1]):
                ramp = min(1.0, ua / 0.18)               # fade in from inside the brain
                col = lerp_color(0.55 + 0.45 * ua) + (int(base_alpha * ramp),)
                sd.line([a, b], fill=col, width=ss)
        out.alpha_composite(glow(streaks, radii=(2, 8), weights=(1.0, 0.8)))
        out.alpha_composite(streaks)
        alpha = np.array(out.split()[3], dtype=float)
        xs = np.linspace(0, 1, W)
        fade = np.clip((1.0 - xs) / 0.30, 0, 1) ** 1.2   # soft fade toward the right edge
        out.putalpha(Image.fromarray((alpha * fade[None, :]).astype("uint8")))
    return out.resize(size, Image.LANCZOS)


def render_wave(size, seed=5, ss=2):
    rng = np.random.default_rng(seed)
    W, H = size[0] * ss, size[1] * ss
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    xs = np.linspace(0, W, 500)
    for k in range(46):
        off = k / 45
        ys = H * (0.80 - 0.34 * np.sin(xs / W * 3.0 + 0.4 + off * 0.9) * np.exp(-((xs / W - 0.45) ** 2) / 0.35)) + off * H * 0.10 \
             + 8 * ss * np.sin(xs / W * 9 + off * 6)
        col = lerp_color(0.10 + 0.90 * off) + (int(70 + 120 * (1 - abs(off - 0.5) * 1.4)),)
        d.line(list(zip(xs, ys)), fill=col, width=ss)
    for _ in range(160):
        x = rng.uniform(0, W); y = H * (0.80 - 0.34 * math.sin(x / W * 3.0 + 0.4) * math.exp(-((x / W - 0.45) ** 2) / 0.35)) + rng.uniform(-0.12, 0.2) * H
        r = rng.uniform(0.8, 2.2) * ss
        d.ellipse([x - r, y - r, x + r, y + r], fill=lerp_color(rng.random()) + (int(rng.uniform(140, 255)),))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(glow(layer, radii=(2, 7), weights=(1.0, 0.8)))
    out.alpha_composite(layer)
    ys_ = np.linspace(0, 1, H)
    fade = np.clip(ys_ / 0.40, 0, 1) ** 1.2
    alpha = np.array(out.split()[3], dtype=float)
    out.putalpha(Image.fromarray((alpha * fade[:, None]).astype("uint8")))
    return out.resize(size, Image.LANCZOS)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    jobs = {
        "brain_hero.webp": render_brain((1100, 520), min_dist=30, seed=11),
        "brain_logo.webp": render_brain((300, 230), min_dist=15, seed=7, line_alpha=170, node_scale=0.8, outline=True, fade_right=False),
        "wave.webp": render_wave((520, 200)),
    }
    for name, img in jobs.items():
        img.save(OUT / name, "WEBP", quality=88, method=6)
        print(f"{name}: {img.size}, {(OUT / name).stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
