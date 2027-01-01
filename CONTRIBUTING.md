# Contributing

Thanks for looking. Blood Engine is early, and small, careful help is welcome.

**You don't need a Mac.** On Linux you can work on people's minds, physics, netcode, the world and the tests; only pictures need one. Open a
pull request and GitHub checks, builds and tests it on Linux in a few minutes. A maintainer runs every test on both
systems, and takes the pictures for a change that can be seen.

## Ways to help

- Say what confused you. Docs that lose a beginner are bugs: open an issue or send a fix.
- Run [Your first 10 minutes](docs/start/GETTING_STARTED.md) and tell us where it failed, with your machine and system.
- Pick an issue marked [good first issue](https://github.com/4cecoder/bloodengine/issues?q=is%3Aopen+label%3A%22good+first+issue%22), a step from the table in [docs/project/PORTING.md](docs/project/PORTING.md), or something from [docs/project/ROADMAP.md](docs/project/ROADMAP.md). Say so in an issue first,
  so two people do not build the same thing.

## Rules in short

The full list is in [AGENTS.md](AGENTS.md). The ones you will meet first:

- Put `~/.blood/bin` on your PATH. Before a commit: `tools/ci/static.sh` and `blood test --release` in full. A second
  `blood test` in the same folder cancels the first. What the first of those looks at is under [Checks](#checks).
- Tests come with the code.
- A new package starts with `tools/new package NAME "One sentence."` (the engine) or `tools/new package rio.NAME "One sentence."` (the game), which passes every check as it stands.
- Anything that players share must give the same bits on every machine: use `be.core` for maths, hashes and random numbers, and no clocks.
- Port only from code under MIT, Apache 2.0, BSD, CC0 or CC BY. Put the licence in `licenses/` and a row in the README table.
- Never open a game window to test: see [docs/start/HARNESS.md](docs/start/HARNESS.md).
- No names, emails, home folders or keys in anything committed.
- Found a security fault? Don't open an issue: see [SECURITY.md](SECURITY.md).
- One package per commit where possible; stage files by name.

## Where things are

The one map of the repository. Inside `engine/`, the folder table in the [README](README.md#what-is-in-the-folders) says what each package is.

| Folder | What it holds |
|---|---|
| `engine/` | The engine, one package per part (`be.core`, `be.physics`, ...). No game rules |
| `game/` | Rio's own parts of the game, one package per subject (`rio.streets`, ...) |
| `apps/` | Programs you can run: `apps/town` is the game, the rest are demos of one part each |
| `assets/` | Data the game reads: the world, scripts, scans, sounds, clips, materials |
| `docs/` | These pages. Start at [docs/README.md](docs/README.md) |
| `licenses/` | Licence texts of everything we ported or copied |
| `reference/` | Other projects we port from, fetched by `reference/fetch.sh` (not committed) |
| `site/` | The website, built from `docs/`. `site/deploy.sh` publishes it, by hand only |
| `tools/` | Offline scripts, below |
| `workspace.blood` | The Blood workspace: lists the packages |

| In `tools/` | What it does |
|---|---|
| `alleys` | Bakes and checks alleys, pavements and street furniture |
| `anim` | Fits recorded clips to the body |
| `art` | Draws the fixed views the look is judged by |
| `car` | Zebra-stripe check of a car body's surface |
| `ci` | What GitHub runs on a pull request and weekly, each also run by hand |
| `check_ffi.py` | Every `extern service` declaration against its C |
| `cloth` | Reference and export code for the cloth solver |
| `docs` | `check.py`: checks the docs |
| `golden` | Runs the original C and C++ code to make the tests the ports must pass |
| `human` | Builds the human models from Google's weights |
| `life` | Test data and pictures for `engine/life` |
| `live` | Plays the game and puts each saved change in while it runs |
| `material` | Bakes materials offline |
| `perf` | The speed gate: budgets and the scenes they are measured on |
| `release` | Makes the macOS release |
| `scan` | Turns scanned models and photographs into game assets |
| `sound` | Makes the footstep sounds |
| `trees` | Makes the tree species data from the C++ TreeGen |
| `world` | Makes the hospital, Windsor Tower, the mall, land, streets and roads |

## Checks

`tools/ci/static.sh` is what GitHub runs on a pull request besides the tests. It needs `blood`, Python and clang.

- **Lint.** Any warning fails. Advice is counted and printed. A definition nothing calls fails in `apps/`, or when it is `priv`;
  a public one in the engine is only counted. There is no `blood-lint.json`: nothing is switched off. `tools/ci/lint_pending.txt`
  holds the few warnings in files another branch is changing, and goes empty when it lands.
- **C.** `check_ffi.py` holds each `extern service` declaration to every backend's C. A slice passed as `@ptr` goes with its length
  next, or a comment over it says why not: `// @ptr name: why`. `native.sh` compiles the C that isn't Objective-C with warnings as
  errors and runs clang's analyzer. Without the Vulkan, shaderc and SDL3 headers it says so and reads less; GitHub fetches them.
- **Leaks.** Home folders, keys, tokens and private e-mail addresses in the lines a change adds.
- **Models.** A test that reads `assets/human` must first pass over where it is missing, as it is in a fresh clone.
- **How it's put together** ([ARCHITECTURE](docs/project/ARCHITECTURE.md)): layers, no loops, functions to 100 lines, files to 800, and
  a sentence and tests for every package. `tools/ci/structure_list.txt` holds what was already over, and only gets shorter.
- **Docs**, below.

A pull request also runs `tools/ci/tests.sh quick`: every test but those marked `@tag("slow")`. A test that takes over 5 seconds gets
that mark. `tools/ci/tests.sh all` runs every one, on the maintainers' machines before a change is published and on a Mac after it
(`mac.yml`). A change to documents alone builds nothing.

Weekly, not on each change: the tests of the graphics and file readers under AddressSanitizer and UBSan (memory leaks are off: the
system's own libraries leak), the `fuzz:` tests for ten seconds each, and `tools/ci/opinions.sh scanner` and `bindgen`, other people's tools pinned by
commit, which never fail anything. `tools/ci/deep.sh` fuzzes for longer and measures which lines the tests reach.

## Checking the docs

`python3 tools/docs/check.py` runs in a few seconds and needs only Python. It fails on a broken link or missing picture in any `.md` page,
on a `docs/...` path in code or comments that does not exist, and on a page that `docs/README.md` does not reach. Run it before a commit
that moves or adds a page. A new page goes in a folder under `docs/` and gets one line in `docs/README.md`.

By contributing you agree your work is under the [MIT licence](LICENSE).
