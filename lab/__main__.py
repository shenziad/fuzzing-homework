import argparse
from pathlib import Path
from .ir import read, execute, render, Invalid
from .optimizer import optimize
from .versions import CHANGES, build
from .oracle import compare, observe, POINTS

parser = argparse.ArgumentParser(description='Optimize and compare a single TAC program')
parser.add_argument('path', type=Path)
parser.add_argument('--x', type=int, default=2)
parser.add_argument('--y', type=int, default=3)
parser.add_argument('--version', choices=['clean', *CHANGES], default='clean')
args = parser.parse_args()
try:
    p = read(args.path.read_text(encoding='utf-8'))
except Invalid as e:
    parser.error(str(e))
opt = optimize if args.version == 'clean' else build(args.version)
q, hits = opt(p)
print(render(q))
print('rewrites:', dict(hits))
points = ((args.x, args.y), *POINTS)
failure = compare(observe(p, points), q, points)
print('original:', execute(p, args.x, args.y))
if failure:
    print('difference:', failure)
    raise SystemExit(1)
print('optimized:', execute(q, args.x, args.y))
print('all sampled points agree')
