"""Check archived test inputs, mutation outcomes, hit counts and coverage against source."""
import csv
import gzip
import json
import random
import sys
from pathlib import Path
from .generators import BASE
from .aware import aware
from .ir import read, Invalid, Syntax
from .optimizer import optimize, RULES
from .oracle import observe, compare
from .run import MUTANTS
from .versions import instrument


def require(condition, where):
    if not condition:
        raise AssertionError(where)


def audit(path):
    config = json.loads((path/'config.json').read_text())
    methods = dict(BASE)
    if not config['pilot']:
        methods['D'] = aware
    with (path/'trials.csv').open() as f:
        trials = list(csv.DictReader(f))
    require(len(trials) == len(methods)*len(config['seeds']), path)
    pairs = {(r['method'],int(r['seed'])) for r in trials}
    require(pairs == {(k,s) for k in methods for s in config['seeds']}, path)
    total = 0
    with gzip.open(path/'cases.jsonl.gz','rt') as stream:
        for t in trials:
            method, seed = t['method'], int(t['seed'])
            rng = random.Random(seed)
            probed, lines, arms, all_lines, all_arms = instrument()
            valid = activated = 0
            found = set()
            triggers = {k:0 for k in RULES}
            for i in range(1, config['budget']+1):
                record = json.loads(next(stream))
                key = method, seed, i
                require(key == (record['method'],record['seed'],record['index']), key)
                src = methods[method](rng)
                require(src == record['src'], key)
                try:
                    p = read(src)
                except Invalid as error:
                    require(record['status']==('syntax' if isinstance(error,Syntax) else 'semantic'), key)
                    continue
                valid += 1
                ref = observe(p)
                q, hits = optimize(p)
                require(record['status']=='ok' and dict(hits)==record['hits'], key)
                require(probed(p)==(q,hits) and compare(ref,q) is None, key)
                activated += bool(hits)
                for k in hits:
                    triggers[k] += 1
                detected = {}
                for name, opt in MUTANTS.items():
                    failure = compare(ref,opt(p)[0])
                    if failure:
                        detected[name] = failure['kind']
                        found.add(name)
                require(detected == record['detected'], key)
            for k, number in dict(valid=valid, triggered=activated, detected=len(found), **triggers).items():
                require(int(t[k]) == number, (method,seed,k))
            require(float(t['line_cov'])==len(lines)/len(all_lines), (method,seed))
            require(float(t['branch_cov'])==len(arms)/len(all_arms), (method,seed))
            total += valid
        require(not stream.readline(), path)
    print(f'{path}: verified {len(trials)*config["budget"]} candidates, {total} valid, '
          f'{total*len(MUTANTS)} teaching-version checks')


if __name__ == '__main__':
    for path in sys.argv[1:] or ['results/pilot', 'results/full']:
        audit(Path(path))
