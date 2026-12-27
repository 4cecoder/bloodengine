//! Section 2: vrooom-rop. Colour write and blend into RGBA8 / sRGB, 4x MSAA resolve, depth compare.

use crate::gen::*;
use vrooom_rop::depth_stencil::depth_compare;
use vrooom_rop::rop::{resolve_rt_wave_fn, resolve_tile_msaa4_to_u32, write_rt_tile_msaa4_u32, TileMsaa4};
use vrooom_rop::{ActiveAttachment, ColorBlendState};
use vrooom_vk::sys;

const W: u32 = 16;

pub fn blend_for(mode: u32) -> ColorBlendState {
    let mut b = ColorBlendState::default();
    let (sc, dc, sa, da) = match mode {
        0 => return b,
        1 => (sys::VK_BLEND_FACTOR_SRC_ALPHA, sys::VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA, sys::VK_BLEND_FACTOR_ONE, sys::VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA),
        2 => (sys::VK_BLEND_FACTOR_ONE, sys::VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA, sys::VK_BLEND_FACTOR_ONE, sys::VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA),
        _ => (sys::VK_BLEND_FACTOR_ONE, sys::VK_BLEND_FACTOR_ONE, sys::VK_BLEND_FACTOR_ONE, sys::VK_BLEND_FACTOR_ONE),
    };
    b.enable = true;
    b.src_color = sc;
    b.dst_color = dc;
    b.src_alpha = sa;
    b.dst_alpha = da;
    b
}

pub fn fmt_of(srgb: bool) -> sys::VkFormat {
    if srgb { sys::VK_FORMAT_R8G8B8A8_SRGB } else { sys::VK_FORMAT_R8G8B8A8_UNORM }
}

/// Colour values around [0, 1] with a few exact edges and NaN.
pub fn soa(g: &mut G) -> [f32; 256] {
    let mut s = [0.0f32; 256];
    for v in s.iter_mut() {
        *v = match g.ri(24) {
            0 => 0.0,
            1 => 1.0,
            2 => f32::NAN,
            3 => g.rf(-3.0, 3.0),
            _ => g.rf(0.0, 1.0),
        };
    }
    s
}

/// Pixels of a 16x16 target written by waves of 8x8 tiles: full tiles take the fast path, others the scalar one.
pub fn rop(out: &mut Vec<(String, u64)>) {
    let mut g = G::new(0x20b50007);
    let mut buf = vec![0u32; (W * W) as usize];
    for p in buf.iter_mut() {
        *p = g.next();
    }
    for _ in 0..600 {
        let srgb = g.ri(2) == 1;
        let mode = g.ri(4);
        let tx = [0i32, 8, 12, -4][g.ri(4) as usize];
        let ty = [0i32, 8, 12, -4][g.ri(4) as usize];
        let mask = if g.ri(2) == 0 { u64::MAX } else { ((g.next() as u64) << 32) | g.next() as u64 };
        g.hu(mask as u32);
        let s = soa(&mut g);
        let att = ActiveAttachment {
            ptr: buf.as_mut_ptr() as *mut u8,
            width: W,
            height: W,
            row_stride: W * 4,
            bpp: 4,
            format: fmt_of(srgb),
            layer_stride: 0,
            layer_count: 1,
            samples: 1,
            sample_stride: 0,
        };
        let blend = blend_for(mode);
        let f = resolve_rt_wave_fn(att.format, &blend, false);
        unsafe { f(&att, tx, ty, 0, mask, &s, std::ptr::null(), &blend, [0.0; 4], 0) };
        for p in buf.iter() {
            g.hu(*p);
        }
    }
    out.push(("rop".into(), g.h));
}

pub fn msaa(out: &mut Vec<(String, u64)>) {
    let mut g = G::new(0x4a5a0008);
    for round in 0..300 {
        let srgb = round % 2 == 1;
        let fmt = fmt_of(srgb);
        let mut t = TileMsaa4([0u32; 256]);
        for p in t.0.iter_mut() {
            *p = g.next();
        }
        // Samples that really differ resolve by averaging; a packed quad copies sample 0.
        let packed = if round % 3 == 0 { 0 } else { ((g.next() as u64) << 32) | g.next() as u64 };
        let r = resolve_tile_msaa4_to_u32(fmt, packed, &t);
        for p in r.0.iter() {
            g.hu(*p);
        }
    }
    out.push(("msaa_resolve".into(), g.h));
    let mut g = G::new(0x4a5a0009);
    for round in 0..300 {
        let srgb = round % 2 == 1;
        let fmt = fmt_of(srgb);
        let mode = g.ri(4);
        let mut t = TileMsaa4([0u32; 256]);
        for p in t.0.iter_mut() {
            *p = g.next();
        }
        let mut packed = 0u64;
        let mut cov = [0u8; 64];
        for c in cov.iter_mut() {
            *c = match g.ri(4) {
                0 => 0xf,
                1 => 0,
                _ => (g.next() & 0xf) as u8,
            };
        }
        let mut mask = if g.ri(2) == 0 { u64::MAX } else { ((g.next() as u64) << 32) | g.next() as u64 };
        if round % 10 == 0 {
            // a whole covered tile: the original's single-sample fast path
            cov = [0xf; 64];
            mask = u64::MAX;
        }
        let s = soa(&mut g);
        let blend = blend_for(mode);
        unsafe {
            write_rt_tile_msaa4_u32(&mut t, &mut packed, fmt, 0, 0, 8, 8, true, 0, mask, &cov, &s, std::ptr::null(), &blend, [0.0; 4], false, 0, false);
        }
        // What the picture shows: every pixel resolved.
        let r = resolve_tile_msaa4_to_u32(fmt, packed, &t);
        for p in r.0.iter() {
            g.hu(*p);
        }
    }
    out.push(("msaa_write".into(), g.h));
}

pub fn compare(out: &mut Vec<(String, u64)>) {
    let mut g = G::new(0xc0a40010);
    for _ in 0..4000 {
        let op = g.ri(8);
        let a = if g.ri(20) == 0 { f32::NAN } else { g.rf(0.0, 1.0) };
        let b = if g.ri(4) == 0 { a } else { g.rf(0.0, 1.0) };
        g.hu(depth_compare(op, a, b) as u32);
    }
    out.push(("compare".into(), g.h));
}
