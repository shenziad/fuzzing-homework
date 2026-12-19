"""Summarize each run, keeping nested budget prefixes paired by seed."""
import json, gzip, sys, math
from statistics import mean,median,stdev
from collections import Counter
from pathlib import Path
from scipy.stats import t as student
from .experiment import save_csv
from .archive import entropy,canonical
from lab.ir import read

def describe(x):
    avg=mean(x)
    sd=stdev(x)
    delta=float(student.ppf(.975,len(x)-1))*sd/math.sqrt(len(x))
    return dict(n=len(x),mean=avg,median=median(x),sd=sd,low=avg-delta,high=avg+delta)


def metrics(file,method,seed,cfg):
    text=set()
    forms=set()
    masks=Counter()
    n=v=sy=depth=length=0
    values=[]
    def snapshot(budget,ns,ok=True):
        if not v:
            raise ValueError('empty valid prefix')
        active=v-masks[0]
        duration=ns/1e9
        values.append(dict(method=method,seed=seed,budget=budget,complete=int(ok),
                attempts=n,seconds=duration,syntax=sy,valid=v,valid_rate=v/n,
                triggered=active,activation=active/v,throughput=n/duration,valid_s=v/duration,
                activated_s=active/duration,unique=len(text),forms=len(forms),text_ratio=len(text)/v,
                form_ratio=len(forms)/v,forms_s=len(forms)/duration,masks=len(masks),
                entropy=entropy(masks),length=length/v,depth=depth/v))
    timed=False
    prev=0
    with gzip.open(file,'rt') as f:
        for line in f:
            ns,mask,src=json.loads(line)
            assert ns>prev and -2<=mask<=63
            if ns>cfg['time_ns'] and not timed:
                snapshot('time',cfg['time_ns'])
                timed=True
            prev=ns
            n+=1
            sy+=mask!=-2
            if mask>=0:
                v+=1
                text.add(src)
                p=read(src)
                forms.add(canonical(p))
                masks[mask]+=1
                length+=len(p)-1
                d={}
                for dst,(a,_,b) in p:
                    d[dst]=max(d.get(a,0),d.get(b,0))+1
                depth+=d[None]-1
                if v==cfg['valid']:
                    snapshot('valid',ns)
            if n==cfg['attempts']:
                snapshot('attempts',ns)
    if not timed:
        snapshot('time',prev,prev==cfg['time_ns'])
    if v<cfg['valid']:
        snapshot('valid',prev,False)
    assert len(values)==3
    return values


def summarize(data,cfg,out):
    save_csv(out/'trials.csv',data)
    stats=[]
    effects=[]
    for b in ('attempts','valid','time'):
        groups={m:{r['seed']:r for r in data if r['budget']==b and r['method']==m and r['complete']} for m in cfg['methods']}
        for m,g in groups.items():
            for col in list(data[0])[4:]:
                if len(g)>1:
                    stats.append(dict(budget=b,method=m,metric=col,**describe([r[col] for r in g.values()])))
        # Descriptive exploratory contrasts. Only equal-valid comparisons form the inferential family.
        if b!='valid':
            continue
        contrasts={'D-C':{'D':1,'C':-1},
            'identity':{'C':-.5,'D1':.5,'D2':-.5,'D3':.5},
            'link':{'C':-.5,'D1':-.5,'D2':.5,'D3':.5},
            'interaction':{'C':1,'D1':-1,'D2':-1,'D3':1}}
        for label,weights in contrasts.items():
            common=sorted(set.intersection(*(set(groups[m]) for m in weights)))
            for col in ('activation','form_ratio','entropy','depth','masks'):
                diff=[sum(w*groups[m][seed][col] for m,w in weights.items()) for seed in common]
                s=describe(diff)
                dz=s['mean']/s['sd'] if s['sd'] else None
                p=float(2*student.sf(abs(dz)*math.sqrt(len(diff)),len(diff)-1)) if dz is not None else None
                effects.append(dict(contrast=label,metric=col,**s,dz=dz,p=p,holm=None))
    ranked=sorted([e for e in effects if e['p'] is not None],key=lambda e:e['p'])
    high=0
    for i,r in enumerate(ranked):
        high=max(high,min(1,(len(effects)-i)*r['p']))
        r['holm']=high
    save_csv(out/'summary.csv',stats)
    save_csv(out/'contrasts.csv',effects)


def analyze(root):
    folder=root/'new'
    cfg=json.loads((folder/'config.json').read_text())
    data=[]
    for seed in cfg['seeds']:
        for m in cfg['methods']:
            data.extend(metrics(folder/f'{seed}-{m}.jsonl.gz',m,seed,cfg))
    summarize(data,cfg,root)
    print(len(data),'prefixes, complete',sum(r['complete'] for r in data))

if __name__=='__main__':
    analyze(Path(sys.argv[1] if len(sys.argv)>1 else 'extension/data'))
