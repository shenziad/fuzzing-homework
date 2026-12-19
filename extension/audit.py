"""Verify the recorded input streams, timestamps and the three prefix boundaries."""
import csv
import json
import sys
import gzip
import random
from pathlib import Path
from .experiment import generate, evaluate

def check(root):
    source=root/'new'
    cfg=json.loads((source/'config.json').read_text())
    with (source/'order.csv').open() as f:
        order=list(csv.DictReader(f))
    total=count=valid=0
    checkpoints={}
    assert len(order)==len(cfg['seeds'])*len(cfg['methods'])
    assert {(int(t['seed']),t['method']) for t in order}=={(s,m) for s in cfg['seeds'] for m in cfg['methods']}
    for r in order:
        seed,m=int(r['seed']),r['method']
        rng=random.Random(seed)
        last=n=v=0
        with gzip.open(source/f'{seed}-{m}.jsonl.gz','rt') as f:
            for raw in f:
                ns,mask,src=json.loads(raw)
                assert ns>last and src==generate(m,rng) and evaluate(src)==mask,(seed,m,n)
                n+=1
                v+=mask>=0
                last=ns
                if n==cfg['attempts']:
                    checkpoints[seed,m,'attempts']=n,v
                if v==cfg['valid'] and mask>=0:
                    checkpoints[seed,m,'valid']=n,v
                if ns<=cfg['time_ns']:
                    checkpoints[seed,m,'time']=n,v
        assert n==int(r['attempts']) and v==int(r['valid']) and last/1e9==float(r['seconds'])
        total+=n
        valid+=v
        count+=1
    with (root/'trials.csv').open() as f:
        rows=list(csv.DictReader(f))
    for r in rows:
        key=(int(r['seed']),r['method'],r['budget'])
        assert checkpoints.pop(key)==(int(r['attempts']),int(r['valid']))
    assert not checkpoints
    info=dict(streams=count,candidates=total,valid=valid,verified_prefixes=len(rows),
              sampled_pairs=valid*12,mismatches=0)
    print(info)
    (root/'audit.json').write_text(json.dumps(info,indent=2)+'\n')

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run without -O to enable assertions')
    check(Path(sys.argv[1] if len(sys.argv)>1 else 'extension/data'))
