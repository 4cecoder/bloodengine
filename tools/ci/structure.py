#!/usr/bin/env python3
"""Checks how the code is put together: docs/project/ARCHITECTURE.md in the form of a check.

    tools/ci/structure.py [BASE]        check; BASE is the commit the list is compared with (without it, where this branch left main)
    tools/ci/structure.py --list        print what is over today, as the list writes it

It fails on a dependency against the layers, a loop between packages, a function over FUNCTION_LINES lines, a file over FILE_LINES, and
a package without a one-sentence `///` or without tests. What was over when the check came in is in structure_list.txt, which may only
get shorter.

It also fails on a function of a kind that is kept in a list (LISTED) when nothing calls or lists it: the line in the list was forgotten.

What is not counted against a limit, each recognised by the text alone so that nothing has to be marked by hand:
  tests        files named *_tests.blood, *_spec.blood or tests.blood (and `test` blocks are not functions)
  data tables  the lines of a top-level `const` whose value runs over several lines
  shader text  the lines inside a string written between three quotes, or between r#" and "#
"""
import bisect
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
LIST = "tools/ci/structure_list.txt"
FUNCTION_LINES, FILE_LINES = 100, 800
# A package in one layer may depend on packages of these layers. See "Layers" in ARCHITECTURE.md.
MAY_USE = {"core": set(), "engine": {"core", "engine"}, "game": {"core", "engine", "game"}, "apps": {"core", "engine", "game", "apps"}}

# Comments and strings, so that braces and words in them are not read as code. A `${...}` may itself hold strings, one deep.
NOT_CODE = re.compile(
    r'(?P<comment>//[^\n]*)'
    r'|(?P<long>"""[\s\S]*?"""|r#"[\s\S]*?"#)'
    r'|(?P<short>r"[^"\n]*"|"(?:\\.|\$\{(?:[^{}"\n]|"(?:\\.|[^"\\\n])*"|\{[^{}\n]*\})*\}|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])\')')
FN = re.compile(r"^[ \t]*(?:@\w+(?:\([^)\n]*\))?[ \t]+)*(?:pub[ \t]+|priv[ \t]+)?fn[ \t]+([A-Za-z_][\w.]*)", re.M)


def strip(text):
    """The text with comments and strings blanked, line for line, and the set of lines that are inside a long string."""
    long_lines = set()

    def blank(m):
        found = m.group(0)
        if m.lastgroup == "long":
            first = text.count("\n", 0, m.start()) + 1
            long_lines.update(range(first + 1, first + found.count("\n") + 1))
        return re.sub(r"[^\n]", " ", found)

    return NOT_CODE.sub(blank, text), long_lines


MARK = re.compile(r"[()\[\]{}]")


def closing(code, i):
    """Where the brace opened at `i` closes, or the end."""
    depth = 0
    for m in re.compile(r"[{}]").finditer(code, i):
        depth += 1 if m.group() == "{" else -1
        if depth == 0:
            return m.start()
    return len(code) - 1


def body_end(code, start):
    """Where the body of the function declared at `start` closes, or None for a signature with no body."""
    depth, i = 0, start
    while m := MARK.search(code, i):
        c, i = m.group(), m.start()
        if c in "([":
            depth += 1
        elif c in ")]":
            depth -= 1
        elif c == "}" and depth == 0:
            return None
        elif c == "{":
            # `needs { .. }` and `fails { .. }` are part of the signature.
            end = closing(code, i)
            if depth == 0 and not re.search(r"\b(needs|fails|requires|ensures)\s*$", code[max(start, i - 24):i]):
                return end
            i = end
        i += 1
    return None


def functions(stripped):
    """(name, first line, lines counted) of every function with a body, of what `strip` returned."""
    code, long_lines = stripped
    breaks = [m.start() for m in re.finditer("\n", code)]
    for m in FN.finditer(code):
        end = body_end(code, m.end())
        if end is None:
            continue
        first, last = bisect.bisect_left(breaks, m.start(1)) + 1, bisect.bisect_left(breaks, end) + 1
        yield m.group(1), first, sum(1 for n in range(first, last + 1) if n not in long_lines)


def file_lines(stripped):
    """The lines of a file that count: all but long strings and the values of top-level consts."""
    code, long_lines = stripped
    lines = code.split("\n")
    total = len(lines) - (1 if code.endswith("\n") else 0)
    out = set(long_lines)
    i = 0
    while i < len(lines):
        if re.match(r"(?:pub |priv )?const ", lines[i]):
            depth, j = 0, i
            while j < len(lines):
                depth += sum(lines[j].count(c) for c in "([{") - sum(lines[j].count(c) for c in ")]}")
                if depth <= 0:
                    break
                j += 1
            out.update(range(i + 2, j + 1))
            i = j
        i += 1
    return total - len([n for n in out if n <= total])


