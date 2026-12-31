#!/usr/bin/env python3
"""Looks through the lines a change adds for what shouldn't be published: home folders, keys, tokens and private e-mail addresses.

    tools/ci/leaks.py [BASE]     BASE is a commit; without it, where this branch left main.

Commit authors and messages are not read: only the files' own lines. licenses/ may name its authors, as licences require.
"""
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
# Folders that stand for anybody's, as documents and tests write them.
PLACEHOLDERS = {"u", "user", "you", "me", "name", "username", "runner", "someone"}
HOME = re.compile(r"(?:/home/|/Users/|[A-Za-z]:\\+Users\\+)([A-Za-z0-9._-]+)")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})")
PUBLIC_MAIL = re.compile(r"(^|\.)(example\.(com|org|net)|users\.noreply\.github\.com|anthropic\.com)$|\.(png|jpg|pic|blood|py|sh)$")
SECRETS = [
    ("a private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY")),
    ("a GitHub token", re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})")),
    ("an AWS key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("a Google key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}")),
    ("a Slack token", re.compile(r"\bxox[abprs]-[0-9A-Za-z-]{10,}")),
    ("a secret key", re.compile(r"\bsk-[A-Za-z0-9_-]{32,}")),
    ("a password or key written out", re.compile(r"(?i)\b(api_?key|secret|passw(or)?d|token)\b[\"']?\s*[:=]\s*[\"'][^\"'$<{]{12,}[\"']")),
]


def faults(path, line):
    out = [f"a home folder ({m.group(0)})" for m in HOME.finditer(line) if m.group(1).lower() not in PLACEHOLDERS]
    if not path.startswith("licenses/"):
        out += ["an e-mail address" for m in EMAIL.finditer(line) if not PUBLIC_MAIL.search(m.group(1)) and not m.group(0).startswith("git@")]
    # What was found is named, never printed: a check's log is public too.
    out += [what for what, pattern in SECRETS if pattern.search(line)]
    return out


def added(diff):
    """(path, line number, text) for every line a unified diff adds."""
    path, number, in_hunk = None, 0, False
    for line in diff.split("\n"):
        if line.startswith("diff --git "):
            path, in_hunk = None, False
        elif not in_hunk and line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@"):
            number, in_hunk = int(re.search(r"\+(\d+)", line).group(1)), True
        elif in_hunk and line.startswith("+") and path:
            yield path, number, line[1:]
            number += 1


def git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT, capture_output=True, text=True, errors="replace")


def main(argv):
    base = argv[0] if argv and argv[0].strip("0") else None
    if not base:
        for main_branch in ("origin/main", "main"):
            found = git("merge-base", main_branch, "HEAD")
            if found.returncode == 0:
                base = found.stdout.strip()
                break
    if not base:
        sys.exit("leaks: no commit to compare with; give one")
    diff = git("diff", "--unified=0", "--no-color", "--no-ext-diff", base)
    if diff.returncode:
        sys.exit(f"leaks: {diff.stderr.strip()}")
    found = [f"{path}:{number}: {what}" for path, number, text in added(diff.stdout) for what in faults(path, text)]
    for line in found:
        print(line)
    print(f"leaks: {len(found)} found in what {base[:12]}.. adds")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
