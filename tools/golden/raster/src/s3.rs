//! Section 3: vrooom-tex. BC decode and 2D sampling through the original's per-lane scalar path.

use crate::gen::*;
use vrooom_tex::abi::*;
use vrooom_tex::bc::*;
use vrooom_tex::texture::vrooom_sample_wave_fallback;
use vrooom_tex::{TexWaveRequest, IMG_LAYOUT_BC};

pub const FORMATS: [(u32, bool); 8] = [
    (VK_FORMAT_BC1_RGB_UNORM_BLOCK, false),
    (VK_FORMAT_BC1_RGBA_SRGB_BLOCK, true),
    (VK_FORMAT_BC1_RGBA_UNORM_BLOCK, false),
    (VK_FORMAT_BC3_UNORM_BLOCK, false),
    (VK_FORMAT_BC3_SRGB_BLOCK, true),
    (VK_FORMAT_BC5_UNORM_BLOCK, false),
    (VK_FORMAT_BC7_UNORM_BLOCK, false),
    (VK_FORMAT_BC7_SRGB_BLOCK, true),
];
const VK_FORMAT_R8G8B8A8_UNORM: u32 = 37;
const VK_FORMAT_R8G8B8A8_SRGB: u32 = 43;

/// 16 random bytes; for BC7 the first byte gets a random mode (or none, now and then).
pub fn block(g: &mut G, fmt: u32) -> [u8; 16] {
    let mut b = [0u8; 16];
    for k in 0..4 {
        b[k * 4..k * 4 + 4].copy_from_slice(&g.next().to_le_bytes());
    }
    if fmt == VK_FORMAT_BC7_UNORM_BLOCK || fmt == VK_FORMAT_BC7_SRGB_BLOCK {
        let mode = g.ri(9);
        b[0] = if mode == 8 { 0 } else { (b[0] & !(((1u32 << (mode + 1)) - 1) as u8)) | (1 << mode) };
    }
    b
}

pub fn bc(out: &mut Vec<(String, u64)>) {
    let mut g = G::new(0xbc7e0011);
    for round in 0..4000 {
        let (fmt, _) = FORMATS[round % FORMATS.len()];
        let blk = block(&mut g, fmt);
        for ly in 0..4 {
            for lx in 0..4 {
                let px = unsafe { decode_bc_texel(fmt, blk.as_ptr(), lx, ly) };
                for c in px {
                    g.hf(c);
                }
            }
        }
    }
    out.push(("bc".into(), g.h));
}

fn mip_dim(b: u32, m: u32) -> u32 {
    (b >> m).max(1)
}

/// Random images and samplers, sampled a quad at a time by the original's wave fallback with a LOD bias (which sends it down the
/// per-lane scalar path for every format).
pub fn tex(out: &mut Vec<(String, u64)>) {
    let mut g = G::new(0x7e8a0012);
    for round in 0..500 {
        let kind = round % 10; // 0 rgba8, 1 rgba8 srgb, 2.. bc
        let (w, h) = (1 + g.ri(40), 1 + g.ri(40));
        let mut levels = 1;
        while (w.max(h) >> (levels - 1)) > 1 {
            levels += 1;
        }
        let levels = if g.ri(4) == 0 { 1 } else { levels };
        let (fmt, bpp, bw) = match kind {
            0 => (VK_FORMAT_R8G8B8A8_UNORM, 4u32, 1u32),
            1 => (VK_FORMAT_R8G8B8A8_SRGB, 4, 1),
            k => (FORMATS[(k - 2) as usize].0, bc_block_bytes(FORMATS[(k - 2) as usize].0), 4),
        };
        let mut data: Vec<u8> = Vec::new();
        let mut offs = [0u64; 16];
        let mut strides = [0u32; 16];
        for m in 0..levels {
            let (mw, mh) = (mip_dim(w, m as u32), mip_dim(h, m as u32));
            offs[m] = data.len() as u64;
            let (bx, by) = ((mw + bw - 1) / bw, (mh + bw - 1) / bw);
            strides[m] = bx * bpp;
            for _ in 0..by {
                for _ in 0..bx {
                    if bw == 4 {
                        let b = block(&mut g, fmt);
                        data.extend_from_slice(&b[..bpp as usize]);
                    } else {
                        let p = g.next().to_le_bytes();
                        data.extend_from_slice(&p);
                    }
                }
            }
        }
        let mut img = DescriptorImageBinding {
            ptr: data.as_mut_ptr(),
            size: data.len() as u64,
            width: w,
            height: h,
            format: fmt,
            bpp,
            mip_count: levels as u32,
            block_w: bw as u8,
            block_h: bw as u8,
            ..Default::default()
        };
        img.mip_offsets = offs;
        img.mip_strides = strides;
        if bw == 4 {
            img.layout_kind = IMG_LAYOUT_BC;
        } else {
            // an RGBX texture: the swizzle (alpha is one) sends the original off its RGBA8 kernels, onto the scalar path
            img.swizzle = [0, 0, 0, 2];
        }
        let samp = DescriptorSamplerBinding {
            mag_filter: g.ri(2),
            min_filter: g.ri(2),
            mipmap_mode: g.ri(2),
            address_u: g.ri(3),
            address_v: g.ri(3),
            mip_lod_bias: if g.ri(2) == 0 { 0.0 } else { g.rf(-1.5, 1.5) },
            min_lod: if g.ri(3) == 0 { g.rf(0.0, 2.0) } else { 0.0 },
            max_lod: if g.ri(3) == 0 { g.rf(0.0, 3.0) } else { 1000.0 },
            ..Default::default()
        };
        g.hu(samp.mag_filter);
        for _quad in 0..6 {
            let (u0, v0) = (g.rf(-2.0, 3.0), g.rf(-2.0, 3.0));
            let scale = [0.0005f32, 0.004, 0.03, 0.12, 0.5][g.ri(5) as usize];
            let (a, b, c, d) = (g.rf(-1.0, 1.0) * scale, g.rf(-1.0, 1.0) * scale, g.rf(-1.0, 1.0) * scale, g.rf(-1.0, 1.0) * scale);
            let mut req: TexWaveRequest = unsafe { core::mem::zeroed() };
            req.img = &img;
            req.samp = &samp;
            req.lane_count = 4;
            req.flags = 1 << 2; // BIAS
            req.active_quad_mask = 1;
            for lane in 0..4usize {
                let (ix, iy) = ((lane & 1) as f32, (lane >> 1) as f32);
                req.data[0][lane] = u0 + ix * a + iy * c;
                req.data[1][lane] = v0 + ix * b + iy * d;
                req.data[3][lane] = if g.ri(2) == 0 { 0.0 } else { g.rf(-1.0, 1.0) };
            }
            let inputs = req.data;
            unsafe { vrooom_sample_wave_fallback(&mut req) };
            for lane in 0..4 {
                g.hf(inputs[0][lane]);
                g.hf(inputs[1][lane]);
                g.hf(inputs[3][lane]);
                for c in 0..4 {
                    g.hf(req.data[c][lane]);
                }
            }
        }
    }
    out.push(("tex".into(), g.h));
}

