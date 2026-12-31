import unittest
from live import words


class Words(unittest.TestCase):
    def test_behaviour_needs_nothing_made_again(self):
        self.assertEqual(words(['apps/town/passersby.blood', 'engine/crowd/frame.blood']), [])

    def test_shapes_need_the_world(self):
        self.assertEqual(words(['engine/place/lifts.blood']), ['world'])
        self.assertEqual(words(['game/furniture/seafront.blood', 'apps/town/play.blood']), ['world'])
        self.assertEqual(words(['game/streets/plan.blood']), ['world'])

    def test_shaders_need_both(self):
        self.assertEqual(words(['engine/render/shaders.blood']), ['world', 'shaders'])


if __name__ == '__main__': unittest.main()
