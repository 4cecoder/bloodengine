# Hair: what others do, what real hair is, and what we do

Study notes, December 2026, written before the hair work of branch `hair3`. Not legal advice. Where a number comes from memory or
could not be confirmed it says so. The leaked source of a commercial game was not opened or used for any of this.

## 1. How shipped systems do it

| System | Geometry | Shading | Shadow and light | Notes |
|---|---|---|---|---|
| Unreal Engine Groom (4.24 on, 5.x) | Strands (curves, tessellated to camera-facing ribbons in a visibility buffer), cards and meshes as the LOD chain; strand count cut by LOD | Marschner-style R, TT, TRT lobes, Karis 2016 fits; scattering through a voxelised density | Voxel volume of hair density for self-shadow and for "dual scattering" style multiple scattering | The engine ships strands as the top LOD and cards below. Source: Epic's 2020 tech blog (could not be fetched; from memory) and Karis 2016. |
| Frostbite strands | 10,000 to 15,000 simulated strands, 5 to 24 points each, tessellated to triangle strips | Marschner 2003 far field with Karis's fits; Zinke 2008 dual scattering for multiple scattering | Visibility buffer plus MSAA to solve strands thinner than a pixel; thin visibility term for shadow | Measured on a PS4 at 900p, no MSAA: long hair 10,000 strands, 240,000 points, 4.5 ms render and 4.7 ms physics; short hair 15,000 strands, 75,000 points, 1.9 ms and 0.4 ms. Planned: simulate a tenth of the strands and interpolate (about 5 times faster), LOD by decimation. Source: Tafuri, "Strand-based Hair Rendering in Frostbite", SIGGRAPH 2019 Advances (fetched). |
| AMD TressFX 4.x | Strands as ribbons, 2 to 64 points each; guides plus interpolated followers | Kajiya-Kay or Marschner variants, per-pixel linked list or short-cut OIT | Self-shadow by a deep shadow map | MIT licensed, in `reference/tressfx`. The simulation is the thing to learn from: global shape constraints, local shape constraints, length constraints, velocity shock propagation. |
| Software-rasterised strands (Frostbitten, WebGPU) | Each strand a few pixels wide, compute shader writes pixels, analytic anti-aliasing, order independent transparency | Marschner-like | Cheap because a strand under a pixel is a coverage value | MIT, in `reference/strand-hair`. Shows that on a modern card the pixel-thin strand is a coverage problem, not a geometry problem. |
| Hair meshes (Bhokare, Montalvo, Diaz, Yuksel, SIGGRAPH 2024) | A coarse tetrahedral-like control mesh, strands generated in a mesh shader from a few parameters; 100 characters of 100,000 strands each rasterised in 2 ms on an RTX 4090 with 8x MSAA, 1.7 MB in all (the authors' figures) | Any strand shading | LOD by merging | **Patented** (the author's page says "US and International patents" and asks to be contacted for use). We do not implement it. Mesh shaders are also not on every Mac. |
| Unity HDRP hair, Filament | Cards with alpha test, Kajiya-Kay or Marschner-like shader with shifted tangents (two lobes) | Two specular lobes along the strand, the second tinted and shifted | Shadow from the cards; a baked root-to-tip occlusion | Unity's HDRP shader is the common "two shifted Kajiya-Kay lobes" form. Filament has no hair model, only anisotropy and cloth; not checked in depth. |
| Hair cards authored by artists | Many layers of alpha-textured ribbons | Marschner-like | See below | The working method of nearly every shipped game and the LOD of most strand systems. |

### Card authoring with layers (practice)

From general practice in game art, not one source: a head's cards are built in layers, each with its own texture and density.

1. **Skin tint under the hair**, the scalp painted in the hair's colour with darker roots, so any gap shows hair colour, not skin.
2. **Base layer**, many small, dense, flat cards hugging the skull, following the growth direction, giving the mass.
3. **Locks**, larger cards with clumped strands that give the silhouette and the flow.
4. **Break-up strands**, thin cards that cross the locks at an angle to cut the repetition and soften the card edges.
5. **Flyaways**, single curved fibres standing off the outline.
6. **Baby hairs**, a fringe of short, fine, nearly transparent hairs where the hairline meets the skin.

Rules that follow: cards have no hard silhouette (alpha thins to the tip and the sides), the root end is lost in the tint (never visible), card
normals follow the head's roundness, not the card's flat plane, and the alpha is a coverage that a temporal upscaler can settle.

