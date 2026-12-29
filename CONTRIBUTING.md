# Contributing

Thanks for looking. Blood Engine is early, and small, careful help is welcome.

## Ways to help

- Say what confused you. Docs that lose a beginner are bugs: open an issue or send a fix.
- Run [Your first 10 minutes](docs/start/GETTING_STARTED.md) and tell us where it failed, with your Mac model.
- Take a step from the table in [docs/project/PORTING.md](docs/project/PORTING.md), or something from [docs/project/ROADMAP.md](docs/project/ROADMAP.md). Say in an issue first
  so two people do not build the same thing.

## Rules in short

The full list is in [AGENTS.md](AGENTS.md). The ones you will meet first:

- Put `~/.blood/bin` on your PATH. Before a commit: `blood check`, `blood lint` on the packages you changed with no findings, and
  `blood test --release` in full. A second `blood test` in the same folder cancels the first.
- Tests come with the code.
- Anything that players share must give the same bits on every machine: use `be.core` for maths, hashes and random numbers, and no clocks.
- Port only from code under MIT, Apache 2.0, BSD, CC0 or CC BY. Put the licence in `licenses/` and a row in the README table.
- Never open a game window to test: see [docs/start/HARNESS.md](docs/start/HARNESS.md).
- No names, emails, home folders or keys in anything committed.
- One package per commit where possible; stage files by name.

## Where things are

The one map of the repository. Inside `engine/`, the folder table in the [README](README.md#what-is-in-the-folders) says what each package is.

| Folder | What it holds |
|---|---|
| `engine/` | The engine, one package per part (`be.core`, `be.physics`, ...). No game rules |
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

## Checking the docs

`python3 tools/docs/check.py` runs in a few seconds and needs only Python. It fails on a broken link or missing picture in any `.md` page,
on a `docs/...` path in code or comments that does not exist, and on a page that `docs/README.md` does not reach. Run it before a commit
that moves or adds a page. A new page goes in a folder under `docs/` and gets one line in `docs/README.md`.

By contributing you agree your work is under the [MIT licence](LICENSE).
