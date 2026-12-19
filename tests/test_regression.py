from itertools import product
from pathlib import Path
from random import Random
from unittest import TestCase
from lab.generators import BASE
from lab.aware import aware
from lab.ir import read, execute, Invalid, MIN, MAX
from lab.optimizer import optimize
from lab.versions import build, instrument
from lab.oracle import compare, observe


class Regression(TestCase):
    def test_archived_witnesses(self):
        points = tuple(product((MIN, MAX, -2, -1, 0, 1, 2, 3, 65536), repeat=2))
        for i in range(1, 7):
            name = f'M{i}'
            with self.subTest(version=name):
                src = (Path(__file__).parent/'regression'/f'{name}.tac').read_text()
                p = read(src)
                truth = observe(p, points)
                failure = compare(truth, build(name)(p)[0], points)
                self.assertEqual(failure['kind'], 'invalid_output' if i == 5 else 'value')
                self.assertIsNone(compare(truth, optimize(p)[0], points))

    def test_cse_redefinition(self):
        src = (Path(__file__).parent/'regression'/'M4.tac').read_text()
        p = read(src)
        self.assertEqual(execute(p, 1, -1), 0)
        self.assertEqual(execute(build('M4')(p)[0], 1, -1), 9)
        self.assertEqual(execute(optimize(p)[0], 1, -1), 0)

    def test_repeated_definition_boundaries(self):
        for src in ('a=x+y\nb=a*x\na=y-x\nreturn a*x',
                    'a=x+y\na=y-x\nreturn x+y',
                    'a=x+y\na=a+x\nreturn a+x',
                    'a=x+y\nb=a\na=x\nreturn b',
                    'a=x-y\na=a*a\nreturn a'):
            p = read(src)
            self.assertIsNone(compare(observe(p), optimize(p)[0]))

    def test_sampling_and_probes(self):
        probe = instrument()[0]
        for method, gen in {**BASE, 'D':aware}.items():
            rng = Random(314159)
            for _ in range(200):
                src = gen(rng)
                try:
                    p = read(src)
                except Invalid:
                    self.assertIn(method, 'AB')
                    continue
                self.assertLessEqual(len(p)-1, 12)
                q, hits = optimize(p)
                self.assertEqual(probe(p), (q, hits))
                self.assertIsNone(compare(observe(p), q))