def is_test_file(path):
    return path.endswith(("_tests.blood", "_spec.blood")) or path.endswith("/tests.blood")


def manifest(text):
    """(name, names of deps, names of all deps and test deps, the `///` summary) of a package.blood."""
    code_lines = [line for line in text.split("\n") if not line.lstrip().startswith("//")]
    code = "\n".join(code_lines)
    name = re.search(r'\bname:\s*"([^"]+)"', code).group(1)

    def listed(key):
        m = re.search(r"\b%s:\s*\[" % key, code)
        if not m:
            return []
        depth = 1
        for i in range(m.end(), len(code)):
            depth += {"[": 1, "]": -1}.get(code[i], 0)
            if depth == 0:
                break
        return re.findall(r'\bDep\s*\{\s*name:\s*"([^"]+)"', code[m.end():i])

    head = re.match(r"(?:\s*///[^\n]*\n)*", text).group(0)
    paragraph = []
    for line in head.split("\n"):
        said = line.strip()[3:].strip()
        if said:
            paragraph.append(said)
        elif paragraph:
            break
    return name, listed("deps"), listed("test_deps"), " ".join(paragraph)


def sentences(said):
    return len(re.findall(r"[.!?](?=\s|$)", re.sub(r"`[^`]*`|\b(e\.g|i\.e)\.", "x", said)))


def layer(folder):
    if folder == "engine/core":
        return "core"
    return folder.split("/")[0]


def layer_faults(packages):
    """`packages` is {name: (folder, deps, test deps)}."""
    out = []
    for name, (folder, deps, test_deps) in sorted(packages.items()):
        for dep in deps + test_deps:
            if dep not in packages:
                continue
            to = packages[dep][0]
            if layer(to) not in MAY_USE.get(layer(folder), set()):
                out.append(f"{folder}/package.blood: {name} depends on {dep}, which is above it ({layer(to)} is not under {layer(folder)}). "
                           f"Move what is shared down into a package both may use, or pass it in as a value. See Layers in docs/project/ARCHITECTURE.md.")
    return out


def loop_faults(packages):
    done, out = set(), []

    def walk(name, path):
        if name in path:
            ring = path[path.index(name):] + [name]
            out.append(f"packages use each other in a loop: {' -> '.join(ring)}. Move what both need into a package under them.")
            return
        if name in done:
            return
        for dep in packages[name][1]:
            if dep in packages:
                walk(dep, path + [name])
        done.add(name)

    for name in sorted(packages):
        walk(name, [])
    return out


# Kinds of function that are of no use until a list names them: (folder, how one is declared, how it is named, where to add it).
LISTED = [
    ("apps/town/script", r"^(?:pub |priv )?fn Script\.(\w+)\(mut \w+: Script, \w+: \[str\]\) -> Result<str, str>", r"(?<!fn Script)\.{0}\b",
     "a script command that no script can give. Add its `Command {{ .. }}` line to apps/town/script/table.blood"),
    ("apps/town/script", r"^(?:pub |priv )?fn (\w+_commands)\(\)", r"(?<!fn )\b{0}\b",
     "a list of commands that is left out. Add it in `commands` in apps/town/script/table.blood"),
    ("engine/place", r"^(?:pub |priv )?fn (\w+)\(mut \w+: Vec<Block>", r"(?<!fn )\b{0}\b",
     "a thing that is never built. Add its arm to the `match` in `furniture_at` (furniture.blood) or `hotel_furniture_at` (hotel.blood)"),
]


def unlisted(files):
    out = []
    for folder, declared, named, say in LISTED:
        code = {path: strip(text)[0] for path, text in files.items() if path.startswith(folder + "/") and not is_test_file(path)}
        for path, text in sorted(code.items()):
            for name in re.findall(declared, text, re.M):
                if not any(re.search(named.format(name), other) for other in code.values()):
                    out.append(f"{path}: {name} is {say.format()}.")
    return out


def measure(files):
    """`files` is {path: text} of every .blood file. Returns ({(kind, key): size} of what is over, and the layer and loop faults)."""
    packages, folders = {}, {}
    for path, text in files.items():
        if path.endswith("/package.blood"):
            name, deps, test_deps, said = manifest(text)
            folder = path[:-len("/package.blood")]
            packages[name] = (folder, deps, test_deps)
            folders[folder] = (name, said)
    tested = set()
    over = {}
    for path, text in files.items():
        if path.endswith("package.blood") or path == "workspace.blood":
            continue
        folder = path.rsplit("/", 1)[0]
        while "/" in folder and folder not in folders:
            folder = folder.rsplit("/", 1)[0]
        if re.search(r'^[ \t]*(?:@[^\n]*[ \t\n])?test "', text, re.M):
            tested.add(folder)
        if is_test_file(path):
            continue
        stripped = strip(text)
        size = file_lines(stripped) if text.count("\n") > FILE_LINES else 0
        if size > FILE_LINES:
            over["file", path] = size
        for name, _, length in functions(stripped):
            if length > FUNCTION_LINES:
                key = ("function", f"{path} {name}")
                over[key] = max(length, over.get(key, 0))
    for folder, (name, said) in folders.items():
        if sentences(said) != 1:
            over["sentence", folder] = sentences(said)
        if folder not in tested:
            over["tests", folder] = 0
    return over, layer_faults(packages) + loop_faults(packages) + unlisted(files)


