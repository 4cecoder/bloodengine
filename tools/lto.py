"""Link-time optimisation of the game as players get it: which compiler and linker can do it, and whether they did.

The game is compiled in well over a hundred units, and only at link time can a call from one into another be inlined: without it the same
code takes a few per cent more work, and how much moves whenever any function does. Blood's `--lto` is silently ignored when the linker
doesn't match the compiler, so nothing is taken on trust: `tools/build` asks the linker to keep the code it generates at link time
(its cache), which it only has when it optimised across units, and writes what it found beside the game, tied to its bytes.
Where its limits were taken from such builds (`"built": "lto"`), `tools/perf/gate.py`
judges no build without that note.
"""
import glob
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

MAC = sys.platform == "darwin"
NOTE = ".lto"


def major(command):
    """The major version a compiler or linker says it is, or None if it can't be run or doesn't say."""
    try:
        said = subprocess.run([str(command), "--version"], capture_output=True, text=True, timeout=30).stdout
    except OSError:
        return None
    found = re.search(r"(?:version|LLD) (\d+)\.", said)
    return int(found.group(1)) if found else None


def lld_for(clang):
    """The ld.lld of the same major version as this clang, or None: beside it first, then on the PATH."""
    wanted = major(clang)
    if wanted is None:
        return None
    beside = pathlib.Path(os.path.realpath(clang)).parent / "ld.lld"
    for lld in [beside, shutil.which(f"ld.lld-{wanted}"), shutil.which("ld.lld")]:
        if lld and pathlib.Path(lld).exists() and major(lld) == wanted:
            return pathlib.Path(lld)
    return None


def installed():
    """Every clang this machine seems to have."""
    found = [p for pattern in ["/usr/lib/llvm/*/bin/clang", "/usr/lib/llvm-*/bin/clang"] for p in glob.glob(pattern)]
    found += [shutil.which(name) for name in ["clang", *(f"clang-{v}" for v in range(15, 31))]]
    return [p for p in dict.fromkeys(found) if p]


def pair(preferred, others):
    """(clang, ld.lld, major) for `preferred` if a linker matches it, else for the newest of `others` that has one; None if none has."""
    if preferred and (lld := lld_for(preferred)):
        return preferred, lld, major(preferred)
    pairs = [(major(clang), clang, lld_for(clang)) for clang in others]
    pairs = [(version, clang, lld) for version, clang, lld in pairs if lld]
    if not pairs:
        return None
    version, clang, lld = max(pairs, key=lambda p: p[0])
    return clang, lld, version


def digest(binary):
    return hashlib.sha256(pathlib.Path(binary).read_bytes()).hexdigest()


def note_path(binary):
    return pathlib.Path(str(binary) + NOTE)


def note(binary, compiler, units, ignored=""):
    """Writes what was found beside the game. `ignored` says why a Mac's build has none, which is allowed there only."""
    found = {"sha256": digest(binary), "compiler": compiler, "units": units, "ignored": ignored}
    note_path(binary).write_text(json.dumps(found) + "\n", encoding="utf-8")


def why_not(binary, mac=MAC):
    """Why this build is not the game as players get it, in a sentence; None if it is."""
    again = "Make it with `tools/build OUT`."
    try:
        found = json.loads(note_path(binary).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return f"{binary} has no note of link-time optimisation. {again}"
    if found.get("sha256") != digest(binary):
        return f"{binary} is not the file its note of link-time optimisation was written for. {again}"
    if found.get("units", 0) > 0 or (mac and found.get("ignored")):
        return None
    return f"{binary} was linked without link-time optimisation. {again}"


if __name__ == "__main__":
    # tools/lto.py BINARY: exits 1, saying why, unless it is the game as players get it.
    sys.exit(why_not(sys.argv[1]))
