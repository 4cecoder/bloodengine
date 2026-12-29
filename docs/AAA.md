# What the big studios' engines do, and what we do about it

Read on 2026-12-29, from public sources only: studios' own articles, talks and press releases, and reviews. No leaked code is used or looked at.
What a source did not say is marked as not found. Our own column is what is in this repository today.

The goal: an engine that game developers, designers and artists would choose over the big ones, and that a beginner can start with.

## What they do

### Ubisoft: Anvil (Assassin's Creed Shadows)

- **Geometry**: a virtualised "micropolygon" system lowers detail by distance by itself. Artists no longer build levels of detail by hand
  or tune when they load. ([Ubisoft, 2026](https://news.ubisoft.com/en-gb/article/6u0kflsdY20YlnZks7rUeG/inside-anvil-the-technology-powering-assassins-creed-shadows))
- **Weather**: Atmos is a group of systems that act on each other. Wind moves rain, and puddles dry into clouds. (same)
- **Light**: baked light for the 60-pictures-a-second console mode, ray-traced where the world changes, and a ray tracer in software for
  cards without the hardware. Plants bend on the card in a wind that is a fluid simulation. Broken things are taken out of one merged object only when
  something wakes them. ([Ubisoft, 2025](https://www.ubisoft.com/en-us/game/assassins-creed/news/4XbPPtFyQEtIMWrA9xVDmZ/assassins-creed-shadows-tech-q))
- Slides on its ray tracing are listed at [Advances in Real-Time Rendering 2025](https://advances.realtimerendering.com/s2025/index.html). Not read yet.

### Ubisoft: Snowdrop (Avatar, Star Wars Outlaws)

- Light is traced for each pixel, so nothing is baked: an artist moves a thing and sees its light at once, where the whole game used to be baked on a
  build machine first. Programmers try it on a red cube, artists find what's wrong in real levels, and artists may break physics to make a night readable.
  ([Massive](https://massive.se/article/snowdrops-ray-tracing-shines-a-light-on-pandora))

### EA: Frostbite

- **Hair**, in Dragon Age: The Veilguard: 50,000 strands a character, over 100 styles, up to 255 points a strand, drawn by a rasteriser of its own in
  compute. Budget for 8 heads on consoles: 3 ms of a 16.6 ms picture, 6.5 ms of 33.3. Movement about 2 ms, at worst nearly 5. Extra shadow maps fitted to each head,
  with fewer strands. The weakest machines get cards. ([EA](https://www.ea.com/technology/news/strand-hair-dragon-age-the-veilguard))
- **Breaking things**, in Battlefield 6: a thing goes from one state of health to the next, and game teams hang their own steps on each change. What it is made of
  picks the dust and the sound from the same numbers. Events are ranked and culled for 64 players. ([EA](https://www.ea.com/news/how-battlefield-6-redefined-destruction))

### CD Projekt Red

- **Cyberpunk 2077 (REDengine)**: path tracing with two bounces replaced light probes 1.5 to 4 m apart, and every lamp can cast a shadow.
  ([NVIDIA interview, 2023](https://www.nvidia.com/en-us/geforce/news/cyberpunk-2077-ray-tracing-overdrive-mode-interview.md)) How its crowds and streaming work: not found.
- **The Witcher 4 (Unreal Engine 5)**: a demo at 60 pictures a second on a PlayStation 5, with leaves as real geometry, a crowd system, streaming of
  fast static geometry, and muscles learnt by a small network. ([CDPR, 2025](https://press.cdprojektred.com/news/1778/cd-projekt-red-and-epic-games-present-the-witcher-4-unreal-engine-5-tech-demo-at-the-state-of-unreal-2025))

### Rockstar: RAGE (GTA VI)

Rockstar says little about its engine. These are Digital Foundry's findings **as a fan site retells them**, not checked against the original:
30 pictures a second on every console, 1440p enlarged to 4K on PS5 and Series X, ray-traced bounced light and reflections, traced shadows on PS5 Pro, strand hair on every character even
on Series S, and traffic and lamps drawn to the horizon. ([gta-vi.io](https://gta-vi.io/news/gta6-digital-foundry-30fps-all-consoles)) Crowds and physics: not found.

Take-Two holds a patent on a way of building character movement (US11620781B1). We do not build from it; our movement comes from open work and our own.

### Engines anyone can use

- **Godot** brings in a scene when the editor regains focus: save in Blender, switch window, see it. Scripts and scenes reload live, the running game is shown in
  the editor with pause, single frame and time scale, and there is a visual shader editor.
  ([features](https://docs.godotengine.org/en/stable/about/list_of_features.html), [formats](https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_3d_scenes/available_formats.html))
- **Unity** can skip reloading code and scene on Play, at the price of a less exact start.
  ([manual](https://docs.unity.com/en-us/engine/6000.0/manual/programming-environment/code-reload-serialization/code-reloading-editor/configurable-enter-play-mode))
- **Bevy** 0.20 has a real-time path tracer that runs on Metal, and no editor yet. ([Bevy](https://bevy.org/news/bevy-0-20/))

## What that says

1. **Strand hair on everybody is now ordinary.** We have it, and it moves. We are behind on hair's own shadows and on its cost.
2. **Nobody bakes light by choice any more**, because of what it does to artists' time. We bake nothing, but have little bounced light. This is our largest gap in looks.
3. **Nobody makes levels of detail by hand.** Ours are made by tools for people and trees, and still by hand for much else.
4. **The best tools show a change at once, in the real scene.** We reload code in 3 to 5 seconds and data twice a second, and have no window to point and click in. This is our largest gap for artists and designers.
5. **What a thing is made of should decide how it breaks, sounds and throws dust**, from one description.
6. **Where we can lead**: the same world on every machine from the first day (netcode is the base, not an extra), people who live by themselves, scenes in short text, tests for
   looks, speed and fun, one small download, and an MIT licence.

## The work, in order

Each has a check that can fail. The people work now under way comes first; the first two tool steps can go beside it.

| | What | Who it is for | Done when |
|---|---|---|---|
| 1 | Hands on things, sitting, loose objects | players | no skin more than 3 mm inside a cup, a table or a seat, measured |
| 2 | `new`, `run`, `watch`, `shot`: one command each | developers | a beginner has a scene of their own on screen within 10 minutes, timed on somebody new |
| 3 | glTF and images in from Blender, seen on saving | artists | saved in Blender, on screen within 2 s; every fault says the file and what to do |
| 4 | An editor in the running game: pick, move, turn, undo, sliders for materials and light, save as text | artists, designers | the hotel street's furniture can be laid out without touching code |
| 5 | One description of each material: look, weight, grip, sound, dust, how it breaks | artists, designers | a new material is one text file, and a dropped cup sounds and breaks by it |
| 6 | Bounced light that needs no baking, by what the machine can do | artists, players | a red wall colours a white one, within the picture's time on an M1 |
| 7 | Levels of detail made by the engine for any mesh | artists | a scan of a million triangles goes in as it is, with no visible jump |
| 8 | An inspector for people: what each saw, wanted and chose | designers | any act of an NPC can be explained in the game |
| 9 | A shadow for each head of hair, with fewer strands | players | hair darkens itself in low sun, 8 heads within 3 ms |
| 10 | Linux and Windows | developers | the same tests and pictures pass there |
