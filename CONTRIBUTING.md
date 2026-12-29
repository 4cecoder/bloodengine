# Contributing

Thanks for looking. Blood Engine is early, and small, careful help is welcome.

## Ways to help

- Say what confused you. Docs that lose a beginner are bugs: open an issue or send a fix.
- Run [Your first 10 minutes](docs/GETTING_STARTED.md) and tell us where it failed, with your Mac model.
- Take a step from the table in [docs/PORTING.md](docs/PORTING.md), or something from [docs/ROADMAP.md](docs/ROADMAP.md). Say in an issue first
  so two people do not build the same thing.

## Rules in short

The full list is in [AGENTS.md](AGENTS.md). The ones you will meet first:

- Put `~/.blood/bin` on your PATH. Before a commit: `blood check`, `blood lint` on the packages you changed with no findings, and
  `blood test --release` in full. A second `blood test` in the same folder cancels the first.
- Tests come with the code.
- Anything that players share must give the same bits on every machine: use `be.core` for maths, hashes and random numbers, and no clocks.
- Port only from code under MIT, Apache 2.0, BSD, CC0 or CC BY. Put the licence in `licenses/` and a row in the README table.
- Never open a game window to test: see [docs/HARNESS.md](docs/HARNESS.md).
- No names, emails, home folders or keys in anything committed.
- One package per commit where possible; stage files by name.

By contributing you agree your work is under the [MIT licence](LICENSE).
