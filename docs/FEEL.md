# Faces that show what people feel

`engine/life/feel.blood`. Each person has a small seeded state: a resting face of their own (corners a little up or down, brows a
little drawn, a mouth that is never level, never blank and never a grin) and passing events. `Feel.step(dt, Around)` gives a
`Mood` for `Life.show` only when the face should change, a few times a minute. The town hands them to the crowd in
`Passersby.feel` and `Shown.follow`; `Life.show` keeps the resting face the same one after each event.

Events: eyes meeting a stranger's (a brow raise or a small smile, mostly nothing), a greeting or talk (smiles and interest, more
when the other smiles), a bump or someone too close (annoyance), a loud noise or near miss (surprise, then relief or anger), sun in
the face without sunglasses (squint), effort and heat (mouth shut), pain and fear. A mind's mood moves how often people smile.

## Numbers from research
- A spontaneous smile comes in about 0.5 s and lasts 4 to 6 s in all, going more slowly than it came (Schmidt and Cohn,
  PMC2668537, and BioPsy 2003). Here: in at 7.8/s (90% in 0.5 s), out at 2.2/s (1.8 s); measured 10% up to 10% down, mean 4 to 6 s.

## Assumptions (not from a source)
- A stranger's look is answered with a small smile `LOOK_SMILE` = 0.2 of the time on average (0.7 to 1.3 times that by person,
  0.76 to 1.24 by the mind's mood, 2 times if the other smiles, 1.4 for children); a brow raise 0.22; the rest nothing.
- Surprise holds 0.1 to 0.3 s after coming in 0.35 s and goes in 0.65 s; startle delay 0.05 to 0.35 s, a look's reply 0.15 to 0.5 s.
- Expressiveness 0.65 to 1.35 times; every event is a mood of a third to a half of full strength.
- "A change someone 2 m away could see" is a mean movement of the face of at least half of `LEAST_MOOD` (1.4 mm).
- A private smile at nothing, once in 60 to 240 s.
- The sun is the scene's sun with no account of cloud; effort is from walking speed.

## What is not wired yet
Greetings, loud noises, pain and fear have no source in the street yet, and strollers have no mind. Children are
detected from the crowd's own person and get milder annoyance (no snarl).

## What still looks wrong
Each new face is a random sample of the face network scaled to a size, so two samples of "surprise" or "brow" can differ a lot: some
open the mouth and show the tongue at a strength where only the brows should move; "brow" is rarely brows only. Effort and squint
are barely visible. Annoyance can read as a grimace on some faces.

## Muscles, not moods

The first version mixed the moods of `faces.benet`. Each of its samples moves the whole face, so a raised brow opened the mouth and a small smile
bared the teeth. Now `Kit.act` adds up single muscles, the inputs of `headset.benet` (lip_corner_puller, cheek_raiser and so on), a little stronger on
one side than the other. `lips_toward` keeps a smile's lips together. The test "feel: brows go up with the mouth shut..." measures the gap on the full body:
at most 1.5 mm at rest, with a raised brow, annoyed or squinting, and 2 mm in a smile or surprise.

Still to do: an open mouth (laughing, panting, a dropped jaw), once the teeth and tongue sit right in one. The beard stays where it grew while the skin moves;
it is drawn as if 8 mm nearer so that the skin doesn't cover it. Films of a feeling coming and going, with these muscles, haven't been judged yet.
