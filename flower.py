"""
Animated bouquet: moon, blooming flowers, ribbon and falling petals.

Install once :  pip install pillow
Run          :  python bouquet.py
Keys         :  R = replay    C = show/hide code panel    Esc = quit
"""
import math
import random
import tkinter as tk
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageTk

# ---------------- settings (change these) ----------------
W, H = 270, 340          # internal (pixel art) size
SCALE = 2                # window zoom
FPS = 24
PETAL = (206, 140, 150)  # flower colour
RIBBON = (112, 92, 170)  # ribbon colour
FLOWERS = 38
BG = (4, 2, 5)
KNOT = (146, 252)        # where the stems are tied

rng = random.Random(7)


# ---------------- helpers ----------------
def clamp(x):
    return max(0.0, min(1.0, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def shade(color, k):
    return tuple(max(0, min(255, int(c * k))) for c in color)


def bezier(p0, p1, p2, t):
    return tuple((1 - t) ** 2 * a + 2 * (1 - t) * t * b + t * t * c
                 for a, b, c in zip(p0, p1, p2))


# ---------------- scene data ----------------
def make_flowers():
    flowers = []
    for i in range(FLOWERS):
        # golden-angle spiral gives an even dome of blossoms
        r = math.sqrt((i + 0.5) / FLOWERS)
        a = i * 2.39996
        flowers.append({
            "x": 130 + math.cos(a) * r * 72 + rng.uniform(-4, 4),
            "y": 112 + math.sin(a) * r * 55 + rng.uniform(-4, 4),
            "size": rng.uniform(13, 18),
            "angle": rng.uniform(0, math.tau),
            "tone": rng.uniform(0.72, 1.12),
            "delay": 2.6 + r * 2.0 + rng.uniform(0, 0.6),
        })
    flowers.sort(key=lambda f: f["y"])  # lower flowers are in front
    return flowers


flowers = make_flowers()
stars = [(rng.randrange(W), rng.randrange(H), rng.random() * math.tau)
         for _ in range(90)]
petals = [{"x": rng.uniform(-20, W + 20), "offset": rng.uniform(0, 1),
           "speed": rng.uniform(0.05, 0.11), "size": rng.uniform(2.5, 5),
           "phase": rng.uniform(0, math.tau)} for _ in range(45)]


def make_moon():
    """Moon with soft craters and a halo, built once."""
    r = 46
    layer = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(layer)
    cx, cy = 92, 62
    d.ellipse((cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6), fill=(30, 20, 24))
    layer = layer.filter(ImageFilter.GaussianBlur(9))
    d = ImageDraw.Draw(layer)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(120, 96, 90))
    craters = Image.new("L", (W, H), 0)
    cd = ImageDraw.Draw(craters)
    for _ in range(60):
        a, q = rng.uniform(0, math.tau), math.sqrt(rng.random()) * (r - 8)
        s = rng.uniform(2, 8)
        x, y = cx + math.cos(a) * q, cy + math.sin(a) * q
        cd.ellipse((x - s, y - s, x + s, y + s), fill=rng.randint(40, 120))
    craters = craters.filter(ImageFilter.GaussianBlur(2))
    layer.paste((82, 62, 64), (0, 0), craters)
    return layer


moon = make_moon()


# ---------------- drawing ----------------
def draw_stems(d, t):
    grow = ease((t - 0.8) / 1.6)
    for i, f in enumerate(flowers):
        top = (f["x"], f["y"])
        mid = ((f["x"] + KNOT[0]) / 2, KNOT[1] - 62)
        pts = [bezier(KNOT, mid, top, grow * s / 12) for s in range(13)]
        d.line(pts, fill=(105, 66 + i % 3 * 8, 55), width=1)
        # stem tail under the ribbon
        if i % 5 == 0:
            tail = (KNOT[0] + (KNOT[0] - f["x"]) * 0.22, KNOT[1] + 68)
            end = bezier(KNOT, KNOT, tail, ease(t / 1.0))
            d.line((KNOT, end), fill=(100, 60, 50), width=2)


def draw_wrapper(img, t):
    k = ease((t - 1.8) / 1.2)
    if k <= 0:
        return img
    layer = img.copy()
    d = ImageDraw.Draw(layer)
    kx, ky = KNOT
    left, right = (48, 138), (226, 132)
    d.polygon([KNOT, left, (92, 172), (134, 158), (180, 176), right],
              fill=(92, 72, 72))
    for i in range(23):  # paper folds
        u = i / 22
        x = left[0] + (right[0] - left[0]) * u
        y = 140 + math.sin(u * math.pi * 3) * 13 + 18 * math.sin(u * math.pi)
        d.line((KNOT, (x, y)), fill=(165, 138, 128) if i % 3 == 0 else (118, 94, 92))
    return Image.blend(img, layer, 0.8 * k)


def draw_flower(d, x, y, size, angle, tone, bloom):
    if bloom <= 0:
        return
    s = size * (0.25 + 0.75 * bloom)
    for i in range(5):
        a = angle + i * math.tau / 5
        spread = 0.25 + 0.42 * bloom  # petals open as the flower blooms
        tip_l, tip_r = a - spread * 0.55, a + spread * 0.55
        pts = [
            (x, y),
            (x + math.cos(a - spread) * s * 0.7, y + math.sin(a - spread) * s * 0.7),
            (x + math.cos(tip_l) * s, y + math.sin(tip_l) * s),
            (x + math.cos(a) * s * 0.82, y + math.sin(a) * s * 0.82),  # notch
            (x + math.cos(tip_r) * s, y + math.sin(tip_r) * s),
            (x + math.cos(a + spread) * s * 0.7, y + math.sin(a + spread) * s * 0.7),
        ]
        light = tone * (1.0 - 0.18 * math.sin(a))
        d.polygon(pts, fill=shade(PETAL, light), outline=shade(PETAL, light * 0.62))
        d.line((x, y, x + math.cos(a) * s * 0.62, y + math.sin(a) * s * 0.62),
               fill=shade(PETAL, light * 0.7))
    c = max(1.0, s * 0.2)
    d.ellipse((x - c, y - c, x + c, y + c), fill=shade((125, 52, 68), tone))
    d.point((x, y), fill=(240, 205, 150))


def draw_ribbon(d, t):
    k = ease((t - 4.0) / 1.0)
    if k <= 0:
        return
    kx, ky = KNOT
    sway = math.sin(t * 1.8) * 3
    dark = shade(RIBBON, 0.65)
    for side in (-1, 1):
        # tail
        start, mid = (kx, ky), (kx + side * 26 * k, ky + 18 * k)
        end = (kx + side * 17 * k + sway, ky + 52 * k)
        pts = [bezier(start, mid, end, s / 14) for s in range(15)]
        d.line(pts, fill=dark, width=6, joint="curve")
        d.line(pts, fill=RIBBON, width=3, joint="curve")
        # loop
        loop = [(kx, ky), (kx + side * 30 * k, ky - 13 * k),
                (kx + side * 34 * k, ky + 3 * k), (kx + side * 18 * k, ky + 8 * k)]
        d.polygon(loop, fill=RIBBON, outline=shade(RIBBON, 1.35))
        d.line(((kx, ky), (kx + side * 24 * k, ky - 2 * k)), fill=dark, width=2)
    d.ellipse((kx - 6, ky - 5, kx + 6, ky + 6), fill=shade(RIBBON, 1.15), outline=dark)


def draw_petals(d, t):
    if t < 4.5:
        return
    for p in petals:
        age = (t - 4.5) * p["speed"] - p["offset"]
        if age < 0:
            continue
        age %= 1.0
        x = p["x"] + math.sin(age * 9 + p["phase"]) * 16 + age * 30
        y = -10 + age * (H + 20)
        spin = t * 2 + p["phase"]
        s = p["size"]
        w = s * (0.35 + 0.65 * abs(math.cos(spin)))  # flipping in the air
        pts = []
        for px, py in ((-s, 0), (0, -w * 0.7), (s, -w * 0.3), (s * 0.6, 0), (s, w * 0.4), (0, w * 0.7)):
            pts.append((x + px * math.cos(spin) - py * math.sin(spin),
                        y + px * math.sin(spin) + py * math.cos(spin)))
        d.polygon(pts, fill=shade((220, 165, 175), 0.65 + p["size"] / 14))


def draw_sparkles(d, t):
    for i, (x, y, phase) in enumerate(stars):
        v = 0.5 + 0.5 * math.sin(t * 2.2 + phase)
        d.point((x, y), fill=shade((200, 175, 150), 0.15 + 0.6 * v))
    if t < 5:
        return
    for i in range(12):
        f = flowers[(i * 7) % len(flowers)]
        v = math.sin(t * 2.5 + i * 1.7)
        if v > 0.55:
            x, y, n = f["x"] + 4, f["y"] - 3, int((v - 0.55) * 11)
            d.line((x - n, y, x + n, y), fill=(255, 232, 226))
            d.line((x, y - n, x, y + n), fill=(255, 232, 226))


def make_grid():
    """Dark lines between big pixels: the 'diamond painting' texture."""
    grid = Image.new("RGB", (W * SCALE, H * SCALE), (255, 255, 255))
    d = ImageDraw.Draw(grid)
    for x in range(0, W * SCALE, SCALE):
        d.line((x, 0, x, H * SCALE), fill=(205, 205, 205))
    for y in range(0, H * SCALE, SCALE):
        d.line((0, y, W * SCALE, y), fill=(188, 188, 188))
    return grid


grid = make_grid()


def render(t):
    img = Image.blend(Image.new("RGB", (W, H), BG), moon, ease(t / 1.8))
    draw_stems(ImageDraw.Draw(img), t)
    img = draw_wrapper(img, t)
    d = ImageDraw.Draw(img)
    for i, f in enumerate(flowers):
        sway = math.sin(t * 1.3 + i) * 0.8
        draw_flower(d, f["x"] + sway, f["y"], f["size"], f["angle"],
                    f["tone"], ease((t - f["delay"]) / 1.1))
    draw_ribbon(d, t)
    draw_petals(d, t)
    draw_sparkles(d, t)
    big = img.resize((W * SCALE, H * SCALE), Image.NEAREST)
    return ImageChops.multiply(big, grid)


# ---------------- window ----------------
def main():
    root = tk.Tk()
    root.title("Bouquet")
    root.configure(bg="black")
    root.resizable(False, False)

    view = tk.Label(root, bd=0, bg="black")
    view.pack()
    panel = tk.Text(root, height=9, width=1, bg="#050305", fg="#c9b8bd",
                    bd=0, padx=12, font=("Consolas", 9), wrap="none")
    panel.pack(fill="x")

    source = Path(__file__).read_text(encoding="utf-8")
    state = {"frame": 0, "typed": 0, "panel": True}

    def toggle_panel(_=None):
        state["panel"] = not state["panel"]
        if state["panel"]:
            panel.pack(fill="x")
        else:
            panel.pack_forget()

    def replay(_=None):
        state["frame"] = state["typed"] = 0
        panel.delete("1.0", "end")

    def tick():
        photo = ImageTk.PhotoImage(render(state["frame"] / FPS))
        view.configure(image=photo)
        view.image = photo  # keep a reference
        state["frame"] += 1

        # type this file's own code under the animation
        if state["typed"] >= len(source):
            state["typed"] = 0
            panel.delete("1.0", "end")
        panel.insert("end", source[state["typed"]:state["typed"] + 4])
        state["typed"] += 4
        panel.see("end")
        root.after(1000 // FPS, tick)

    root.bind("<Escape>", lambda _: root.destroy())
    root.bind("r", replay)
    root.bind("c", toggle_panel)
    tick()
    root.mainloop()


if __name__ == "__main__":
    main()