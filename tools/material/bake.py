"""Bakes the wall material set into two engine pictures:  python3 tools/material/bake.py SOURCE_DIR OUT_DIR
SOURCE_DIR holds one folder per CC0 scan from Poly Haven (diff.jpg, nor.jpg, rough.jpg, disp.jpg; see assets/scans/README.md).
Writes OUT_DIR/walls_atlas.pic (3 x 3 tiles of 512: colour, alpha = height) and walls_atlas_n.pic (3 x 3 tiles of 256: normal x, y,
roughness, cavity) and prints the mean colour of each tile for the shader. Tile order is in MATERIALS."""
import sys, struct, json, os
import numpy as np
from PIL import Image
import nodes as N

TILE, NT = 512, 256
# Tile order in the 3 x 3 atlas (see engine/render/facade.blood): stucco, painted plaster, ceramic tile, brick, concrete, stone, clay roof, painted metal, wood.
MATERIALS = ['stucco', 'plaster', 'tile', 'brick', 'concrete', 'stone', 'roof', 'metal', 'wood']
COLS = 3

def load(src, name, size, mode='RGB'):
    p = os.path.join(src, name)
    if not os.path.exists(p): return None
    im = Image.open(p).convert(mode)
    if im.size[0] != im.size[1]: im = im.crop((0, 0, min(im.size), min(im.size)))
    return np.asarray(im.resize((size, size), Image.LANCZOS)).astype('f4') / 255.0

def lum(c): return c @ np.array([0.3, 0.5, 0.2], 'f4')

def neutral(c, keep=0.25, mean=0.8, contrast=1.0):
    """Colour mostly removed (paint will supply it), brightness set to `mean`, contrast about the mean scaled."""
    l = lum(c); l = (l - l.mean()) * contrast + l.mean()
    g = np.dstack([l, l, l]); out = g + (c - g) * keep
    return np.clip(out * (mean / max(float(lum(out).mean()), 1e-6)), 0, 1)

def tiled(a):
    """A scan that is already seamless is left alone; one that isn't is made to be."""
    ch = a if a.ndim == 2 else lum(a)
    return a if N.seam_error(ch) < 2.0 else N.make_tile(a, 0.3, lowpass=48)

def scan(src, mat, size):
    d = os.path.join(src, mat)
    c = load(d, 'diff.jpg', size); h = load(d, 'disp.jpg', size, 'L'); r = load(d, 'rough.jpg', size, 'L'); nm = load(d, 'nor.jpg', size)
    if h is None: h = lum(c)
    if r is None: r = np.full((size, size), 0.85, 'f4')
    return tiled(c), tiled(h), tiled(r), (tiled(nm) if nm is not None else N.height_to_normal(h))

def cavity(h, size):
    """Cavity darkening and where grime sits: the height below its surroundings, at two scales, in 0..1 (1 deep)."""
    return np.clip(1 - N.occlusion(h, size / 80.0, 5.0) * 0.5 - N.occlusion(h, size / 20.0, 3.0) * 0.5, 0, 1)

def flatten(c, h, radius=14):
    """Takes the slow blotches out of a render scan (colour and height), leaving the grain; wear is put back by masks in the shader."""
    c = c - 0.85 * (N.blur(c, radius) - c.reshape(-1, 3).mean(0))
    h = np.clip(0.5 + (h - N.blur(h, radius)) * 2.2, 0, 1)
    return np.clip(c, 0, 1), h

def lin_mean(c, mean_lum):
    l = lum(c); return c * (mean_lum / max(float(l.mean()), 1e-6))

