# Clothes: faults found, causes, tests

Seeds 21 to 32 (the coordinator's sheet `who N`) are the fixed sheet so far. A critic's list is not yet in: the table has the coordinator's round 0 and my own checks. Every fault in it was seen in a picture and checked against the cause before it was changed.

| Round | Fault | Cause | Test | Before | After |
|---|---|---|---|---|---|
| 0 | Vests cut straight across like a bib, no straps, no neckline | the vest's armhole was a vertical line at the side and the neck a flat plane (`inside` in `engine/crowd/wear.blood`) | "a vest has straps, a scooped neck and round armholes, not a straight bib": strap cloth at 9.5 cm from the middle, none in the front scoop, cloth in the shallower back scoop, no armhole beside the strap, cloth below the armpit, no step over 1 cm along the scoop | scoop and strap tests fail (no neck, no strap) | pass; the cut line is continuous |
| 0 | Tops shorter than anyone wears | hem 4.5 cm under the hip joint | picture only (no measure of a real hem is in the repo yet) | 4.5 cm | 11 cm |
| 0 | Shorts all one length, like cycling shorts | one hem height for every fit | picture | knee + 16.5 cm | knee + 23 (tight), 14 (easy), 7 cm (loose) |
| 0 | Trousers like tights | leg ease 1 to 2.4 cm | picture | 1.0 to 2.4 cm | 1.2 to 4.2 cm towards the ankle |
| 1 | Vest straps folded on the coarse bodies | a 4 cm strap is two or three points wide | "open edges run smoothly": fine body under 0.5, vest straps on coarse bodies under 2.1 | 1.95 | within bound |
| 1 | A man's vest read as a woman's strapless top (founder) | one vest cut for everyone | "a man's regata has straps 5 to 7 cm wide ...": strap width, cloth over the shoulder top, neck depth under the notch, for both cuts | one cut, men's vests barred | man: 6.5 cm straps, neck 7 cm under the notch, armhole to mid-chest; woman: 2.5 cm straps, 10 cm scoop; men may wear it again |
| 2 | Every strap ended in a cut-off point on the front of the shoulder (founder) | the collar plane cut vests at the shoulder top | "a vest's strap is one unbroken strip ...": every 1 cm bin front to back over the shoulder has cloth | strap cut at a point | one strip, front neckline to back |
| 2 | Neck ended at the breastbone; strap too wide or too deep | landmarks taken from the neck joint, which is 2.3 cm under the notch | "a vest's neck, straps and armholes are measured ...": notch to neck 6-9 cm (man) / 8-11 (woman), back 3-5 cm under the nape, strap 5-7 / 2.5-4 cm halfway between neck and shoulder point, armhole 3-6 cm under the armpit | 14 cm under the notch | within the ranges |
| 2 | See-through ribs under the arm | the side seam was 2.6 cm inside the trunk's width, so the cloth was cut off there while the skin was hidden; the regata also hid the woman's tank skin | "no skin is left out ...": every hidden skin triangle of a vest above the hips has cloth within 4 cm along its normal, at all three levels | 5 left out (hands, from the arm zone), after the side fix | 0 |
| 2 | Tanks 11 cm under the hip joint | one hem for all tops | the length is set in `inside` (6 cm for vests) | 11 cm | 6 cm |
| 3 | Tops sucked in at the waist and flared at the hem like a peplum (tanks and tees) | cloth followed the body's waist and its hem ease grew to 3.6 cm | "tops fall straight from the chest ...": cloth girth from under the chest to the hips at least 0.93 of the chest's; hem width no wider than the body's widest hips plus 4 cm; average body and three random ones, tee, tank and regata | waist 0.88 of the chest, hem 11 cm wider | waist 1.05, hem 4.0 cm (3.5 for tees at 9.5 cm under the hip joint, 1 to 2 cm for tanks) |
| 3 | A loose shirt's swing test needed the old flare | the swing test cut an Easy tee; with a straight fall that trails less | the same test now cuts a Loose tee, which keeps the old ease | | |

The trousers poking through the front hem in mid-stride (seeds 103, 106) are not tested yet: the cloth in the test is skinned to the bones only, and the poke-through is in the shirt's swing, which that test doesn't run. I made the shirt's hem ease smaller (1 cm against 3.6), which can only bring the swing tube nearer the legs, so it is the first thing to check.
| 4 | Trainer soles 8 mm under the floor (bug hunter) | sole bottom at floor - 8 mm | "qa shape shoe soles do not sink or float more than five millimetres", held from heel to ball (the toe is turned up by design) | 8 mm | 3 mm |
| 4 | Hem steps 11 mm, neck steps 11 mm, 38,940 folded triangles (bug hunter) | near people are cut along whole triangles, not trimmed; the folded ones are mostly sleeves and armpits of the coat and shirt | taken over from `qa_shape_crowd_tests.blood`, kept out of the repo until they pass: hem steps (unsound for necks and armholes as written: a curved edge legitimately steps, it should measure the second difference), flips, coat outside shirt (47 of 60 bodies fail) | | not fixed |

Not yet fixed: hoops and dots stretching over the stomach, white on white hem bite (seed 21), tops flare like bells at the hem (the swing tube in `shirt.blood`, not mine to change: the test for the swing needs 4 mm of trail and the shirt's hem ease is what gives it), shoes as black hooves, collar thickness, glasses, women's swimwear and sundresses, the critic rounds themselves.

## T-shirt shoulders and stripes

Over the top of the shoulder and the outer deltoid a T-shirt now lies at most 6 mm off the skin (it was 14.8 mm), and printed stripes and bars follow the angle round the trunk or sleeve, not world x (16.5 in a hundred chest triangles were over 8 degrees from upright, now under 3). This is not yet a sewn pattern: no front, back and sleeve panels, and no shoulder or side seam lines. GarmentCode (MIT, Maria Korosteleva) was read for its panel proportions only; nothing was copied, so no notice is needed yet. GarmentCodeData is CC BY 4.0 and would need credit if used. The back hem still shows a notch where trousers poke through on some bodies.

## Beachwear (swim)

On the sand adults now wear beachwear (91 of 100 adults at 13:00 in the test, 29 before): bare-chested men in board shorts or trunks, a tank or a tee over board shorts, and women in a crop top and short shorts, a tank and short shorts, or a tee and board shorts. Under-18s keep ordinary tees and shorts or trunks to the knee; the street keeps what it had (tests prefixed `swim`).

Worn on the sand too: the one-piece (10) and the sundress (11, 15). Left out: the strapless bikinis (8, 9), whose band shows steps of about a centimetre along its lower edge from 1 m (the cloth's edge measures within 3 mm, so it is probably skin showing through between the band and the belly, not found yet). No canga or open shirt either: the shirt has no open front. A tank or tee sinks up to 13.6 mm into the skin somewhere at rest (measured over forty adults, not located). Walking, sitting and lying were not measured, nor straps over 40 people.

### Clean edges (tests prefixed `edges`)

The teeth were not from whole triangles alone. Four causes, each found by measuring the drawn edge's distance from the line `inside` means (20 adult women, outfits 8-11, 15, 23, 24):

| Fault | Cause | Fix |
|---|---|---|
| Detailed people: bra side edge up to 62 mm off | the measure for a bra had a jump (`!smooth` sent the side to the briefs' formula) and its way out was `up` for a sideways measure | `cut` uses the continuous measure; an arm's root continues the side line instead of `never` |
| Detailed people: vest and bra edges 3 to 8 mm off, hems up to 25 mm | a point outside the line was moved along one fixed direction by its measure (wrong for curved and slanted lines), triangles with a point over 6 cm out were dropped whole, and `sew` smoothed open edges 8 rounds along themselves, cutting corners | an outside point is moved along its triangle's side to where the measure itself reaches nought (bisection), triangles up to 50 cm out are kept, one smoothing round at 0.35 |
| Baked bodies: hems and necks 2 to 20 cm off, mostly far | `Pattern.trim` interpolated the measure linearly between a triangle's two points, but the far body's triangles reach from the hip to the thigh (two zones, two formulas) and the measure is curved | `Pattern.trim` finds the crossing on the measure itself (`Pattern.line`), with the inside point's formula |
| Baked bodies: a band's side and the legs' hem off by 3 to 28 mm | the measure was `never` for an arm, a shin or a foot, a jump next to the line | a bra's side continues over the arm's root; a shirt's and the underwear's hem continue over the shin and foot (not for a coat) |

Measured, millimetres, worst over the 20 women and every open edge (sleeve cuffs and joins with a hand or the neck left out, see the tests): detailed 218 before (205 for a tank's armhole), 2.8 after; baked near 49 before, 3.0 after; baked far 197 before, 2.8 after. Limits: 3 mm detailed, 10 mm baked.
