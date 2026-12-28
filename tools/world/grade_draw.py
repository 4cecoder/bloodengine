"""CPU inspection views of the baked sites and the Blood forest stream."""

import csv
from pathlib import Path
import struct
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import grade

OUT = Path(sys.argv[1])
OUT.mkdir(exist_ok=True, parents=True)
font = ImageFont.load_default(size=20)
small = ImageFont.load_default(size=15)


def site():
    b = (grade.ROOT / "hospital.grade").read_bytes()
    _, nx, nz, x0, z0, *_ = struct.unpack_from("<4sHHhhiiiiii", b)
    ground = np.frombuffer(b, "<u2", nx * nz, 36).reshape(nz, nx) * 0.01 - 60
    mat = Image.new("L", (nx, nz))
    roofs = Image.new("F", (nx, nz))
    d = ImageDraw.Draw(mat)
    r = ImageDraw.Draw(roofs)

    def pts(ps):
        return [(x - x0, z - z0) for x, z in ps]

    def building(shape, h, kind):
        p = pts(shape.exterior.coords)
        r.polygon(p, h)
        d.polygon(p, kind)

    for line in (grade.ROOT / "grounds.txt").read_text().splitlines():
        w = line.split()
        if w[0] == "face":
            if w[1] != "grass":
                d.polygon(pts([grade.xy(p) for p in w[2:]]), 1 if w[1] == "road" else 2)
        elif w[0] in ("garage", "house", "cottage"):
            fields = grade.fields(w)
            building(
                grade.footprint(line),
                fields.get("h", fields.get("levels", 1) * 3.1),
                4 if w[0] == "garage" else 3,
            )
        elif w[0] == "mark":
            d.point(pts([grade.xy(w[2])]), 6)
    building(grade.box(0, 0, 114, 78), 53.6, 5)
    d.rectangle(pts([(62, 35), (88, 59)]), 7)
    d.ellipse(pts([(64, 37), (86, 57)]), outline=6, width=1)
    a = np.asarray(mat)
    h = np.asarray(roofs)
    col = np.array(
        [
            [113, 146, 91],
            [73, 83, 88],
            [183, 178, 162],
            [213, 184, 152],
            [136, 151, 165],
            [246, 240, 222],
            [247, 203, 83],
            [47, 112, 105],
        ]
    )[a]
    gz, gx = np.gradient(ground)
    lit = np.clip((0.68 - 0.55 * gx - 0.42 * gz) / np.sqrt(1 + gx * gx + gz * gz), 0, 1)
    lit[h > 0] = 0.8
    shadow = np.zeros_like(h)
    for i in range(3, 88, 3):
        shadow = np.maximum(shadow, np.roll(ground + h, (-i, -i), axis=(0, 1)) - i * 1.2 - ground - h)
    light = (0.45 + 0.72 * lit) * (1 - 0.35 * np.clip(shadow / 4, 0, 1))
    col = np.uint8(np.clip(col * light[:, :, None], 0, 255))
    for n, name in enumerate(["below", "east", "above", "west"]):
        # Oblique parallel projection. Draw far rows first, extruding each roof to its own pad.
        image = Image.new("RGB", (1560, 1030), (228, 235, 234))
        pen = ImageDraw.Draw(image)
        g, rgb, roof, kind = [np.rot90(q, n + 2) for q in [ground, col, h, a]]
        rows, cols = g.shape
        scale = min(1380 / cols, 1180 / rows)
        for j in range(rows):
            base = 534 + (j - rows * 0.5) * 0.49 * scale
            y = np.rint(base - (g[j] - 80) * scale).astype(int)
            top = np.rint(y - roof[j] * scale).astype(int)
            for i in range(cols):
                x = round(780 + (i - cols * 0.5) * scale)
                w = round(780 + (i + 1 - cols * 0.5) * scale)
                if roof[j, i] > 0 and (j == rows - 1 or roof[j + 1, i] != roof[j, i]):
                    wall = (162, 172, 177) if kind[j, i] == 5 else (139, 122, 104)
                    pen.rectangle((x, int(top[i]), w, int(y[i])), wall)
                    for level in range(int(top[i]) + 3, int(y[i]) - 1, max(5, round(4 * scale))):
                        pen.line((x, level, w, level), (58, 81, 90), width=2)
                if not roof[j, i] and j + 1 < rows and g[j, i] - g[j + 1, i] > 1:
                    pen.rectangle(
                        (x, int(y[i]), w, round(y[i] + scale * (g[j, i] - g[j + 1, i]))), (102, 92, 80)
                    )
                pen.rectangle((x, int(top[i]), w, int(top[i] + 1)), tuple(rgb[j, i]))
        pen.text(
            (32, 25),
            "HOSPITAL   /   " + name.upper() + "     ·     1 m surface and building massing",
            font=font,
            fill="#253d43",
        )
        pen.line((35, 943, 35 + 50 * scale, 943), "#34474c", 4)
        pen.text((35, 953), "50 m", font=small, fill="#253d43")
        image.save(OUT / (name + ".png"))


def forest():
    data = list(csv.DictReader(open(sys.argv[2])))
    profile = [p for p in data if -4002 < float(p["z"]) < -3996]
    image = Image.new("RGB", (1660, 820), "#f1f0e6")
    draw = ImageDraw.Draw(image)
    colors = {
        "emergent": "#174239",
        "canopy": "#2b7050",
        "understorey": "#78a461",
        "palm": "#3a8070",
        "fern": "#96a642",
        "shrub": "#afab41",
        "epiphyte": "#cb5338",
        "liana": "#795597",
    }
    draw.text(
        (50, 35), "ATLANTIC FOREST   /   6 m transect across a 48 m clearing", font=font, fill="#183f34"
    )
    for i, (k, v) in enumerate(colors.items()):
        x = 50 + i * 185
        draw.ellipse((x, 90, x + 14, 104), v)
        draw.text((x + 21, 89), k, font=small, fill="#31483c")
    lo = min(float(p["y"]) for p in profile)
    hi = max(float(p["y"]) + float(p["height"]) for p in profile)
    scale = min(8, 570 / (hi - lo))

    def project(p):
        return (50 + 8 * (float(p["x"]) - 2848), 720 - scale * (float(p["y"]) - lo))

    floor = sorted(project(p) for p in profile if p["group"] not in ["epiphyte", "liana"])
    draw.polygon(floor + [(floor[-1][0], 750), (floor[0][0], 750)], "#ccbda0")
    for p in sorted(profile, key=lambda p: (p["group"] in ("liana", "epiphyte"), p["z"])):
        x, y = project(p)
        h = float(p["height"]) * scale
        k = p["group"]
        fill = colors.get(k, "#78783d")
        if k == "liana":
            draw.line((x, y, x + 3, y + h), fill, 2)
        elif k == "epiphyte":
            draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill)
        else:
            draw.line((x, y, x, y - h * 0.7), "#604e38", max(1, round(float(p["diameter"]) * 8)))
            w = max(2, min(23, h * 0.23))
            draw.ellipse((x - w, y - h, x + w, y - h * 0.46), fill, "#f1f0e6")
    draw.text(
        (50, 770),
        "Side elevation    /    symbol widths illustrative    /    east →",
        font=small,
        fill="#31483c",
    )
    image.save(OUT / "edge.png")


site()
forest()
