#!/usr/bin/env python3
"""A test that opens the human models must first pass over where they aren't: they are not in git, so a fresh clone has none.

A test is taken to open them when it, or a function of the same package's tests that it calls, reads a file under assets/human before
anything that looks whether it is there (`exists`) or passes the test over (`std.test.skip`).
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
MODEL = r'"assets/human/[A-Za-z0-9_.]+"'
# The start of a top-level test or function; it ends at its first `}` in the first column, or on its own line.
HEAD = re.compile(r'^(?:@\S.*\n)*(?:pub |priv )?(?:test "((?:[^"\\]|\\.)*)"|fn ([A-Za-z_][A-Za-z0-9_.]*))', re.M)


def blocks(text):
    """(is_test, name, line, body) for each."""
    for m in HEAD.finditer(text):
        first = text[m.start():text.find("\n", m.end())]
        if first.rstrip().endswith("}"):
            end = m.start() + len(first)
        else:
            close = re.compile(r"^\}", re.M).search(text, m.end())
            end = close.end() if close else len(text)
        yield m.group(1) is not None, m.group(1) or m.group(2), text.count("\n", 0, m.start()) + 1, text[m.end():end]


def first_move(body, paths, functions):
    """What the body does first about the models: "opens", "guards" or None."""
    names = set(paths)
    names.update(re.findall(r"\blet (\w+)(?::[^=\n]*)? = %s" % MODEL, body))
    path = "(?:%s%s)" % (MODEL, "".join(r"|\b%s\b" % n for n in names))
    moves = [(m.start(), "opens") for m in re.finditer(r"\bread(?:_text)?\(\s*%s" % path, body)]
    moves += [(m.start(), "guards") for m in re.finditer(r"std\.test\.skip\(|\bexists\(\s*(?:%s|\w+\))" % path, body)]
    for name, move in functions.items():
        moves += [(m.start(), move) for m in re.finditer(r"(?<![\w.])%s\(" % re.escape(name), body)]
    return min(moves)[1] if moves else None


def faults(files):
    """`files` is {path: text} of one package's test files. The tests that open the models unguarded."""
    paths = [n for text in files.values() for n in re.findall(r"\bconst (\w+): str = %s" % MODEL, text)]
    found = [(path, *block) for path, text in files.items() for block in blocks(text)]
    functions = {}
    while True:
        now = {}
        for _, is_test, name, _, body in found:
            move = None if is_test else first_move(body, paths, {k: v for k, v in functions.items() if k != name})
            if move:
                now[name] = move
        if now == functions:
            break
        functions = now
    return [f'{path}:{line}: test "{name}" opens assets/human without first passing over where it is missing'
            for path, is_test, name, line, body in found if is_test and first_move(body, paths, functions) == "opens"]


def main():
    packages = {}
    for top in ("engine", "game", "apps"):
        for path in sorted((ROOT / top).rglob("*_tests.blood")):
            packages.setdefault(path.parent, {})[str(path.relative_to(ROOT))] = path.read_text()
    found = [line for files in packages.values() for line in faults(files)]
    for line in found:
        print(line)
    print(f"models: {len(found)} tests open the human models unguarded")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
