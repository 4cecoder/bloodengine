# Lighting the hospital

**Use room-local diffuse probes, raster sun shadows and tiled panel lists.** The hospital has
8,800 ceiling panels but only seven in the patient room below. Reject other rooms before
spending a shadow sample. People need contact shadows now. Their effect on average room
colour can wait. Keep the CPU path tracer for measurements.

## The town's rooms: light left on the walls

The town doesn't run the probe grids above. `light_storey` works out once, at load, what each room's lamps and windows leave in
it, on a 25 cm grid of each storey's plan (50 cm for a plan as large as the hospital's), a space (a room, or rooms with an open way between) at a time. Each lamp's light, as
the shaders cast it, is followed to the floor, walls and ceiling of its room, in the colours that can be seen there; things
standing about send back half of what they catch in the way. The enclosure then sends it round (ρ/(1−ρ)), gathered about each
lamp. A second picture holds all of a space's lamps' own light on its floor, so that far off, where the shaders' few listed
lamps end, the same light goes on. The daylight's factor falls off as the cube of the way from a window.

`apps/town/glow_tests.blood` holds it against the path tracer. Lamps: in thirteen rooms of the hotel and hospital floor, walls and
ceiling are within 30%, and the test fails past that. Others it only prints: ceilings to 36% short, the hospital's lobby floor 50% over,
and under stairs nothing like it. Daylight: by a bedroom window, curtains away, the floor is about 11.5 times as bright as
across the room (the tracer: 13). Over the day it goes with the light out of doors: at 8 about half as much as the tracer has
against noon, at 17.6 a sixth more. A hall's floor between its lamps is as even as the tracer's.

What doesn't work: shut and open doors are alike; on walls the far light is the floor's value times 0.8, and the ceiling's times
0.35; the grid is flat, so a tall room is lit alike from skirting to ceiling; far lamps cast no shadows from the things in the
way; the share a thing sends back (half) was picked, not derived; the eye does not open further indoors early and late.

A hall open to the storey over it counts the lamps up there, and its upper walls are worked out with the whole height. The
hospital's has round lamps let in under its ceiling's slats, three metres apart, and a lit band over the welcome desk; each
stair's landing has a bulkhead lamp. A clear pane sends back 8% of what reaches it: its colour in the kit is what it lets
through.

## Reproduce it

Run `blood run --release light_demo.main` at the repo root. Append `-- bench`, `-- floor`,
`-- probes` or `-- room12` for one job. With no arguments it replaces eight PNGs in
`apps/light_demo`. May 10 2025, UTC−3, seed 42. Weather at (2681,−2329) map metres.
Cameras and geometry are in hospital-local metres.

| 7.room01 at 08 | 12 | 17 |
|---|---|---|
| ![08](../../apps/light_demo/room08.png) | ![12](../../apps/light_demo/room12.png) | ![17](../../apps/light_demo/room17.png) |

| 7.hall_back at 22 | 1.lobby at 10, including level two |
|---|---|
| ![Hall](../../apps/light_demo/corridor.png) | ![Lobby](../../apps/light_demo/lobby.png) |

