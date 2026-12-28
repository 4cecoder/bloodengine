# Hair: what is true, what we do, what we turned down

Written December 2026 from four studies (scalp, generation, physics, shading) and a reading of our own code. How each fact is known:
**[r]** the source was opened, **[s]** seen in search results or a summary only, **[m]** from memory or craft, not checked. An estimate says so.
This is not legal advice. No leaked source was opened for any of it.

## 1. What a head of hair is

| | Value | Known |
|---|---|---|
| Hairs per cm2 | Asian 175 +-54, African 161 +-50, Caucasian 226 +-73 | [r] 1 |
| Hairs on a head | about 100,000 | [m] |
| Thickness | 40 to 140 um across the wide way; a sample 79 +-16 um | [r] 2 |
| Hair from one pore group | 1 to 4, about 2 | [s] |
| Hairline, women: mid brow to front middle | 5.5 cm; out to the highest side point 3.7 to 4.0; on to the temporal point 3.5 to 3.8 | [s] 3, 360 women; secondary summaries, the paper itself not read. We use a range by person (women about 5.1 to 5.9, men 5.8 to 6.6 and higher with age: the men's figures are our estimate) |
| Widow's peak | 81 percent of those women, but 24 percent of a Thai sample: it varies by people | [s] 3, 4 |
| Hairline as surgeons set it for men | 7.5 to 9.5 cm above the glabella (older men, set high on purpose) | [r] 5 |
| Soft zone in front of the line | 0.5 to 1 cm of single, finer hairs | [r] 5 |
| Angle to the skin | front 10 to 20 degrees forward, temple 5 to 10 down and back, crown 25 to 45 along the whorl | [r] 5, surgical advice |
| Whorl | clockwise in 75 to 84 percent of heads; double in 3 to 7 | [s] |
| Curl by diameter of the curve | straight over 10.8 cm, then 5.7, 3.1, 1.2; tighter is judged by waves and shrinkage | [r] 6 |
| 210 Brazilians, types I to VIII | 8, 19, 32, 29, 10, 2, 0, 0 percent | [r] 6, one sample; not for all of Rio |

Not found: how far hair stands off the skin, height of the nape line, order of greying by region, curl diameters for the four tightest types.

**How thick hair lies.** All hair rooted between the parting and a place passes over it. With 200 hairs/cm2, a section of 3.8e-5 cm2 and a sixth of the
space filled, each centimetre of scalp crossed adds 0.45 mm: 6 mm over the ear, not 5 cm. This is our own estimate. It is the rule the generator is built on.

## 2. How hairdressers and groom artists think

- **Sections:** fringe, top, crown, sides, back over the occipital bone, nape. Each is combed to where it falls before it is cut.
- **A cut is a line in space, not a length.** One length: held down (0 degrees) and cut at a line, so roots higher up have longer hair. Graduated: held at up
  to 45 degrees, weight stacks above the line. Layered: held at 90 or more, short on top, long below. A fringe is a triangle at the front, cut on its own line.
- **Artists' order:** undercoat, main guides for the outline, finer guides, clumps in two to four sizes, fringe and hairline on their own, strays last.
  Strays and noise do not save a wrong outline. No source gave true counts; ours are tuned by eye.
- **What reads as a wig:** a crisp hairline, equal clumps, one direction, hair that starts above the skin, no parting skin, nothing out of place.
- **Curl changes everything, not only the strand:** clumps, length (shrinkage), volume, parting and edges. Straight, wavy, curly and coily each need
  their own clumping and their own cut; none is another with noise on it. Children have finer hair; ageing thins the shaft as well as the number.

## 3. What was wrong with ours

One cause for most of it: hair was laid on an ellipsoid fitted round the skull, and the hairline was a table of angles on it.

| Seen | Cause |
|---|---|
| High hairline, bare temples | angles that ignore the face; skin inside the line without roots |
| Flare like a thatched roof | paths keep the ellipsoid's distance and leave it sideways; gravity comes late |
| Smooth cap at the crown | the ellipsoid itself, painted; at levels 1 and 2 for all cuts |
| Bare parting | four guides blended by position across the parting, so both sides cancel |
| Clumps like planks | cards 4 cm wide |

Kept: strands widened to a pixel with their true share as coverage, roots on the skin's triangles, the brows, the lobes.

## 4. What we do now (`Cut.Long`; the other cuts are still the old way)

`engine/human/scalp.blood`: a distance field of the real skin (8 mm grid round head, neck, shoulders); the hairline as a curve on the skin through measured
landmarks; the combing direction at each place (away from the parting, round the whorl, then down). `engine/human/tress.blood`: about 900 guides 8 mm apart, walked along that
direction and lying on the hair rooted below them (section 1); the cut as a surface they end at; strands bound to guides on their own side of the
parting, drawn into clumps, 12 percent strays; a narrow card for each guide as mass; an undercoat of the skin's own triangles. All levels use the same guides.

To look at one head: `crowd_demo.main --people 1 --who 14 --cut 12 --shoulders 0 --size 900x900 --round out/hair` (six pictures, no window).

**How the other kinds come out of the same guides and field** (a plan, not built):
- *Afro and coily volume:* guides leave along the skin's outward direction instead of the combing one, short, each with its own lean; the cut is a surface at a
  distance from the skin (a rounded shape), not a height. Strands coil round their guide, clumps are 3 to 8 mm, and length along the coil is several times the reach.
- *Locs and braids:* the scalp is divided into cells (squares, or rows for cornrows) as clump areas, one guide each, with skin showing between cells. The body
  is a tube or three crossing strands round that guide; the roots of the cell are drawn into it within a centimetre. The layer height is the rope's thickness.
- *Ponytail and bun:* the field points to the tie along the skin instead of away from the parting, and guides hug the skin until they reach it. There all
  are gathered into a ring, and a second walk starts from the tie: a falling bundle that fans out, or a coil for a bun.
What this asks of the structure: the field, the cut and the clump areas are separate parts that a style supplies; the walk, layers, binding and drawing are shared.

**Order of work.** Stage A: the look in full detail, lighting by depth included, with no limit on points, only a record of ms, MB, vertices and time to
grow. The approved head, with its settings and cameras, becomes the reference. Stage B: smaller and faster, one change at a time, compared with the reference side by side
and as a difference, stopping where the eye starts to see it. Targets for B: 120,000 vertices and 6 MB for a near head, the nearest two or three
people only, a blend to the middle level that does not jump, at most 2 ms of a frame to grow one.

## 5. Physics: later, but the shape is ready for it

Chosen: position based, *follow the leader* with the velocity correction of Mueller, Kim and Chentanez [r] 7 (the authors: it hides the uneven masses at the
price of some damping), and a pull back to the groomed shape as TressFX does (MIT). Straight hair needs no more. Tight curls may need rods (Cosserat); decide when they are built.
Fixed 60 Hz steps, about 100 guides of 12 points near, 16 to 32 in the middle, one bone far, asleep when still. These counts are starting points, not measurements.

Needed from the groom now, and there: evenly spaced points, each strand's guides and weights stored, the parting side, outward direction at each
point, a rest shape already resting on the body (or hair drops in its first frame), the skin field for collision.

What goes wrong: a head that teleports whips the hair (carry it along rigidly past a speed); collision capsules that differ from the skin; volume
lost when everything falls to the skin (keep each layer's height as its least distance); wind in step.

## 6. Shading

Ours has the three lobes of Marschner (2003) with Karis' fits (2016), and coverage by hash settled over frames. Missing, in order of worth:
1. light by depth in the hair: exp(-absorption x hair between here and the light), from the layer height;
2. bounced light for blond and white hair (dual scattering, Zinke 2008): not needed for black hair;
3. absorption from melanin in place of powers of a colour;
4. wider highlights with distance, or far heads glitter.
Traps: every card adding its own glint makes a grey sheet; alpha tests thin the hair with distance unless the small picture sizes keep their share of cover.

## 7. Turned down

| What | Why |
|---|---|
| Hair meshes (Yuksel) | the authors say it is patented |
| Drawing strands in compute | much work; US 11,551,387 (Electronic Arts, tiled strand drawing) is listed as active to 2041, and its claims were not read |
| 100,000 strands | memory and time; 14,000 wider ones over cards show the same |
| Voxel volumes for shadow | cost for each head; depth by layer comes first |
| USC-HairSalon and sets made from it | reported as not to be passed on [s] |
| Unreal or Unity hair source, GPL code | licence |

Expired by Google Patents' own (unwarranted) listing: US 6,720,962 (2021), US 7,098,910 (2024), US 7,609,261 (guides and clumps, Pacific Data Images, 13 June 2024).
US 8,674,988 (Disney) lapsed for unpaid fees and could be revived: not used. No search was exhaustive, and none was done for physics beyond a first look.

## 8. Sources

1. Trichoscopy of hair density, PMC7187942. 2. Goldstein, Warren, Ball, "The shape of a ponytail", 2012, arXiv 1204.0371.
3. Nusbaum, Fuentefria, "Naturally occurring female hairline patterns", 2009 (abstract and summaries). 4. Thai women's hairlines, 2020, PMC8367035 (summary).
5. Rousso, Kim, review of treatment for hair loss, JAMA Facial Plastic Surgery 2014. 6. Loussouarn et al., "Worldwide diversity of hair curliness", 2007.
7. Mueller, Kim, Chentanez, "Fast simulation of inextensible hair and fur", 2012. Others: Marschner et al. 2003; Karis 2016 (SIGGRAPH course);
Kajiya, Kay 1989; Zinke et al. 2008; d'Eon et al. 2011; Chiang et al. 2016; Tafuri, Frostbite strands, SIGGRAPH 2019; Kim, Neumann 2002 (clumps in levels);
Choe, Ko 2005 (wisps); Hsu et al. 2025 (stable Cosserat rods). Code read, none copied: TressFX (MIT). Papers carry no code licence: we write from the formulas.
