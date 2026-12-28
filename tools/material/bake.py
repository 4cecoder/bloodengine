"""Bakes the wall material set into two engine pictures:  python3 tools/material/bake.py SOURCE_DIR OUT_DIR
SOURCE_DIR holds one folder per CC0 scan from Poly Haven (diff.jpg, nor.jpg, rough.jpg, disp.jpg; see assets/scans/README.md).
Writes OUT_DIR/walls_atlas.pic (4 x 2 tiles of 1024: colour, alpha = height) and walls_atlas_n.pic (4 x 2 tiles of 512: normal x, y,
roughness, dirt mask) and prints the mean colour of each tile for the shader. Tile order is in MATERIALS."""
import sys, struct, json, os
import numpy as np
from PIL import Image
import nodes as N

TILE, NT = 1024, 512
# name, source scan, how it is graded. 'neutral' pulls colour towards grey and scales to a mean the paint can multiply.
MATERIALS = ['render_new', 'render_old', 'render_patched', 'brick', 'block', 'pastilha', 'concrete', 'roof']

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

def dirt_mask(h, seed):
    """Dirt that collects in cavities and runs down: occlusion plus noise, smeared downwards; 0 clean, 1 dirty."""
    occ = 1 - N.occlusion(h, h.shape[0] / 40.0, 4.0)
    base = np.clip(occ * 1.5 + N.fbm(h.shape[0], 4, 5, seed=seed) * 0.6 - 0.25, 0, 1)
    return N.levels(N.smear_down(base, h.shape[0] // 6, 10), 0.05, 0.8)

def pastilha(src, size):
    """Small square glass or ceramic tiles, 2.5 cm, on a one-metre sheet: 40 x 40 cells, each its own blue or white, with the glaze's mottling
    taken from a ceramic-tile scan and a cell bevel for the height."""
    cells = 40
    ys, xs = np.mgrid[0:size, 0:size].astype('f4') * cells / size
    fy, fx = ys - np.floor(ys), xs - np.floor(xs)
    cid = (np.floor(ys).astype(int) % cells) * cells + np.floor(xs).astype(int) % cells
    rnd = np.random.default_rng(11).random(cells * cells).astype('f4')[cid]
    blue = np.array([0.18, 0.34, 0.52], 'f4'); white = np.array([0.78, 0.80, 0.78], 'f4'); deep = np.array([0.10, 0.22, 0.40], 'f4')
    col = np.where((rnd < 0.62)[..., None], blue, np.where((rnd < 0.88)[..., None], white, deep)).astype('f4')
    col = col * (0.88 + 0.24 * np.random.default_rng(12).random(cells * cells).astype('f4')[cid])[..., None]
    mott = lum(scan(src, 'floor_tiles_08', size)[0]); mott = mott / mott.mean()
    col = col * (0.85 + 0.15 * N.blur(mott, 1.0))[..., None]
    edge = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy))
    grout = (edge < 0.075).astype('f4'); bevel = np.clip(edge / 0.2, 0, 1)
    col = col * (1 - grout[..., None]) + np.array([0.46, 0.45, 0.42], 'f4') * grout[..., None]
    h = bevel * (1 - grout) * 0.7 + 0.1
    return col.astype('f4'), N.blur(h, 0.8).astype('f4')

