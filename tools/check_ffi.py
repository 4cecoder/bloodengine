#!/usr/bin/env python3
"""Checks every `extern service` declaration against its C definitions: the same symbol on every backend, the same number of
arguments, types that agree, and no slice handed over without its length unless the declaration says why.

The C compiler never sees the Blood side and Blood never sees the C side, so nothing else would notice. A slice is `(pointer,
length)` in C; with `@ptr` it is the pointer alone, and then either the next parameter is its length (`n`, `m`, `len`, `count`, or a
name ending so) or a comment over the declaration says why none is needed:

    // @ptr title: NUL-ended.

Usage: python3 tools/check_ffi.py [ROOT]
"""
import pathlib
import re
import sys

SCALARS = {"i32": "i32", "u32": "u32", "i64": "i64", "u64": "u64", "f32": "f32", "f64": "f64", "bool": "bool", "std.ffi.CSize": "u64"}
C_TYPES = {
    "int": "i32", "int32_t": "i32", "unsigned": "u32", "unsigned int": "u32", "uint32_t": "u32", "long long": "i64", "int64_t": "i64",
    "uint64_t": "u64", "unsigned long long": "u64", "size_t": "u64", "float": "f32", "double": "f64", "bool": "bool", "_Bool": "bool",
    "void": "void", "char": "char", "unsigned char": "u8", "uint8_t": "u8",
}
# What a slice's elements may be on the C side.
ELEMENTS = {
    "u8": {"u8", "char", "void"}, "i32": {"i32", "void"}, "u32": {"u32", "void"}, "f32": {"f32", "void"}, "f64": {"f64", "void"},
    "be.core.Vec3": {"f32", "void"},
}
PLATFORMS = ("macos", "linux", "windows")


