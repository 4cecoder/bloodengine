# Roadmap

What Blood Engine is going to have, and where each part comes from. Names in `code` are folders of
[reference/](../../reference/README.md), whose licences allow porting. The order within a table is the order of work.

What the big studios' engines do, and how we compare, is in [AAA.md](AAA.md).

The game it's for: a beautiful, ordinary-looking modern world where you can't tell who is a player and who isn't. So a player's hands and an
NPC's mind steer the same body through the same few inputs (where to go, what to look at, what to do, what to say), and
glances, blinks, gait, hesitation and talk come from the body, the same for both. Nothing sent over the network says
which is which either. Nobody is told when another player comes or goes: a player steps into someone who already lives in
the world, and when they leave, that person's own mind takes over again in the middle of whatever they were doing.

The bar for how it looks and feels, not for porting, since they're closed: CryEngine for nature and light, Decima (Death
Stranding) for terrain and faces, REDengine (Cyberpunk 2077) and GTA VI for dense towns, bodies and crowds, Havok for physics.

It's a sandbox somewhat like Kenshi: nobody is special, and the world gets on without you. Nothing holds the player's hand: no HUD, no markers, no floating names. What there is to know is in the world, on things
that can be found, picked up, read, used, shown to someone, lost or wrong: maps, phones and satnavs, signs, letters, books,
clocks, and people to ask. NPCs learn things the same way, and know only what they've seen, read or been told.

Everything that affects play runs the same on every machine, since the netcode depends on it. Looks (cloth folds, jiggle,
sweat, hair) may differ, and run on the graphics card where they can.

The first place is an invented tropical city on the sea, a mixture of Rio de Janeiro (granite peaks straight out of the
water, beaches, neighbourhoods climbing the hills), Kuala Lumpur (towers among rainforest, daily storms) and Shenzhen (dense
high-rises, old villages swallowed by the city, markets), with a drier end learnt from Lima (cliffs over the ocean, sea
mist, bare hills). The map is to be about 10 by 10 km, as big as today's large open worlds; at that size a position is
still exact to a millimetre. Its weather is one system that everything reads: heat, humidity,
wind and rain decide the haze, the clouds, how wet streets and clothes are, how much people sweat, what grows, and where
people go.

Shops and services are real places with people working in them. You go in, choose from what's on the shelves or ask, and
someone does it while you sit there: paints your nails, cuts your hair, does make-up, pierces ears, tailors a jacket. What
you leave with is on your body for others to see: rings, watches, earrings, glasses, bags. It wears off as it really would:
polish chips, hair grows. NPCs are customers too.

Not decided yet: how carrying things works. A suggestion that needs no screen: you have what your body carries. Two hands,
pockets, a belt and a bag, each with room for so much. Open the bag and the things themselves are in it, to look through and
take out. Weight shows in how someone walks. NPCs carry the same way, and people can see what you hold.


## The order of work

Beside all of it runs fun: what it is made of, what this game claims, and the tests and playtests that can prove it wrong are in [FUN.md](FUN.md).

1. **Looks real, and runs at sixty pictures a second with a fifth of the card free.** Judged against photographs of Rio at three
   distances: across a street, at arm's length, and close up (skin, hair, cloth, leaves, bark, grass, water). Colours are measured,
   not guessed. Crowds of hundreds. Streets, bridges, wires, signs and signals as they are there.
2. **Water by kind.** River, canal, lagoon, sea, beach, pool and puddle each know what they are, and have their own flow, colour,
   bed, banks and growth: Rio's rivers run brown over boulders in the hills and grey between concrete walls in the city; its
   lagoons are green and still, with mangrove; its sea is clear green over sand and dark blue beyond.
3. **A full world.** What stands in Rio's streets and blocks and not yet in ours: walls and yards between houses, trees within
   blocks, parked cars, bins, stalls, kiosks, rubble, signs, awnings, laundry, water tanks, satellite dishes. Scanned things (CC0)
   before modelled ones, each drawn at several levels and counted against the picture's time.
4. **Light that bounces, by what the computer can do.** The start-up check picks one: rays traced by the card where it has the hardware
   for it (Apple M3 and later), a few rays a picture into light probes where it hasn't, and today's sky light on the slowest. No tier
   may take a picture past its time: 13.3 ms, a fifth less than sixty a second allows.
5. **Then the game and its physics:** glass that cracks and falls by how it was hit, things that break, bullets, vehicles and bodies
   at the level of Arma and of the best open worlds.

