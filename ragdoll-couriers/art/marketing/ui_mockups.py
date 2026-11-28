"""Batch 9 UI mock-ups: how each screen should look, for sign-off before building it in Luau.
Same style as the logo and icons: Fredoka lettering with ink outlines, chunky pill buttons with a
darker lip, the real 3D icons, over real city renders.

Run:  python3 marketing/ui_mockups.py   writes export/ui/mock_*.png and previews/_ui_mockups.png
"""

import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPORT = os.path.join(ART, "export")
OUT = os.path.join(EXPORT, "ui")
FONT = os.path.join(ART, "fonts", "FredokaOne-Regular.ttf")
W, H = 1920, 1080

INK = (27, 28, 33)
WHITE = (255, 255, 255)
CREAM = (255, 248, 235)
YELLOW = (255, 210, 63)
ORANGE = (255, 154, 46)
BLUE = (58, 123, 240)
GREEN = (67, 184, 92)
RED = (232, 68, 58)
PURPLE = (139, 92, 246)
GREY = (150, 150, 165)


def font(size):
    return ImageFont.truetype(FONT, size)


def darker(c, k=0.72):
    return tuple(int(v * k) for v in c[:3])


def background(name, dim=0.0, blur=0):
    img = Image.open(os.path.join(EXPORT, "marketing", name)).convert("RGB").resize((W, H))
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    if dim:
        img = Image.blend(img, Image.new("RGB", (W, H), (20, 22, 34)), dim)
    return img.convert("RGBA")