def build(src):
    tiles, normals = {}, {}
    S = TILE
    # 1. render, new: the fine stucco of the painted plaster scan, flattened; nothing but grain.
    c, h, r, nm = scan(src, 'painted_plaster_wall', S)
    tiles['render_new'] = (neutral(c, 0.0, 0.82, 0.55), h); normals['render_new'] = (nm, np.clip(r + 0.05, 0, 1), dirt_mask(h, 1) * 0.35)
    # 2. render, old: the same scan at full contrast, with run-down dirt baked into the colour and a darker, rougher grain.
    d = dirt_mask(h, 2)
    tiles['render_old'] = (neutral(c, 0.15, 0.78, 1.5) * (1 - 0.30 * d[..., None]), h); normals['render_old'] = (nm, np.clip(r + 0.1, 0, 1), d)
    # 3. render, patched: broken plaster showing brick, kept in its own colours but muted and paler.
    c3, h3, r3, n3 = scan(src, 'damaged_plaster', S)
    g = np.dstack([lum(c3)] * 3)
    tiles['render_patched'] = (np.clip((g + (c3 - g) * 0.8) * (0.72 / lum(c3).mean()), 0, 1), h3); normals['render_patched'] = (n3, r3, dirt_mask(h3, 3))
    # 4. ceramic brick
    c4, h4, r4, n4 = scan(src, 'brick_wall_001', S)
    g = np.dstack([lum(c4)] * 3)
    tiles['brick'] = (np.clip(g + (c4 - g) * 0.85, 0, 1), h4); normals['brick'] = (n4, r4, dirt_mask(h4, 4))
    # 5. cement block: the scan is dark brown; pulled to a cement grey
    c5, h5, r5, n5 = scan(src, 'concrete_block_wall_03', S)
    tiles['block'] = (neutral(c5, 0.12, 0.5, 1.4), h5); normals['block'] = (n5, r5, dirt_mask(h5, 5))
    # 6. pastilha
    c6, h6 = pastilha(src, S)
    tiles['pastilha'] = (c6, h6); normals['pastilha'] = (N.height_to_normal(h6, 6.0), np.full((S, S), 0.3, 'f4'), dirt_mask(h6, 6) * 0.4)
    # 7. weathered concrete
    c7, h7, r7, n7 = scan(src, 'concrete_wall_007', S)
    tiles['concrete'] = (neutral(c7, 0.2, 0.62, 1.3) * (1 - 0.2 * dirt_mask(h7, 7)[..., None]), h7); normals['concrete'] = (n7, r7, dirt_mask(h7, 7))
    # 8. clay roof tiles, less saturated and darker than the scan, with lichen on the upper faces in grey-green and yellow
    c8, h8, r8, n8 = scan(src, 'clay_roof_tiles_02', S)
    g = np.dstack([lum(c8)] * 3)
    c8 = g + (c8 - g) * 0.45
    target = np.array([0.38, 0.28, 0.24], 'f4')       # measured: Casa na Rua Almirante Joao Candido Brasil, eave pantiles, +-0.05 (sunlit ones are paler)
    c8 = np.clip(c8 * (target / c8.reshape(-1, 3).mean(0)), 0, 1)
    lich = N.histogram_scan(N.fbm(S, 5, 5, seed=8) * 0.7 + (1 - N.occlusion(h8, S / 60.0, 3.0)) * 0.0 + N.levels(h8, 0.3, 0.9) * 0.4, 0.78, 0.2)
    lich = lich * np.clip(N.levels(h8, 0.35, 0.8), 0, 1)
    c8 = N.mix(c8, np.array([0.40, 0.42, 0.28], 'f4') * (0.7 + 0.5 * N.fbm(S, 40, 2, seed=9))[..., None], lich * 0.7)
    c8 = c8 * (1 - 0.25 * dirt_mask(h8, 8)[..., None])
    tiles['roof'] = (c8.astype('f4'), h8); normals['roof'] = (n8, np.clip(r8 * 0.6 + 0.3, 0, 1), np.clip(dirt_mask(h8, 8) * 0.5 + lich * 0.5, 0, 1))
    return tiles, normals

def pack(tiles, normals):
    colour = np.zeros((2 * TILE, 4 * TILE, 4), 'u1'); data = np.zeros((2 * NT, 4 * NT, 4), 'u1')
    means = {}
    for i, name in enumerate(MATERIALS):
        c, h = tiles[name]; nm, r, d = normals[name]
        x, y = (i % 4), (i // 4)
        colour[y * TILE:(y + 1) * TILE, x * TILE:(x + 1) * TILE] = np.dstack([np.clip(c, 0, 1), np.clip(h, 0, 1)]).__mul__(255).round().astype('u1')
        def small(a): return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).round().astype('u1')).resize((NT, NT), Image.LANCZOS)).astype('f4') / 255
        nn = np.dstack([small(nm[..., 0]), small(nm[..., 1]), small(r), small(d)])
        data[y * NT:(y + 1) * NT, x * NT:(x + 1) * NT] = (nn * 255).round().astype('u1')
        lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)      # sRGB to linear, as the card reads it
        means[name] = [round(float(v), 4) for v in lin.reshape(-1, 3).mean(0)]
    return colour, data, means

def write(path, a, colour):
    h, w = a.shape[:2]
    open(path, 'wb').write(b'BPIC' + struct.pack('<III', w, h, 1 if colour else 0) + a.tobytes())

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    t, n = build(src); colour, data, means = pack(t, n)
    write(os.path.join(out, 'walls_atlas.pic'), colour, True); write(os.path.join(out, 'walls_atlas_n.pic'), data, False)
    print(json.dumps(means))
