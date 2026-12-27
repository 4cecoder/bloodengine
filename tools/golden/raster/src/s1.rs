//! Section 1: vrooom-rast. Triangle setup, clipping, tile coverage, depth plane, interpolation.

use crate::gen::*;
use vrooom_rast::*;

pub const VW: u32 = 61;
pub const VH: u32 = 43;

pub fn vp() -> Viewport {
    Viewport::new(VW, VH)
}

pub fn cv(p: V4, var: [f32; 4]) -> ClipVertex {
    let mut v = ClipVertex::default();
    v.pos = p;
    v.varyings[..4].copy_from_slice(&var);
    v
}

/// A random triangle of `kind` with four random varyings per vertex.
pub fn rtri(g: &mut G, kind: u32) -> [ClipVertex; 3] {
    let p = tri(g, kind);
    let mut out = [ClipVertex::default(); 3];
    for k in 0..3 {
        let var = [g.rf(-2.0, 2.0), g.rf(-2.0, 2.0), g.rf(-2.0, 2.0), g.rf(-2.0, 2.0)];
        out[k] = cv(p[k], var);
    }
    out
}

pub fn hash_setup(g: &mut G, t: &TriangleSetup, nvar: usize) {
    for f in [t.x0, t.y0, t.z0, t.dz10, t.dz20, t.q0, t.q1, t.q2, t.db1_dx, t.db1_dy, t.db2_dx, t.db2_dy] {
        g.hf(f);
    }
    for c in 0..nvar {
        for k in 0..3 {
            g.hf(t.varyings[c][k]);
        }
    }
    for e in &t.edges {
        g.hl(e.a);
        g.hl(e.b);
        g.hl(e.c);
        g.hl(e.bias);
    }
    g.hi(t.bbox.min_x);
    g.hi(t.bbox.min_y);
    g.hi(t.bbox.max_x);
    g.hi(t.bbox.max_y);
    g.hu(t.is_front_facing);
    g.hf(t.z_clamp_min);
    g.hf(t.z_clamp_max);
}

pub fn opts(g: &mut G) -> (CullMode, FrontFace, RasterOptions, PixelRect) {
    let cull = match g.ri(4) {
        0 => CullMode::None,
        1 => CullMode::None,
        2 => CullMode::Back,
        _ => CullMode::Front,
    };
    let front = if g.ri(2) == 0 { FrontFace::CounterClockwise } else { FrontFace::Clockwise };
    let mut o = RasterOptions::default();
    o.depth_clamp = g.ri(4) == 0;
    o.depth_bias_enable = g.ri(2) == 0;
    o.depth_bias_constant = g.rf(-4.0, 4.0);
    o.depth_bias_slope = g.rf(-3.0, 3.0);
    o.depth_bias_clamp = [0.0, 0.01, -0.01][g.ri(3) as usize];
    o.depth_res_r = [0.0, 1.0 / 16_777_215.0, 1.0 / 65535.0][g.ri(3) as usize];
    let scissor = if g.ri(3) == 0 {
        let x0 = g.ri(30) as i32;
        let y0 = g.ri(20) as i32;
        PixelRect { min_x: x0, min_y: y0, max_x: x0 + 5 + g.ri(50) as i32, max_y: y0 + 5 + g.ri(30) as i32 }
    } else {
        PixelRect { min_x: 0, min_y: 0, max_x: 4096, max_y: 4096 }
    };
    (cull, front, o, scissor)
}

pub fn fixed(out: &mut Vec<(String, u64)>) {
    let mut g = G::new(0x1234abcd);
    let specials = [
        f32::NAN, f32::INFINITY, f32::NEG_INFINITY, 0.0, -0.0, 8_000_000.0, -8_000_000.0, 8_000_001.0, 1e30, -1e30, 1e-30, 0.001953125,
        -0.001953125, 0.005859375, 0.5, 1.5, 2.5, 255.5 / 256.0, 16_777_216.0, 0.0019531252,
    ];
    for s in specials {
        g.hi(Fixed24_8::from_f32(s).0);
    }
    for i in 0..3000u32 {
        let v = match i % 4 {
            0 => g.rf(-70.0, 70.0),
            1 => g.rf(-9e6, 9e6),
            2 => (g.ri(65536) as f32 - 32768.0) / 512.0,
            _ => g.rf(-1.0, 1.0) * 1e-2,
        };
        g.hi(Fixed24_8::from_f32(v).0);
    }
    out.push(("fixed".into(), g.h));
}

