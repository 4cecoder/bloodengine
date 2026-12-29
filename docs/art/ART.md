# Art direction

**The look: Rio on a humid afternoon, as a good documentary photographer would show it.** Warm low sun, blue shade, soft far hills, worn
paint, plain people who are clearly somebody. Real, but chosen: each view has one thing to look at.

## Why older games look better

They have fewer triangles and simpler light than this engine. They look better because somebody decided what each view is about.

| Game | What it does | What we take |
|---|---|---|
| Assassin's Creed Unity | Baked bounced light at a fixed time of day, in a small world ([80.lv](https://80.lv/articles/gdc-2025-talk-rendering-assassin-s-creed-shadows)) | Bounced light first; streets dense with things and people |
| Deus Ex: Mankind Divided | A limited palette that carries the story, and variety between places on purpose ([GamesRadar](https://www.gamesradar.com/artistic-vision-deus-ex-mankind-divided-its-less-piss-coloured), [80.lv](https://80.lv/articles/deus-ex-mankind-divided-building-prague-city-hub/)) | A palette for each place; clothes designed as whole outfits |
| Death Stranding | Air that artists can shape: height fog with its own colour ([Guerrilla](https://www.guerrilla-games.com/read/decima-engine-advances-in-lighting-and-aa)) | Distance, weather and empty space as the subject |
| Detroit: Become Human | Light in real units, with over 27,000 shots lit by hand ([Quantic Dream](https://blog.quanticdream.com/?p=384), [GDC](https://gdconf.com/news/get-behind-scenes-look-detroit-become-humans-tech-gdc-2018)) | Faces get the best light; eyes, skin and small expressions |

The left column is from the sources; the right one is our own reading. We can't light shots by hand, since the player looks where they like, so
the hour, the weather and what stands where must do that work.

## Rules

1. **Light has a direction.** Sun or shade, never even grey. Clouds throw shade over parts of the land.
2. **Three depths.** Something near and dark, the subject, and something far and pale. Distance loses contrast before it gains colour.
3. **Few colours.** Walls, ground and plants stay dull. Strong colour is for people, signs, stalls, tiles and the sea.
4. **Nothing pure.** No wall is white, no leaf bright green, no shadow black. Under 5% of a day picture is near white, the sun's glare aside.
5. **No bare surface over 3 m.** A wall has a joint, stain, pipe, sign, poster or shade on it; grass has paths, litter and edges.
6. **Everyone is somebody.** An outfit that goes together, something in their hands, somewhere to go, a face that shows it.
7. **Night is lamps.** Warm pools with dark between them, not a dim day.

## Palettes

| Place | Mostly | Then | A little |
|---|---|---|---|
| Hotel street | Warm grey stone, cream | Dull green | Red and yellow of stalls, blue tiles |
| Beach | Pale sand, grey-green sea | White foam, sky | Parasols, swimwear |
| Lobby | Walnut, warm stone | Charcoal | Brass, plants |
| Hospital | Pale green-grey | Worn blue | Orange signs |
| Old town | Ochre, faded pink | Dark wood | Laundry, painted doors |

## Judging

`tools/art/views.py BINARY FOLDER` takes eight fixed views as one sheet. Every change to the look is judged by the sheet before it beside
the sheet after it. `docs/art/REALISM.md` has the methods.

## Where it stands, 29 December 2026

| View | Worst thing now |
|---|---|
| Street, afternoon | A café terrace with guests, planters, a Portuguese-stone band and a real bus stop now stand on the hotel front (`apps/town/hotelstreet.blood`); the plants are too bright and ferny, and the far wall of the neighbour is blank |
| Street, night | Pools of warm light under the posts, dark between; the terrace glows. Lamps throw no shadows; plants bright in lamplight |
| Face | Smooth balloon shirt, blank look |
| Person | Same, and stands like a doll |
| Beach | Empty; the parasol's shade is a hard disc |
| Lobby | Blank walls and floor, nobody there |
| City, afternoon | Towers all alike and pale |
| City, morning | The same |

Order: people (clothes, faces, things to do), then the hotel street as one finished place, then night, lobby and beach.