### Shading

- **Kajiya and Kay (1989)**: a fibre is a cylinder, diffuse is the sine of the angle between tangent and light, specular is a power of the sine of the angle between tangent and half vector. Cheap; no coloured second glint.
- **Marschner et al. (2003)**: measured; lobes R (surface glint), TT (through), TRT (internal reflection, coloured, a second highlight shifted towards the root). Each lobe is a Gaussian in the longitudinal angle with its own shift (the cuticle tilt, about 2 to 4 degrees) and width, times an azimuthal term.
- **Karis (2016)**: fits for the azimuthal terms so the model runs in a pixel shader without integrals (TT as exp(-3.65 cos phi - 3.98), TRT as exp(17 cos phi - 16.78)). These are the constants in `hair_shader.blood`.
- **d'Eon et al. (2011)**: energy-conserving version with the longitudinal term done right; **Chiang et al. (2016)**: Disney's production model, simplified to be artist-friendly.
- **Zinke et al. (2008)** dual scattering: multiple scattering as a forward part (through the hair between the light and the point) plus a backscatter part; the cheap form for real time is a density-based absorption, which we approximate with depth.
- Blond and white hair need the multiple scattering, black hair hardly does.

## 2. What real hair is

Numbers marked (s) come from a search in this study; (m) from memory and not checked; (a) are our own assumptions.