## First playable: a small map with a hospital

One street with a few homes and a shop, and a small hospital you can walk all through: waiting room, triage, treatment rooms,
theatre, ward, ambulance bay. About twenty people live and work there. It's done when you can walk about as one of them, open
the doors, watch an ordinary day, and see someone hurt in the street be found, fetched, treated and put to bed, by people who
decide for themselves. In order:

1. Minds and the hospital's day, as text (`engine/mind`).
2. The place in 3D from the same file: floors, walls, doors, windows, beds, lamps, daylight inside.
3. Twenty bodies at once at 60 frames a second: skinning on the card, simpler bodies further off.
4. Clothes: scrubs, a coat, day clothes, shoes.
5. Walking about in it: walls that stop you, doors that open, things to pick up and use.
6. Voices, or at first the words said shown as sound from where they come. (Words on screen are for making the game only.)
7. Two people on two machines, neither knowing who's who.

## People

| Part | State | From |
|---|---|---|
| Body, face, 383 expressions, moods, blinks, breathing | Works: `engine/human`, `engine/life` | Google GNM |
| Eyes: iris, cornea, pupil size, colours, slits | Works: `engine/render/eye.blood` | Ours |
| Skin: tone, blood, pores, goosebumps, sweat from a sheen to running drops; lips | Works: `engine/render/skin.blood` | `neural-shaders` |
| Eyebrows and lashes | Works: `engine/human/strands.blood` | Ours |
| Make-up, nails, beards, freckles, moles, veins | Next: layers in the skin, and more strands | `neural-shaders` |
| Clothes: each piece a thing of its own, worn in layers and slots (shirt, jacket, coat, trousers, socks, shoes, hat, gloves, bag), put on, taken off, dropped, traded, on any body shape. Underwear always stays on. Skin under them isn't drawn | After the cloth | `open-cloth-sim`, `human-gen` |
| Cloth that hangs, folds and swings | In progress | `nedo`, `tiny-nedo` |
| Feet with five toes | Works: `tools/human/feet.py`. Bones for each toe and drawn toenails are next | MakeHuman's body mesh (CC0) |
| A muscle and fat layer over Google's body: calves, thighs, seat, back, chest, arms, collarbones and knuckles closer to real anatomy, by build, and moving as muscles tighten | After the nails | Ours |
| Beards and stubble that grow by the day; fine hair on arms and legs | With the strands | Ours |
| Freckles, moles, scars and tan lines | After the nails | Ours |
| Hair in strands | After the cloth: they share contact with the body | `strand-hair`, `tressfx`, `neural-shaders` |
| Ragdolls, then active ones that stagger, brace and get up | After joints | `jolt`, `emil-ragdoll` |
| Soft bodies: muscle and fat that move a little after the bones | After ragdolls | `physx`, `newton` |
| Lip sync and speech | Later | `rhubarb`, `audio2face` |
| Better walking, turning and stopping | Later | `motion-matching`, `motionbricks`, `ardy` |

## A living world

| Part | State | From |
|---|---|---|
| Finding the way: walkable ground, paths, crowds that step aside | Next | `recast` |
| Minds: needs, habits, memory, who they like, and what each place and thing lets them do | Next | `behavior-tree`, and ours |
| Talk: anyone can start one with anyone, players too; faces and eyes follow it | With the minds | `engine/life`, `engine/ik` |
| Things to use: pick up, open, read, write, give, show; what each one offers, the same to players and NPCs | With the minds | Ours |
| Pages and screens in the world: books, maps, signs, phones, drawn sharp from any distance | After textures | `rmlui`, `msdfgen` |
| Director: watches the whole world, sets the pace, sends people and events where the story needs them | On top of the minds | Ours |
| Thinking less far away: near people every tick, far ones now and then, the furthest as numbers only | From the first day of the minds | Ours |

## Places

| Part | State | From |
|---|---|---|
| Trees: 406 kinds | Works: `engine/trees`. Bark and leaf pictures, distant versions and more kinds to come | TreeGen |
| Terrain to sketch with: shape, erosion and rivers in moments | Next | `terraforge`, `geotransport`, `rivers`, `fast-noise` |
| Climate and weather: heat, humidity, sea wind, storms, wetness; biomes come from it | With the terrain | `sky`, and ours |
| Grass and scattering | After the terrain | `grass` |
| Inside and outside: rooms joined by openings, which decide what is drawn, lit, heard and simulated | After the terrain | `occlusion`, `steam-audio` |
| Doors, drawers and gates | After hinge joints | Box3D |
| Towns and buildings | Later | `city-tour`, `city-gpu`, `wfc` |

