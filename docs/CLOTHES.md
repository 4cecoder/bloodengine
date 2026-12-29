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

Not yet fixed: hoops and dots stretching over the stomach, white on white hem bite (seed 21), tops flare like bells at the hem (the swing tube in `shirt.blood`, not mine to change: the test for the swing needs 4 mm of trail and the shirt's hem ease is what gives it), shoes as black hooves, collar thickness, glasses, women's swimwear and sundresses, the critic rounds themselves.
