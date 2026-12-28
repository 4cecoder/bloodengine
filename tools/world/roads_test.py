#!/usr/bin/env python3
"""Checks tools/world/roads.py and the road lines in assets/world/grounds.txt and windsor_grounds.txt: python3 tools/world/roads_test.py"""
import math, os, subprocess, sys, tempfile, unittest, json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import roads

FILES = ['grounds.txt', 'windsor_grounds.txt']


def parse(path):
    out = []
    for l in open(path, encoding='utf-8'):
        w = l.split()
        if w and w[0] == 'road':
            ps = [s for s in w[2:] if ',' in s and s[0] in '-0123456789']
            out.append((w[1], [x for x in w[2:] if '=' in x and ',' not in x], ps))
    return out


class Roads(unittest.TestCase):
    def test_splice_is_idempotent_and_keeps_other_bytes(self):
        osm = {'elements': [
            {'type': 'way', 'id': 1, 'tags': {'highway': 'residential', 'name': 'Rua A'}, 'geometry': [{'lat': -23.0116 + i * 1e-4, 'lon': -43.3219} for i in range(4)]},
            {'type': 'way', 'id': 2, 'tags': {'highway': 'service'}, 'geometry': [{'lat': -23.0116 + 1e-4, 'lon': -43.3219}, {'lat': -23.0116 + 1e-4, 'lon': -43.3216}]}]}
        with tempfile.TemporaryDirectory() as d:
            f, j = os.path.join(d, 'windsor_grounds.txt'), os.path.join(d, 'm.json')
            json.dump(osm, open(j, 'w'))
            open(f, 'wb').write(b'# head\nflat road 0.02 0,0 1,0 0,1\nroad street old 0,0 1,1\nend 0,0 join\nkerb 0,0 1,0\n')
            run = lambda: subprocess.run([sys.executable, os.path.join(HERE, 'roads.py'), 'splice', f, j], check=True, capture_output=True)
            run(); a = open(f, 'rb').read()
            run(); b = open(f, 'rb').read()
            self.assertEqual(a, b)
            self.assertTrue(a.startswith(b'# head\nflat road 0.02 0,0 1,0 0,1\nkerb 0,0 1,0\n'))
            self.assertNotIn(b'road street old', a)
            self.assertIn(b'road street', a)
            self.assertEqual(a.count(b'# roads:'), 1)

    def test_split_at_shared_vertex_is_bit_identical(self):
        ways = [(1, {'highway': 'residential'}, [(0, 0), (10.123456, 0), (20, 0)]), (2, {'highway': 'service'}, [(10.123456, 0), (10.123456, 9)])]
        ls = [l for l in roads.lines_for(ways, (-50, -50, 50, 50)) if l.startswith('road ')]
        self.assertEqual(len(ls), 3)
        self.assertEqual(sum('10.12,0' in l for l in ls), 3)

    def test_files(self):
        for f in FILES:
            p = os.path.join(ROOT, 'assets', 'world', f)
            rs = parse(p)
            self.assertGreater(len(rs), 10, f)
            ends = {}
            for kind, kv, ps in rs:
                self.assertIn(kind, roads.KINDS)
                self.assertGreaterEqual(len(ps), 2)
                for s in ps:
                    x, y = map(float, s.split(','))
                    self.assertFalse(math.isnan(x) or math.isnan(y) or math.isinf(x) or math.isinf(y))
                    self.assertLessEqual(len(s.split(',')[0].partition('.')[2]), 2)
                for e in (ps[0], ps[-1]): ends.setdefault(e, 0)
            # a road's vertex that is another road's end must be an end of this road too: no road passes through a junction
            for kind, kv, ps in rs:
                for s in ps[1:-1]:
                    self.assertNotIn(s, ends, f'{f}: {s} is a junction in the middle of a road')
            for l in open(p, encoding='utf-8'):
                w = l.split()
                if w and w[0] == 'end': self.assertIn(w[2], ('join', 'edge', 'entrance', 'loop', 'park', 'turn', 'hammer', 'bay'))
                if w and w[0] == 'footprint': self.assertGreaterEqual(len(w) - 1, 3)

    def test_junction_text_matches(self):
        # every `join` end is the end of two or more roads
        for f in FILES:
            p = os.path.join(ROOT, 'assets', 'world', f)
            n = {}
            for kind, kv, ps in parse(p):
                for e in (ps[0], ps[-1]): n[e] = n.get(e, 0) + 1
            for l in open(p, encoding='utf-8'):
                w = l.split()
                if w and w[0] == 'end' and w[2] == 'join': self.assertGreaterEqual(n.get(w[1], 0), 2, f'{f}: {w[1]}')


if __name__ == '__main__':
    unittest.main()