/// Not hashed: how far apart the original's own RGBA8 paths are (scalar per-lane path against its prepared kernels, with and
/// without a LOD bias), over random quads. Printed to stderr.
pub fn spread() {
    let mut g = G::new(0x5b2e0013);
    let (mut d_bias, mut d_none, mut n) = (0f32, 0f32, 0);
    for round in 0..200 {
        let (w, h) = (1 + g.ri(40), 1 + g.ri(40));
        let mut levels = 1;
        while (w.max(h) >> (levels - 1)) > 1 {
            levels += 1;
        }
        let mut data: Vec<u8> = Vec::new();
        let mut offs = [0u64; 16];
        let mut strides = [0u32; 16];
        for m in 0..levels {
            let (mw, mh) = (mip_dim(w, m as u32), mip_dim(h, m as u32));
            offs[m] = data.len() as u64;
            strides[m] = mw * 4;
            for _ in 0..mw * mh {
                data.extend_from_slice(&g.next().to_le_bytes());
            }
        }
        let mk = |swz: [u8; 4], data: &mut Vec<u8>| {
            let mut img = DescriptorImageBinding {
                ptr: data.as_mut_ptr(),
                size: data.len() as u64,
                width: w,
                height: h,
                format: if round % 2 == 0 { VK_FORMAT_R8G8B8A8_UNORM } else { VK_FORMAT_R8G8B8A8_SRGB },
                bpp: 4,
                mip_count: levels as u32,
                ..Default::default()
            };
            img.mip_offsets = offs;
            img.mip_strides = strides;
            img.swizzle = swz;
            img
        };
        let generic = mk([3, 4, 5, 1], &mut data);
        let fast = mk([0; 4], &mut data);
        let samp = DescriptorSamplerBinding {
            mag_filter: g.ri(2),
            min_filter: g.ri(2),
            mipmap_mode: g.ri(2),
            address_u: g.ri(3),
            address_v: g.ri(3),
            ..Default::default()
        };
        for _ in 0..6 {
            let (u0, v0) = (g.rf(-2.0, 3.0), g.rf(-2.0, 3.0));
            let s = [0.001f32, 0.01, 0.1][g.ri(3) as usize];
            let mut run = |img: &DescriptorImageBinding, bias: bool| {
                let mut req: TexWaveRequest = unsafe { core::mem::zeroed() };
                req.img = img;
                req.samp = &samp;
                req.lane_count = 4;
                req.flags = if bias { 1 << 2 } else { 0 };
                req.active_quad_mask = 1;
                for lane in 0..4usize {
                    req.data[0][lane] = u0 + (lane & 1) as f32 * s;
                    req.data[1][lane] = v0 + (lane >> 1) as f32 * s;
                }
                unsafe { vrooom_sample_wave_fallback(&mut req) };
                req.data
            };
            let a = run(&generic, true);
            let b = run(&fast, true);
            let c = run(&fast, false);
            for ch in 0..3 {
                for l in 0..4 {
                    d_bias = d_bias.max((a[ch][l] - b[ch][l]).abs());
                    d_none = d_none.max((a[ch][l] - c[ch][l]).abs());
                }
            }
            n += 1;
        }
    }
    eprintln!("rgba8: scalar path against the original's kernels, max abs diff over {n} quads: with bias {d_bias:e}, without {d_none:e}");
}