## Water, from cloud to tap to sea

One system that buildings, streets and people depend on, not a set of effects:

- Rain falls by the weather's seed, wets what it reaches, soaks into soil, and runs off roofs, streets and rock by their slope.
- It gathers in gutters and drains, and in streams that find their way down the mountains, over falls and under bridges to the
  lagoons and the sea. A blocked drain or a cloudburst floods the low streets, as in Rio.
- Reservoirs feed treatment works, mains, pumps, and the tank on every roof; the tanks feed taps, showers, toilets, sprinklers and the
  hospital's sterilisers and dialysis. Waste goes down stacks to sewers and back to treatment.
- Pipes have pressure and valves. When a main bursts or the power to a pump goes, taps run dry floor by floor, people notice, fetch
  water, call a plumber, and the hospital goes over to its own supply.
- Far away it's a network of flows, a few numbers a pipe. Close by, the same flow becomes water you can see.

## The land

Real heights for the whole of Barra and the mountains behind it: granite domes, forested ridges, valleys with streams, lagoons and
the beach. Detail finer than the survey is added by erosion, by rock type and by what grows there. Roads cut into slopes and cross
streams on bridges; tunnels go through where Rio's do. Forest is Rio's own: embaúba, jerivá and juçara palms, quaresmeira, tree
ferns, bromeliads, and it moves with the wind and with whoever pushes through it.

## Water, fire and smoke

| Part | State | From |
|---|---|---|
| Sea, lakes and rivers: waves on a surface, with floating and wakes | Next | `web-ocean`, `ocean-waves`, `wavelets` |
| Liquid that pours and splashes, only near the camera | After the surface | `fluid`, `flip-sph`, `fast-vem` |
| Fire and smoke | After compute on the card | `fire`, `tiny-nedo` |

## Physics and vehicles

| Part | State | From |
|---|---|---|
| Rigid bodies, stacks, bullets | Works: `engine/physics` | Box3D |
| Sleep, hinges, ball joints, ray casts | In progress | Box3D |
| Vehicles: wheels, suspension, tyres, engine; getting in and out | After joints | `jolt`, `off-road` |

## Getting about

There's no fast travel: every journey happens, and anyone can take any of these, player or not.

| Way | What makes it real |
|---|---|
| On foot: walk, jog, sprint, crouch, crawl, climb, swim, limp | Weight, breath and tiredness; stairs, slopes, wet floors; carrying things and people |
| Skateboard, bicycle, motorbike | Balance and lean, pushing and pedalling, kerbs, falls that hurt |
| Car, van, taxi, bus, ambulance, lorry | Suspension, tyres on dry and wet road, gears, damage; doors, seats and belts used by hand. A taxi is hailed, told where, and paid |
| Boat, metro, cable car | Waves and tides; timetables that people live by |
| Helicopter | Rotor lift, ground effect, torque and wind, as Arma does it; start-up by its own switches; lands on the hospital's roof |

Vehicles take the same roads and laws for everyone. In what they simulate, Arma 3 and 4 are the bar; the ideas are used, never their code.

## Drawing

| Part | State | From |
|---|---|---|
| Window, materials, sun, soft shadows, sky, on Metal | Works: `engine/gfx`, `engine/render` | Ours |
| Drawing on the processor, for tests and servers | In progress | VROOOM |
| Compute shaders | In progress, with the cloth | Ours |
| Textures, skinning on the card, shadows to the horizon, ambient occlusion | Next | `xegtao` |
| Vulkan, for Windows and Linux | After compute | `iso-native` |
| Millions of triangles, light that bounces | Later | `nanite-webgpu`, `cluster-lod`, `kajiya`, `surface-cascades` |

## Netcode

See [PORTING.md](PORTING.md).

## Things to fill the world with

NVIDIA's [SimReady Assets](https://huggingface.co/datasets/nvidia/simready-assets) (CC BY 4.0, so credit NVIDIA) has 3,285 things made to scale
with physics: hospital beds, chairs, screens, signs, X-ray machines, a surgical light, stethoscopes, bandages, clogs, and plenty
for shops, homes and garages. One can be hundreds of megabytes, so an importer cuts its triangles and pictures down to what a
game needs. Check each one's own licence file. Other NVIDIA sets differ: DigitalCousin, for one, can't be sold.

