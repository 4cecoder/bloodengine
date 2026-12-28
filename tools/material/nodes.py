"""Texture nodes for the offline baker: tiling noises, warp, slope blur, curvature and occlusion from height, edge wear, levels,
height-aware blending and a make-it-tile for photographs. Everything works on float32 arrays in 0..1, wraps round at the edges (so every
result tiles), and is deterministic for a seed.

Written for this engine from the usual published definitions of these nodes (Perlin's value noise, Worley's cells, Gaussian blur,
Laplacian curvature, horizon occlusion, Hoppe-style height blends). The node *lists* of MaterialCraft (MIT OR Apache-2.0, storytold/materialcraft)
and Material Maker (MIT, RodZill4) were read to choose what is worth having; no code from either was copied, and nothing from TextureLab
(GPL-3.0) was opened beyond the public list of its node kinds. See tools/material/README.md."""
import numpy as np

def _rng(seed): return np.random.default_rng(seed)

def blur(a, radius):
    """Gaussian blur with wrap-round edges, by FFT; `radius` is the standard deviation in pixels. Works on 2-D and on [h,w,c]."""
    if radius <= 0: return a.copy()
    h, w = a.shape[:2]
    fy = np.fft.fftfreq(h)[:, None]; fx = np.fft.fftfreq(w)[None, :]
    k = np.exp(-2.0 * (np.pi * radius) ** 2 * (fx * fx + fy * fy)).astype('f4')
    if a.ndim == 3: k = k[..., None]
    return np.fft.ifft2(np.fft.fft2(a, axes=(0, 1)) * k, axes=(0, 1)).real.astype('f4')

def value_noise(size, cells, seed=0):
    """Smooth random values on a periodic grid of `cells` x `cells` points, interpolated with the quintic fade. In 0..1."""
    g = _rng(seed).random((cells, cells)).astype('f4')
    xs = (np.arange(size) + 0.5) * cells / size
    i = np.floor(xs).astype(int); f = (xs - i).astype('f4')
    u = f * f * f * (f * (f * 6 - 15) + 10)
    i0, i1 = i % cells, (i + 1) % cells
    a = g[i0][:, i0]; b = g[i0][:, i1]; c = g[i1][:, i0]; d = g[i1][:, i1]
    ux = u[None, :]; uy = u[:, None]
    return (a * (1 - ux) + b * ux) * (1 - uy) + (c * (1 - ux) + d * ux) * uy

def fbm(size, cells=4, octaves=5, gain=0.5, seed=0):
    """Fractal sum of value noises, each octave doubling the cells; normalised to 0..1. Tiles because every octave does."""
    total = np.zeros((size, size), 'f4'); amp = 1.0; norm = 0.0
    for o in range(octaves):
        total += amp * value_noise(size, cells * 2 ** o, seed * 131 + o)
        norm += amp; amp *= gain
    return total / norm

def worley(size, cells=8, seed=0, mode='f1'):
    """Cellular noise: distance to the nearest of one random point per cell, wrapping. 'f1' nearest, 'edge' f2-f1 (cell borders).
    In 0..1 after scaling by the cell size."""
    pts = _rng(seed).random((cells, cells, 2)).astype('f4')
    ys, xs = (np.mgrid[0:size, 0:size].astype('f4') + 0.5) * cells / size
    cy, cx = np.floor(ys).astype(int), np.floor(xs).astype(int)
    best1 = np.full((size, size), 9.0, 'f4'); best2 = best1.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ny, nx = cy + dy, cx + dx
            p = pts[ny % cells, nx % cells]
            d = np.hypot(ys - (ny + p[..., 0]), xs - (nx + p[..., 1]))
            lo = d < best1
            best2 = np.where(lo, best1, np.minimum(best2, d)); best1 = np.where(lo, d, best1)
    out = best1 if mode == 'f1' else best2 - best1
    return np.clip(out / 1.2, 0, 1).astype('f4')

def warp(a, amount, dx, dy=None):
    """Moves each pixel of `a` by `amount` pixels along the vector (dx, dy), where dx, dy are maps in 0..1 (0.5 is no move). Bilinear, wrapping."""
    if dy is None: dy = dx
    h, w = a.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w].astype('f4')
    sx = xs + (dx - 0.5) * 2 * amount; sy = ys + (dy - 0.5) * 2 * amount
    x0 = np.floor(sx).astype(int); y0 = np.floor(sy).astype(int); fx = sx - x0; fy = sy - y0
    if a.ndim == 3: fx = fx[..., None]; fy = fy[..., None]
    g = lambda yy, xx: a[yy % h, xx % w]
    return (g(y0, x0) * (1 - fx) + g(y0, x0 + 1) * fx) * (1 - fy) + (g(y0 + 1, x0) * (1 - fx) + g(y0 + 1, x0 + 1) * fx) * fy