def shadow(img, box, r, off=10, alpha=110):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle((box[0] + off // 2, box[1] + off, box[2] + off // 2, box[3] + off), r, fill=(0, 0, 0, alpha))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(8)))


def panel(img, box, fill=CREAM, r=30, outline=6):
    shadow(img, box, r)
    ImageDraw.Draw(img).rounded_rectangle(box, r, fill=fill, outline=INK, width=outline)


def text(img, xy, s, size, fill=WHITE, stroke=None, anchor="la"):
    d = ImageDraw.Draw(img)
    sw = stroke if stroke is not None else max(3, size // 9)
    d.text(xy, s, font=font(size), fill=fill, stroke_width=sw, stroke_fill=INK, anchor=anchor)


def button(img, box, colour, label, size=44, r=None):
    """A chunky button: a darker lip under a bright face, ink outline, outlined white label."""
    r = r if r is not None else (box[3] - box[1]) // 2
    shadow(img, box, r, off=8, alpha=90)
    d = ImageDraw.Draw(img)
    lip = 8
    d.rounded_rectangle(box, r, fill=darker(colour), outline=INK, width=5)
    d.rounded_rectangle((box[0], box[1], box[2], box[3] - lip), r, fill=colour, outline=INK, width=5)
    d.rounded_rectangle((box[0] + 12, box[1] + 8, box[2] - 12, box[1] + (box[3] - box[1]) // 3), r, fill=tuple(min(255, v + 45) for v in colour))  # shine
    text(img, ((box[0] + box[2]) // 2, (box[1] + box[3] - lip) // 2), label, size, anchor="mm")


def icon(img, name, box):
    path = os.path.join(EXPORT, "icons", name + ".png")
    ic = Image.open(path).convert("RGBA")
    w, h = box[2] - box[0], box[3] - box[1]
    k = min(w / ic.width, h / ic.height)
    ic = ic.resize((int(ic.width * k), int(ic.height * k)), Image.LANCZOS)
    img.alpha_composite(ic, (box[0] + (w - ic.width) // 2, box[1] + (h - ic.height) // 2))


def bar(img, box, frac, colour, back=(60, 60, 75)):
    d = ImageDraw.Draw(img)
    r = (box[3] - box[1]) // 2
    d.rounded_rectangle(box, r, fill=back, outline=INK, width=4)
    if frac > 0:
        x = box[0] + max(2 * r, (box[2] - box[0]) * frac)
        d.rounded_rectangle((box[0], box[1], x, box[3]), r, fill=colour, outline=INK, width=4)
        d.rounded_rectangle((box[0] + 8, box[1] + 5, x - 8, box[1] + (box[3] - box[1]) // 3 + 2), r, fill=tuple(min(255, v + 50) for v in colour))


def coin(img, centre, r):
    d = ImageDraw.Draw(img)
    x, y = centre
    d.ellipse((x - r, y - r, x + r, y + r), fill=(240, 170, 30), outline=INK, width=4)
    d.ellipse((x - r * 0.65, y - r * 0.65, x + r * 0.65, y + r * 0.65), fill=YELLOW)
    text(img, centre, "$", int(r * 1.1), fill=(240, 170, 30), stroke=0, anchor="mm")


def star(img, centre, r, filled):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((centre[0] + math.cos(a) * rr, centre[1] + math.sin(a) * rr))
    ImageDraw.Draw(img).polygon(pts, fill=YELLOW if filled else (90, 90, 105), outline=INK, width=5)


def chip(img, xy, label, colour, size=26):
    d = ImageDraw.Draw(img)
    w = d.textlength(label, font=font(size)) + 30
    box = (xy[0], xy[1], xy[0] + w, xy[1] + size + 18)
    d.rounded_rectangle(box, (box[3] - box[1]) // 2, fill=colour, outline=INK, width=4)
    text(img, ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), label, size, anchor="mm", stroke=3)
    return box[2]


def title(img, s, y=60, size=96, colour=YELLOW):
    text(img, (W // 2, y), s, size, fill=colour, stroke=10, anchor="mt")


# ---------------------------------------------------------------------------- screens


def hud():
    img = background("thumb_mountain.png")
    # coins and level, top left
    panel(img, (28, 26, 400, 108), fill=INK, r=40)
    coin(img, (78, 67), 30)
    text(img, (124, 67), "12,450", 52, anchor="lm")
    d = ImageDraw.Draw(img)
    d.ellipse((30, 124, 118, 212), fill=BLUE, outline=INK, width=6)
    text(img, (74, 168), "7", 52, anchor="mm")
    bar(img, (126, 148, 400, 188), 0.65, BLUE)
    text(img, (263, 168), "340 / 520 XP", 24, anchor="mm", stroke=3)
    # job card, top centre
    panel(img, (640, 22, 1280, 178))
    icon(img, "parcel_tv", (656, 34, 776, 166))
    text(img, (790, 44), "TV  >  Fish Market, Docks", 36, fill=INK, stroke=0)
    bar(img, (790, 96, 1180, 132), 0.87, GREEN)
    text(img, (985, 114), "87%", 26, anchor="mm", stroke=3)
    text(img, (1195, 114), "FRAGILE", 22, fill=ORANGE, stroke=3, anchor="lm")
    text(img, (790, 142), "320 m to go  ·  par 0:42", 24, fill=(90, 90, 100), stroke=0)
    # minimap, top right
    mm = (1640, 26, 1890, 276)
    shadow(img, mm, 125)
    mp = os.path.join(ART, "previews", "map_topdown.png")
    if os.path.exists(mp):
        m = Image.open(mp).convert("RGBA")
        m = m.crop((m.width * 0.42, m.height * 0.42, m.width * 0.58, m.height * 0.58)).resize((250, 250))
        mask = Image.new("L", (250, 250), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 249, 249), fill=255)
        img.paste(m, mm[:2], mask)
    d = ImageDraw.Draw(img)
    d.line([(1765, 151), (1765, 100), (1820, 100), (1820, 60)], fill=YELLOW, width=9, joint="curve")
    d.polygon([(1765, 136), (1752, 166), (1778, 166)], fill=WHITE, outline=INK)
    d.ellipse(mm, outline=INK, width=8)
    # side buttons
    for k, (name, colour) in enumerate((("vehicle_scooter", ORANGE), ("product_crate", (220, 70, 140)), ("upgrade_engine", BLUE))):
        y = 300 + k * 108
        button(img, (1790, y, 1890, y + 96), colour, "", r=48)
        icon(img, name, (1800, y + 4, 1880, y + 80))
    # near miss toast
    button(img, (790, 800, 1130, 880), YELLOW, "NEAR MISS! +4", 40)
    # mobile controls
    d = ImageDraw.Draw(img)
    d.ellipse((60, 760, 300, 1000), fill=(255, 255, 255, 60), outline=INK, width=6)
    d.ellipse((130, 830, 230, 930), fill=(255, 255, 255, 150), outline=INK, width=6)
    button(img, (1700, 800, 1880, 980), GREEN, "GO", 64, r=90)
    button(img, (1540, 860, 1670, 990), RED, "STOP", 34, r=65)
    return img


def board():
    img = background("thumb_oldtown_fishtank.png", dim=0.55, blur=6)
    title(img, "PICK A JOB")
    cards = [
        ("parcel_teddy", "Teddy", "House, Suburbs", 84, "410 m", [], BLUE),
        ("parcel_vase", "Vase", "Townhouse, Old Town", 312, "650 m", [("FRAGILE", ORANGE)], ORANGE),
        ("parcel_pizza", "Pizza", "Customer on foot", 140, "380 m", [("ON FOOT", GREEN), ("+30%", GREEN)], GREEN),
    ]
    for k, (ic, name, dest, pay, dist, tags, colour) in enumerate(cards):
        x0 = 210 + k * 520
        box = (x0, 210, x0 + 460, 900)
        panel(img, box)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((x0, 210, x0 + 460, 300), 30, fill=colour, outline=INK, width=6)
        d.rectangle((x0 + 3, 260, x0 + 457, 300), fill=colour)
        d.line((x0, 300, x0 + 460, 300), fill=INK, width=6)
        text(img, (x0 + 230, 255), name.upper(), 52, anchor="mm")
        icon(img, ic, (x0 + 90, 310, x0 + 370, 560))
        text(img, (x0 + 230, 580), dest, 34, fill=INK, stroke=0, anchor="mt")
        text(img, (x0 + 230, 625), dist, 28, fill=(110, 110, 120), stroke=0, anchor="mt")
        coin(img, (x0 + 150, 700), 30)
        text(img, (x0 + 190, 700), str(pay), 64, fill=YELLOW, anchor="lm")
        cx = x0 + 30
        for label, c in tags:
            cx = chip(img, (cx, 745), label, c) + 12
        button(img, (x0 + 50, 800, x0 + 410, 880), GREEN, "TAKE JOB", 44)
    return img


def garage():
    img = background("thumb_ramp_crash.png", dim=0.55, blur=6)
    title(img, "GARAGE", y=40)
    # vehicle list
    rows = [("vehicle_scooter", "Scooter", "RIDING", GREEN), ("vehicle_ebike", "E-Bike", "OWNED", BLUE), ("vehicle_cargobike", "Cargo Bike", "4,000", ORANGE), ("vehicle_van", "Van", "LEVEL 10", GREY), ("vehicle_rocketscooter", "Rocket Scooter", "LEVEL 15", GREY)]
    for k, (ic, name, status, colour) in enumerate(rows):
        y = 170 + k * 168
        box = (80, y, 640, y + 150)
        panel(img, box, fill=(255, 240, 200) if k == 0 else CREAM)
        icon(img, ic, (96, y + 8, 236, y + 142))
        text(img, (256, y + 40), name, 40, fill=INK, stroke=0)
        chip(img, (256, y + 88), status, colour, size=28)
    # detail
    panel(img, (700, 170, 1840, 990))
    icon(img, "vehicle_scooter", (730, 190, 1080, 520))
    text(img, (1110, 200), "Scooter", 64, fill=INK, stroke=0)
    for k, (label, frac, colour) in enumerate((("Speed", 0.55, RED), ("Acceleration", 0.5, ORANGE), ("Handling", 0.7, BLUE), ("Toughness", 0.35, GREEN), ("Protection", 0.15, PURPLE))):
        y = 290 + k * 46
        text(img, (1110, y + 18), label, 28, fill=INK, stroke=0, anchor="lm")
        bar(img, (1330, y, 1800, y + 36), frac, colour)
    ups = [("upgrade_engine", "Engine", 2, "2,700"), ("upgrade_suspension", "Suspension", 1, "1,000"), ("upgrade_brakes", "Brakes", 0, "200"), ("upgrade_padding", "Padding", 3, "5,600"), ("upgrade_cargo", "Cargo Hold", 5, "MAX")]
    for k, (ic, name, lvl, cost) in enumerate(ups):
        y = 545 + k * 86
        icon(img, ic, (730, y, 810, y + 76))
        text(img, (826, y + 38), name, 36, fill=INK, stroke=0, anchor="lm")
        d = ImageDraw.Draw(img)
        for p in range(5):
            x = 1130 + p * 56
            d.rounded_rectangle((x, y + 18, x + 44, y + 58), 10, fill=BLUE if p < lvl else (210, 210, 220), outline=INK, width=4)
        if cost == "MAX":
            chip(img, (1500, y + 14), "MAXED", GREY, 30)
        else:
            button(img, (1480, y + 6, 1800, y + 74), GREEN, "", 34)
            coin(img, (1540, y + 36), 22)
            text(img, (1570, y + 36), cost, 36, anchor="lm")
    return img


def store():
    img = background("thumb_docks.png", dim=0.55, blur=6)
    title(img, "STORE", y=40)
    d = ImageDraw.Draw(img)
    for k, (label, on) in enumerate((("PASSES", True), ("COINS", False), ("ITEMS", False))):
        x = 560 + k * 280
        button(img, (x, 160, x + 250, 230), (220, 70, 140) if on else GREY, label, 36)
    items = [
        ("pass_2xpay", "2x Pay", "Double coins, forever", "R$ 299"),
        ("pass_bubblewrap_pro", "Bubble Wrap Pro", "Half parcel damage", "R$ 199"),
        ("pass_vip", "VIP", "+10% pay and a tag", "R$ 149"),
        ("pass_autoroute", "Auto-Route", "Route line to every drop", "R$ 99"),
        ("product_rocket_boost", "Rocket Boost", "+50% speed for 30 s", "R$ 25"),
        ("product_crate", "Mystery Crate", "See odds below", "R$ 49"),
        ("product_banana", "Banana Peel", "Wipe out a rival", "R$ 15"),
        ("product_starter_pack", "Starter Pack", "2,000 coins + E-Bike", "R$ 79"),
    ]
    for k, (ic, name, blurb, price) in enumerate(items):
        col, row = k % 4, k // 4
        x0, y0 = 120 + col * 430, 270 + row * 370
        panel(img, (x0, y0, x0 + 400, y0 + 345))
        icon(img, ic, (x0 + 100, y0 + 14, x0 + 300, y0 + 180))
        text(img, (x0 + 200, y0 + 190), name, 36, fill=INK, stroke=0, anchor="mt")
        text(img, (x0 + 200, y0 + 232), blurb, 24, fill=(110, 110, 120), stroke=0, anchor="mt")
        button(img, (x0 + 80, y0 + 268, x0 + 320, y0 + 332), GREEN, price, 36)
    text(img, (W // 2, 1030), "Crate odds: 60% 300 coins · 25% 800 · 10% 2,000 · 4% 5,000 · 1% Rocket Scooter", 30, anchor="mm", stroke=4)
    return img


def result():
    img = background("thumb_skeleton_jump.png", dim=0.5, blur=6)
    box = (560, 110, 1360, 980)
    panel(img, box)
    text(img, (960, 130), "DELIVERED!", 88, fill=GREEN, stroke=9, anchor="mt")
    for k in range(3):
        star(img, (840 + k * 120, 300), 52 if k == 1 else 44, filled=k < 2)
    icon(img, "parcel_tv", (600, 380, 780, 560))
    lines = [("TV at 87%", "261"), ("Speedy", "+52"), ("No crash", "+65"), ("In person", "+78")]
    for k, (label, v) in enumerate(lines):
        y = 400 + k * 52
        text(img, (800, y), label, 38, fill=INK, stroke=0)
        text(img, (1310, y), v, 38, fill=INK, stroke=0, anchor="ra")
    d = ImageDraw.Draw(img)
    d.line((800, 620, 1310, 620), fill=INK, width=4)
    coin(img, (850, 690), 40)
    text(img, (905, 690), "+456 COINS", 72, fill=YELLOW, stroke=8, anchor="lm")
    bar(img, (640, 780, 1280, 830), 0.8, BLUE)
    text(img, (960, 805), "+101 XP", 30, anchor="mm", stroke=4)
    button(img, (740, 860, 1180, 950), GREEN, "NEXT JOB", 52)
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    shots = {"hud": hud(), "job_board": board(), "garage": garage(), "store": store(), "result": result()}
    for name, img in shots.items():
        img.convert("RGB").save(os.path.join(OUT, f"mock_{name}.png"))
    sheet = Image.new("RGB", (W, int(H * 1.5) + 20), (30, 31, 36))
    for k, (name, img) in enumerate(shots.items()):
        small = img.convert("RGB").resize((W // 2 - 10, H // 2 - 10))
        sheet.paste(small, ((k % 2) * (W // 2) + 5, (k // 2) * (H // 2) + 5))
    sheet.save(os.path.join(ART, "previews", "_ui_mockups.png"))
    print("wrote", len(shots), "mock-ups to", OUT)


if __name__ == "__main__":
    main()
