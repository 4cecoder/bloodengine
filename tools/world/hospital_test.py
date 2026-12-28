"""Exercise the offline furnishing pass, including door and circulation constraints."""
import unittest
from pathlib import Path
import tempfile
import hospital


class HospitalTest(unittest.TestCase):
    def test_cafe_is_a_place_to_eat(self):
        text = Path(__file__).parents[2].joinpath('assets/world/hospital.txt').read_text()
        self.assertIn('kind=dining', text)
        self.assertIn('kind=servery', text)

    def test_all_storeys(self):
        levels, joined = hospital.prepare(17)
        hospital.check(levels, joined)
        for level in levels:
            for room in level.layouts:
                room.validate()
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            path = Path(folder) / 'hospital.txt'
            hospital.write(path, levels, joined)
            self.assertEqual(path.read_bytes(), Path(__file__).parents[2].joinpath('assets/world/hospital.txt').read_bytes())

    def test_visitor_route(self):
        levels,_ = hospital.prepare(17)
        rooms = {r.name:r for r in levels[0].layouts}
        for name in ('1.lobby','1.hall_front','1.hall_back','1.cafe','1.waiting','1.toilet_a'):
            kinds = [t[0] for t in rooms[name].items]
            self.assertIn('waste_bin',kinds,name)
            if name!='1.toilet_a': self.assertIn('wall_clock',kinds,name)
        for name in ('1.hall_front','1.hall_back'):
            points = sorted([0,114]+[t[1] for t in rooms[name].items])
            self.assertLess(max(b-a for a,b in zip(points,points[1:])),16)
        self.assertTrue(any(49<x<65 and k=='welcome' for k,x,z,h in rooms['1.lobby'].items))

    def test_seed_and_intrusions(self):
        a, _ = hospital.prepare(17)
        b, _ = hospital.prepare(31)
        self.assertNotEqual(a[0].things, b[0].things)
        self.assertEqual(a[0].rooms, b[0].rooms)
        cafe = next(r for r in a[0].layouts if r.name == '1.cafe')
        self.assertFalse(cafe.free(('chair', 90, 60, 0)))
        self.assertFalse(cafe.free(cafe.items[0]))
        room = next(r for r in a[0].layouts if r.kind == 'treatment')
        x, y = room.entries[0]
        self.assertFalse(room.free(('chair', x, y, 0)))
        room.items.append(room.items[0])
        with self.assertRaises(AssertionError):
            room.validate()


if __name__ == '__main__':
    unittest.main()
