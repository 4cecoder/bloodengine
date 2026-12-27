# Porting Cheetah's netcode

Source: https://github.com/PurrNet/Cheetah at `aeacde23a3949ccbce95eab1a0c21ed18b20fbee`.

All of the netcode is in scope. Physics is a separate port, of Box3D and Jolt.

## Rules

- **Bit for bit.** Extend `tools/golden/golden.c` for each piece, so Cheetah's C code says what is right.
  `tools/golden/run.sh reference/cheetah` regenerates the `golden_tests.blood` files. Never edit those by hand.
- **Name the source.** Each ported file says which Cheetah file it came from.
- **Deterministic code uses `be.core`**, never the platform's sin, cos, clock or random numbers.
- **Input from the network is hostile.** Reading must set `failed` or `overflow`, never trap.

## Order

Lines are Cheetah's, source and header together. Each step needs the ones above it.

| # | Piece | Cheetah files | Lines | State |
|---|---|---|---|---|
| 1 | Hashes, random, entity keys | `net`, `nan`, `random` | part of 2 | Done |
| 2 | Addresses, bytes, bits, loopback | `net` | 1,928 | Done, but for the conditioned transport |
| 3 | Deterministic math | `math`, `math64/` | 2,164 + `math64/` | Done, but for `noise` |
| 4 | SHA-256, pages and deltas | `sha256`, `page`, `delta` | 1,921 | Done in `engine/state`, but for asset regions |
| 5 | World storage and events | `entity`, `table`, `events`, `event_pack` | 4,724 | |
| 6 | Jobs and workers | `jobs`, `worker` | 4,068 | |
| 7 | Session: server, client, prediction, rollback, consensus | `session`, `session_consensus`, `consensus_hand`, `recipient_*` | 18,467 | |
| 8 | Hosting and custom networks | `hosting`, `network`, `intake` | 1,728 | |
| 9 | Real sockets, rooms, relay client | platform `udp`, `relay_udp`, `purrlay`, `rooms`, `consensus` | 4,178 | |
| 10 | WebRTC, TLS | platform `rtc/` | 7,978 | |
| 11 | Replays, checkpoints, host migration | `replay_play`, platform `recording`, `timeline`, `checkpoint`, `migrate` | 4,025 | |
| 12 | Shards | `shard*` | 4,546 | |
| 13 | Dedicated servers, sign-in | platform `serve`, `gate`, `authenticator`, `http`, `fetch` | 3,209 | |

Before reading a page that came from the network, call `Pages.budget_begin`: without it, as in Cheetah, a few bytes
can ask for up to 4 GiB.

Step 7 is where two players first share a match. `purrc`, Cheetah's compiler, is left out: it turns C# and
GDScript into simulation code, and ours is written in Blood.
