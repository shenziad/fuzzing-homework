from collections import Counter
import random
import unittest
from lab.ir import read
from .archive import canonical,features,entropy
from .experiment import generate,evaluate,transform


class MeasurementTests(unittest.TestCase):
    def test_rename_only(self):
        a=canonical(read('a=x+y\na=a*2\nreturn a'))
        self.assertEqual(a,canonical(read('v=x+y\nv=v*2\nreturn v')))
        self.assertNotEqual(a,canonical(read('v=y+x\nv=v*2\nreturn v')))
        self.assertNotEqual(a,canonical(read('a=x+y\nb=a*2\nreturn b')))
        self.assertNotEqual(a,canonical(read('a=x+y\na=a*3\nreturn a')))

    def test_depth_uses_latest_definition(self):
        f=features(read('a=x+y\nb=a*a\nb=y\nreturn b'))
        self.assertEqual((f['depth'],f['peak_depth'],f['def_use']),(1,2,3))
        self.assertEqual(f['live'],2)
        self.assertEqual(features(read('a=x\nreturn x'))['depth'],0)

    def test_chain(self):
        f=features(read('a=x+y\nb=a*2\nc=a+3\nd=b+c\nreturn d'))
        self.assertEqual((f['length'],f['variables'],f['depth'],f['def_use']),(4,4,3,5))
        self.assertEqual((f['add'],f['sub'],f['mul']),(3,0,1))

    def test_entropy(self):
        self.assertEqual(entropy(Counter('aaaa')),0)
        self.assertEqual(entropy(Counter('aabbccdd')),2)

    def test_coding(self):
        self.assertEqual(evaluate('return x'),0)
        self.assertEqual(evaluate('return x*1'),4)
        self.assertEqual(evaluate('return 5-3'),1)
        self.assertEqual(evaluate('return a'),-1)
        self.assertEqual(evaluate('x+'),-2)

    def test_pairs(self):
        streams={k:random.Random(431) for k in ('C','D1','D2','D3')}
        for _ in range(100):
            batch={k:generate(k,rng) for k,rng in streams.items()}
            self.assertEqual(batch['D3'],transform(batch['D1'],False,True))
            self.assertEqual(batch['D3'],transform(batch['D2'],True,False))
            self.assertEqual(batch['C'],transform(batch['C'],False,False))
            self.assertTrue(all(evaluate(p)>=0 for p in batch.values()))
            self.assertEqual(len(set(len(read(p)) for p in batch.values())),1)
