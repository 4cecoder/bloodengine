# Docs

Blood Engine is early. Every page says what works and what does not. Back to the [project README](../README.md).

## Where to start

- **I want to play.** There is no release yet. Read [Releases](project/RELEASES.md), then try the demos in [Your first 10 minutes](start/GETTING_STARTED.md).
- **I want to make a game.** [Copy and change a two-player game](start/MAKE_A_GAME.md). For setup see [Your first 10 minutes](start/GETTING_STARTED.md) and the [FAQ](start/FAQ.md). Then read the pages in "Engine parts" and "People" for the parts you need.
- **I want to work on the engine.** Read [Roadmap](project/ROADMAP.md), [Contributing](../CONTRIBUTING.md) and [AGENTS.md](../AGENTS.md). The [folder map](../CONTRIBUTING.md#where-things-are) says where code lives.

## Start here

- [Your first 10 minutes](start/GETTING_STARTED.md): install Blood, run a demo, change one thing
- [FAQ](start/FAQ.md): plain answers, and good first things to try
- [Playing without a window](start/HARNESS.md): scripts that play the town with no window
- [Changing the game while it runs](start/LIVE.md): live reload of places and materials

## Engine parts

- [Physics](engine/PHYSICS.md): Box3D's solver with Jolt's features
- [Raster](engine/RASTER.md): a software rasterizer that draws the same on every machine
- [Rendering](engine/RENDERING.md): the graphics layer, on Metal so far
- [Lighting](engine/LIGHTING.md): sun, sky, lamps and bounced light
- [Sky and weather](engine/SKY.md)
- [Water](engine/WATER.md)
- [Sound](engine/SOUND.md): footsteps and room echo made from numbers
- [Doors, windows and lifts](engine/BUILDING.md): in a place file
- [Building with be.shape](engine/SHAPES.md): an architect's kit
- [Stairs](engine/STAIRS.md)
- [City walls](engine/FACADES.md)
- [Roofs at eye height](engine/ROOFS.md)
- [Loose objects](engine/PROPS.md)
- [Roads](engine/ROADS.md): centre lines turned into roads
- [Trees](engine/TREES.md): TreeGen's growth, in Blood
- [Far trees](engine/FAR_TREES.md): pictures of trees, and the wood out to 450 m

## People

- [Humans](people/HUMAN.md): bodies and faces of any shape
- [Animation](people/ANIMATION.md): clips, blending, and feet on the ground
- [Ground movement](people/MOVEMENT.md): how a body moves over the ground
- [Faces that show what people feel](people/FEEL.md)
- [Hair](people/HAIR.md): what is true, what we do, what we turned down
- [Cloth](people/CLOTH.md): NeDO's solver, on the processor
- [People on foot](people/PEOPLE.md): ways through buildings, doors, lifts, queues
- [Minds](people/MIND.md): what people know, want and decide
- [Lives](people/LIVES.md): how the people of a street behave
- [Crowds](people/CROWD.md): many people at once

## The Rio game

Notes for the one game we are making: a city where you cannot tell who is a player.

- [Windsor Tower](game/WINDSOR.md): the hotel in Barra
- [Mission Hospital rooms](game/HOSPITAL.md): the showpiece building
- [The mall](game/MALL.md): BarraShopping
- [Barra da Tijuca](game/LAND.md): the land, from heights, coast and streams
- [Streets and trails](game/STREETS.md)
- [Surveyed ways by section](game/street-lengths.md)
- [Walking outdoors](game/ALLEYS.md): alleys and pavements
- [Bridges](game/BRIDGES.md)
- [Condominium plots](game/CONDOS.md)
- [Rio buildings](game/RIO-BUILDINGS.md): what the city code is read from
- [Scanned trees and palms](game/SCANNED_TREES.md)
- [Plants of Rio de Janeiro](game/PLANTS.md)
- [Driving in Barra](game/DRIVING.md)
- [Flying in Barra](game/FLYING.md)

## Art

- [Art direction](art/ART.md): the look we aim for and the fixed views we judge by
- [How boxy things are](art/BOXY.md): a score for every object, worst first
- [Realism](art/REALISM.md): suggestions for what to improve

## The project

- [How the code is put together](project/ARCHITECTURE.md): layers, what a package owes the rest, and where a new thing goes
- [Roadmap](project/ROADMAP.md): what the engine is going to have, and where each part comes from
- [What the big studios' engines do](project/AAA.md): a survey from public sources, and what we do about it
- [Releases](project/RELEASES.md): versions and what is in each
- [Porting Cheetah's netcode](project/PORTING.md): the multiplayer part, step by step, with what is done
- [Fun](project/FUN.md): what makes the game fun, and how we check
- [Clothes](project/CLOTHES.md): faults found, causes, tests
