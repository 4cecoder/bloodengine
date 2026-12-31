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

**How thick hair lies.** All hair rooted between the parting and a place passes over it. With 200 hairs/cm2, a section of 3.8e-5 cm2 and a fifth of the
space filled, each centimetre of scalp crossed adds 0.36 mm: 5 mm over the ear, not 5 cm. This is our own estimate. It is the rule the generator is built on.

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
landmarks; the combing direction at each place (away from the parting, round the whorl, then down). `engine/human/tress.blood`: about 700 guides 6 to 7 mm apart, walked along that
direction and lying on the hair rooted below them (section 1); the cut as a surface they end at; strands bound to guides on their own side of the
parting, drawn into clumps, 12 percent strays; two cards for each guide as mass, but none near an edge; an undercoat of the skin's own triangles. All levels use the same guides.

To look at one head: `crowd_demo.main --people 1 --who 14 --cut 12 --shoulders 0 --size 900x900 --round out/hair` (eight pictures, no window; `--walk` for the same head walking).

**Cost.** Full detail (the reference look, commit "third round"): 1.8 to 2 million vertices of 72 bytes, 1.4 s to grow. Now, for one near head, brows included:

| | near | middle | far |
|---|---|---|---|
| vertices | about 120,000 | under a quarter of that | under a quarter of the middle |
| memory | 5.2 MB with indices | | |
| time to grow | 0.16 s in about 440 slices | 0.12 s | 0.11 s |