## The first place

Windsor Tower and the hospital are two buildings in two places, about 3.5 km apart: the table in [AGENTS.md](../../AGENTS.md) says which is which.

The land is Rio around Windsor Tower in Barra da Tijuca: its real shoreline, flat city, lagoons and mountains. On a shelf of
the mountain behind it stands a hospital laid out like Mission Hospital in Asheville, North Carolina: its main building, garages,
helipad and ring road. Outlines and shores come from OpenStreetMap, whose licence (ODbL) asks for credit and that map data made
from it stays under the same terms, so those files are kept apart from the code. The rooms inside are our own.

This map is permanent: every game has the same one, and detail is added to it over time. The hospital is close to life size, and
people and players can go everywhere in it; it gets close detail from the start. The land around it is made from height maps, with
varied ground textures, and filled in later.

## Buildings that look real up close

- **Glass:** see-through, tinted, with reflections that grow at a slant; mirrors; frosted and wired glass; rain and fingers on it.
- **Lights:** ceiling panels, lamps and signs that light the room they're in, with their own colour, and can be switched off.
- **Surfaces:** wood boards with grain and gaps, tiles with grout, brick, stone, terracotta panels, carpet, brushed metal, painted
  plaster. Made from patterns in the shader, varied from place to place, so nothing repeats and little is stored.
- **Small things:** bevelled edges that catch the light, joints, screws, hinges, sockets, switches, vents, scuffs, dust, stains.

## Sky, weather and light

- **Bounced light** (global illumination): light from a window or a lamp goes on from floor to wall to ceiling, and changes when a
  door opens or a lamp goes out. Rooms are boxes, so start with light probes in each room, worked out ahead and blended by what's
  open and lit; then update them a few at a time as the game runs.
- **Sun, moon and stars where they really are** over Rio (22.9 degrees south, 43.3 west) for any date and hour, by the usual
  astronomical formulas, with the moon's phase, and the southern stars from a public catalogue.
- **Weather that moves through:** humid heat, haze, sea breeze, cloud building up over the mountains, sudden summer storms, wet
  streets that dry, cold fronts. It follows from the date and the game's seed, so every player in a game has the same weather.
  People react to it: they sweat, shelter, hurry, and carry umbrellas.
- **Storms from research, not a loop of rain:** a cell grows, matures and dies as published studies of Rio's summer storms
  describe: heat and sea air rising against the mountains, an anvil, a cold gust ahead of the rain, rain and wind by distance from
  the core, lightning by the cell's strength, thunder late by its distance, then flooding in low streets and slides on steep ones.

## Bodies that act and get hurt

- **Nothing passes through anything.** Each body part has a solid shape. An animation is only a wish: before it's drawn, hands,
  arms and what they hold are pushed out of other people, their own body, walls and things. A blade or an arrow is the
  exception, and goes in only as far as its speed and sharpness, and what it hits, allow.
- **Bones** carry the weight and have limits. **Muscles** pull on them, with only so much strength, and tire; they bulge as they
  tighten. So drawing a heavy bow looks heavy, and a tired arm shakes.
- **A bow**, as the first whole scene to get right: hands that hold the bow and string, limbs that bend and store the energy,
  an arrow that flies with drag and drop, and someone it hits who staggers from the push at the place it struck.
- **Injury** follows from where, how deep and how hard: bruise, cut, puncture, sprain, break. Blood is lost at a rate, soaks cloth
  and stains the ground. A hurt leg limps, a hurt arm drops things, and wounds are bandaged, treated and heal over days or
  scar. Everyone has the same body, so it tells nobody who is a player.

- **Doctors do the job, not a gesture.** A body has measurable state: blood volume, pressure, pulse, breathing, oxygen,
  temperature, pain, and each wound with its depth and bleeding. A doctor NPC finds it out by looking, asking and measuring,
  and only knows what they found. They choose what to do by published first-aid and triage steps, with the supplies they have,
  and each act changes the numbers: pressure slows bleeding, a splint holds a bone, fluid raises pressure. They can be wrong.
  Other trades work the same way: a job is state to find out, steps to choose from, and acts that change it.
