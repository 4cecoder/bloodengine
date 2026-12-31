#!/usr/bin/env python3
"""`blood lint` as a gate: any warning fails, and so does a definition nothing calls, where nothing outside could be meant to.

Advice is counted and printed. A dead definition fails when it is in a program (apps/) or is `priv`; a public one in the engine that
nothing calls yet is the engine's offer to games, and is only counted. tools/ci/lint_pending.txt lists warnings let by while the
branch that holds their files is open.
"""
import collections
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
PENDING = pathlib.Path(__file__).with_name("lint_pending.txt")


def allowed(text):
    """Lines of `count rule path`; `#` starts a comment."""
    out = collections.Counter()
    for line in text.splitlines():
        words = line.split("#")[0].split()
        if words:
            count, rule, path = words
            out[rule, path] += int(count)
    return out


def warnings(report, pending):
    """The findings that fail, and the advice by rule."""
    left = collections.Counter(pending)
    failing, advice = [], collections.Counter()
    for f in report["findings"]:
        if f["severity"] == "advice":
            advice[f["rule"]] += 1
            continue
        key = (f["rule"], f["span"]["file"])
        if f["severity"] == "warning" and left[key] > 0:
            left[key] -= 1
            continue
        failing.append(f"{f['span']['file']}:{f['span']['line']}: {f['severity']} {f['rule']}: {f['message']}")
    return failing, advice, +left


def dead(text, line_of):
    """The dead definitions that fail, and how many there are in all. `line_of(path, n)` gives a line of a source file."""
    head = re.search(r"^dead \((\d+) definitions", text, re.M)
    if not head:
        if re.search(r"^total: 0 dead|^dead: 0 ", text, re.M):
            return [], 0
        raise ValueError("no list of dead definitions in what `blood lint --dead` said")
    failing = []
    for line in text[head.end():].splitlines()[1:]:
        if not line.startswith("  "):
            break
        item = re.match(r"  (\S+) +([^:]+):(\d+) \(\d+ lines\)(.*)", line)
        if not item:
            continue
        name, path, number, rest = item.groups()
        # One that other dead definitions still name goes with them.
        if "dead use it" in rest:
            continue
        if path.startswith("apps/") or re.match(r"\s*(@\S+\s+)*priv ", line_of(path, int(number))):
            failing.append(f"{path}:{number}: nothing calls {name}: remove it")
    return failing, int(head.group(1))


def main():
    def blood(*args):
        return subprocess.run(["blood", "lint", *args], cwd=ROOT, capture_output=True, text=True)

    said = blood("--format", "json")
    try:
        report = json.loads(said.stdout)
        report["findings"]
    except (json.JSONDecodeError, KeyError):
        sys.exit(f"lint: `blood lint` did not report (exit {said.returncode}):\n{said.stdout[-2000:]}{said.stderr[-2000:]}")
    failing, advice, unused = warnings(report, allowed(PENDING.read_text() if PENDING.exists() else ""))
    said = blood("--dead")
    lines = {}

    def line_of(path, number):
        if path not in lines:
            lines[path] = (ROOT / path).read_text().splitlines()
        return lines[path][number - 1]

    try:
        unused_code, total = dead(said.stdout, line_of)
    except ValueError as error:
        sys.exit(f"lint: {error} (exit {said.returncode}):\n{said.stdout[-2000:]}{said.stderr[-2000:]}")
    print("lint advice: " + (", ".join(f"{rule} {n}" for rule, n in advice.most_common()) or "none"))
    print(f"lint: {total} definitions nothing calls, {len(unused_code)} of them in a program or private")
    for (rule, path), n in unused.items():
        print(f"lint: {n} of {rule} in {path} are mended: take them out of {PENDING.name}")
    for line in failing + unused_code:
        print(line)
    return 1 if failing or unused_code else 0


if __name__ == "__main__":
    sys.exit(main())