Every cut, with its brows and beard, is grown in slices, and then packed and sent to the card 6,000 points at a time (`Packing`). Measured on the Mac, the longest slice of a cut worn in the street is about 1.1 ms (the skin's normals) and the longest piece sent 0.3 ms; two tests hold the points of a slice and of a piece to 6,000. In play a picture takes one step of hair (`HAIR_STEPS`), if it has time to spare, so a
near head takes some while to fill in, showing the coarser level until then. A beard adds at most 6,800 hairs near and 1,100 at the middle level, over some 3,200 and 1,500 triangles of paint.
On the card, in the game's own picture at 1920x1080 on a busy machine (quickest tenth of 90 frames, with and without hair): 2.5 and 3.0 ms at 0.6 m,
1.3 and 2.2 ms at 3 m. The target of 2 ms is not met close up.

**Beards** (`beard.blood`): `beard_of` gives a grown man one of four kinds by age and his own number, and `Jaw.full` is one map of where a beard grows. The hairs, the
paint of their roots and the crowd's painted bodies all read that map. Hairs lie along the skin as it turns away, whiten from the chin, and share neither the head's band of
light nor most of its mirrored sky: with those, a black beard was pale grey to whoever stood in front of it. Shares and map are by eye, not from a survey. Not done: beards that grow
by the day, long beards, curled whiskers for coily hair, and movement with the jaw (they are grown on the face at rest).

**What made it small**, in order of worth:
- *Strands nobody sees are not grown.* Each guide knows the light its best lit part gets under the hair above it; of 52,000 strands 22,000 never got a tenth. The rest are
  thinned to some 3,600, a little wider (0.42 mm against 0.32): the cards underneath fill in.
- *Points where hair bends:* 12 for a strand, close together over the round of the head. Ten put too far down drew corners in the outline.
- *32 bytes a vertex* (`Hair.pack` in be.render): directions as bytes, width with side and length with kind in one number each.
- *The hairline test* took a third of the time: the line's angles are now worked out once.
- *Shadows* come from the far level's cards.

**Learned while building it:**
- *A strand's width in pixels must not turn with the camera.* It was read from one number of the view matrix, so looking one way strands came out 2 cm wide
  and nearly clear, as a halo of dots round every head. It is the length of the matrix's row.
- *Dither has to step evenly.* Each pixel's threshold moves by the golden ratio each frame, with a number of the strand's own; fresh noise never settled.
- *Strands need a motion of their own.* They are lines until the vertex shader widens them, so the motion pass skipped them and walking smeared the hair.
- *Locks are lit as one.* Strands of a lock share a small turn of the highlight, and each reflects the sky by a different amount: that, not more strands, made it hair.
- *Hair is stiff:* it bridges the hollow above the ear. Following the skull in and out again gave a tent with a bulge at the ears.
- *At the hairline locks gather* from a few hairs; full width at the root draws a stepped edge.

- *A wide card may not be rooted near a hairline or a parting* (15 mm): its edge shows as a plank, whatever its texture. Tufts of 2 to 4 mm go there. This was what
  made the front read as a wig, not the hairline's shape.
- *A parting closes itself:* strands rooted beside it fall to both sides. Within 2 cm of the forehead they must not, or they hang before the eye.
- *The highlight's place* came from the band alone; the sky off the strands is even, and about four fifths of dark hair's brightness.

**How the other kinds come out of the same guides and field** (a plan, not built):
- *Afro and coily volume:* guides leave along the skin's outward direction instead of the combing one, short, each with its own lean; the cut is a surface at a
  distance from the skin (a rounded shape), not a height. Strands coil round their guide, clumps are 3 to 8 mm, and length along the coil is several times the reach.
- *Locs and braids:* the scalp is divided into cells (squares, or rows for cornrows) as clump areas, one guide each, with skin showing between cells. The body
  is a tube or three crossing strands round that guide; the roots of the cell are drawn into it within a centimetre. The layer height is the rope's thickness.
- *Ponytail and bun:* the field points to the tie along the skin instead of away from the parting, and guides hug the skin until they reach it. There all
  are gathered into a ring, and a second walk starts from the tie: a falling bundle that fans out, or a coil for a bun.
What this asks of the structure: the field, the cut and the clump areas are separate parts that a style supplies; the walk, layers, binding and drawing are shared.

**Order of work.** Done: the look in full detail, then its compression, compared side by side and as a difference at 0.6, 1.5, 3 and 8 m. Next, with this generator: men's fade with a
textured top, women's long layered waves, curls, coils, tied back; the old cuts go as theirs come. Open for long hair: the change from the middle to the near level is a jump, not a
blend; the far level is a flat grey patch from behind at 8 m; every other cut is still made in one go, which holds up a frame.

**Men's short hair** (`crop.blood`, `short.blood`; tests in `fade_tests.blood`):
- *A fade goes by shares, not by lengths.* Each guard of the clippers is longer than the last by the same share, and the paint follows the logarithm of the length. Straight
  steps in length hid the skin within a centimetre and drew a line round the head. Largest step in darkness a centimetre: 0.38 to 0.43 before, 0.25 at most now.
- *It begins 4.5 cm lower behind than at the sides*, under the bulge of the skull.
- *The far level throws the shadow of every level, as if solid.* Over shaved skin it turned that dark orange, so it has no paint there.
- *Edges thin out over 1.4 cm, and 2.7 at the corners of the forehead*, unevenly.
- *Who wears what* (`cut_for` in be.crowd): a crop with 3 to 5 cm on top for about a quarter of men, the young more often, nobody with a bare crown or tight curls. The shares are estimates.
- Open: a buzz cut keeps the shape of its corners; skin at the back of the head is still a little darker and warmer than the neck; the crop's front is thin seen from below; no fringe.

## 5. Physics: later, but the shape is ready for it

Chosen: position based, *follow the leader* with the velocity correction of Mueller, Kim and Chentanez [r] 7 (the authors: it hides the uneven masses at the
price of some damping), and a pull back to the groomed shape as TressFX does (MIT). Straight hair needs no more. Tight curls may need rods (Cosserat); decide when they are built.
Fixed 60 Hz steps, about 100 guides of 12 points near, 16 to 32 in the middle, one bone far, asleep when still. These counts are starting points, not measurements.

Needed from the groom now, and there: evenly spaced points, each strand's guides and weights stored, the parting side, outward direction at each
point, a rest shape already resting on the body (or hair drops in its first frame), the skin field for collision.

What goes wrong: a head that teleports whips the hair (carry it along rigidly past a speed); collision capsules that differ from the skin; volume
lost when everything falls to the skin (keep each layer's height as its least distance); wind in step.

## 6. Shading

Ours has the three lobes of Marschner (2003) with Karis' fits (2016), and coverage by hash settled over frames. Light by depth in the hair comes from the layer height
(falls to a third in 1.6 mm). Missing, in order of worth:
1. shadow of one lock on the next from the sun's own side (depth is measured to the outside only);
2. bounced light for blond and white hair (dual scattering, Zinke 2008): not needed for black hair;
3. absorption from melanin in place of powers of a colour;
4. wider highlights with distance, or far heads glitter.
Traps: every card adding its own glint makes a grey sheet; alpha tests thin the hair with distance unless the small picture sizes keep their share of cover.

## 7. Turned down

| What | Why |
|---|---|
| Hair meshes (Yuksel) | the authors say it is patented |
| Drawing strands in compute | much work; US 11,551,387 (Electronic Arts, tiled strand drawing) is listed as active to 2041, and its claims were not read |
| 100,000 strands | memory and time; 40,000 of three hairs' width (0.32 mm) over cards look the same at 0.6 m |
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

## 9. Measured on photographs

Straight dark hair cut near the shoulders, on adults, from Wikimedia Commons. For looking and measuring only: no picture is a texture, a tracing or a likeness, and
none is kept in the repository. All CC BY-SA 4.0 but the third (CC BY 2.0): Alex Neman, the back views [1](https://commons.wikimedia.org/wiki/File:Back_view_of_woman_with_short_black_hair_(1).jpg),
[2](https://commons.wikimedia.org/wiki/File:Woman_with_short_black_hair,_rear_view_(1).jpg), [3](https://commons.wikimedia.org/wiki/File:Rear_view_of_woman_with_short_black_hair_(1).jpg),
[4, shiny](https://commons.wikimedia.org/wiki/File:Woman_with_short_black_hair,_rear_view_(17_December_2019).jpg); the Office of the President, Taiwan, [front](https://commons.wikimedia.org/wiki/File:Wen-Chen_Chang_as_the_nominee_of_President_and_Chief_Justice_of_the_Judicial_Yuan_2024-08-30_(cropped).jpg);
Gunbold12, [three-quarter](https://commons.wikimedia.org/wiki/File:%D0%91%D0%90%D0%A2-%D3%A8%D0%9B%D0%97%D0%98%D0%99%D0%9D_%D0%9D%D0%AF%D0%9C%D0%96%D0%90%D0%92.jpg); Patrick Cristiano, [side](https://commons.wikimedia.org/wiki/File:Ivana_Alawi.jpg); Nekoneko774, [close](https://commons.wikimedia.org/wiki/File:Southeast_Asian_straight_hair_close-up.jpg).

| Back view | Photographs | Ours (person 14) |
|---|---|---|
| Width a quarter of the way down, of the widest | 0.85 to 0.90 | 0.81 |
| Width half way down | 0.95 to 0.97 | 0.97 |
| Width three quarters down | 0.99 | 0.99 |
| Widest over height | 0.73 to 0.75 | 1.05 (ours is cut about 8 cm shorter) |
| Light of the middle of the hair, of the background's | 2.5 to 3.6 percent | about 3 percent |
| Strand to strand contrast (at the same size) | 0.42 to 0.47; 0.88 shiny | 0.40 |
| Where it is brightest, down from the top | 0.37 to 0.59 | 0.08 |
| Darkest twentieth over the middle | 0.31 to 0.33; 0.02 shiny | 0.31 |

The last but one is a real difference: rooms and streets light hair from the side, and the band sits half way down; our open sky lights the crown. Seen in all of them:
short hairs standing 1 to 3 cm off the crown, single long strays outside the outline, locks 5 to 15 mm wide told apart by light and not by gaps, and ends in one line, not
a comb of points. Not measured, for want of a picture: the parting from above, and hairline height (no front view shows it bare).

**One length, as hairdressing books have it** [r]: horizontal partings, each section combed down with no lift and cut to the first one's line, so the weight is
at the bottom edge. Long layers: vertical partings, held at 90 degrees or more, each cut to the one before; lifting takes weight away, under 90 degrees builds it.
Neither gives lengths. [Cosmetology, trade theory, India 2022, p. 64-66](https://bharatskills.gov.in/pdf/E_Books/CTS/21/English/TT/Cosmetology%20-%20TT%20%28NSQF%202022%29.pdf); [CBSE, Beauty and Hair XI, p. 114](https://cbseacademic.nic.in/web_material/publication/cbse/32BeautyHair-XI.pdf).

## 10. What people in Rio wear: a list for the kinds to come

Forms are from the pages linked; **every figure is our estimate** to start from. The pages show styles, not how common they are.

| Kind | Sections and length | Parting | Off the head | Held by | See |
|---|---|---|---|---|---|
| Wavy, long | layers; 30 to 55 cm at the ends, crown 25 to 40 | off centre or none | 3 to 8 cm half way down | nothing, or cream | [1](https://www.allthingshair.com/br/penteados-cortes/cortes-para-cabelo-ondulado.html) [2](https://www.allthingshair.com/br/penteados-cortes/cabelo-longo/cabelo-longo.html) |
| Curly (cachos) | rounded layers to spread the volume; 12 to 30 cm stretched, a third less dry | side, soft | 3 to 8 cm | curl cream or gel | [1](https://www.allthingshair.com/br/cortes-de-cabelo/corte-em-camadas-cabelo-cacheado.html) [2](https://www.allthingshair.com/br/penteados-cortes/cortes-para-cabelo-ondulado.html) |
| Coily, afro (crespo, black power) | a rounded shape cut at a distance; 8 to 20 cm stretched | none | 5 to 15 cm | picked out | [1](https://blog.beard.com.br/cabelo-crespo-masculino/) [2](https://www.pexels.com/photo/portrait-of-woman-with-afro-16559618/) |
| Box braids (trancas) | squares of 1 to 2 cm; 25 to 60 cm, often lengthened | the grid itself | the braid's thickness, 6 to 15 mm | plaited, tied ends | [1](https://blog.beard.com.br/trancas-masculinas/) [2](https://www.pexels.com/photo/styling-braided-hair-in-rio-de-janeiro-28383173/) |
| Locs | uneven roots 1 to 2 cm apart; 10 to 45 cm | rows or none | 2 to 8 cm | matted; tied back | [1](https://www.boticario.com.br/dicas-de-beleza/como-cuidar-do-cabelo-com-dread/) [2](https://blog.beard.com.br/dreads/) |
| Bun, ponytail | all drawn to a tie at crown or nape; tail 20 to 50 cm | centre, side or none | tight at the sides; bun 5 to 10 cm | elastic, pins | [1](https://www.allthingshair.com/br/penteados-cortes/cabelo-medio/corte-swag-tendencia-para-cabelo.html) [2](https://blog.beard.com.br/dreads/) |
| Short fade (degrade) | skin to 2 cm up the sides, 2 to 8 cm on top | none | 0 to 4 cm on top | nothing, matte wax | [1](https://blog.beard.com.br/corte-masculino-degrade/) [2](https://blog.beard.com.br/cabelo-crespo-masculino/) |
| Men's side part | sides 0.5 to 3 cm, top 4 to 8 combed over | side, natural | 1 to 3 cm | light pomade | [1](https://blog.beard.com.br/side-part-masculino/) |
| Greying, thinning | short, top 2 to 5 cm; fewer hairs at temples and crown, not a cover | where it still can be | 0 to 2 cm | little | [1](https://blog.beard.com.br/cortes-valorizam-cabelos-grisalhos/) [2](https://lhbarbershop.com.br/blog/cabelo-grisalho-masculino/) |
| Children's plain cuts | round shape 3 to 7 cm, fringe or swept aside (from words only) | none | 0 to 2 cm | nothing | [1](https://www.ceaacolegiobrasil.com.br/Biblioteca_virtual/img/familia_cursos/Curso%20de%20Cabeleireiro%20vol%202.pdf) |

Several kinds have fewer than the three sources wanted, and most are shops' own pages. Look for photographs from the street before building each one.