- **The way to hospital**, as the second whole scene: someone is hurt, a passer-by calls, a crew drives there through the traffic,
  treats and loads them, and hands them over; nurses and doctors work out among themselves who does what, by who is near, free
  and able. You can follow all of it without a cut, or walk away, and it goes on. What nobody watches is worked out in less
  detail, with the same outcome.
- **What happened stays.** If a leg can't be saved, that person has one leg from then on: they heal, learn crutches or a
  prosthesis, walk differently, and others remember. The body, its movement and its clothes all have to allow for a missing part.
- **People talk and act by who they are, what they do and where they are.** Doctors among themselves are quick, use the trade's
  words, argue over what's wrong and rule things out; to a patient the same doctor is plainer and slower. Nurses hand over in a
  set order and say what they've seen. A market seller, a driver or a teenager sounds like none of them, and a doctor off duty
  sounds like anyone. So each way of talking is data: words, pace, how direct, who outranks whom, what stress does to it. Medical
  dramas such as House are an inspiration for the pace, the disagreements and how scenes are staged; the lines and
  characters are our own.
- **Personality is numbers that change choices.** Each person has steady traits (the five that psychology measures: openness,
  conscientiousness, extraversion, agreeableness, neuroticism), values, skills, habits and a past. Moods come and go on top, and
  what happens to someone slowly shifts who they are. Traits weigh what they want and choose, how they stand, look, walk and
  speak, and whom they like. It has to show: two people in the same scene with different traits do visibly different things,
  and a test checks that they do.
- **Learn from the games that did this well**, in ideas only: Dwarf Fortress (personality, memories, grudges and wounds to each
  part of the body, from which stories come by themselves), RimWorld (a storyteller that paces events, moods with reasons),
  Prison Architect (daily routine, staff with roles, needs that build up, trouble that spreads), The Sims (things say what
  they offer).
- **From Hitman: World of Assassination**, for how places are laid out, in ideas only:
  - A place works without the player. Everyone in it has a round and a reason, and the player's chances come from watching them.
  - Rings of access, from the street to where only a few may go, and who may be where depends on what they wear and carry. People
    who know the staff notice a stranger in the right clothes.
  - Several ways into every room worth reaching: the front, the service way, a window, over a roof. Each asks for something else.
  - Landmarks and sight lines instead of markers: you can tell where you are from what you see, and see a place before you reach it.
  - Dense and small beats wide and empty. Kitchens, laundries, plant rooms and loading bays join the grand rooms from behind.
  - Doors, windows, blinds, lifts and lights are the tools: shut, drawn, stopped and switched off, they change who sees whom.
- **From the Arma games**, again in ideas only:
  - Bullets and arrows really fly: drop, drag, wind, going through thin walls, glancing off. A shot is heard after it lands.
  - A body has weight to carry, breath and a pulse, and they show in how steady its hands are.
  - Map, compass, watch and radio are things you hold. Voices carry as far as they would, and are muffled behind a door.
  - Groups work together: one leads, others cover, spread out, and take over when someone falls. People in danger take cover,
    run or freeze by who they are.
  - Someone can be the director live, as in Zeus: place people, things and trouble while others play. It's the same tool that
    makers use to build scenes.
  - Big distances and long views, and minds that can run on a machine of their own.
- **The director** sees the whole and never forces an outcome. It chooses what gets computing time, keeps the city's services
  going, and nudges chances (who happens to walk by), never what someone knows or decides.
- **Movement for all this** comes from generated animation (`ardy` and the like, made ahead of time or on the card), then goes
  through the same solid-body, strength and reach rules, so hands land on the actual wound, tool or string.

## Every world has a seed

The land and the city are most likely the same in every game, made once and made well, so players can come to know them. What the
seed changes is the life in it, as Minecraft's changes the land: who lives there, with their personalities, families, homes, jobs
and pasts, who owns which shop, what lies where, the weather to come, and what is about to happen. A place on your own machine can have its own seed; everyone on a shared server is in the same one.

- The director makes people and situations as they're needed, from the seed, the place and what has happened so far. Whoever
  goes there first finds the same as they would have later.
- People come from the seed too: traits, values, looks, voice, family, job, past. When a game is made they're all written into
  its save, and from then on the save is what counts. A later version of the engine may make people differently, but nobody in
  a game already begun changes.
- After that a person's record grows with what they live through: memories, grudges, friends, skills, wounds, and how these
  shifted who they are. Places and things keep only what has changed since the seed made them, so a city's save stays small.
