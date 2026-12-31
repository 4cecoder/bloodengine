#!/usr/bin/env python3
"""Plays the game and puts each saved change into it while it runs (docs/start/LIVE.md).

    tools/live/live.py [flags for town.main, such as --place assets/world/windsor.txt --grounds assets/world/windsor_graded.txt]
"""
import json, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = 'out/live'
NOW = OUT + '/now'
KEEP = OUT + '/keep'
SOURCES = ['apps/town', 'game', 'engine']
# What decides how things move and act shows at the next picture. The rest makes what's drawn, which has to be made again to show.
ACTS_TOWN = {'passersby', 'play', 'game', 'care', 'rounds', 'ride', 'company', 'shift', 'clinical_day', 'pace', 'day', 'balance', 'loose', 'impact', 'flight', 'vehicle', 'drive'}
ACTS_ENGINE = {'life', 'mind', 'crowd', 'movement', 'drive', 'fly', 'traffic', 'anim', 'ik', 'physics', 'sound', 'weather', 'state', 'net'}
CARD = {'render', 'gfx', 'sky', 'light'}


def stamps():
    out = {}
    for top in SOURCES:
        for folder, _, names in os.walk(top):
            for n in names:
                if n.endswith('.blood') and not n.endswith('_tests.blood'):
                    p = os.path.join(folder, n)
                    try: out[p] = os.stat(p).st_mtime_ns
                    except OSError: pass
    return out


def words(changed):
    """What has to be made again after these files changed."""
    out = set()
    for p in changed:
        q = p.split('/')
        name = q[-1][:-len('.blood')]
        if q[0] == 'engine' and q[1] in CARD: out |= {'world', 'shaders'}
        elif q[0] == 'engine' and q[1] not in ACTS_ENGINE: out.add('world')
        elif q[0] in ('apps', 'game') and name not in ACTS_TOWN: out.add('world')
    return sorted(out, reverse=True)


def blood(*args):
    """Builds; says why when it can't. The state's layout goes by a hash that the compiler writes beside a module."""
    t = time.time()
    r = subprocess.run(['blood', 'build', '--release', *args], capture_output=True, text=True)
    if r.returncode: print((r.stdout + r.stderr).strip()[-3000:], flush=True)
    return r.returncode == 0, time.time() - t


def module(n):
    path = f'{OUT}/{os.getpid()}-{n}.dylib'
    ok, took = blood('town.live_frame', '--emit', 'dylib', '--state-type', 'town.Game', '-o', path)
    if not ok: return None, None, took
    return path, json.load(open(path + '.state-abi.json'))['hash'], took


def say(what):
    with open(NOW + '.new', 'w') as f: f.write(what)
    os.replace(NOW + '.new', NOW)


def play(flags):
    """One run of the program. True to go on with a new one, when what `Game` holds is laid out another way."""
    seen = stamps()
    say('')
    ok, took = blood('--export-rt', 'town.main', '-o', OUT + '/game')
    if not ok: return wait_for_change(seen)
    path, layout, _ = module(0)
    if not path: return wait_for_change(seen)
    print(f'live: playing (built in {took:.1f} s)', flush=True)
    game = subprocess.Popen([OUT + '/game', '--live', NOW, '--keep', KEEP, *flags])
    n = 0
    owed = []  # A module that comes while the world is being made takes the place of the one before, so it asks for that one's words too.
    while game.poll() is None:
        time.sleep(0.2)
        now = stamps()
        changed = [p for p in now if now[p] != seen.get(p)] + [p for p in seen if p not in now]
        if not changed: continue
        seen = now
        n += 1
        path, was, took = module(n)
        if not path: continue
        if was != layout:
            print('live: what the game holds has changed its layout, so it starts again where you stand', flush=True)
            say('stop')
            game.wait()
            return True
        owed = [(at, w) for at, w in owed if time.time() - at < 30.0] + [(time.time(), w) for w in words(changed)]
        say(' '.join([os.path.abspath(path), *sorted({w for _, w in owed}, reverse=True)]))
        print(f'live: {", ".join(changed)} built in {took:.1f} s', flush=True)
    return False


def wait_for_change(seen):
    while stamps() == seen: time.sleep(0.3)
    return True


def main():
    os.chdir(ROOT)
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if '.dylib' in f: os.remove(os.path.join(OUT, f))
    while play(sys.argv[1:]): pass


if __name__ == '__main__': main()
