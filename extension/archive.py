"""Stages 7-10. Derive features and feedback categories from the archived IR only."""
import csv
import gzip
import json
import math
import sys
from collections import Counter,defaultdict
from pathlib import Path
from statistics import mean
from lab.ir import read
from lab.optimizer import RULES
from lab.versions import instrument
from .experiment import save_csv

def entropy(c):
    n=sum(c.values())
    return -sum((v/n)*math.log2(v/n) for v in c.values() if v) if n else 0.0


def canonical(rows):
    names={'x':'x','y':'y'}
    out=[]
    for dst,(a,op,b) in rows:
        aa,bb=names.get(a,a),names.get(b,b)
        if dst is not None and dst not in names:
            names[dst]='v'+str(len(names)-2)
        out.append((names.get(dst),aa,op,bb))
    return tuple(out)


def features(rows):
    depth={'x':0,'y':0}
    edges=0
    peak=0
    ops=Counter()
    for dst,(a,op,b) in rows:
        operands=[v for v in (a,b) if isinstance(v,str)]
        d=max((depth[v] for v in operands),default=0)
        edges+=sum(v not in ('x','y') for v in operands)
        if op:
            ops[op]+=1
        if dst is not None:
            depth[dst]=d+1
            peak=max(peak,d+1)
    live=set()
    maxlive=0
    for dst,(a,op,b) in reversed(rows):
        live.discard(dst)
        live.update(v for v in (a,b) if isinstance(v,str))
        maxlive=max(maxlive,len(live))
    return dict(length=len(rows)-1,variables=len(depth)-2,depth=d,peak_depth=peak,
                expressions=sum(ops.values()),add=ops['+'],sub=ops['-'],mul=ops['*'],
                def_use=edges,live=maxlive)


def replay(folder,path):
    groups=defaultdict(list)
    with gzip.open(folder/'cases.jsonl.gz','rt') as f:
        for s in f:
            r=json.loads(s)
            groups[r['method'],r['seed']].append(r)
    trials,signatures,trajectories,distributions=[],[],[],[]
    opt,ls,bs,all_l,all_b=instrument()
    with (folder/'trials.csv').open() as f:
        originals={(r['method'],int(r['seed'])):r for r in csv.DictReader(f)}
    file=gzip.open(path/'features.csv.gz','wt',newline='')
    writer=None
    for (m,seed),batch in sorted(groups.items()):
        tag=dict(method=m,seed=seed)
        unique,forms,lines,arms=set(),set(),set(),set()
        sig=defaultdict(Counter)
        joint=defaultdict(Counter)
        data=[]
        active=0
        milestones={}
        n=len(batch)
        for r in batch:
            i,t=r['index'],r['t']
            if r['status']=='ok':
                p=read(r['src'])
                ls.clear()
                bs.clear()
                _,hits=opt(p)
                assert dict(hits)==r['hits']
                form=canonical(p)
                unique.add(r['src'])
                forms.add(form)
                lines.update(ls)
                arms.update(bs)
                mask=sum(1<<j for j,k in enumerate(RULES) if hits[k])
                active+=bool(mask)
                fs=features(p)
                data.append(fs)
                vals=dict(lines=tuple(sorted(ls)),branches=tuple(sorted(bs)),
                          active=int(bool(mask)),rule_count=mask.bit_count(),
                          mask=mask,counts=tuple(hits[k] for k in RULES),form=form)
                for k,v in vals.items():
                    sig[k][v]+=1
                    joint[k][v,mask]+=1
                row=dict(**tag,index=i,seconds=t,mask=mask,**fs,
                         lines=' '.join(map(str,vals['lines'])),
                         branches=' '.join(str(l)+('T' if a else 'F') for l,a in vals['branches']))
                if writer is None:
                    writer=csv.DictWriter(file,fieldnames=list(row))
                    writer.writeheader()
                writer.writerow(row)
            lc,bc=len(lines)/len(all_l),len(arms)/len(all_b)
            for k,ok in [('line90',lc>=.9),('line100',lc==1),('branch100',bc==1),('both',lc==bc==1)]:
                if ok and k not in milestones:
                    milestones[k]=(i,t,len(forms),len(sig['mask']))
            if i==1 or r['status']=='ok' or i==n:
                trajectories.append(dict(**tag,index=i,seconds=t,valid=len(data),lines=lc,
                                         branches=bc,forms=len(forms),masks=len(sig['mask'])))
        orig=originals[m,seed]
        assert float(orig['line_cov'])==lc and float(orig['branch_cov'])==bc
        v=len(data)
        assert (v,active)==(int(orig['valid']),int(orig['triggered']))
        summary=dict(**tag,attempts=n,syntax=int(orig['syntactic']),valid=v,activated=active,
                     valid_s=v/t,activated_s=active/t,unique=len(unique),forms=len(forms),
                     text_ratio=len(unique)/v,form_ratio=len(forms)/v,masks=len(sig['mask']),
                     entropy=entropy(sig['mask']),**{k:mean(z[k] for z in data) for k in data[0]})
        for k in ('line90','line100','branch100','both'):
            j,sec,f,h=milestones.get(k,(None,)*4)
            summary[k+'_i']=j
            summary[k+'_s']=sec
        summary['new_forms']=len(forms)-f if f is not None else None
        summary['new_masks']=len(sig['mask'])-h if h is not None else None
        trials.append(summary)
        for k,counts in sig.items():
            signatures.append(dict(**tag,feature=k,categories=len(counts),bits=entropy(counts),
               residual=max(0.,entropy(joint[k])-entropy(counts))))
        for mask in range(64):
            distributions.append(dict(**tag,mask=mask,n=sig['mask'][mask],
                fraction=sig['mask'][mask]/v,rules='+'.join(k for j,k in enumerate(RULES) if mask>>j&1) or 'none'))
    file.close()
    for name,rows in [('quality',trials),('signals',signatures),('trajectories',trajectories),('masks',distributions)]:
        save_csv(path/(name+'.csv'),rows)
    print(folder,len(trials),sum(r['attempts'] for r in trials),sum(r['valid'] for r in trials))


if __name__=='__main__':
    root=Path(sys.argv[1] if len(sys.argv)>1 else 'extension/data')
    for label in ('pilot','full'):
        out=root/label
        out.mkdir(exist_ok=True,parents=True)
        replay(Path('results')/label,out)
