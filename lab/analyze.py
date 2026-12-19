"""Additional descriptive analyses. Treat each run as one observation."""
import csv
import gzip
import json
import sys
from collections import defaultdict, Counter
from pathlib import Path
from statistics import mean, stdev
from .run import csv_file
from .optimizer import RULES


def analyze(folder):
    with (folder/'trials.csv').open() as f:
        trials = list(csv.DictReader(f))
    groups = defaultdict(list)
    sizes = defaultdict(Counter)
    by_rule = []
    kinds = defaultdict(Counter)
    with gzip.open(folder/'cases.jsonl.gz', 'rt') as cases:
        for raw in cases:
            r = json.loads(raw)
            key = (r['method'], r['seed'])
            groups[key].append(r)
            if r['status'] != 'ok':
                continue
            bucket = (r['size']-1)//4
            s = sizes[(key[0],bucket)]
            s.update(valid=1, activated=int(bool(r['hits'])), differing=int(bool(r['detected'])))
            for name, kind in r['detected'].items():
                kinds[key[0],name][kind] += 1
    csv_file(folder/'size.csv', [dict(method=m, assignments=f'{4*b+1}-{4*b+4}', **sizes[m,b])
                                  for m,b in sorted(sizes)])
    csv_file(folder/'kinds.csv', [dict(method=m, version=v, value=kinds[m,v]['value'],
                                     invalid_output=kinds[m,v]['invalid_output']) for m,v in sorted(kinds)])
    prefixes = []
    for m in sorted(set(t['method'] for t in trials)):
        subset = [t for t in trials if t['method']==m]
        for k in RULES:
            rates = [int(t[k])/int(t['valid']) for t in subset if int(t['valid'])]
            if rates:
                by_rule.append(dict(method=m,rule=k,mean=mean(rates),sd=stdev(rates) if len(rates)>1 else None))
        for axis,cut in [('seconds',.2),('attempts',100),('attempts',500),('value_only',1500)]:
            scores = []
            for t in subset:
                batch = groups[m,int(t['seed'])]
                if (axis=='seconds' and batch[-1]['t'] < cut) or (axis=='attempts' and len(batch)<cut):
                    continue
                prefix = [r for r in batch if (r['t'] if axis=='seconds' else r['index']) <= cut]
                killed = {v for r in prefix for v,kind in r.get('detected',{}).items()
                          if axis!='value_only' or kind=='value'}
                scores.append(len(killed)/6)
            if scores:
                prefixes.append(dict(method=m,axis=axis,budget=cut,n=len(scores),
                                     mean=mean(scores),sd=stdev(scores) if len(scores)>1 else None))
    if prefixes:
        csv_file(folder/'prefix.csv',prefixes)
    if by_rule:
        csv_file(folder/'rule_rates.csv',by_rule)


if __name__ == '__main__':
    analyze(Path(sys.argv[1] if len(sys.argv)>1 else 'results/full'))
