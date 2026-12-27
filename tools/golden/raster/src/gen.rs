//! The random numbers and the hash of tools/golden/raster: the same as engine/raster/golden_support.blood, change one, change both.

pub struct G {
    pub rng: u32,
    pub h: u64,
}

impl G {
    pub fn new(seed: u32) -> G {
        G { rng: seed, h: 0xcbf29ce484222325 }
    }
    pub fn next(&mut self) -> u32 {
        let mut r = self.rng;
        r ^= r << 13;
        r ^= r >> 17;
        r ^= r << 5;
        self.rng = r;
        r
    }
    pub fn rf(&mut self, lo: f32, hi: f32) -> f32 {
        let w = self.next();
        lo + (hi - lo) * ((w >> 8) as f32 * 5.9604645e-8)
    }
    /// 0 to n-1.
    pub fn ri(&mut self, n: u32) -> u32 {
        self.next() % n
    }
    pub fn begin(&mut self) {
        self.h = 0xcbf29ce484222325;
    }
    pub fn hu(&mut self, w: u32) {
        self.h = (self.h ^ w as u64).wrapping_mul(0x100000001b3);
    }
    pub fn hf(&mut self, f: f32) {
        self.hu(f.to_bits());
    }
    pub fn hi(&mut self, i: i32) {
        self.hu(i as u32);
    }
    pub fn hl(&mut self, v: i64) {
        self.hu(v as u64 as u32);
        self.hu((v as u64 >> 32) as u32);
    }
}

/// Clip-space vertex: x, y, z, w.
pub type V4 = [f32; 4];

/// A triangle of the given kind. Kinds: 0 ordinary, 1 thin, 2 tiny, 3 huge, 4 off screen, 5 crossing the near plane.
pub fn tri(g: &mut G, kind: u32) -> [V4; 3] {
    let mut v = [[0.0f32; 4]; 3];
    match kind {
        0 => {
            for p in v.iter_mut() {
                let w = g.rf(0.5, 5.0);
                *p = [g.rf(-1.3, 1.3) * w, g.rf(-1.3, 1.3) * w, g.rf(-0.1, 1.1) * w, w];
            }
        }
        1 => {
            let w = g.rf(0.8, 3.0);
            let a = [g.rf(-1.0, 1.0), g.rf(-1.0, 1.0)];
            let b = [g.rf(-1.0, 1.0), g.rf(-1.0, 1.0)];
            let t = g.rf(0.2, 0.8);
            let off = g.rf(-0.004, 0.004);
            let c = [a[0] + (b[0] - a[0]) * t + off, a[1] + (b[1] - a[1]) * t - off];
            let z = g.rf(0.1, 0.9);
            for (p, q) in v.iter_mut().zip([a, b, c]) {
                *p = [q[0] * w, q[1] * w, z * w, w];
            }
        }
        2 => {
            let w = g.rf(0.8, 3.0);
            let cx = g.rf(-1.0, 1.0);
            let cy = g.rf(-1.0, 1.0);
            let z = g.rf(0.1, 0.9);
            for p in v.iter_mut() {
                *p = [(cx + g.rf(-0.012, 0.012)) * w, (cy + g.rf(-0.012, 0.012)) * w, z * w, w];
            }
        }
        3 => {
            for p in v.iter_mut() {
                let w = g.rf(0.5, 3.0);
                *p = [g.rf(-60.0, 60.0) * w, g.rf(-60.0, 60.0) * w, g.rf(0.0, 1.0) * w, w];
            }
        }
        4 => {
            for p in v.iter_mut() {
                let w = g.rf(0.5, 3.0);
                *p = [g.rf(1.5, 6.0) * w, g.rf(-3.0, 3.0) * w, g.rf(0.0, 1.0) * w, w];
            }
        }
        _ => {
            for p in v.iter_mut() {
                let w = g.rf(-1.0, 3.0);
                *p = [g.rf(-1.5, 1.5) * w, g.rf(-1.5, 1.5) * w, g.rf(-1.0, 1.5), w];
            }
        }
    }
    v
}
