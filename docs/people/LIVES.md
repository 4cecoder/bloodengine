# Lives: how the people of the street behave

Research and the measures the behaviour engine must meet. The code is `engine/steer` (stage 2, avoidance) and later the lives
built on `engine/mind` (stage 3). Numbers marked (assumed) are design values nobody has measured for this city; the others
have a source. Things I could not confirm are said so.

## a. Local avoidance and measured human facts

### Methods
| Method | Licence | What we take |
|---|---|---|
| ORCA / RVO2, van den Berg et al. 2011 | Apache-2.0 since 2016 ([RVO2](https://gamma.cs.unc.edu/RVO2/downloads/)) | The idea of a velocity that keeps a time horizon free of collision, and sharing the effort. Not ported; `engine/people/move.blood` already has a projection of it, and it can stop in a bottleneck. |
| Universal power law, Karamouzas, Skinner, Guy 2014 ([arXiv](https://www.arxiv.org/abs/1412.1082)) | paper | Interaction energy `E(tau) = k / tau^2 * exp(-tau / tau0)` of the time to collision tau, tau0 about 3 s, cut off beyond about 1.4 s (dense bottleneck data) to 2.4 s (sparse outdoor), saturating under 0.2 s (reaction time). Fitted on 1,146 outdoor and 354 bottleneck tracks, R2 0.92 and 0.94. This is the cost we use. |
| Social force, Helbing and Molnar 1995 | paper | Not used as the core: forces on distance give oscillation and overlap in head-on cases. Kept only as the idea of a driving term towards the wanted velocity. |
| Moussaid, Helbing, Theraulaz 2011 ([PNAS](https://arxiv.org/pdf/1105.2152)) | paper | Pedestrians pick a direction by looking ahead for the nearest obstacle in each direction and adapt to it with a 0.5 s relaxation time. We use the relaxation time for how fast a wanted velocity is followed. |
| Olivier, Marin, Cretual, Berthoz, Pettre 2012 ([HAL](https://hal.archives-ouvertes.fr/hal-00821854)) | paper | Measure: minimal predicted distance (MPD), the closest approach if both keep going. Walkers adapt when the initial MPD is under about 1 m; the one giving way contributes more; adaptation is anticipatory and finished before the meeting. |
| Detour Crowd (Recast Navigation) | zlib (I could not confirm this from the pages I read; check the repository's LICENSE before any port) | Design only: a path corridor, separation and obstacle avoidance by sampling velocities and scoring them. We do the same sampling, with our own cost. |
| Moussaid et al. 2010, groups ([PLoS ONE](https://pmc.ncbi.nlm.nih.gov/articles/PMC2850937/)) | paper | See below. |

Chosen: sample velocities (heading and speed) that this body can reach, score each by deviation from the wanted velocity plus the
power-law energy of every neighbour's time to collision, keep the cheapest. It is deterministic, has no solver, copes with
standing people and walls, and the cost is the only part that is tuned.

### Human facts used
- Free walking speed, Weidmann: mean 1.34 m/s, standard deviation 0.37 m/s over studies (Daamen 2004, quoted in
  [Nikolic et al.](https://transp-or.epfl.ch/documents/technicalReports/NikBieFar_PedMixFD_2015.pdf)). Bohannon and Andrews 2011 ([PubMed](https://pubmed.ncbi.nlm.nih.gov/21820535/)),
  41 studies, 23,111 adults: men 1.36 (20s), 1.43 (30s to 50s), 1.34 (60s), 1.26 (70s), 0.97 (80+); women 1.34 (20s), 1.24 to
  1.39 up to the 60s, 0.94 (80+). Outdoor meta-analysis ([PubMed](https://pubmed.ncbi.nlm.nih.gov/33030707/)): slow 0.82, usual
  1.31, medium 1.47, fast 1.72 m/s. Children under 12: not found; (assumed) 1.0 to 1.2 m/s.
- Speed against density, Weidmann: `v = v0 * (1 - exp(-1.913 * (1/rho - 1/5.4)))`, rho in people per m2, jam density 5.4
  (formula from memory, the parameters from the sources above; Seyfried et al. found the curve off above 1.8 per m2). At 0.25
  per m2 (a busy walkway) speed is almost free, at 1 per m2 about 1.0 m/s, at 2 per m2 about 0.6 m/s (computed, to check by test).
- Groups ([Moussaid 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC2850937/)): 55% of people walked in groups at 0.03 per m2
  (a working afternoon) and 70% at 0.25 per m2 (a Saturday shopping street); sizes 2 to 4 most common. Speed falls linearly
  with group size: `1.26 - 0.04 n` and `1.24 - 0.08 n` m/s. Spacing: pairs at 90 degrees to the way (abreast), 0.78 m apart
  (low density) or 0.54 m (moderate). Triples bend into a V (angles 108 and 71 degrees) and fours into a U at the busier
  density; distances 0.55 to 0.93 m. A V is about 17% slower than the same group without conversation.
- Giving way: the power law says people react from about 2.4 s before the meeting outdoors and not before 3 s anyway; at 1.3 m/s
  that is 3 to 4 m. Design: begin to deviate at a time to collision of 3 s, be done by 1 s.
- Side preference: a slight tendency to keep right in head-on meetings, and more to give way to people coming from the right at a
  right angle (a TUM study, [record](https://mediatum.ub.tum.de/node?id=1695571); I did not read its numbers). Brazil keeps right on the road. We use a small bias to the right and a small
  fixed personal bias from the person's seed, and test that neither side is forced.
- Personal space: Hall's zones, intimate to about 0.45 m, personal to 1.2 m, social to 3.6 m (as quoted in
  [this review](https://www.arxiv.org/pdf/2503.14931)). Passing a stranger is comfortable at about 0.8 m of free gap
  in robot experiments (a [frontiers study](https://www.frontiersin.org/journals/robotics-and-ai/articles/10.3389/frobt.2022.915972/pdf));
  strangers are approached into social space and rarely into personal space. Anisotropic: front more than sides
  ([Gerin-Lajoie et al. 2008](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6548369/)). Design: preferred gap between shoulders
  0.3 m in a pass on a wide pavement, 0.15 m when crowded, 0.6 m round a standing stranger, friends 0.1 m.
- Doors: one at a time at 0.4 to 0.7 m (2.2 down to 1.78 people per m per s); the literature disagrees on whether capacity is
  linear in width or steps, and gives no figure for 1.2 m that I could read. Design: a 1.2 m door passes one file each way
  alternating, so the target is a share of about 1.3 people per second for a stream in one direction and not under
  about 0.8 per second counting both (assumed; measured as a ratio to the free case).
- Passing standing people: not found as numbers. Design: begin the sidestep at 3 s, give 0.6 m between shoulders.
- Queues: no measured data read. Design: stand 0.6 to 0.8 m apart, close up when the head moves (stage 3).
- Body: shoulder half-width 0.22 m (median adult shoulder breadth about 0.44 m, assumed from ergonomic tables, not read).

## b. Daily life: who is on the street at which hour

IBGE does not publish an hour-by-hour diary for Brazil. What exists: PNAD Continua 2022 "Outras formas de trabalho":
people 14 and over spent about 17 h a week on housework and care, women 21.3 and men 11.7; 91.3% of women and 79.2% of men did
some ([news summary](https://agenciagov.ebc.com.br/noticias/202308/em-2022-mulheres-dedicaram-9-6-horas-por-semana-a-mais-do-que-os-homens-aos-afazeres-domesticos-ou-ao-cuidado-de-pessoas)).
Unemployment in the state of Rio was 11.3% in the second quarter of 2023 (IBGE). One observation on the Barra boardwalk
([Geriatrics, Gerontology and Aging 2024](https://doaj.org/article/0d1b3a2745ef4139b5ce5324235c4870)): 112 people on the cycle
path and boardwalk for exercise in 30 minutes at 9:00 at one point. I found nothing on counts by hour. The hourly table below is
therefore authored (assumed), shaped like the usual weekday diary curve, and is the first thing to correct when a source turns up
(SIDRA tables for PNAD Continua hours worked, IBGE's pending time-use module, Rio city boardwalk counts).

Shares of the people on the street (not of the population), weekday, authored, sums to 100 per row:

| Hour | Commute | Work errand | Shopping | Exercise | Beach and promenade | Idle, cafe, phone | Home errands |
|---|---|---|---|---|---|---|---|
| 5-7 | 25 | 5 | 0 | 45 | 5 | 5 | 15 |
| 7-9 | 55 | 5 | 5 | 20 | 5 | 5 | 5 |
| 9-12 | 10 | 20 | 25 | 15 | 15 | 10 | 5 |
| 12-14 | 15 | 25 | 15 | 5 | 15 | 20 | 5 |
| 14-17 | 10 | 15 | 25 | 5 | 25 | 15 | 5 |
| 17-19 | 50 | 5 | 10 | 15 | 10 | 5 | 5 |
| 19-22 | 10 | 0 | 15 | 15 | 30 | 25 | 5 |
| 22-5 | 10 | 5 | 0 | 0 | 20 | 55 | 10 |

At weekends (assumed): commute 5, beach and promenade 40 from 9 to 18, exercise peaks 6 to 9, shopping 30 from 10 to 20.
The count out (the existing `abroad`) rises with the same curve. Rain halves beach and exercise.

## c. Architecture

| Option | Seen in | Fit here |
|---|---|---|
| Behaviour tree | Halo, BioShock ([article](https://gamedeveloper.com/programming/are-behavior-trees-a-thing-of-the-past-)) | Good for the short script inside one act (queue, board, pay). Priorities are hand-ordered, so a day of choices becomes a tangle. |
| Utility AI, Mark and Dill (GDC 2010) | many | Scores every act from needs, traits and distance. Less hand-authored, and it is what `engine/mind/decide.blood` already does (needs squared, traits, values, mood, relations, distance, commitment). |
| GOAP (F.E.A.R.) / HTN (Horizon) | | Long chains with world-state search. A street person's day has short plans (go, do, go), so the search buys little. I did not confirm the Horizon details. |
| Smart objects, The Sims ([summary](https://gameindustrylibrary.com/documents/gmtk-the-genius-ai-behind-the-sims)) | The Sims | Objects advertise what need they feed; the person scores by need, personality and distance, and picks among the best at random. |
| Activity schedule | many open-world games | A time-of-day prior, not a decision maker. |

Recommendation: utility choice over smart-object advertisements, with the day's plan as a time-of-day weight in the utility, and
each chosen act run as a short fixed script (a small behaviour tree is allowed only inside an act). It adds nothing to
`engine/mind` but weights and acts: bench, stall, bus stop, door and promenade become `kind`s with `acts`, exactly as the
catalogue has them. Choice picks among the top three with the person's seeded dice so that neighbours do not act in step.

## d. Guardrails

Every row is measured by a test in `engine/steer` (stage 2) or later (stage 3). Result: measured here, on the Linux machine.

| # | Measure | Target | Source | Result |
|---|---|---|---|---|
| 1 | Pairs overlapping: centre distance under the sum of radii (0.44 m), friends excepted | 0 pairs, 0 steps | the brief | see below |
| 2 | Minimum time to collision at each step, 1st percentile | over 1.0 s; never under 0.4 s | Karamouzas 2014 (response under 0.2 s is reaction time) | see below |
| 3 | Closest approach of pairs that pass (MPD at the pass) | median over 0.4 m between shoulders; none under 0.05 m | Olivier 2012, Hall | |
| 4 | Heading change rate | max 120 deg/s, p99 under 90 | the walk animation | |
| 5 | Acceleration, jerk | under 1.5 m/s2 up, 2.5 m/s2 braking; jerk under 8 m/s3 | the walk animation | |
| 6 | Stop and go: times speed falls under 0.2 m/s and rises again while the goal is far | 0 per person per minute outside a queue or a door | the brief | |
| 7 | Goal reached within 2.5 times the free time | 100% of scenario people | the brief | |
| 8 | Detour ratio: path length over straight distance | median under 1.1, p95 under 1.4 in the open | assumed | |
| 9 | Flow through a door, specific (people a second for each metre of width), from a queue standing at it | 1.0 to 1.4 a second a metre; everyone through | Weidmann 1993: about 1.3 for a stream at its fullest; Seyfried 2009 measures higher still (1.5 to 2) for people pressing, which is not the aim here (from memory, not re-read) | 0.9 m: 1.31; 1.2 m: 1.12; 1.8 m: 1.32; 2.4 m: 1.35 (32 of 32 through each) |
| 10 | Flow at a crossing (90 degrees, 2 x 8) | everyone through, mean speed over 0.7 of free | Weidmann | |
| 11 | Speed distribution of free walkers | mean 1.3, sd 0.2 to 0.4, none over 2.2 or negative | Bohannon 2011 | |
| 12 | Speed in a stream against density | within 25% of Weidmann up to 1 per m2 | Weidmann | |
| 13 | Groups: members stay within 2 m of each other | 95% of the time, pairs abreast on open ground, single file in 1.2 m or less | Moussaid 2010 | |
| 14 | Variety: neighbours within 3 m with the same act at the same phase | under 15% of pairs (stage 3) | the brief | not yet |
| 15 | Cost for 32 near people full steering, and 500 far cheap | under 0.5 ms and under 1 ms a step on one core | frame budget (assumed) | |
| 16 | Determinism: two runs, same bits | identical | AGENTS.md | |

### Open point: the counterflow corridor with a goal cluster

Not understood, left open on purpose. Two streams of 15 in a corridor 3 m wide and 20 m long, where each person's goal is a spread
place 14 m past the other end (`goal z = len + 14 + 1.2 * (k / 5)`, `x = 0.9 * ((k % 5) - 2)`, each person stopping on arrival),
left one pair of the 30 not arrived after 80 s on some runs (28 or 29 of 30 arrived). With the same people walking on to a goal
25 m past the end without stopping, all 30 arrive (last at 70.8 s, detour 1.52, no overlaps). The stuck pair was not dumped far
enough to say whether those who had arrived and stood in a cluster blocked them, or whether it is a mutual wait inside the corridor.
To reproduce: put the old goals back in `corridor` (engine/steer/scenes.blood), set `arrive` true, run 100 s, and list who has no
arrival time.

Door flow, tried and left: widening the hard gap from 3 cm to 5 or 7 cm lifted the closest approach in the corridor (0.09 and
0.12 m) but made the door flow swing between 0.5 and 1.5 a second a metre from one width to the next, and the corridor lose a
person at 7 cm. A crowd pressing at a door from a block 4 m wide (`door_crowd`) is not in the test: it passes 0.8 to 1.1 a second
a metre and leaves some people pinned against the wall for over 15 s; that is open. Without it the door is measured with a queue
(`door_queue`), which is what the published specific flows are.

## Asked for next

- **Beachwear.** On the sand and the promenade adults wear what they do in Rio: bikinis, one-pieces, sungas, board shorts, a canga or an open
  shirt over them, flip-flops, hats, sunglasses, some wet hair. Ordinary coverage; never in the street far from the beach. Children wear ordinary
  full clothes. `styles.blood` describes the outfits already; `kinds.blood` leaves the bikini, the one-piece and the sundress out.
- **Drinking and more to do.** The kiosk bar on the sand stood empty at 14:00. People there order, sit, hold a glass, a can or a green coconut and
  sip from it, share a table, pay and leave; on the sand they lie, read, play football and altinha, swim, buy from a vendor, put on sun cream; in
  the street they look at a phone, wait, carry bags, lean, walk a dog, eat. What someone does follows from their needs, the hour and the place.
- **Done when**, over 20 seeds: at 14:00 on a dry day a third or more of the kiosk's seats are taken; at least 8 different doings can be seen
  within 60 m; under 15% of neighbours do the same at the same phase; a held drink stays in the hand and reaches the mouth within 2 cm.