- What the seed decides is made by the engine's own exact maths. Anything an AI model writes on the fly, such as a line of talk
  or a movement, can differ between machines, so the server makes it once, and it's saved and sent like any other event.

## Easy to make things with

- **A scene is a short text file**: a place, the people and what each wants, the things there, and what has just happened. "A
  street clinic at night, a surgeon and a nurse, someone brought in with a severed forearm on ice." The NPCs then act it out
  with what they know and have; nobody animates it by hand. The same scene and seed always play the same way, so it can be
  watched again, paused, slowed, seen from anywhere, and used as a test.
- **Cutscenes are the same thing with marks and a camera.** The file can also say who must be where by when, what has to be said or
  done, and how it's filmed: "close on the nurse as she sees him", "follow the stretcher". Between the marks people still act for
  themselves, with their own faces, hands and habits, so a scene of ten lines looks acted. The camera knows the usual rules of
  film: who to look at, when to cut, which side to stay on. In the game itself such scenes are seen through your own eyes.
- **Save and see it.** Change a scene, a person, a material or a shader, and the running world changes within a second.
- **One command each**: `new`, `run`, `watch`, `test`, `shot`. One small runnable example for every feature.
- **Artists use their own tools**: Blender in, with glTF and images picked up as they're saved. Problems are said in plain words
  with the file and what to do.
- **Tools may have panels and sliders; the game doesn't.** An inspector shows why an NPC did what it did: what it saw, wanted
  and chose.

## How it stays fast

There is no fast travel, so the world is one place without loading screens: what's ahead of someone is loaded and grown while
they go there. Everything costs in proportion to how much of it a player can notice.

| | Next to you | Across the street | Far away | Out of sight |
|---|---|---|---|---|
| Skin | Pores, sweat, light inside the skin | Tone, shine | One colour | Nothing |
| Brows, lashes, hair | Each hair | Fewer, thicker hairs, then a shell | Part of the head's colour | Nothing |
| Make-up | A layer in the skin | The same | Part of the skin's colour | Nothing |
| Face | All expressions, blinks | Main expressions, less often | Still | Nothing |
| Body | Every joint, feet on the ground, cloth, jiggle | Main joints, cloth that follows the bones | A picture from a few sides | Nothing |
| Mind | Every tick: what they see, hear and say | A few times a second | Every few seconds: where they're going | As numbers: where they should be by now |
| Terrain and buildings | Full detail | Simpler meshes | Simplest meshes | Not loaded |
| Water | Waves, wakes, splashes | Waves | A moving picture of waves | Nothing |

- Pores, sweat and make-up are worked out for each pixel, so they cost by how much of the screen skin covers, not by how many
  people there are.
- Changing between levels must never show, and never change what happens: a far mind takes the same decisions, less often.
- A server runs minds and physics but draws nothing.
- Each part has a budget in milliseconds and a benchmark that measures it. Sixty frames a second on a plain laptop is the aim.

## Big reveals

Places are led up to and then shown whole, as they are in life; each is judged beside photographs of the real view.

- Windsor Tower's 18th floor: the lift shuts the world out, and its doors open on the rooftop bar, the gym and the pool, with the open deck all
  round: the pool on one side and the beach, the lagoons and the mountains on the other three.
- Mountain roads: out of a tunnel or round a bend, a range opens over a town below, with houses built up the slopes; by night their lights
  climb the mountain.
- What they need: far things that hold up at once (no popping as the doors open), haze by distance, lit windows and street lamps kept to the
  horizon, and roads whose bends and cuttings hide the view until it's due.

## After graphics and speed

In this order, once the picture and the frame rate are where they should be:

1. Bodies that meet the world: feet, hands and wheels that touch what's really there (kerbs, steps, sand that gives, slopes), calibrated against
   measured walking; weight that shows in the ankles, the knees and the hips; no foot that slides or sinks.
2. A behaviour engine: people with somewhere to go and a reason to, who notice, remember, wait, give way, talk, shop, work and go home.

## Bodies in the heat (for the simulation of people)

People in this Rio eat well and move a lot, so being fit is the rule and being heavy the exception. They sweat as a matter of course: most
of what they drink leaves as sweat, in the sun and when exercising above all, and little as urine, so they stop for water, coconuts and
shade often, and for a toilet seldom. Skin and sports clothes show it (a light sheen, darker patches); nobody remarks on it.
