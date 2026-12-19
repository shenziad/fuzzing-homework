"""Offline overlap of exact feedback signatures across held-out seeds."""
import csv,gzip
from collections import defaultdict,Counter
from pathlib import Path
from .experiment import save_csv
import sys

def analyze(directory):
    with gzip.open(directory/'full/features.csv.gz','rt') as f:
        rows=list(csv.DictReader(f))
    data=defaultdict(lambda:defaultdict(Counter))
    by_len=defaultdict(list)
    for row in rows:
        keys={k:row[k] for k in ['lines','branches','mask']}
        keys.update(active=str(int(row['mask'])>0),rule_count=int(row['mask']).bit_count())
        for k,val in keys.items():
            data[row['method'],k][row['seed']][val]+=1
        by_len[row['method'],int(row['length'])].append(int(row['depth']))
    results=[]
    for (m,k),runs in sorted(data.items()):
        total=Counter()
        for r in runs.values():
            total.update(r)
        for seed,counts in runs.items():
            unseen=sum(n for x,n in counts.items() if total[x]==n)
            n=sum(counts.values())
            results.append(dict(method=m,signal=k,seed=seed,valid=n,unseen=unseen,
                                fraction=unseen/n))
    save_csv(directory/'overlap.csv',results)
    save_csv(directory/'length_depth.csv',[dict(method=m,length=j,n=len(ds),depth=sum(ds)/len(ds))
                                           for (m,j),ds in sorted(by_len.items())])

if __name__=='__main__':
    analyze(Path(sys.argv[1] if len(sys.argv)>1 else 'extension/data'))
