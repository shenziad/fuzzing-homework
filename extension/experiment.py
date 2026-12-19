"""Stage 11. Timed sampling of the local, straight-line teaching IR."""
import csv
import gzip
import json
import platform
import random
import sys
from time import perf_counter_ns as clock
from pathlib import Path
from lab.generators import BASE, grammar
from lab.aware import aware
from lab.ir import read, Invalid, Syntax
from lab.optimizer import optimize, RULES
from lab.oracle import observe, compare

METHODS = ['A','B','C','D','D1','D2','D3']
CONFIG = dict(seeds=list(range(23100,23120)), attempts=5000, valid=500,
              cap=80000, time_ns=500_000_000, methods=METHODS,
              platform=platform.platform(),python=sys.version, rules=RULES)


def transform(src, identity, link):
    """Both factors are deterministic edits. Never consume additional RNG draws."""
    lines = src.splitlines()
    if identity:
        i = (len(lines)-2)//2
        dst, _, a, *rest = lines[i].split()
        lines[i] = f'{dst} = {a} * 1'
    if link:
        ret = lines[-1].split()
        ret[1] = lines[-2].split()[0]
        lines[-1] = ' '.join(ret)
    return '\n'.join(lines)


def generate(method,rng):
    if method in BASE:
        return BASE[method](rng)
    if method == 'D':
        return aware(rng)
    return transform(grammar(rng), method in ('D1','D3'), method in ('D2','D3'))


def evaluate(src):
    try:
        p = read(src)
    except Invalid as e:
        return -2 if isinstance(e,Syntax) else -1
    q,hits = optimize(p)
    if compare(observe(p),q) is not None:
        raise AssertionError('teaching IR output mismatch')
    return sum(1<<i for i,r in enumerate(RULES) if r in hits)


def trial(method, seed, cfg):
    rng = random.Random(seed)
    rows = []
    n = valid = elapsed = 0
    t0 = clock()
    while n < cfg['cap'] and (n < cfg['attempts'] or valid < cfg['valid'] or elapsed < cfg['time_ns']):
        src = generate(method,rng)
        mask = evaluate(src)
        valid += mask>=0
        n += 1
        elapsed = clock()-t0
        rows.append((elapsed,mask,src))
    return rows


def save_csv(path, rows):
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(out, cfg=CONFIG):
    out.mkdir(parents=True,exist_ok=False)
    (out/'config.json').write_text(json.dumps(cfg,indent=2))
    order=[]
    for m in METHODS:
        r=random.Random(301)
        for _ in range(60):
            evaluate(generate(m,r))
    for idx,seed in enumerate(cfg['seeds']):
        group=METHODS.copy()
        if idx%2:
            group.reverse()
        k=(idx//2)%len(group)
        for m in group[k:]+group[:k]:
            rows=trial(m,seed,cfg)
            with gzip.open(out/f'{seed}-{m}.jsonl.gz','wt',compresslevel=2) as f:
                for row in rows:
                    f.write(json.dumps(row,separators=(',',':'))+'\n')
            order.append(dict(seed=seed,method=m,attempts=len(rows),valid=sum(r[1]>=0 for r in rows),
                              seconds=rows[-1][0]/1e9))
        print(seed,[(r['method'],r['attempts']) for r in order[-7:]],flush=True)
    save_csv(out/'order.csv',order)


if __name__=='__main__':
    run(Path(sys.argv[1] if len(sys.argv)>1 else 'extension/data/new'))