def gradient(h):
    """Central differences of a height map, wrapping; per pixel."""
    return (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5

def slope_blur(a, height, amount=8.0, passes=6):
    """Smears `a` downhill along `height`: each pass samples `a` a little way up the slope, so features stretch into drips and runs."""
    out = a.copy(); gx, gy = gradient(height)
    m = max(float(np.abs(gx).max()), float(np.abs(gy).max()), 1e-6)
    ex = 0.5 + 0.5 * gx / m; ey = 0.5 + 0.5 * gy / m
    for _ in range(passes):
        out = 0.5 * out + 0.5 * warp(out, amount / passes, ex, ey)
    return out

def smear_down(a, length=24, steps=8):
    """Drags `a` downwards (towards larger y), wrapping: each pixel becomes the mean of itself and `steps` copies up to `length` pixels above it,
    so spots turn into streaks the way rain runs from a sill."""
    out = np.zeros_like(a)
    for k in range(steps + 1): out += np.roll(a, int(round(length * k / steps)), 0)
    return (out / (steps + 1)).astype('f4')

def height_to_normal(h, strength=2.0):
    """Tangent-space normal map (OpenGL, green up) from height, as 0..1 RGB; `strength` is slope per unit height at the pixel scale."""
    gx, gy = gradient(h)
    n = np.dstack([-gx * strength * h.shape[1] * 0.1, gy * strength * h.shape[0] * 0.1, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return (n * 0.5 + 0.5).astype('f4')

def curvature(h, radius=2.0):
    """How much a surface bulges: Laplacian of the blurred height, centred on 0.5 (above 0.5 convex: edges and corners)."""
    b = blur(h, radius)
    lap = np.roll(b, 1, 0) + np.roll(b, -1, 0) + np.roll(b, 1, 1) + np.roll(b, -1, 1) - 4 * b
    return np.clip(0.5 - lap * radius * radius * 2.0, 0, 1).astype('f4')

def occlusion(h, radius=12.0, strength=3.0):
    """Cavity occlusion from height: how far a point lies below the blurred surface round it, in 0..1 (1 open, 0 closed)."""
    return np.clip(1.0 - np.clip(blur(h, radius) - h, 0, None) * strength, 0, 1).astype('f4')

def levels(a, lo=0.0, hi=1.0, gamma=1.0, out_lo=0.0, out_hi=1.0):
    """Input range lo..hi stretched to 0..1, then gamma, then onto out_lo..out_hi."""
    x = np.clip((a - lo) / max(hi - lo, 1e-9), 0, 1) ** (1.0 / gamma)
    return (out_lo + x * (out_hi - out_lo)).astype('f4')

def histogram_scan(a, position=0.5, width=0.1):
    """A soft threshold: 0 below position-width/2, 1 above position+width/2, linear between."""
    return np.clip((a - (position - width * 0.5)) / max(width, 1e-9), 0, 1).astype('f4')

def height_blend(h1, h2, mask, contrast=0.2):
    """Weights for two layers where the taller one shows through the mask edge: returns w, the share of layer 2. `mask` is 0 (all 1) to 1 (all 2)."""
    d = (h2 + mask * 2.0 - 1.0 * 1.0) - (h1 + (1.0 - mask) * 2.0 - 1.0)
    # d>0 where layer 2 wins; the contrast sets how soft the border between the two is.
    return np.clip(0.5 + d / max(contrast * 2, 1e-6) * 0.5, 0, 1).astype('f4')

def mix(a, b, w):
    if a.ndim == 3 and w.ndim == 2: w = w[..., None]
    return a * (1 - w) + b * w

def edge_wear(h, noise, radius=2.0, amount=0.5, grain=0.5):
    """Where paint or render has chipped off: convex edges of the height (curvature above 0.5), broken up by `noise`. In 0..1."""
    edge = np.clip((curvature(h, radius) - 0.5) * 2.0 * amount * 8.0, 0, 1)
    return np.clip(edge * (1.0 - grain + grain * 2.0 * noise), 0, 1).astype('f4')

def make_tile(a, width=0.25, lowpass=0.0):
    """Makes a picture that doesn't tile do so: shifts it by half so the seams run through the middle, then fades the shifted copy's
    border into the original with a smooth mask whose width is a fraction of the size; optionally flattens colour drift across the
    picture first (`lowpass` pixels), as a photograph's lighting gradient would otherwise show every repeat."""
    h, w = a.shape[:2]
    a = a.astype('f4')
    if lowpass > 0:
        mean = a.reshape(-1, a.shape[-1]).mean(0) if a.ndim == 3 else a.mean()
        a = a - blur(a, lowpass) + mean
    s = np.roll(np.roll(a, h // 2, 0), w // 2, 1)
    # A pyramid mask: 1 in the middle of the original, 0 on its edges, where the seams of the shifted copy are NOT.
    ys = np.abs((np.arange(h) + 0.5) / h * 2 - 1); xs = np.abs((np.arange(w) + 0.5) / w * 2 - 1)
    m = 1 - np.maximum(ys[:, None], xs[None, :])
    m = np.clip(m / max(width, 1e-6), 0, 1); m = m * m * (3 - 2 * m)
    # m=1 inside: show the original there; at the border (its seams, which tile badly) show the shifted copy whose middle is smooth.
    if a.ndim == 3: m = m[..., None]
    return (a * m + s * (1 - m)).astype('f4')

def seam_error(a):
    """Mean absolute jump across the wrap-round seam, relative to the mean jump between neighbouring pixels inside. 1 is seamless."""
    inside = (np.abs(a[:, 1:] - a[:, :-1]).mean() + np.abs(a[1:] - a[:-1]).mean()) * 0.5
    seam = (np.abs(a[:, 0] - a[:, -1]).mean() + np.abs(a[0] - a[-1]).mean()) * 0.5
    return float(seam / max(inside, 1e-9))
