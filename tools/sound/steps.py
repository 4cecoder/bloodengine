"""Packs recorded footsteps into assets/sound/steps.bin: python tools/sound/steps.py FOLDER, with numpy and ffmpeg.

FOLDER holds the three public domain (CC0) sets from opengameart.org, unpacked in a, b and c:
a  "Different steps on wood, stone, leaves, gravel and mud", TinyWorlds
b  "Fantozzi's Footsteps (Grass/Sand & Stone)", Fantozzi
c  "Footsteps Leather, Cloth, Armor", HaelDB
The file: "BSTP", how many, then for each its floor (as be.sound.KINDS) and samples (u32), then all samples, 48 kHz mono s16."""
import glob, struct, subprocess, sys
import numpy as np

STONE, VINYL, WOOD, CARPET, GRASS, GRAVEL, METAL, WATER = range(8)
f = sys.argv[1]
# floor, files, highest pitch kept, loudness against the others
SETS = [
    (STONE, "b/*/flac/*Stone*.flac", 9000, 1.0),
    (VINYL, "b/*/flac/*Stone*.flac", 2200, 0.85),
    (WOOD, "a/wood*.ogg", 7000, 1.0),
    (CARPET, "c/footsteps/step_cloth*.ogg", 1100, 0.55),
    (GRASS, "b/*/flac/*Sand*.flac", 6000, 0.75),
    (GRAVEL, "a/gravel.ogg", 10000, 1.0),
    (METAL, "c/footsteps/step_metal*.ogg", 9000, 0.8),
    (WATER, "a/mud*.ogg", 9000, 0.9),
]
out = []
for kind, pattern, top, loud in SETS:
    names = sorted(glob.glob(f"{f}/{pattern}"))
    assert names, pattern
    for name in names:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", name, "-af", f"highpass=f=45,lowpass=f={top}", "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32).copy()
        # From just before it is first heard, so that a foot sounds when it lands.
        first = int(np.argmax(np.abs(x) > 0.06 * np.abs(x).max()))
        x = x[max(0, first - 96):][: int(0.42 * 48000)]
        # As loud as the others to the ear: by its strongest 50 ms.
        w = 2400
        p = np.convolve(x * x, np.ones(w) / w, "same") if len(x) > w else np.array([np.mean(x * x)])
        x *= loud * 0.16 / np.sqrt(p.max())
        x = np.tanh(x)
        x[:48] *= np.linspace(0, 1, 48)
        end = min(len(x), 1920)
        x[-end:] *= np.cos(np.linspace(0, np.pi / 2, end)) ** 2
        e = np.sqrt(np.convolve(x * x, np.ones(480) / 480, "same"))
        hits = [i for i in range(480, len(e) - 480, 240) if e[i] == e[max(0, i - 1920):i + 1920].max() and e[i] > 0.35 * e.max()]
        print(f"{kind} {name.split('/')[-1]:28} {len(x)/48:5.0f} ms peak {np.abs(x).max():.2f} hits at {[round(h/48) for h in hits]}")
        out.append((kind, (x * 32767).astype("<i2")))
with open("assets/sound/steps.bin", "wb") as g:
    g.write(b"BSTP" + struct.pack("<I", len(out)))
    for kind, x in out: g.write(struct.pack("<II", kind, len(x)))
    for _, x in out: g.write(x.tobytes())