- A head holds about 100,000 hairs (Frostbite's slides say the same; the commonly quoted range is 90,000 to 150,000 (m)). Blond heads have more, red fewer (m).
- Density by group, trichoscopy of adults in New York (s, PMC7187942): African descent 148 to 160 per cm2, Hispanic 169 to 178, Caucasian 214 to 230. A pooled table gives Asian 175, African 161, Caucasian 226 per cm2. A study of Arab adults gave 147 per cm2 (s).
- Diameter: 60 to 90 micrometres is the usual range; Ghanaian adults averaged about 72 (s), Arab adults 87 (s). Asian fibres are thickest and rounder in section, African fibres have the flattest cross-section and the strongest curl (s, review).
- Density falls at the hairline: the first 1 to 2 cm of the frontal hairline is a gradient of finer, shorter, lighter hairs (vellus-like) mixed with terminal hairs (m). The temples, sideburns and nape have their own gradients (m).
- Follicles grow in groups of 1 to 4 hairs ("follicular units"), average about 2 (m). That is the origin of the small clumps seen in close photographs.
- Growth angle: hairs leave the scalp at about 30 to 60 degrees to the surface, pointing along the whorl, which is at the crown, usually single (m). The hair near the front hairline points forward and to the side.
- Growth: about 1 cm a month, so 10 to 15 cm a year (m).
- Beard hair is thicker than scalp hair, 100 to 150 micrometres across (m). A bearded cheek holds on the order of 100 to 300 follicles per cm2 (m, unchecked); the figure used in the engine is an assumption (a).
- Brows: 250 to 600 hairs per brow, 5 to 10 mm long, lying along each other from the nose outwards and up (m). Lashes: about 100 to 150 on the upper lid and fewer below, 8 to 12 mm, in two or three rows (m). Lashes and brows are normally the colour of the hair, often a shade darker.
- Greying: a share of strands lose pigment; the rest keep it, so the head turns salt-and-pepper before it turns white (m). Colour of lashes goes grey last.

### Curl types (Walker's scale)

Andre Walker's 1 to 4C is a marketing scale from the 1990s, not a measurement; critics point out it ranks hair by closeness to straight (s). A rough working reading:

| Type | Shape | In our groom |
|---|---|---|
| 1 | straight | Straight |
| 2A to 2C | loose S wave, closer to the head to wider and frizzier | Wavy |
| 3A to 3C | defined spiral curls, from a wide loop to a pencil-wide corkscrew | Curly |
| 4A | S-shaped coils, tight and small | Coily |
| 4B, 4C | Z-shaped, tightest, strong shrinkage | Coily and Afro |

How curl types occur in Brazil: **not known**. IBGE's 2022 census reports colour or race, not hair: 45.3 percent pardo, 43.5 branca, 10.2 preta, 0.8 indigenous, 0.4 amarela (s). A qualitative study of Brazilian women reports types from 2A to 4B, without population shares (s). The engine's people already follow IBGE counts for Rio (`engine/human/resident.blood`); for hair we use an assumption (a): of the pretos and many pardos, a majority wavy to coily (3 and 4), the rest wavy and straight, and a significant share of women who straighten or chemically relax hair. This should be replaced when a source is found.

## 3. Patents

Only patents with a confirmed end are quoted. Status as on Google Patents on 28 December 2026, which says itself that the status is an assumption and not a legal conclusion.

| Patent | What it claims | Filed | Status on Google Patents |
|---|---|---|---|
| US 6,720,962 B1, "Hair generation and other natural phenomena with surface derived control volumes in computer graphics and animation" (Joseph Alter Inc.; now shown as Epic Games) | Guide curves grown from the vertices of a surface and joined into a layered lattice, hair instanced by interpolation across it, with kink, frizz and clumping | 4 December 2000, granted 13 April 2004 | "Expired - Lifetime", adjusted expiration 15 June 2021 |
| US 7,098,910 B2, "Hair rendering method and apparatus" (Pixar) | A voxel grid round the hair particles, smoothed density, a shell and a distance field for a normal per particle | 14 May 2003, granted 29 August 2006 | "Expired - Lifetime", adjusted expiration 20 July 2024 |
| US 8,674,988 B2, "System and method for artist friendly controls for hair shading" (Disney) | Setting reflection, transmission and internal reflection separately for each fibre | 9 June 2010, granted 18 March 2014 | "Expired - Fee Related": lapsed for unpaid maintenance fees, effective 20 April 2026; adjusted term would have run to 2 February 2032. A lapse can in principle be revived, so **do not rely on it**; we do not implement the artist controls in the form claimed (our lobes are fixed by the paper's formulas, with only gain and width per hairstyle) |
| Hair meshes (Yuksel, US and international, 2011 per the author's page) | A control mesh that generates strands | 2011 | **Alive, as far as the author says.** Not used. |

Not patents, free to use: Kajiya-Kay (1989), Marschner 2003, d'Eon 2011, Karis 2016 formulas; the papers say how to implement them.

What this study does not know: whether Epic, EA or AMD hold live patents on the details of their hair systems (not searched), and how patents on neighbouring methods (strand OIT, voxel shadows) stand. Before shipping a feature that mimics a commercial system closely, ask someone qualified.

## 4. Code

Permissive code only, with attribution:

- TressFX 4.1 (MIT) in `reference/tressfx`: read for the constraints of the simulation (step 6). Not ported yet.
- Frostbitten hair WebGPU (MIT) in `reference/strand-hair`: read for coverage and analytic anti-aliasing. Not ported.
- Bloodshot (MIT): the flyaway frame in `engine/human/groom.blood`, already attributed in `docs/HUMAN.md`.

## 5. What this means for us

1. Our budget is about 2 ms for one head filling half the picture, on an M1. Frostbite's strands cost 2 to 4.5 ms at 900p on a PS4 for 10,000 to 15,000 strands, so the whole 100,000 as strands is out, but 5,000 to 10,000 guide strands rendered as camera-facing ribbons with hashed coverage is within reach near; below that, cards.
2. The near hair is therefore layered: scalp tint, base, locks, break-up, flyaways, hairline baby hairs. All layers are in one shader family; the far levels use the same strand identities, so colour does not change on the way.
3. Hashed alpha coverage, settled by the temporal upscaler, is how a strand thinner than a pixel stays stable (the shader already does this when `still` is set).
4. The scalp under hair takes the hair's own colour and a root gradient.
5. The things to remember not to do: no hair meshes, no copying a commercial implementation, no use of leaked sources.

## 6. Sources

- Marschner, Jensen, Cammarano, Worley, Hanrahan, "Light Scattering from Human Hair Fibers", SIGGRAPH 2003.
- Kajiya and Kay, "Rendering Fur with Three Dimensional Textures", SIGGRAPH 1989.
- Karis, "Physically Based Hair Shading in Unreal", SIGGRAPH 2016 course, https://blog.selfshadow.com/publications/s2016-shading-course/karis/s2016_pbs_epic_hair.pdf
- d'Eon, Francois, Hill, Letteri, Aubry, "An Energy-Conserving Hair Reflectance Model", EGSR 2011.
- Zinke, Yuksel, Weber, Keyser, "Dual Scattering Approximation for Fast Multiple Scattering in Hair", SIGGRAPH 2008.
- Chiang, Bitterli, Tappan, Burley, "A Practical and Controllable Hair and Fur Model for Production Path Tracing", 2016 (from memory).
- Tafuri, "Strand-based Hair Rendering in Frostbite", Advances in Real-Time Rendering, SIGGRAPH 2019, https://www.advances.realtimerendering.com/s2019/hair_presentation_final.pdf
- Bhokare, Montalvo, Diaz, Yuksel, "Real-Time Hair Rendering with Hair Meshes", SIGGRAPH 2024, https://www.cemyuksel.com/research/hairmesh_rendering
- AMD TressFX 4.1 (MIT), https://github.com/GPUOpen-Effects/TressFX ; Matuszczyk, frostbitten-hair-webgpu (MIT).
- IBGE, Censo 2022, cor ou raca.
- Trichoscopy of hair density by ancestry, PMC7187942; Thai adult study PMC7035527; Lasisi 2016, "Quantifying variation in human scalp hair".
- Google Patents pages for the patents in section 3.

## 7. Research for real strands, and the design chosen

Written 28 December 2026. "From memory" means the paper or talk is known to me but was not re-read here; the Frostbite numbers, the TressFX and
Frostbitten licences, and the hair-mesh patent were read in this study. Licences: `reference/tressfx/license.txt` is MIT (AMD, 2020) and
`reference/strand-hair/LICENSE` is MIT (2024); neither is vendored or adapted so far, only read for ideas, so no licence file is added to `licenses/`
yet; if code is adapted, `licenses/` gets the text and `README.md` a row.

**How a strand thinner than a pixel is drawn without shimmer.** Three working ways. (1) Widen it to a pixel and carry the true width as
coverage: the strand is a ribbon at least one pixel wide, whose alpha is its real width over the pixel's, taken by hashed or stochastic
coverage and settled by MSAA or the temporal filter (Frostbite does it with a visibility buffer and MSAA, Tafuri 2019, read; TressFX widens
and keeps a thin tip, MIT, read; Cook et al., "Stochastic simplification of aggregate detail", SIGGRAPH 2007, from memory, is the origin of
"fewer, wider strands with the same total coverage"). (2) A compute rasteriser with analytic coverage and order-independent transparency
(Matuszczyk's Frostbitten WebGPU, MIT, read; Lipp et al. 2026, arXiv 2607.04230, software rasterisation of strands, found, not read).
(3) Hair meshes (patented, excluded). We use (1): it is in `hair_shader.blood` (vertex expansion to 0.6 pixel each side, hashed coverage, early
discard so that nothing is shaded for what is not taken). What still shimmers: no velocity-aware handling, and the hash is screen-space, so fast
head turns show grain until the upscaler settles.

**Self-shadow and light between strands, cheaply.** Deep opacity maps (Yuksel and Keyser, I3D 2008, from memory): a shadow map from the light
that stores, per texel, the depth of the first strand, then accumulates opacity in a few layers behind it, so the transmittance at a point is
read in one lookup; about a millisecond for a head. Dual scattering (Zinke et al. 2008, from memory; Frostbite uses it, read): multiple
scattering as a forward part from the density between the light and the point plus a back-scattered part, from a voxel density or from the
strand's depth in the hair. Voxelised density is Unreal's route (from memory, Epic's page could not be fetched). Cheapest of all, and what the
shader does now: absorption by the strand's layer (`depth`, 0 against the scalp to 1 outermost) and by distance from the root. A deep
opacity map is the next step if depth alone looks flat in the sun behind the head.

**Thousands of strands from a few guides.** Guide and follower: simulate 1 to 10 percent and interpolate the rest at the strand's root
(TressFX does it, MIT, read; Frostbite measured a 5x gain simulating a tenth, read). Followers keep an offset in the guide's frame, clump
towards it (a clump radius) and take a per-strand curl. Dynamic follow-the-leader (Müller, Kim, Chentanez, SCA 2012, "Fast simulation of
inextensible hair and fur", from memory) is the cheap solver for inextensible hair: each point is moved to keep its segment length to the one
before it, after the root is pinned to the skinned head. That is what step 6 uses; no code is taken.

**Strands to cards to a shell without a visible change.** The rule from all three: keep the *same strands* and the same colour at every level, and
change only how many are drawn and how wide (stochastic simplification), then merge the rest into a few cards whose alpha is the
coverage the strands had, then into the shell whose paint is their average colour (Unreal's groom LODs are strands, cards, meshes; from
memory). Ours: the shell is already the average colour with the grey share; the cards use the same ids and colour; strands exist only at the
nearest level. The change from strands to cards is the thing not done: it needs the cards to be built from the strands' own guides.

**Memory of a head.** Ours now: 9,000 to 15,000 strands of 8 points is 72,000 to 120,000 points, two vertices each, at 72 bytes (position 12,
normal 12, hair data 48) plus 12 bytes a triangle: about 10 to 17 MB for the nearest head. Ways down, in order: pack the hair data to half
floats and drop the normal (32 bytes: 45 percent less); one vertex per point with the ribbon made in the vertex shader from vertex_id
(half again); 6 points a strand; fewer strands for the second head. These reach under 6 MB a head. TressFX 4 documents about 64 bytes a point
for simulation data (from memory), so 100,000 strands is out for the card as well as the time; Frostbite renders 10,000 to 15,000 (read).

**Chosen design** (to build next, in the order set): strands for the nearest one or two heads only, as now, with their data packed and the
ribbon made from one vertex per point; two lobes from the existing Marschner and Karis terms plus the sky seen in each strand's own surface
(done), with light through the thin ends by a TT term that grows when the sun is behind (partly done); self-shadow by layer now, a deep opacity
map if it is not enough; a fade from strands to cards between 1.2 and 2.2 m by thinning strands and thickening the cards' coverage, so the
total share of cover stays; movement by follow-the-leader on about 400 guides, followers interpolated in the vertex shader. Expected: the
nearest head under 1.5 ms is likely (the strand pass measured at no more than the noise of 1 ms on the Mac); 20 people at 0.8 ms for all hair
is only possible if the others stay on cards and shell, as planned. Neither is measured well yet: `time against` has a spread of 1 to 2 ms on
this machine in a street frame.

## 8. Shape first: the outline, the growth field, guides (28 December 2026)

**Hairline.** Measured along the skin from the glabella (the front-most point of each 3 mm of height on the centre line, summed), each head is
fitted to a target of 8 cm in the middle, 7.6 to 8.4 over people (`hairline_target`), by moving the forehead line (`fit_lift`) because heads
differ in how tall the forehead is. The test `the hairline of an adult is four fingers above the glabella...` checks 6.8 to 9.2 cm for adults of
25 to 45 and a mean within 0.5 cm of 8 cm. Measured on those heads after fitting: 6.9 to 8.6 cm, mean 7.9. Before fitting they measured 6.4 to 9.3 cm, mean 7.8.

**Vault height.** The model's crown stands about 11 cm above the eye line (the top of the head is `0.09 m` from the head's centre, which is
6 mm below the eyes, and the highest vertex is 11 to 12.5 cm over the eyes). I have no verified published figure for eye-to-vertex height (anthropometric tables such as ANSUR were not re-read, and numbers from memory are not used here), so the vault is judged only against photographs. What makes a front view read as bald is the
8 cm hairline leaving 2 to 3 cm of skull above it, so the hair has to stand 3 to 5 cm over that to give the mass. The head was not changed.

**Outline.** `Skull.end` is now the real outline by angle from straight ahead: forehead line, frontal corner, temple point (which recedes with age),
a sideburn tongue in front of the ear that stops at the eye line, the ear (a hole the hair stays above: the test `no hair covers an ear` checks every
ear vertex lies outside the outline), the line behind the ear and down to the nape. The old rule that cut the shell at the eyes' height
(`r.y < 0`) is gone; only the ears are excluded (`Skull.on_ear`).

**Growth field.** `growth_angle(part, whorl, sweep, a, phi)` is the direction of growth on the skull as an angle from straight down it: forward on
top, away from the parting, back at the temples, round the whorl at the crown. The test `the growth field does not jump between neighbouring roots`
bounds the change between roots 2 mm apart (worst measured 0.059 rad, bound 0.10), leaving out a hand's breadth round the parting.

**Guides.** A lattice of 24 by 17 = 408 guides over the skull, each 7 points walked from its root along the field, standing off the skin, drooping,
resting on the body (`Body`, a height map of the skin below the chin) for long hair. A strand's points are the four nearest guides blended in its
own frame, with a wave shared by its clump and, for long hair, locks that part towards the tips (a coarse and a fine cell). The old lock paths
remain for the other cuts and for the middle and far levels. Cuts using guides so far: `Straight` (a short men's cut: 7.5 cm on top, 1.6 at the
sides, 2.6 at the back) and `Long`.

**What the numbers say about single strands.** A strand is expanded to 0.6 px each side and keeps its true share of that pixel as coverage by
hash. At 0.5 to 1 m that is about a tenth, and the ribbon is thinner than a pixel, so 15,000 to 20,000 strands over a bell of 30 cm hair give a
curtain that is about half transparent, not a mass. Strands are therefore the texture and the edge; the mass is the shell (short hair) or cards laid on
the same guides (long hair, 300 plus 460 over the top). This is what a studio's strand renderers pay for with 100,000 strands and 5 ms.


## 9. Sections, flow and layers (research and build)

**How a hairdresser divides a head** (sources: MIMAS G23 cutting guide, a UK university open hairdressing course; open-exam-prep cosmetology
study guides; HJI on vertical and horizontal sectioning; HairFinder graduated-cut guides; quality mixed, and they disagree on exact borders).
Landmarks: front hairline, temple recession point, parietal ridge (the crest where the skull turns from top to side), apex and crown whorl, occipital
bone, nape. Partings: centre front to nape, and ear to ear over the crown. Sections: fringe (front hairline back to the parting), top, crown, sides
(temples to ears), occipital (back, over the occipital bone) and nape. The horseshoe section runs from the temple recessions over the parietal
ridge round the crown and separates the inner top from the outer perimeter. Growth direction: away from the whorl, turning to lie forwards at the
front hairline, down and round the ear at the sides, and downward at the nape. Elevation (the angle a lock is held from the head when cut) is
0, 45, 90 or 180 degrees: one length is cut at 0 with a blunt perimeter, graduation at up to 45 with tension (the lower rows are shorter, so they
stack), layers at 90 (the upper rows are shorter, so they blend). Length is kept over the crown whorl or it springs up.

**Taken from it.** The scalp is six named sections (`Section`, `section_of` in `groom.blood`), mirrored about the parting. Each has its own row in
a cut's table (`Hair`, `hair_of`: length, stand-off from the skull, and per-cut gravity, sweep, shrink and wrap); the values blend between section
anchors with a Gaussian weight (`Hair.mix`) so nothing jumps at a border; the seed varies lengths by about 12 per cent. The growth field is
continuous except at the parting. The whorl sits 0.4 rad (3 to 4 cm) behind the vertex.

**How research builds hair.** Choe and Ko (statistical wisp model, IEEE TVCG 2005): hair as wisps, each a curve with a random, clumped spread of
strands round it; taken: lock splitting, wisp parameters per region. Kim and Neumann (multiresolution hair, SIGGRAPH 2002): clusters at several
scales, split as you zoom in; taken: locks split into smaller locks and then strands, which is the level-of-detail plan. Ward et al. (strip and
cluster levels of detail for hair): only found in search results, authors and patent status not confirmed; taken: strips for far hair. Yuksel et
al. (hair meshes): patented, so not followed. Orientation fields from photographs (Paris et al. 2008): not checked, idea only: the field is a
2D direction map over the scalp, which is what `growth_angle` is. Clumping: strands pull towards a lock's axis, more at the tips.

**Live-patent checks.** US 6,720,962 expired 2021; US 7,098,910 expired 2024; US 7,418,371 (Choe et al., wisp model): Google Patents shows
expired (anticipated expiry 2026-01-17), which is not a legal conclusion, and I read only most of that page; US 8,674,988 lapsed for unpaid
fees in 2026 and could be revived, so not relied on; US 10,685,499 (Ephere, live) cites Kim and Neumann: its method is not followed. Not
checked: any patent by Kim and Neumann or Ward et al., Paris et al. and the Yuksel family beyond the one noted. This is not legal advice.

**Layers, scalp outward** (debug switch `DEBUG_HAIR` in `groom.blood`, set at build time: 1 layers, 2 sections, 3 flow): (a) scalp: skin tinted by
the roots, the shell's strength fading over about 1.2 cm at the hairline (`t0` per vertex); (b) undercoat: the short dense shell, opaque from
every angle; (c) body: rows of locks rooted from the hairline upward, lower rows darker (covered) and the upper ones standing further off;
(d) top and fringe: from the parting and front hairline, front roots included, combed by the field, held out of the face and ears by the
`Body` face and ear maps (`Body.clear`, a hair that would cross the face is dropped); (e) breakup: about 4 per cent loose, longer, wilder
strands. Not done: baby hairs and split tips of different lengths, and tests for rays through the scalp and for row overlap (see the report).