def blank_comments(text):
    """C with comments and the insides of strings blanked, every newline kept."""
    def blank(m):
        s = m.group(0)
        if s[0] in "\"'":
            return s[0] + " " * (len(s) - 2) + s[0]
        return re.sub(r"[^\n]", " ", s)
    return re.sub(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', blank, text, flags=re.S)


def split_top(text):
    """Splits at the commas that are inside no brackets."""
    parts, depth, last = [], 0, 0
    for i, c in enumerate(text):
        if c in "([<{":
            depth += 1
        elif c in ")]>}" and not (c == ">" and text[i - 1] == "-"):
            depth -= 1
        elif c == "," and depth == 0:
            parts.append(text[last:i])
            last = i + 1
    parts.append(text[last:])
    return [p.strip() for p in parts if p.strip()]


def declarations(path):
    """Every function of every `extern service` in a Blood file."""
    text = path.read_text(encoding="utf-8")
    code = re.sub(r"//[^\n]*", lambda m: " " * len(m.group(0)), text)
    lines = text.split("\n")
    for service in re.finditer(r"\bextern\s+service\s+([\w.]+)\s*\{", code):
        depth, end = 1, service.end()
        while end < len(code) and depth:
            depth += {"{": 1, "}": -1}.get(code[end], 0)
            end += 1
        body = code[service.end():end - 1]
        for fn in re.finditer(r'\bfn\s+(\w+)\s*\(', body):
            depth, i = 1, fn.end()
            while i < len(body) and depth:
                depth += {"(": 1, ")": -1}.get(body[i], 0)
                i += 1
            tail = re.match(r'\s*(?:->\s*([^=\n]+?))?\s*=\s*"', body[i:])
            at = service.end() + fn.start()
            line = code.count("\n", 0, at)
            if not tail:
                yield {"file": path, "line": line + 1, "name": fn.group(1), "symbol": None}
                continue
            # The symbol is inside a string, which only the unblanked text is sure to hold.
            start = service.end() + i + tail.end()
            symbol = text[start:text.index('"', start)]
            params = []
            for p in split_top(body[fn.end():i - 1]):
                ptr = p.startswith("@ptr")
                p = p[4:].strip() if ptr else p
                mut = p.startswith("mut ")
                p = re.sub(r"^(mut|move)\s+", "", p)
                name, _, kind = p.partition(":")
                params.append({"name": name.strip(), "type": kind.strip(), "ptr": ptr, "mut": mut})
            comments = [lines[line]]
            above = line - 1
            while above >= 0 and lines[above].strip().startswith("//"):
                comments.append(lines[above])
                above -= 1
            reasons = {m.group(1) for c in comments for m in re.finditer(r"//.*?@ptr\s+(\w+)\s*:\s*\S", c)}
            yield {"file": path, "line": line + 1, "name": fn.group(1), "symbol": symbol, "params": params,
                   "ret": (tail.group(1) or "").strip(), "reasons": reasons}


def c_type(text, named=True):
    """(base, pointer depth, const) of a parameter or a return type."""
    text = text.strip()
    stars = text.count("*") + text.count("[")
    text = re.sub(r"\[[^\]]*\]", " ", text).replace("*", " ")
    words = text.split()
    const = "const" in words
    words = [w for w in words if w not in ("const", "static", "inline", "extern", "volatile", "restrict")]
    if named and len(words) > 1 and " ".join(words) not in C_TYPES:
        words = words[:-1]
    base = " ".join(words)
    return C_TYPES.get(base, base), stars, const


def definitions(sources, symbol):
    """(file, return, parameters, is static) of each definition of `symbol` among {path: blanked text}."""
    pattern = re.compile(r"^((?:[A-Za-z_]\w*[ \t\*]+)+)" + re.escape(symbol) + r"[ \t]*\(([^()]*)\)\s*\{", re.M)
    for path, text in sources.items():
        for m in pattern.finditer(text):
            params = [p.strip() for p in m.group(2).split(",")]
            if params in (["void"], [""]):
                params = []
            yield path, c_type(m.group(1), named=False), [c_type(p) for p in params], "static" in m.group(1).split()


def variants(package, ffi):
    """{backend name: {path: blanked text}}: each platform's sources with what they include, and apart from those each `.c` that
    one of them includes to stand in for itself (none.c, where a header is missing)."""
    def links(name):
        m = re.search(r"\b" + name + r"\s*:\s*Link\s*\{([^{}]*)\}", ffi)
        files = re.search(r"c_sources\s*:\s*\[([^\]]*)\]", m.group(1)) if m else None
        return re.findall(r'"([^"]+)"', files.group(1)) if files else []

    def gather(path, into, fallbacks):
        if path in into or not path.is_file():
            return
        text = path.read_text(encoding="utf-8")
        into[path] = blank_comments(text)
        for name in re.findall(r'^\s*#\s*include\s+"([^"]+)"', text, re.M):
            inner = path.parent / name
            if name.endswith(".c"):
                fallbacks.append((path, inner))
            else:
                gather(inner, into, fallbacks)

    out, missing = {}, []
    for platform in PLATFORMS:
        names = links("common") + links(platform)
        if not names:
            continue
        real, fallbacks = {}, []
        for name in names:
            path = package / name
            if not path.is_file():
                missing.append(f"{package / 'package.blood'}: {platform} source {name} is not there")
            gather(path, real, fallbacks)
        out[platform] = real
        for whole, stand_in in fallbacks:
            other = {p: t for p, t in real.items() if p != whole}
            gather(stand_in, other, [])
            out[f"{platform} with {stand_in.name}"] = other
    return out, missing


def check_one(d, backend, sources):
    where = f"{d['file']}:{d['line']}: {d['name']} = \"{d['symbol']}\""
    want = []  # (bases allowed, pointer depth, const or None, what it is)
    for p in d["params"]:
        kind = p["type"]
        slice_of = re.fullmatch(r"(?:Option<)?\[([\w.]+)\]>?", kind)
        if slice_of:
            element = slice_of.group(1)
            if element not in ELEMENTS:
                return [f"{where}: {p['name']}: {kind} is a type this check doesn't know"]
            want.append((ELEMENTS[element], 1, not p["mut"], p["name"]))
            if not p["ptr"]:
                want.append(({"u64"}, 0, None, f"the length of {p['name']}"))
        elif kind == "std.ffi.CStr":
            want.append(({"char", "u8"}, 1, True, p["name"]))
        elif kind in SCALARS:
            want.append(({SCALARS[kind]}, 1 if p["mut"] else 0, False if p["mut"] else None, p["name"]))
        else:
            return [f"{where}: {p['name']}: {kind} is a type this check doesn't know"]
    ret = d["ret"].split(" fails")[0].strip()
    if ret and ret not in SCALARS:
        return [f"{where}: returns {ret}, a type this check doesn't know"]
    found = list(definitions(sources, d["symbol"]))
    if not found:
        return [f"{where}: {backend} has no definition of it"]
    out = []
    for path, c_ret, c_params, static in found:
        at = f"{where}: {backend} ({path.name})"
        if static:
            out.append(f"{at}: is static, so nothing can link to it")
        if c_ret[:2] != ((SCALARS[ret] if ret else "void"), 0):
            out.append(f"{at}: returns {c_ret[0]}{'*' * c_ret[1]} where Blood expects {ret or 'nothing'}")
        if len(c_params) != len(want):
            out.append(f"{at}: takes {len(c_params)} arguments where Blood passes {len(want)}")
            continue
        for i, ((bases, depth, const, name), (base, c_depth, c_const)) in enumerate(zip(want, c_params)):
            if base not in bases or c_depth != depth:
                out.append(f"{at}: argument {i + 1} is {base}{'*' * c_depth} where {name} needs {'/'.join(sorted(bases))}{'*' * depth}")
            elif const is True and not c_const:
                out.append(f"{at}: argument {i + 1} ({name}) is read only in Blood but not const in C")
            elif const is False and c_const:
                out.append(f"{at}: argument {i + 1} ({name}) is written through in Blood but const in C")
    return out


def lengths(d):
    """A slice handed over as a bare pointer has its length next, or a reason."""
    out, params, bare = [], d["params"], set()
    for i, p in enumerate(params):
        if not (p["ptr"] and "[" in p["type"]):
            continue
        bare.add(p["name"])
        after = params[i + 1] if i + 1 < len(params) else None
        counted = after and after["type"] in ("i32", "u32", "u64", "std.ffi.CSize") and re.fullmatch(r"(\w+_)?(n|m|len|count)|n[a-z]", after["name"])
        if not counted and p["name"] not in d["reasons"]:
            out.append(f"{d['file']}:{d['line']}: {d['name']}: @ptr {p['name']} goes without its length; pass it next, or say why not in a "
                       f"comment over it: // @ptr {p['name']}: why")
        if counted and p["name"] in d["reasons"]:
            out.append(f"{d['file']}:{d['line']}: {d['name']}: @ptr {p['name']} has its length next, so the reason given for none is stale")
    for name in sorted(d["reasons"] - bare):
        out.append(f"{d['file']}:{d['line']}: {d['name']}: a reason is given for @ptr {name}, which is no bare slice here")
    return out


def check(root):
    """(problems, number of declarations looked at)."""
    problems, count, seen = [], 0, {}
    for path in sorted(root.rglob("*.blood")):
        rel = path.relative_to(root)
        if path.name == "package.blood" or any(part == "out" or part == "reference" or part.startswith(".") for part in rel.parts):
            continue
        found = list(declarations(path))
        if not found:
            continue
        package = next((p for p in [path.parent, *path.parents] if (p / "package.blood").is_file()), None)
        if package is None:
            problems.append(f"{rel}: declares an extern service outside any package")
            continue
        if package not in seen:
            manifest = re.sub(r"//[^\n]*", "", (package / "package.blood").read_text(encoding="utf-8"))
            seen[package], missing = variants(package, manifest)
            problems.extend(missing)
        backends = seen[package]
        for d in found:
            d["file"] = rel
            count += 1
            if d["symbol"] is None:
                problems.append(f"{rel}:{d['line']}: {d['name']}: no `= \"symbol\"`, which this check needs")
                continue
            problems.extend(lengths(d))
            # A package with no C of its own speaks to the system's libraries, which aren't ours to read.
            for backend, sources in backends.items():
                problems.extend(check_one(d, backend, sources))
    return problems, count


def main():
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    problems, count = check(root)
    for p in problems:
        print(p)
    if count == 0:
        print("check_ffi: found no declarations at all, so nothing was checked")
        return 1
    print(f"check_ffi: {count} declarations, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