def write_list(over):
    order = {"function": 0, "file": 1, "sentence": 2, "tests": 3}
    return "".join(f"{kind} {size} {key}\n" for (kind, key), size in sorted(over.items(), key=lambda x: (order[x[0][0]], -x[1], x[0][1])))


def read_list(text):
    out = {}
    for line in text.split("\n"):
        line = line.split("#")[0].strip()
        if line:
            kind, size, key = line.split(" ", 2)
            out[kind, key] = int(size)
    return out


def what_to_do(kind, key, size):
    if kind == "function":
        path, name = key.split(" ")
        return (f"{path}: {name} is {size} lines; the limit is {FUNCTION_LINES}. Split it by what its parts do, each piece a function "
                "named for its job, with what they share passed in.")
    if kind == "file":
        return f"{key}: {size} lines; the limit is {FILE_LINES}. Move one subject of it into its own file in the same folder."
    if kind == "sentence":
        return (f"{key}/package.blood: begins with {size} sentences of `///`; it needs exactly one, saying what the package is. "
                "Anything more goes after an empty `///` line.")
    return f"{key}: has no tests. Add a *_tests.blood file beside its code, with a `test \"...\"` that runs without the rest of the game."


def judge(over, allowed):
    """What fails now, against the list."""
    out = []
    for (kind, key), size in sorted(over.items()):
        if (kind, key) not in allowed:
            out.append(what_to_do(kind, key, size))
        elif size > allowed[kind, key]:
            out.append(f"{LIST}: {key} was {allowed[kind, key]} and is now {size}. What is on the list may not grow. " + what_to_do(kind, key, size))
    for (kind, key) in sorted(set(allowed) - set(over)):
        out.append(f"{LIST}: `{kind} {allowed[kind, key]} {key}` is no longer over (or has moved or gone). Delete the line, or if it moved, change its path.")
    return out


def grown(before, now):
    """What the list has gained since `before`: a new or larger entry, unless an entry of the same size or more left under the same name."""
    def name(entry):
        last = entry[1].split(" ")[-1].rsplit("/", 1)[-1]
        # A method made a plain function is still the same one: `Town.lay` and `lay`.
        return entry[0], last.rsplit(".", 1)[-1] if entry[0] == "function" else last

    gone = {}
    for entry, size in before.items():
        if entry not in now:
            gone.setdefault(name(entry), []).append(size)
    out = []
    for entry, size in sorted(now.items()):
        if entry in before:
            if size > before[entry]:
                out.append(f"{LIST}: `{entry[1]}` was raised from {before[entry]} to {size}. The list may only shrink.")
        elif any(old >= size for old in gone.get(name(entry), [])):
            gone[name(entry)].remove(next(old for old in gone[name(entry)] if old >= size))
        else:
            out.append(f"{LIST}: `{entry[0]} {size} {entry[1]}` is new. The list may only shrink: mend it instead of listing it.")
    return out


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def tree():
    paths = git("ls-files", "--cached", "--others", "--exclude-standard", "*.blood").stdout.split("\n")
    return {p: (ROOT / p).read_text(encoding="utf-8") for p in paths if p and (ROOT / p).is_file()}


def main(argv):
    over, faults = measure(tree())
    if argv == ["--list"]:
        print(write_list(over), end="")
        return 0
    allowed = read_list((ROOT / LIST).read_text(encoding="utf-8"))
    faults += judge(over, allowed)
    base = argv[0] if argv and argv[0].strip("0") else None
    for ref in [] if base else ["origin/main", "main"]:
        found = git("merge-base", "HEAD", ref)
        if found.returncode == 0:
            base = found.stdout.strip()
            break
    before = git("show", f"{base}:{LIST}") if base else None
    # A base from before the check has no list: there is nothing to have grown from.
    if before is not None and before.returncode == 0:
        faults += grown(read_list(before.stdout), allowed)
    for fault in faults:
        print(fault)
    kinds = [kind for kind, _ in allowed]
    print(f"structure: {len(faults)} faults; on the list: {kinds.count('function')} long functions, {kinds.count('file')} long files, "
          f"{kinds.count('sentence')} sentences, {kinds.count('tests')} packages without tests")
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
