#!/usr/bin/env python3
"""The table of commands in docs/start/HARNESS.md is the list in apps/town/script/table.blood.

    tools/ci/commands.py          fails when they differ
    tools/ci/commands.py --write  writes the page's table anew from the list
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
LIST, PAGE = "apps/town/script/table.blood", "docs/start/HARNESS.md"
HEADING = "| Command | What it does |\n|---|---|\n"
TEXT = r'"((?:\\.|[^"\\])*)"'
ROW = re.compile(r"Command \{ name: %s, args: %s, does: [^\n]*, help: %s \}" % (TEXT, TEXT, TEXT))


def table(source):
    """The page's table, made from the list's source."""
    rows = []
    for found in ROW.finditer(source):
        name, args, said = (re.sub(r"\\(.)", r"\1", part) for part in found.groups())
        ways = [f"{name} {way}" for way in args.split(" | ")] if args else [name]
        rows.append("| %s | %s |\n" % (", ".join(f"`{way}`" for way in ways), said))
    listed = len(re.findall(r"^\s*Command \{ name:", source, re.M))
    if len(rows) != listed or not rows:
        raise ValueError(f"{LIST}: {listed} commands and {len(rows)} that can be read: keep each on one line, `name`, `args`, `does`, `help`")
    return HEADING + "".join(rows)


def with_table(page, new):
    start = page.index(HEADING)
    end = start + len(HEADING)
    while page.startswith("|", end):
        end = page.index("\n", end) + 1
    return page[:start] + new + page[end:]


def main(argv):
    page = (ROOT / PAGE).read_text(encoding="utf-8")
    want = with_table(page, table((ROOT / LIST).read_text(encoding="utf-8")))
    if argv == ["--write"]:
        (ROOT / PAGE).write_text(want, encoding="utf-8")
        return 0
    if page != want:
        print(f"{PAGE}: its table of commands is not the list in {LIST}. Run tools/ci/commands.py --write.")
        return 1
    print("commands: the page lists what the game takes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