Against the [actual hospital lobby](https://www.walterpmoore.com/projects/mission-hospital-advanced-medicine),
the wood reflection and tall sidelights read well. The ceiling is dark, the reception wall bare
and the hall empty. The void has slats and no local panels. A [photographed bed and corridor](https://www.tvo.org/article/ontarios-mental-health-crisis-part-1-why-its-so-hard-to-access-care)
shows brighter side fill, fabric shadows and broken lamp reflections. Our corridor is too uniform.
At 17 the room is still too amber. The blank windows show the two-tone environment.
The box bed, flat sheets and missing campus limit realism.

## Checks

`Scene.box` expands oriented `be.place.Block` solids to 12 triangles. Add arbitrary triangles
before `build`. The flat midpoint BVH skips missed subtrees. Two-sided
[Möller–Trumbore](https://doi.org/10.1080/10867651.1997.10487468) hits use a 0.4 mm secondary
origin offset. [Kajiya](https://doi.org/10.1145/15922.15902) paths sample cosine hemispheres
(PDF μ/π, throughput × albedo), explicitly test sun and moon, and find sky and panel emission
by intersection. After four hits survive with min(0.95,max throughput), divide survivors by
that probability. Twelve hits maximum. Single-threaded, per-pixel `be.core.Random`, stable sum.
Diffuse RGB only. Rare panel hits are noisy. Truncation drops long paths. Windows are openings.

* White diffuse plane under a unit upper hemisphere returned 1 within 10⁻⁵.
* [CIE 171:2006 §5.6 scenario 1, table 1.7](https://content.gitbook.com/content/fKJnzF2TwHA3APPbiCpF/blobs/bxotm0zgXgVtLVOBOx7w/CIE171_Testing.pdf#page=19).
  A 0.5 m square, ρ=0.8, 45° distant light, downward receivers 3 m above.
  With 500,000 samples each, 100E/(ρ Ehorizontal) was 0.889 and 0.473 at J and G
  vs 0.864 and 0.491. Misses count zero, equivalent to the black surround.
* Six upward floor receivers outside the bed, 32,768 paths each. Exclude first-hit emitters
  and sky, multiply mean incident radiance by π. Relative L1 = Σ|Yprobe−Ytrace|/ΣYtrace.
  The local window coefficient was fitted at noon (36.3% before fitting). Same room at other times.

| Rio hour | Traced indirect lux, truncated | Probe lux | Relative L1 |
|---|---|---|---|
| 08 | 1593 1536 974 1076 862 890 | 1077 1214 948 993 850 834 | 14.6% |
| 12 | 2456 2161 1888 2006 1720 1614 | 2107 2384 1877 1954 1686 1633 | 5.8% |
| 17 | 529 542 532 547 625 447 | 422 440 449 434 459 429 | 18.3% |

| Noon probes + direct | 1,024 paths/pixel | Absolute RGB error ×4 |
|---|---|---|
| ![Probes](../../apps/light_demo/probes.png) | ![Reference](../../apps/light_demo/reference.png) | ![Error](../../apps/light_demo/difference.png) |

Same 128×80 centre rays and EV 10.4. Relative linear luminance L1 **22.3%** on primary
non-emitting surfaces including direct lighting. The far wall and corners expose missing
directionality. This also measures sampling noise and direct-light approximation. No filter.
The five larger views use four stratified rays/pixel, short-range visibility, sampled windows,
soft solar and panel shadows, rough floor reflection, spatial filtering, manual EV and white
balance. One room's light list per view can shade the far side of a doorway incorrectly.

## Update and cost

`plan(storey,building)` builds rectangular grids, nx,nz = ceil(extent/3 m), centred cells at
1.4 m above each floor. It binds windows by testing 0.3 m either side, lamps by floor plan and
doors by endpoint room. Pass RGB lumens in `Plan.lamps` order and open fractions in source
door order to `Plan.update`. Keep storeys separate. No bake, previous frame or room search
during an update.

For vertical windows use 0.90 × area × [half sky + half ground + positive outward sun
and moon projections]. Ground exitance is 0.18(sky + beam × positive solar altitude sine).
Divide 70% of window flux and 65% of panel flux by enclosure area. Add 10% of window and
35% of lamp flux locally divided by four cell footprints. The missing share approximates
escape and occlusion. Multiply RGB by (1.33,1.08,0.92), a ρ/(1−ρ) series approximation to
[diffuse interreflection](https://doi.org/10.1145/800031.808601). Each door exchanges the
difference times open × min(0.23,width × 2.1/24) once in file order. These splits are ours.
Exchange conserves the two sample values only. Long chains depend on order. No shaft
transport, furniture visibility, exterior blockers, inter-floor exchange or vertical gradient.
Irregular rooms use bounding rectangles.

Linux Threadripper 1950X, release, three runs of 100 updates for `assets/world/hospital.txt`.
**230–301 μs per complete update**, including new arrays and one weather/sky query.
Plan construction took 3.83–4.02 ms after `build_storey`. 1,237 rooms, 1,048 doors,
9,295 probes. GPU payload is 39,584 static bytes and 148,720 changing bytes, 8.9 MB/s
at 60 Hz. Excludes CPU lists, direct lights, BVH, draw and upload overhead.
The comparison image took about 100 seconds with the tracer.

For an M-series laptop allow **0.12–0.60 ms CPU** assuming 0.5–2× this host's throughput.
This is a planning range. The [Mac frame](RENDERING.md) already spends about 10 ms GPU
at retina size. Start at 1280×800 on both targets. Allow 2 ms for direct lights and shadows,
0.5 ms for probes, 1 ms for contact shading and 0.5 ms for exposure and resolve.
These are targets inside 16.67 ms. No GTX 1070 or Mac measurements here.
Reduce shadow refresh and AO resolution first.

## Buffer contract

Replace the constant room diffuse term in `ambient_at` and `skinAround`. Supply the room
on the shaded side (sample 2 cm along the normal for walls). Outdoors retain the sky.
Use a per-draw room for split meshes or an unfiltered plan ID texture per level.
Bind each storey's `headers()` and `update()` separately. Both are contiguous float32.
Header vectors are (firstX,firstZ,dx,dz) and (nx,nz,firstProbe,height), zero-based indices
encoded numerically. Output (R,G,B,0) is indirect lux. Validate room before either call.

```metal
float3 roomLux(float3 p, uint room, device const float4 *h, device const float4 *e) {
    float4 a = h[2*room], b = h[2*room+1];
    float2 uv = clamp((p.xz-a.xy)/a.zw, float2(0), b.xy-1.0f);
    uint2 i = uint2(uv), j = min(i+uint2(1), uint2(b.xy)-uint2(1));
    uint x = uint(b.z)+i.y*uint(b.x), y = uint(b.z)+j.y*uint(b.x);
    float2 t = fract(uv);
    return mix(mix(e[x+i.x].xyz,e[x+j.x].xyz,t.x),
               mix(e[y+i.x].xyz,e[y+j.x].xyz,t.x),t.y);
}
```

GLSL 450 for SPIR-V, same 16-byte stride.

```glsl
layout(std430,set=0,binding=0) readonly buffer Rooms { vec4 h[]; };
layout(std430,set=0,binding=1) readonly buffer Probes { vec4 e[]; };
vec3 roomLux(vec3 p, uint room) {
    vec4 a=h[2u*room], b=h[2u*room+1u];
    vec2 uv=clamp((p.xz-a.xy)/a.zw,vec2(0),b.xy-1.0);
    uvec2 i=uvec2(uv), j=min(i+1u,uvec2(b.xy)-1u);
    uint x=uint(b.z)+i.y*uint(b.x), y=uint(b.z)+j.y*uint(b.x);
    vec2 t=fract(uv);
    return mix(mix(e[x+i.x].xyz,e[x+j.x].xyz,t.x),
               mix(e[y+i.x].xyz,e[y+j.x].xyz,t.x),t.y);
}
```

## Why this passes the first cut

Research through December 2026. Costs below describe work or the authors' measurements
on their hardware. Rows without a code licence are paper or talk references only. No
permission to port their code is assumed. The sole adapted external shader here is
[Khronos PBR Neutral](../../licenses/Khronos-ToneMapping-Apache-2.0.txt).

| Approach | Cost, failure and decision |
|---|---|
| [ReSTIR DI](https://research.nvidia.com/labs/rtr/publication/bitterli2020spatiotemporal/) | Reservoir sampling picks one representative from many lights. For proposal q and scalar target t, accumulate w=t/q, replace with probability w/Σw, evaluate visible RGB × Σw/(M t). M is candidate count. Reusing a reservoir needs its represented count and normalization, fresh target and support checks. Visibility reuse leaks through closing doors. Two 16-byte reservoirs/pixel alone cost 31.25 MiB at 1280×800. Prefer room lists. |
| [GI](https://research.nvidia.com/publication/2021-06_restir-gi-path-resampling-real-time-path-tracing), [PT and GRIS](https://research.nvidia.com/labs/rtr/publication/lin2022generalized/), [conditional reuse](https://research.nvidia.com/labs/rtr/publication/kettunen2023conditional/) | GI reconnects a secondary vertex. PT shifts whole paths, accounting for density changes and MIS support. Condition on fixed prefixes when marginal weights are unavailable. Replay, Jacobians and new visibility rays cost more than DI. Glossy shifts fail near silhouettes. |
| [MCMC decorrelation](https://research.nvidia.com/labs/prl/sawhney2024decorrelating/restirmcmc2024.pdf), [Area ReSTIR](https://about.roblox.com/publications/area-restir-siggraph-2024), [ReSTIR PG, SIGGRAPH Asia 2025](https://cwyman.org/papers/siga25_ReSTIR_PG.pdf) | Mutations break duplicate histories at extra path cost. Film/lens shifts tackle subpixel flicker at four more sample dimensions. Guiding learns better proposals from retained paths, still vulnerable to stale history. Invalidate on light, door or surface changes. |
| [PT Enhanced 2026](https://research.nvidia.com/labs/rtr/publication/lin2026restirptenhanced/), [gradient PT 2026](https://research.nvidia.com/labs/rtr/publication/wang2026gradient/) | Reciprocal neighbours, footprint-aware reconnection and duplication maps yield a reported 2–3× PT speedup. Sparse gradient reuse saves work in smooth regions but adds reconstruction. Both still need a fast tracer. |
| [EGSR photon final gathering](https://diglib.eg.org/items/df98f89d-a0ca-4800-9bc4-74528feaf872) and [guided FG+](https://diglib.eg.org/items/f4bbd38a-fda9-4c43-afc9-dd31e3c5eec1) | Light paths recover glass caustics. Guiding, backprojection and replay reduce wasted photons and blur, at the cost of two path populations. Defer. |
| [I3D 2025 Markov chain guiding](https://i3dsymposium.org/2025/papers.html) | Hash grids exchange directional mixture samples. Continuous MIS protects against poor mixing. Even the reported Quake demo targets over 30 FPS on RTX 20/RX 6000 class GPUs. |
| [Holographic cascades](https://arxiv.org/abs/2505.02041), [Split Radiance Cascades 2026](https://arxiv.org/abs/2607.20384) | Near intervals are spatially dense, far ones angularly dense. Compose (L₁+T₁L₂,T₁T₂). Holographic short-interval reuse reports 7.67 ms at 1024² on a 3080 Laptop **in 2D**. Sparse 3D hashes and distance-split surface rays reduce volume storage, but introduce irregular reads and incomplete coverage. Prototype on a floor plan only. |
| [DDGI](https://jcgt.org/published/0008/02/01/), [production extensions](https://research.nvidia.com/publication/2021-05_scaling-probe-based-real-time-dynamic-global-illumination-production) | Octahedral irradiance and distance moments suppress leaks. Bias, inactive probe pruning, relocation and cascades help, but hysteresis delays switches. At 64 rays each this building would need 594,880 rays per sweep. Add directional visibility first near doors. |
| [EA GIBS](https://www.ea.com/seed/news/siggraph21-global-illumination-surfels), [Lumen](https://dev.epicgames.com/documentation/en-us/unreal-engine/lumen-technical-details-in-unreal-engine) | Surfels follow surfaces but need placement, ray updates and disocclusion repair. Lumen combines screen traces, surface cards and distance fields or triangles. Thin partitions leak and cards miss cavities. Epic quotes about 8 ms at 1080p for Epic GI and reflections on newer consoles. Unreal EULA. |
| [Assassin’s Creed Shadows, SIGGRAPH 2025](https://advances.realtimerendering.com/s2025/content/Advances%202025%20-%20Raytracing%20the%20world%20of%20Assassin%27s%20Creed%20Shadows.pdf), [shipped behaviour](https://www.ubisoft.com/en-us/game/assassins-creed/news/3aw71nNlR7kZJzoCATuNtm/inside-anvil-the-technology-powering-assassins-creed-shadows) | Density must vary with world scale. Preserve changes to sun, weather and destructible lights. Use room boundaries as free visibility information here. Ubisoft proprietary. |
| [Neural radiance caching](https://research.nvidia.com/publication/2021-06_real-time-neural-radiance-caching-path-tracing/), [NIV 2026](https://arxiv.org/abs/2602.12949), [3D embeddings](https://research.nvidia.com/labs/rtr/publication/xu2026generalizable/) | Online path-tail learning costs a reported 2.6 ms full HD plus tracing and has training lag. A precomputed irradiance network compresses a grid but changing doors complicate training. Point-cloud transformers move cost to scene encoding. None beats this small buffer on demonstrated target hardware. |
| [BRDF-aware trees](https://cg.cs.tsinghua.edu.cn/people/`kun/2019manylights/BRDFOrientedSampling_egsr19.pdf), [2025 sampled shadow maps](https://research.nvidia.com/labs/rtr/publication/zhang2025many-light/) | Descend by power, orientation and BSDF bounds. About log₂ N decisions per sample plus refits. Loose bounds waste rays. Reserving full maps for important lights and approximate maps elsewhere risks pops. Use a cached atlas for the closest panels first. |
| [LTC](https://github.com/selfshadow/ltc_code), [Peters polygon sampling](https://momentsingraphics.de/Media/Siggraph2021/peters2021-brdf_importance_sampling_for_polygonal_lights-paper.pdf) | Transform a polygon by an inverse fitted cosine matrix, clip and integrate edges. Two lookup textures plus work per edge. No visibility. BRDF sampling adds shadow rays but resolves occlusion. LTC code has custom attribution conditions. Start with exact diffuse edges and a GGX centre highlight. |
| [GTAO](https://www.activision.com/cdn/research/Practical_Real_Time_Strategies_for_Accurate_Indirect_Occlusion_NEW%20VERSION_COLOR.pdf), [visibility bitmasks](https://arxiv.org/abs/2301.11376) | Two horizon angles per slice over-darken behind rails. A 32-sector mask permits gaps, adding integer masks and counting per slice. Both miss offscreen occluders. Try two slices × six taps each side at half resolution, 0.8 m radius and 0.08 m thickness. Apply only to bounced diffuse. [XeGTAO](https://github.com/GameTechDev/XeGTAO) MIT. |
| [SVGF, HPG](https://research.nvidia.com/labs/rtr/publication/schied2017spatiotemporal/), [HPG 2024 SSS](https://github.com/MircoWerner/ReSTIR-SSS) | Variance-guided wavelets need history, motion, moments and multiple bandwidth-heavy passes. Ghosts follow rejected motion. Reservoir diffusion chooses immediate or delayed reconnection through skin, adding paths and shift tests. MIT for the SSS repo. Use a spatial filter for AO first. |

[RTXDI](https://github.com/NVIDIA-RTX/RTXDI/blob/main/LICENSE.txt),
[RTXGI-DDGI](https://github.com/NVIDIAGameWorks/RTXGI-DDGI/blob/main/License.txt),
[NRC](https://github.com/NVIDIA-RTX/RTXGI) and [NRD](https://github.com/NVIDIA-RTX/NRD)
are NVIDIA SDK references. Their SDK terms fall outside the port list.

## Equations for integration

These are implementation choices for the Mac. The CPU package implements the light
sources, exposure, tone curve, diffuse tracer and room transfer. The following material,
shadow and screen-space passes remain proposals. Coefficients marked as defaults are
engineering choices, not fitted measurements of this hospital.

### Units and direct light

Use linear Rec.709 RGB throughout with Y = dot(RGB,(0.2126,0.7152,0.0722)).
`Day.beam` is direct normal lux. In `shade` drop the final ×π on `sun_color` when passing
it directly. For unit normal n, toward-light l, view v, a=max(n·l,0), b=max(n·v,10⁻⁴),
add V a Ebeam f(l,v). For Lambert use ρ/π. Add ρ AO roomLux/π once.
Direct sky, moon, panels and specular are separate. Never feed indirect lux into a
reflection lookup. All soft masks and attenuation are linear before exposure.

* [Kasten–Young 1989](https://doi.org/10.1364/AO.28.004735), h=max(0,sun.y),
  elevation e=asin(h) in degrees, m=1/[h+0.50572(e+6.07995)^−1.6364].
  Our clear/cloud model uses cloud c and haze H. Normal lux =
  127500 exp[−m(0.18+0.15H)] (1−c²) saturate(100h). Diffuse horizontal lux =
  (550+14500h)(1+0.5c) exp[52 min(sun.y,0)]. Dome radiance = diffuse/π.
  Beam CCT = 2500+3200 saturate(2h), sky = 9500−3000c K. Full moon scale 0.25 lx
  times lit³ (1−c²) saturate(4 moon.y). Star background 0.001 lx times
  (1−c²) saturate(−5 sun.y). This is an aggregate, with no individual star photometry,
  city glow, cloud shadow map or measured weather calibration.
* [Filament physical lights](https://google.github.io/filament/main/filament.html).
  For Φ lumens isotropic intensity is Φ/(4π) cd. For a forward beam use
  Φ(k+1)cosᵏθ/(2π), zero behind. E=Ia/r². `kelvin` uses Kang et al.,
  *Design of advanced color temperature control system for HDTV applications*,
  xy fit over 1667–25000 K, D65 linear sRGB, clip negatives and normalize Y to 1.
  Use 3,100 lm at 4,000 K per demo panel. Uniform one-sided radiance L=Φ/(π area).
  The demo uses a softened centre estimate E=Φ a cosθ/(πr²+area).
* For polygon diffuse use the [LTC cosine integral](https://eheitzresearch.wordpress.com/415-2/).
  Clip at the receiving horizon before normalizing vertex directions uᵢ. For each adjacent
  pair set q=uᵢ×uⱼ, θ=atan2(|q|,uᵢ·uⱼ). E=L |n·Σ θ q/|q||/2, skipping degenerate edges.
  Cull panel backs. For a window multiply by exterior radiance and transmission instead
  of lamp L. Shadowing varies within this integral. Start with four stratified visibility
  taps and 16×16 pixel light lists. Keep the top eight by projected solid angle × Y(L),
  use hysteresis on list changes, and keep the rest in indirect.
* [PCSS](https://developer.download.nvidia.com/shaderlibrary/docs/shadow_PCSS.pdf)
  with a distant sun gives world filter radius max(0,receiver−blocker) tan(0.00465),
  both depths in metres along light travel. Use three texel-snapped 2048² maps ending
  at 12, 48 and 192 m, 10% blends, 8 blocker and 16 comparison taps as defaults.
  Include the whole caster depth above the room. A clipped roof admits noon sunlight.
  Cache static depth and redraw moving occluders. Keep window frames in depth, omit clear panes.

### Surface response

* [GGX](https://www.cs.cornell.edu/`srm/publications/EGSR07-btdf.html) with
  [correlated Smith and energy compensation](https://google.github.io/filament/main/filament.html).
  α=max(0.03,roughness²), h=normalize(l+v), D=α²/[π(1+(α²−1)(n·h)²)²],
  S(x)=sqrt(α²+(1−α²)x²), visibility=0.5/max(10⁻⁶,aS(b)+bS(a)).
  F₀=mix(0.04,ρ,metal), F=F₀+(1−F₀)(1−v·h)⁵. Single scatter is D visibility F.
  For a full furnace-preserving rough conductor use Kulla–Conty,
  *Revisiting Physically Based Shading at Imageworks* (2017). Tabulate unit-Fresnel
  directional albedo E(x,α)=∫ f₁(l,v) a dω, mean A=2∫₀¹ xE(x)dx.
  Add (1−E(a))(1−E(b))/[π max(10⁻⁷,1−A)] times
  Favg² A/[1−Favg(1−A)], Favg=F₀+(1−F₀)/21. Preintegrate a 128² RG16F table.
  This restores lost roughness energy for white F₀ at two reads. It approximates
  coloured higher orders. Gate diffuse by (1−metal)(1−F). Check combined energy separately.
* [EON, JCGT 2025](https://jcgt.org/published/0014/01/06/paper.pdf), rough plaster and cloth.
  r∈[0,1], C=1/[1+(1/2−2/(3π))r], s=l·v−ab. Single scatter =
  ρ C[1+r s/(s>0 ? max(a,b) : 1)]/π. Use the same compensation expression above
  replacing Favg by ρ, A by C[1+(2/3−28/(15π))r], E(x) by
  C[1+r u(0.0571085289+u(0.491881867+u(−0.332181442+0.0714429953u)))], u=1−x.
  Skip compensation at r=0. More arithmetic than Lambert, avoids grazing energy loss.
  Paper CC BY-ND 3.0. Implement equations independently. No listing imported.
* [Burley normalized diffusion](https://blog.selfshadow.com/publications/s2015-shading-course/burley/s2015_pbs_disney_bsdf_notes.pdf)
  gives radial profile (exp(−r/d)+exp(−r/(3d)))/(8πdr) per channel. Integrate the central
  pixel by its disc mass 1−0.25 exp(−R/d)−0.75 exp(−R/(3d)). Blur **diffuse only**,
  reject across depth and material IDs and normalize weights. Start with two 9-tap passes
  on hero pixels, d in mm (1.0,0.45,0.25) skin, (2,2.5,3) marble, (6,4,2) wax.
  These are art defaults. Keep current skin spread elsewhere, never both on one patch.
  Screen diffusion misses backlighting. For thin leaves use two-sided Lambert reflection
  and opposite-side transmission ρt exp(−σt thickness)/π with ρt≤1−ρ, a thin-sheet
  Beer approximation. Avoid blurring across leaf silhouettes.
* [Thin and solid dielectric transport](https://pbr-book.org/4ed/Reflection_Models/Dielectric_BSDF).
  Use IOR 1.52 for glass, 1.333 water. For incident cosine c and η=ηin/ηout,
  t²=1−η²(1−c²). Reflect fully if t²≤0. Else t=sqrt(t²),
  F=0.5[((ηc−t)/(ηc+t))²+((c−ηt)/(c+ηt))²].
  A clear parallel sheet sums internal reflections to 2F/(1+F), transmission
  (1−F)/(1+F). For thick glass trace entry and exit, refract by Snell at each,
  multiply by exp(−σa distance) with σa=−ln(tint)/referenceMetres.
  Two depth layers cost extra passes and fail for overlapping solids. Use the thin case
  for windows. For wet streets mix dry shading with a water coat by `wetness` w.
  Start at coated roughness 0.09, darken the base by 1−0.35w, attenuate it by both
  interface transmissions, add the GGX water reflection once. Fall back from screen
  reflection to local cubemaps offscreen. The CPU demo only approximates varnish.

### Exposure and output

[ISO-style camera equations](https://google.github.io/filament/main/filament.html).
EV100=log₂(N²·100/(seconds·ISO)), or meter EV=log₂(8 max(Y,10⁻⁵)) with K=12.5.
Use a 64-bin log histogram over −16…20 EV, trim bottom 5% and top 2% before averaging
log luminance. Update EV by (target−EV)(1−exp(−Δt/τ)), τ=0.35 s brightening scene,
2 s darkening. Multiply by 1/(1.2·2^EV). Manual camera and scalar adaptation are in
Blood. Histogram metering is a proposed GPU pass. This omits long-term rod adaptation.

Resolve linear HDR first. [AgX](https://github.com/sobotka/AgX) uses a log shaper,
contrast curve and gamut adjustments. It rolls neon toward white and needs transforms
or a LUT. No licence identified for that particular configuration.
[Tony McMapface](https://github.com/h3r2tic/tony-mc-mapface) uses a bounded shaper and
3D lookup, one filtered sample plus texture memory and interpolation error, Apache 2.0.
Choose [Khronos PBR Neutral](https://github.com/KhronosGroup/ToneMapping/tree/main/PBR_Neutral)
for predictable SDR whites and no LUT. It lacks wide-gamut mapping. For exposed RGB,
x=min channel, subtract x−6.25x² if x<0.08 else 0.04 from all channels. With resulting
peak p above 0.76, q=1−0.0576/(p−0.52), mix grey q toward RGB×q/p with weight
1/[1+0.15(p−q)]. Encode sRGB once. Four checks against the original GLSL evaluated
with Clang float vectors are in `lighting_tests.blood`.

The GLSL reader compiled with glslang and passed spirv-val. The Metal reader and the
proposed GPU passes have not been built or timed. No game renderer files changed.