pub fn setup(out: &mut Vec<(String, u64)>) {
    let mut g = G::new(0x5e7a0001);
    for i in 0..1500u32 {
        let [v0, v1, v2] = rtri(&mut g, i % 6);
        let (cull, front, o, scissor) = opts(&mut g);
        let mut t = TriangleSetup::default();
        let ok = t.build_with_opts(&v0, &v1, &v2, &vp(), scissor, cull, front, 4, &o);
        g.hu(ok as u32);
        if ok {
            hash_setup(&mut g, &t, 4);
        }
    }
    out.push(("setup".into(), g.h));
}

pub fn clip(out: &mut Vec<(String, u64)>) {
    let mut g = G::new(0xc11b0002);
    for i in 0..1500u32 {
        let [v0, v1, v2] = rtri(&mut g, i % 6);
        let clamp = g.ri(4) == 0;
        let mut poly = [ClipVertex::default(); MAX_CLIP_POLY_VERTS];
        let n = clip_triangle_vulkan_guard_band(&v0, &v1, &v2, 4, clamp, false, 0, 0, 0, 0, &mut poly);
        g.hu(n as u32);
        for v in &poly[..n] {
            for f in v.pos {
                g.hf(f);
            }
            for c in 0..4 {
                g.hf(v.varyings[c]);
            }
        }
    }
    out.push(("clip".into(), g.h));
}

fn hash_cover(g: &mut G, t: &TriangleSetup, clip_rect: PixelRect, samples: &SampleLocations) {
    let (tx0, ty0, tx1, ty1) = t.bbox.tile_bounds();
    for ty in (ty0 - 1)..(ty1 + 1) {
        for tx in (tx0 - 1)..(tx1 + 1) {
            let (px, py) = (tx * 8, ty * 8);
            let (e, l) = evaluate_tile_8x8(&t.edges, clip_rect, px, py);
            g.hl(e as i64);
            g.hl(l as i64);
            let m = evaluate_tile_8x8_msaa4(&t.edges, clip_rect, px, py, samples);
            g.hl(m.exec_mask as i64);
            g.hl(m.live_mask as i64);
            g.hu(m.interior_quad_mask as u32);
            for w in m.sample_cov.chunks(4) {
                g.hu(u32::from_le_bytes([w[0], w[1], w[2], w[3]]));
            }
        }
    }
}

/// Tiles of a triangle: single sample, 4 samples, any sample offset, 32 and 64 pixel blocks.
pub fn cover(out: &mut Vec<(String, u64)>) {
    let mut g = G::new(0xc0be0003);
    for i in 0..400u32 {
        let [v0, v1, v2] = rtri(&mut g, i % 4);
        let mut t = TriangleSetup::default();
        let scissor = PixelRect { min_x: 0, min_y: 0, max_x: 4096, max_y: 4096 };
        if !t.build_with_opts(&v0, &v1, &v2, &vp(), scissor, CullMode::None, FrontFace::CounterClockwise, 0, &RasterOptions::default()) {
            g.hu(0);
            continue;
        }
        let r = if g.ri(3) == 0 {
            let x0 = g.ri(30) as i32;
            let y0 = g.ri(20) as i32;
            PixelRect { min_x: x0, min_y: y0, max_x: x0 + 5 + g.ri(40) as i32, max_y: y0 + 5 + g.ri(30) as i32 }
        } else {
            vp().pixel_rect()
        };
        hash_cover(&mut g, &t, r, &SampleLocations::STANDARD_4X);
        let (ox, oy) = (g.ri(256) as i32, g.ri(256) as i32);
        let (tx0, ty0, tx1, ty1) = t.bbox.tile_bounds();
        for ty in ty0..ty1 {
            for tx in tx0..tx1 {
                let (e, l) = evaluate_tile_8x8_subpixel(&t.edges, r, tx * 8, ty * 8, ox, oy);
                g.hl(e as i64);
                g.hl(l as i64);
            }
        }
        for by in -1..3 {
            for bx in -1..3 {
                let (x, y) = (bx * 32, by * 32);
                let one = SampleLocations::SINGLE_CENTER;
                let four = SampleLocations::STANDARD_4X;
                let cl = |c: SuperTileCover| match c {
                    SuperTileCover::Reject => 0,
                    SuperTileCover::Partial => 1,
                    SuperTileCover::Full => 2,
                };
                g.hu(cl(evaluate_supertile_generic::<false, 32>(&t.edges, r, x, y, &one)));
                g.hu(cl(evaluate_supertile_generic::<true, 32>(&t.edges, r, x, y, &four)));
                g.hu(cl(evaluate_supertile_conservative::<32>(&t.edges, r, x, y)));
                g.hu(cl(evaluate_supertile_64x64_generic::<true>(&t.edges, r, x, y, &four)));
                g.hu(cl(evaluate_supertile_64x64_conservative(&t.edges, r, x, y)));
            }
        }
    }
    out.push(("cover".into(), g.h));
}

