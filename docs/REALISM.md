# Realism: suggestions

Lessons from making an offline film look less like a game, checked against this engine's documents and shaders on
29 December 2026. Suggestions, of which the table says what has been built since.

The materials are already strong: measured metals, scanned surfaces, AgX, soft shade, wear, rounded edges.
What's left is mostly **light, air, lens and variety**.

## In order

| # | Suggestion | Now | Why it matters |
|---|---|---|---|
| 1 | Shadows of clouds moving over the land | Done: `Air.shade`, `cloud_shade`. The sea and the haze don't use it yet | An evenly lit city reads as a model. Broad patches of sun and shade give it size. |
| 2 | Glare round lamps, sun glints and bright windows | Done: `fs_bright`, `fs_halo`, `glared`, from the finished picture with its curve undone | Real lenses and eyes scatter light. Without it, bright things look like white paint. |
| 3 | Exposure that adapts, and white balance | Manual; metering is only proposed (`LIGHTING.md`) | Walking from a corridor into sun should overwhelm for a moment. The 17:00 room is noted as too amber. |
| 4 | Lost relief turned into roughness | Relief fades out with distance; no replacement found | Far roads, walls and leaves go too smooth, then shine or sparkle. |
| 5 | Variety in every repeated thing | Some, such as wall tints by seed | The eye finds copies very quickly. |
| 6 | Bounced light that knows its direction | Probes have none (`LIGHTING.md`) | The far wall and corners are where the noon room was most wrong. |

## How

1. **Cloud shadows.** Project the cloud cover the sky already uses along the sun onto a coarse map that drifts with the wind.
   Multiply only the sun by it, never the sky light. Haze should use it too, or shaded air will still glow.
2. **Glare.** This needs the picture as light. `finish` applies the tone curve inside each shader, so keep an unfinished
   picture first and apply the curve once at the end. Then shrink, blur and add back about 2 to 4 per cent, with no
   brightness threshold: a threshold makes the familiar game glow. Do this before 3, which needs the same picture.
   Check edges carefully: the four-sample resolve currently averages finished colours, which tames very bright pixels.
3. **Exposure.** Meter the middle of the brightness range and ignore the extremes, so one lamp can't darken a street.
   Adapt faster to light than to dark. Correct only part of the way for the colour of the light: a camera leaves dusk blue
   and lamps warm.
4. **Roughness.** When making smaller copies of a relief picture, store how much its directions disagree and add that to the
   roughness (Toksvig 2005; LEAN mapping, Olano and Baker 2010). For relief worked out in the shader, add what was faded.
5. **Variety.** From a thing's permanent seed: turn, size by 10 to 20 per cent, brightness by 10 to 20 per cent, a small
   shift of hue, and its amount of dirt. Then add variation 5 to 50 m wide across the ground and facades.
6. **Direction in probes.** Store a few coefficients a probe instead of one colour. The CPU path tracer can judge it.

## What made the largest difference in the film

- **Fewer, duller colours.** Our grass looked fake until its green was cut by about a third. Dry grass, thatch, soil and old
  paint are much closer to grey than one expects. Compare with photographs taken in the same light.
- **Broken outlines.** Plain boxes looked like toys at any distance. Sagging ridges, thick eaves, hips, chimneys and mixed
  sizes helped more than better textures did.
- **Clusters, not scatter.** Houses round a yard, rocks below the cliff they fell from, weeds where water collects.
- **Contact.** Sink rocks and walls slightly into the ground, and put dirt, damp or grass where they meet it.
- **Air.** Distance should lose contrast before it gains colour. Low mist and smoke separate near from far.

## What didn't work

- **Scanned saplings as distant trees.** Seen from the air they were thin and nearly vanished. Dense crowns looked better.
- **Enlarging small scans.** A sapling scaled up to a tree has leaves the size of plates. Keep a scan at its real size.
- **Desert scans used as they come.** They were too red. Tint them towards the local stone.
- **A better texture on bare ground.** It still looked like sand. Grass, stones and litter fixed it.
- **Film grain that doesn't change each frame.** It looks like dirt on the glass. Here, keep any added grain out of the
  temporal scaler: apply it last, at full size.
- **Strong lens effects.** Heavy grain, vignette, streaks and blur make a picture look more like a game. Use very little,
  and leave motion blur and depth of field to photographs and cutscenes.

## Judging it

- Pick five fixed views: street at noon, street at dusk, corridor, face at two metres, city from the air.
- Put each beside a photograph of a similar place, hour and weather. Match the exposure first.
- Ask someone who didn't make it to name the five things that look most fake. Fix the first, then ask again.
- Judge in motion too: crawling edges, popping and sparkle don't show in a still.
- Change one thing at a time and record its cost on the card. If nobody can see the difference, leave it out.

## Sharing work with Bloodshot

- It's an offline path tracer, so it can draw reference pictures to compare outdoor light against, as the CPU tracer does indoors.
- Its scanned-model tools (CC0, from Poly Haven) can feed `tools/scan`. The licence of each file still goes in
  `assets/scans/README.md`.
- Its light reuse between frames is for a slow renderer. It isn't a real-time method; don't port it.