def build(src):
    S = TILE; t = {}
    def put(name, c, h, r, nm, tone=None):
        cav = cavity(h, S)
        c = np.clip(c * (1 - 0.35 * cav[..., None]), 0, 1)       # cavity darkening baked in, where the height says it is deep
        t[name] = (c, h, r, nm, cav)
    c, h, r, nm = scan(src, 'grey_plaster_03', S); c, h = flatten(c, h)
    put('stucco', neutral(c, 0.1, 0.80, 1.2), h, np.clip(r + 0.05, 0.6, 1), nm)
    c, h, r, nm = scan(src, 'painted_plaster_wall', S); c, h = flatten(c, h)
    put('plaster', neutral(c, 0.0, 0.84, 0.8), h, np.clip(r, 0.55, 0.9), nm)
    c, h, r, nm = scan(src, 'long_white_tiles', S)
    put('tile', neutral(c, 0.15, 0.80, 1.0), h, np.full((S, S), 0.22, 'f4') + 0.1 * N.levels(r, 0, 1), nm)         # glazed: low roughness
    c, h, r, nm = scan(src, 'brick_wall_001', S); g = np.dstack([lum(c)] * 3)
    put('brick', np.clip(g + (c - g) * 0.85, 0, 1), h, np.clip(r, 0.7, 1), nm)
    c, h, r, nm = scan(src, 'concrete_wall_007', S); c, h = flatten(c, h, 20)
    put('concrete', neutral(c, 0.2, 0.62, 1.2), h, np.clip(r + 0.08, 0.8, 1), nm)
    c, h, r, nm = scan(src, 'granite_tile_04', S); c, h = flatten(c, h, 30)
    put('stone', neutral(c, 0.3, 0.50, 1.2), h, np.clip(r, 0.4, 0.9), nm)
    c, h, r, nm = scan(src, 'clay_roof_tiles_02', S); g = np.dstack([lum(c)] * 3)
    c = g + (c - g) * 0.45
    target = np.array([0.38, 0.28, 0.24], 'f4')       # measured: Casa na Rua Almirante Joao Candido Brasil, eave pantiles, +-0.05 (sunlit ones are paler)
    c = np.clip(c * (target / c.reshape(-1, 3).mean(0)), 0, 1)
    lich = N.histogram_scan(N.fbm(S, 5, 5, seed=8) * 0.7 + N.levels(h, 0.3, 0.9) * 0.4, 0.78, 0.2) * np.clip(N.levels(h, 0.35, 0.8), 0, 1)
    c = N.mix(c, np.array([0.40, 0.42, 0.28], 'f4') * (0.7 + 0.5 * N.fbm(S, 40, 2, seed=9))[..., None], lich * 0.7)
    put('roof', c, h, np.clip(r * 0.6 + 0.3, 0, 1), nm)
    c, h, r, nm = scan(src, 'painted_metal_shutter', S)
    put('metal', neutral(c, 0.2, 0.70, 1.0), h, np.clip(r * 0.7, 0.2, 0.7), nm)
    c, h, r, nm = scan(src, 'brown_planks_03', S)
    put('wood', c, h, np.clip(r, 0.5, 1), nm)
    return t

def pack(t):
    colour = np.zeros((COLS * TILE, COLS * TILE, 4), 'u1'); data = np.zeros((COLS * NT, COLS * NT, 4), 'u1')
    means = {}
    def small(a): return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).round().astype('u1')).resize((NT, NT), Image.LANCZOS)).astype('f4') / 255
    for i, name in enumerate(MATERIALS):
        c, h, r, nm, cav = t[name]; x, y = i % COLS, i // COLS
        colour[y * TILE:(y + 1) * TILE, x * TILE:(x + 1) * TILE] = (np.dstack([np.clip(c, 0, 1), np.clip(h, 0, 1)]) * 255).round().astype('u1')
        nn = np.dstack([small(nm[..., 0]), small(nm[..., 1]), small(r), small(cav)])
        data[y * NT:(y + 1) * NT, x * NT:(x + 1) * NT] = (nn * 255).round().astype('u1')
        lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        means[name] = [round(float(v), 4) for v in lin.reshape(-1, 3).mean(0)] + [round(float(r.mean()), 3)]
    return colour, data, means

def write(path, a, colour):
    h, w = a.shape[:2]
    open(path, 'wb').write(b'BPIC' + struct.pack('<III', w, h, 1 if colour else 0) + a.tobytes())

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    colour, data, means = pack(build(src))
    write(os.path.join(out, 'walls_atlas.pic'), colour, True); write(os.path.join(out, 'walls_atlas_n.pic'), data, False)
    print(json.dumps(means))