/// The depth plane, depth at points and the bounds over boxes.
pub fn depth(out: &mut Vec<(String, u64)>) {
    let mut g = G::new(0xde97b004);
    for i in 0..600u32 {
        let [v0, v1, v2] = rtri(&mut g, i % 3);
        let (_, _, o, _) = opts(&mut g);
        let mut t = TriangleSetup::default();
        let scissor = PixelRect { min_x: 0, min_y: 0, max_x: 4096, max_y: 4096 };
        if !t.build_with_opts(&v0, &v1, &v2, &vp(), scissor, CullMode::None, FrontFace::CounterClockwise, 0, &o) {
            g.hu(0);
            continue;
        }
        for _ in 0..6 {
            let (tx, ty) = (g.ri(8) as i32 * 8, g.ri(6) as i32 * 8);
            let (z, dx, dy) = t.tile_z_plane(tx, ty);
            g.hf(z);
            g.hf(dx);
            g.hf(dy);
            let (cx, cy) = (g.rf(0.0, 8.0), g.rf(0.0, 8.0));
            g.hf(TriangleSetup::eval_tile_depth_unclamped(z, dx, dy, cx, cy));
            let (px, py) = (g.rf(-5.0, 70.0), g.rf(-5.0, 50.0));
            g.hf(t.eval_depth_unclamped(px, py));
            g.hf(t.eval_depth_at(px, py));
        }
        g.hf(t.eval_depth_unclamped(1e7, -3e7));
        for _ in 0..4 {
            let (x0, y0) = (g.ri(50) as i32, g.ri(40) as i32);
            let (x1, y1) = (x0 + 1 + g.ri(12) as i32, y0 + 1 + g.ri(10) as i32);
            let res = [0.0, 1.0 / 16_777_215.0, 1.0 / 65535.0][g.ri(3) as usize];
            let (a, b) = t.box_depth_bounds(x0, y0, x1, y1, res);
            g.hf(a);
            g.hf(b);
            let (a, b) = t.box_depth_bounds_msaa(x0, y0, x1, y1, res);
            g.hf(a);
            g.hf(b);
        }
    }
    out.push(("depth".into(), g.h));
}

