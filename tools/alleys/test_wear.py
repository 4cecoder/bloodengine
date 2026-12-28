import unittest
from wear import traces,causes

class Wear(unittest.TestCase):
    def test_sources(self):
        for source,marks in causes.items():
            with self.subTest(source=source):
                result={r[0] for r in traces(source,storm=True)}
                self.assertEqual(result,set(marks.split()))
                self.assertFalse(traces(source,swept=True))
                self.assertFalse(traces(source,age=0))
        self.assertFalse(traces('empty'))
    def test_weather(self):
        def names(source,**kw): return [r[0] for r in traces(source,**kw)]
        self.assertNotIn('twig',names('tree'))
        self.assertNotIn('lichen',names('gardenwall',sun=1))
        self.assertNotIn('grit',names('drain',flow=2))
        self.assertNotIn('oil',names('car',traffic=0))
        self.assertFalse(names('bench',people=0))
        self.assertLess(traces('tree',wind=-1)[0][1],traces('tree',wind=1)[0][1])
        self.assertGreater(len(names('bin',age=6)),len(names('bin',age=1)))
