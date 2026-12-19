import unittest
from lab.ir import read, render, execute, Invalid, Syntax, MIN, MAX
from lab.optimizer import optimize, RULES
from lab.oracle import compare, observe
from lab.versions import instrument
from lab.generators import SEEDS


class Interpreter(unittest.TestCase):
    def test_hand_calculated(self):
        for src, x, y, want in [
            ('return 3 + 5', 0, 0, 8), ('a=3\nb=5\nc=a+b\nd=c*1\ne=a+b\nreturn d+e', 2, 7, 16),
            ('a=x\nb=a\na=y\nreturn b-a', 8, 3, 5),
            ('a=x*y\na=a-2\nreturn a', -3, 4, -14),
            ('return -7 - -3', 0, 0, -4), ('return 2147483647 + 1', 0, 0, MIN),
            ('return -2147483648-1', 0, 0, MAX), ('return x*y', 65536, 65536, 0),
            ('return x * -1', MIN, 0, MIN), ('return x', 2**32 + 1, 0, 1),
            ('z = x - y\nreturn z * z', 2, 7, 25), ('return y', 0, -8, -8)]:
            with self.subTest(src=src):
                self.assertEqual(execute(read(src), x, y), want)

    def test_rejected(self):
        for bad in ('', 'a=1', 'return 2\nreturn 3', 'return x/0', 'return x+y+1',
                    'return return', 'a=a+1\nreturn a', 'x=3\nreturn x', 'return 2147483648'):
            with self.subTest(bad=bad), self.assertRaises(Invalid):
                read(bad)
        with self.assertRaises(Syntax):
            read('a = @')

    def test_roundtrip(self):
        for seed in SEEDS:
            p = read('\n'.join(seed))
            self.assertEqual(read(render(p)), p)


class Optimizer(unittest.TestCase):
    def test_demo(self):
        self.assertEqual(render(optimize(read('a=3\nb=5\nc=a+b\nd=c*1\ne=a+b\nreturn d+e'))[0]), 'return 16')

    def test_isolated_rules(self):
        for rule, src in zip(RULES, ('return 3+5', 'a=3\nreturn a', 'return x*1',
                              'a=x+y\nreturn x+y', 'a=x\nreturn y', 'a=x\nreturn a'), strict=True):
            p = read(src)
            q, hits = optimize(p)
            self.assertGreater(hits[rule], 0)
            self.assertIsNone(compare(observe(p), q))

    def test_probes(self):
        opt, lines, arms, all_lines, all_arms = instrument()
        for seed in SEEDS:
            p = read('\n'.join(seed))
            self.assertEqual(optimize(p), opt(p))
        self.assertTrue(lines and lines <= all_lines)
        self.assertTrue(arms and arms <= all_arms)

    def test_oracle(self):
        ref = observe(read('return x'))
        self.assertEqual(compare(ref, read('return y'))['kind'], 'value')
        self.assertEqual(compare(ref, ((None, ('a', None, None)),))['kind'], 'invalid_output')