/// Perspective-correct interpolation of a wave of 64 pixels (with 3 slots: the general path; with 4 slots: the fixed one).
pub fn interp(out: &mut Vec<(String, u64)>) {
    let mut g = G::new(0x1a7e0005);
    for i in 0..500u32 {
        let [v0, v1, v2] = rtri(&mut g, i % 2);
        let mut t = TriangleSetup::default();
        let scissor = PixelRect { min_x: 0, min_y: 0, max_x: 4096, max_y: 4096 };
        if !t.build_with_opts(&v0, &v1, &v2, &vp(), scissor, CullMode::None, FrontFace::CounterClockwise, 4, &RasterOptions::default()) {
            g.hu(0);
            continue;
        }
        if i % 5 == 0 {
            // an affine triangle: all w equal
            let w = v0.pos[3];
            let mut a = v0;
            let mut b = v1;
            let mut c = v2;
            for p in [&mut a, &mut b, &mut c] {
                p.pos = [p.pos[0] / p.pos[3] * w, p.pos[1] / p.pos[3] * w, p.pos[2] / p.pos[3] * w, w];
            }
            t.build_with_opts(&a, &b, &c, &vp(), scissor, CullMode::None, FrontFace::CounterClockwise, 4, &RasterOptions::default());
        }
        for slots in [3usize, 4] {
            let (tx, ty) = (g.ri(8) as i32 * 8, g.ri(6) as i32 * 8);
            let qmask = [0xFFFFu32, 0x5555, 0x0F0F, g.ri(65536)][g.ri(4) as usize];
            let mut bufs = vec![[-999.0f32; 64]; slots];
            let dsts: Vec<WaveVaryingDst> =
                (0..slots).map(|k| WaveVaryingDst { dst: bufs[k].as_mut_ptr(), slot: k as u32, _pad: 0 }).collect();
            unsafe {
                eval_wave_persp_varyings(&t, tx, ty, qmask, std::ptr::null_mut(), std::ptr::null_mut(), dsts.as_ptr(), slots as u32);
            }
            g.hu(qmask);
            for lane in 0..64 {
                if (qmask >> (lane / 4)) & 1 != 0 {
                    for k in 0..slots {
                        g.hf(bufs[k][lane]);
                    }
                }
            }
        }
    }
    out.push(("interp".into(), g.h));
}

/// The two-level Hi-Z table: resets, tests with every compare operator and updates, including NaN and infinite ranges.
pub fn hiz(out: &mut Vec<(String, u64)>) {
    use vrooom_rop::depth_stencil::{HiZResult, HiZTable};
    use vrooom_sched::{morton_st_idx, morton_tile_idx, SuperTileSize};
    let mut g = G::new(0x41b20006);
    let table = HiZTable::new_boxed_with_size(SuperTileSize::S64);
    let ops = [0u32, 1, 2, 3, 4, 5, 6, 7];
    let code = |r: HiZResult| match r {
        HiZResult::TrivialReject => 0,
        HiZResult::TrivialAccept => 1,
        HiZResult::Indeterminate => 2,
    };
    for _round in 0..40 {
        let x0 = g.ri(100) as i32;
        let y0 = g.ri(100) as i32;
        let area = PixelRect { min_x: x0, min_y: y0, max_x: x0 + 1 + g.ri(150) as i32, max_y: y0 + 1 + g.ri(90) as i32 };
        let lo = match g.ri(8) {
            0 => f32::NAN,
            1 => f32::NEG_INFINITY,
            _ => g.rf(0.0, 0.5),
        };
        let hi = g.rf(0.5, 1.0);
        table.reset_area(area, lo, hi);
        for _ in 0..60 {
            let (tx, ty) = (g.ri(32), g.ri(24));
            let op = ops[g.ri(8) as usize];
            let zmin = g.rf(-0.1, 1.1);
            let mut zmax = zmin + g.rf(0.0, 0.4);
            if g.ri(16) == 0 {
                zmax = f32::NAN;
            }
            let idx = morton_tile_idx(tx, ty);
            let (bx, by) = (g.ri(4), g.ri(3));
            let bidx = morton_st_idx(bx, by);
            unsafe {
                g.hu(code(table.test_tile(idx, op, zmin, zmax)));
                g.hu(code(table.test_supertile(bidx, op, zmin, zmax)));
                if g.ri(2) == 0 {
                    let wmin = g.rf(0.0, 1.0);
                    let wmax = if g.ri(20) == 0 { f32::INFINITY } else { wmin + g.rf(0.0, 0.3) };
                    table.update_tile(idx, wmin, wmax, g.ri(3) == 0);
                }
                if g.ri(2) == 0 {
                    let wmin = g.rf(0.0, 1.0);
                    let wmax = wmin + g.rf(0.0, 0.3);
                    table.update_supertile(bidx, wmin, wmax, g.ri(3) == 0);
                }
            }
        }
    }
    out.push(("hiz".into(), g.h));
}
