#!/usr/bin/env python3
"""Checks the docs. Python 3 standard library only; runs in a second or two.

  python3 tools/docs/check.py

Fails (exit 1, one line per fault) when:
  1. a .md page links to a file or picture that is not there (links in code blocks are ignored);
  2. a "docs/..." path named in code, scripts, comments or pages does not exist;
  3. a page under docs/ cannot be reached from docs/README.md by following links.
Notes (these do not fail): pictures under docs/ that nothing shows.

Not looked at: assets/ (baked data, rebuilt by tools/), reference/ (other people's projects), site/vendor.
A "docs/" path that ends in "/", "-" or "_" is a prefix that code adds a name to, so only the folder is checked.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKIP = ('assets/', 'reference/', 'site/vendor/', 'site/node_modules/', 'site/out/', 'site/.next/')
PICTURES = ('.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp')
# Pictures that are used from outside the docs (the site and the GitHub page), so need no link in a page.
KEEP = ('docs/social-preview.png',)


def tracked():
    try:
        out = subprocess.check_output(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], cwd=ROOT).decode()
        return [f for f in out.split('\0') if f and os.path.exists(os.path.join(ROOT, f))]
    except Exception:
        found = []
        for d, ds, fs in os.walk(ROOT):
            ds[:] = [x for x in ds if x not in ('.git', 'node_modules', '__pycache__', 'out', '.blood')]
            found += [os.path.relpath(os.path.join(d, f), ROOT) for f in fs]
        return found


def read(rel):
    try:
        with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
            return f.read()
    except (UnicodeDecodeError, OSError):
        return None


FENCE = re.compile(r'^(```|~~~).*?^\1[ \t]*$', re.S | re.M)
INLINE = re.compile(r'`[^`\n]*`')
LINK = re.compile(r'''\]\(\s*<?([^)\s>]+)>?(?:\s+"[^"]*")?\s*\)|(?:src|href)="([^"]+)"|url\(\s*["']?([^)"'\s]+)''')
DOCS_PATH = re.compile(r'(?<![\w/.-])docs/([\w./*${}-]*)')


def links(text):
    text = INLINE.sub('', FENCE.sub('', text))
    for m in LINK.finditer(text):
        yield m.group(1) or m.group(2) or m.group(3)


def resolve(page, target):
    """The repo-relative path a link points at, or None if it is not a local file link."""
    if re.match(r'^[a-z][a-z0-9+.-]*:', target, re.I) or target.startswith(('#', '/')):
        return None
    path = target.split('#')[0].split('?')[0]
    if not path:
        return None
    from urllib.parse import unquote
    return os.path.normpath(os.path.join(os.path.dirname(page), unquote(path))).replace(os.sep, '/')


def main():
    files = tracked()
    errors, notes = [], []
    exists = lambda rel: os.path.exists(os.path.join(ROOT, rel))
    pages = [f for f in files if f.endswith('.md') and not f.startswith(SKIP)]

    # 1. links and pictures in every page; and the link graph for step 3
    graph, shown = {}, set()
    for page in pages:
        graph[page] = set()
        for t in links(read(page) or ''):
            rel = resolve(page, t)
            if rel is None:
                continue
            if rel.startswith('..'):
                errors.append(f'{page}: link leaves the repository: {t}')
            elif not exists(rel):
                errors.append(f'{page}: broken link: {t}')
            else:
                graph[page].add(rel)
                shown.add(rel)
    for f in files:  # the hospital gallery is a page too, and shows pictures
        if f.startswith('docs/') and f.endswith('.html'):
            for t in links(read(f) or ''):
                rel = resolve(f, t)
                if rel is None:
                    continue
                if not exists(rel):
                    errors.append(f'{f}: broken link: {t}')
                shown.add(rel)

    # 2. docs/ paths named in code and prose
    for f in files:
        if f.startswith(SKIP):
            continue
        text = read(f)
        if text is None:
            continue
        for n, line in enumerate(text.split('\n'), 1):
            for m in DOCS_PATH.finditer(line):
                p = m.group(1).rstrip('.,:;)\'"`')
                if not p or any(c in p for c in '*${}'):
                    continue  # docs/ alone, or a pattern
                if p.endswith(('-', '_')):
                    p = p.rsplit('/', 1)[0] if '/' in p else ''
                if not exists('docs/' + p):
                    errors.append(f'{f}:{n}: no such path: docs/{p}')

    # 3. every page under docs/ reachable from docs/README.md
    start = 'docs/README.md'
    seen, todo = {start}, [start]
    while todo:
        for nxt in graph.get(todo.pop(), ()):
            if nxt.endswith('.md') and nxt not in seen and nxt in graph:
                seen.add(nxt)
                todo.append(nxt)
    for page in sorted(pages):
        if page.startswith('docs/') and page not in seen:
            errors.append(f'{page}: not reachable from docs/README.md')

    for f in files:
        if f.startswith('docs/') and f.lower().endswith(PICTURES) and f not in shown and f not in KEEP:
            if not any(f[5:] in (read(g) or '') for g in files if g.startswith('site/src/')):
                notes.append(f'{f}: no page shows this picture')

    for n in notes:
        print('note:', n)
    for e in errors:
        print('FAIL:', e)
    if errors:
        print(f'{len(errors)} fault(s)')
        return 1
    print(f'ok: {len(pages)} pages, {len(seen)} reached from docs/README.md')
    return 0


if __name__ == '__main__':
    sys.exit(main())
