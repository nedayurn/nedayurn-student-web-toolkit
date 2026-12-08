#!/usr/bin/env python3
"""Draw the store/GitHub cover images for the web toolkit (no browser needed)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

KR = "/workspace/.fonts/noto-kr/"
INTER = "/workspace/.fonts/"

def font(path, size):
    return ImageFont.truetype(path, size)

def gradient(w, h, stops, angle=135):
    """Linear gradient between colour stops along `angle` degrees."""
    ys, xs = np.mgrid[0:h, 0:w]
    a = np.deg2rad(angle)
    t = (xs * np.cos(a) + ys * np.sin(a))
    t = (t - t.min()) / (t.max() - t.min())
    out = np.zeros((h, w, 3), dtype=np.float32)
    positions = np.linspace(0, 1, len(stops))
    for i in range(len(stops) - 1):
        c0 = np.array(stops[i], dtype=np.float32)
        c1 = np.array(stops[i + 1], dtype=np.float32)
        seg = (t >= positions[i]) & (t <= positions[i + 1])
        local = ((t - positions[i]) / (positions[i + 1] - positions[i]))[seg]
        for ch in range(3):
            out[..., ch][seg] = c0[ch] + (c1[ch] - c0[ch]) * local
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGB")

def glow(img, xy, r, color, strength=90):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x, y = xy
    for i in range(strength, 0, -4):
        a = int(38 * (1 - i / strength) ** 2)
        d.ellipse([x - r - i, y - r - i, x + r + i, y + r + i], fill=color + (a,))
    layer = layer.filter(ImageFilter.GaussianBlur(40))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")

def card(base, box, radius=26, fill=(21, 25, 38), outline=(46, 53, 76), shadow=True):
    if shadow:
        sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(sh)
        x0, y0, x1, y1 = box
        d.rounded_rectangle([x0 + 4, y0 + 16, x1 + 4, y1 + 18], radius, fill=(0, 0, 0, 150))
        sh = sh.filter(ImageFilter.GaussianBlur(22))
        base = Image.alpha_composite(base.convert("RGBA"), sh).convert("RGB")
    d = ImageDraw.Draw(base)
    d.rounded_rectangle(box, radius, fill=fill, outline=outline, width=2)
    return base

def ring(d, cx, cy, r, width, track, arc_deg, color0, color1):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=track, width=width)
    # draw arc as a series of small segments with a colour ramp
    steps = max(2, int(arc_deg / 3))
    for i in range(steps):
        a0 = -90 + arc_deg * i / steps
        a1 = -90 + arc_deg * (i + 1) / steps + 1.2
        t = i / max(1, steps - 1)
        col = tuple(int(color0[c] + (color1[c] - color0[c]) * t) for c in range(3))
        d.arc([cx - r, cy - r, cx + r, cy + r], a0, a1, fill=col, width=width)

def centered(d, box, text, fnt, fill):
    x0, y0, x1, y1 = box
    bb = d.textbbox((0, 0), text, font=fnt)
    d.text((x0 + (x1 - x0 - (bb[2] - bb[0])) / 2 - bb[0],
            y0 + (y1 - y0 - (bb[3] - bb[1])) / 2 - bb[1]), text, font=fnt, fill=fill)


def make_main(path, W=1600, H=1000):
    img = gradient(W, H, [(12, 14, 22), (18, 20, 34), (30, 24, 58)], angle=120)
    img = glow(img, (240, 60), 220, (91, 91, 214), 70)
    img = glow(img, (1420, 980), 260, (139, 92, 246), 60)
    d = ImageDraw.Draw(img)

    # top-left brand
    d.rounded_rectangle([80, 70, 128, 118], 13, fill=(91, 91, 214))
    d.ellipse([94, 84, 114, 104], outline=(255, 255, 255), width=4)
    d.text((146, 78), "Nedayurn Toolkit", font=font(INTER + "Inter-500.ttf", 26), fill=(226, 230, 243))

    d.text((80, 168), "Three small tools that", font=font(INTER + "Inter-300.ttf", 62), fill=(236, 239, 248))
    d.text((80, 240), "actually get used.", font=font(INTER + "Inter-500.ttf", 62), fill=(167, 139, 250))
    d.text((82, 330), "Focus timer  ·  GPA simulator  ·  Part-time wage & savings",
           font=font(INTER + "Inter-300.ttf", 27), fill=(154, 164, 187))

    # three cards along the bottom
    cards = [
        dict(x=80, art="ring", title="Focus Pomodoro", sub="session log · streak · noise"),
        dict(x=580, art="bars", title="GPA Simulator", sub="4.5 / 4.0 · target GPA"),
        dict(x=1080, art="coin", title="Wage & Savings", sub="주휴수당 · take-home · goal"),
    ]
    for c in cards:
        x = c["x"]
        box = (x, 430, x + 440, 890)
        img = card(img, box)
        d = ImageDraw.Draw(img)
        # inner art area
        d.rounded_rectangle([x + 2, 432, x + 438, 650], 24, fill=(17, 20, 31))
        cx, cy = x + 220, 540
        if c["art"] == "ring":
            track = (36, 42, 60)
            ring(d, cx, cy, 66, 10, track, 252, (91, 91, 214), (167, 139, 250))
            centered(d, (cx - 50, cy - 22, cx + 50, cy + 22), "18:42",
                     font(INTER + "Inter-500.ttf", 27), (238, 241, 249))
            wob = d.textbbox((0, 0), "FOCUS", font=font(INTER + "Inter-500.ttf", 11))
            d.text((cx - (wob[2] - wob[0]) / 2, cy + 26), "FOCUS",
                   font=font(INTER + "Inter-500.ttf", 11), fill=(150, 150, 240))
        elif c["art"] == "bars":
            heights = [46, 70, 58, 92, 112]
            bx = cx - 78
            for i, h in enumerate(heights):
                col0 = np.array([91, 91, 214]); col1 = np.array([167, 139, 250])
                t = i / 4
                col = tuple(int(col0[k] + (col1[k] - col0[k]) * t) for k in range(3))
                d.rounded_rectangle([bx + i * 32, cy + 66 - h, bx + i * 32 + 20, cy + 66], 6, fill=col)
            d.text((bx, cy + 74), "A+ 4.5", font=font(INTER + "Inter-500.ttf", 15), fill=(154, 164, 187))
        else:
            d.ellipse([cx - 62, cy - 62, cx + 62, cy + 62], fill=(91, 91, 214))
            centered(d, (cx - 60, cy - 44, cx + 60, cy + 44), "₩",
                     font(KR + "NotoSansKR-Bold.ttf", 52), (255, 255, 255))
        d.text((x + 34, 690), c["title"], font=font(INTER + "Inter-500.ttf", 32), fill=(238, 241, 249))
        d.text((x + 34, 736), c["sub"], font=font(KR + "NotoSansKR-Regular.ttf", 21), fill=(154, 164, 187))
        # fake ui line
        for i in range(3):
            d.rounded_rectangle([x + 34, 792 + i * 26, x + 260 - i * 40, 802 + i * 26], 5, fill=(38, 44, 64))

    d.text((80, 920), "single HTML file each   ·   free & MIT   ·   works offline   ·   ko / en",
           font=font(INTER + "Inter-300.ttf", 22), fill=(132, 141, 163))
    img.convert("RGB").save(path, quality=95)
    print("wrote", path, img.size)


def make_itch(path, W=1260, H=1000):
    img = gradient(W, H, [(12, 14, 22), (19, 21, 36), (34, 26, 62)], angle=115)
    img = glow(img, (180, 40), 200, (91, 91, 214), 60)
    img = glow(img, (1150, 960), 220, (139, 92, 246), 55)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([70, 66, 110, 106], 11, fill=(91, 91, 214))
    d.ellipse([81, 77, 99, 95], outline=(255, 255, 255), width=3)
    d.text((124, 72), "Nedayurn Toolkit", font=font(INTER + "Inter-500.ttf", 23), fill=(226, 230, 243))

    d.text((70, 150), "Single-file", font=font(INTER + "Inter-300.ttf", 66), fill=(236, 239, 248))
    d.text((70, 224), "web tools", font=font(INTER + "Inter-500.ttf", 66), fill=(167, 139, 250))
    d.text((72, 318), "for students", font=font(INTER + "Inter-300.ttf", 40), fill=(178, 187, 208))

    d.text((72, 400), "Pomodoro · GPA · Part-time pay", font=font(KR + "NotoSansKR-Regular.ttf", 24), fill=(150, 160, 184))

    box = (70, 470, 1190, 830)
    img = card(img, box, radius=28, fill=(19, 23, 35))
    d = ImageDraw.Draw(img)
    cols = [("25:00", "FOCUS LEFT", 0.62, "62% of the session"),
            ("4.25", "GPA / 4.5", 0.94, "94% to target"),
            ("974,970", "WON TAKE-HOME", 0.72, "72% to the goal")]
    for i, (big, label, frac, cap) in enumerate(cols):
        x0 = 70 + i * 373
        if i:
            d.line([x0, 500, x0, 800], fill=(40, 47, 66), width=2)
        if i == 2:
            centered(d, (x0, 498, x0 + 373, 552), "₩",
                     font(KR + "NotoSansKR-Bold.ttf", 30), (167, 139, 250))
            centered(d, (x0, 548, x0 + 373, 616), big, font(INTER + "Inter-500.ttf", 48), (238, 241, 249))
        else:
            centered(d, (x0, 520, x0 + 373, 616), big, font(INTER + "Inter-500.ttf", 52), (238, 241, 249))
        centered(d, (x0, 622, x0 + 373, 656), label, font(INTER + "Inter-500.ttf", 17), (150, 160, 190))
        d.rounded_rectangle([x0 + 46, 686, x0 + 327, 698], 6, fill=(30, 35, 52))
        d.rounded_rectangle([x0 + 46, 686, x0 + 46 + int(281 * frac), 698], 6,
                            fill=(96, 92, 214) if i % 2 == 0 else (124, 100, 230))
        centered(d, (x0, 712, x0 + 373, 742), cap, font(INTER + "Inter-300.ttf", 16), (128, 137, 160))

    d.text((70, 878), "no install  ·  no account  ·  works offline  ·  MIT", font=font(INTER + "Inter-300.ttf", 24), fill=(132, 141, 163))
    d.text((70, 920), "pay what you want", font=font(INTER + "Inter-500.ttf", 25), fill=(167, 139, 250))
    d.text((70, 950), "3 HTML files  ·  ko / en", font=font(KR + "NotoSansKR-Regular.ttf", 20), fill=(110, 118, 138))
    img.convert("RGB").save(path, quality=95)
    print("wrote", path, img.size)


if __name__ == "__main__":
    make_main("/workspace/downloads/web_toolkit_2027/preview.png")
    make_main("/workspace/downloads/web_toolkit_2027/assets/cover-1600.png")
    make_itch("/workspace/downloads/web_toolkit_2027/assets/cover-itch.png")
