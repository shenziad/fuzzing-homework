"""Fixed-attempt trials, with an independent pilot and replay."""
import argparse
import csv
import gzip
import json
import platform
import random
import statistics
import sys
import time
from pathlib import Path

from .generators import BASE
from .ir import read, Invalid, Syntax
from .optimizer import RULES, optimize
from .versions import instrument, build, CHANGES
from .oracle import observe, compare, POINTS

MUTANTS = {name: build(name) for name in CHANGES}


def csv_file(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def trial(method, generate, seed, budget):
    rng = random.Random(seed)
    opt, lines, arms, total_lines, total_arms = instrument()
    records, first, clean_issues, trajectory = [], {}, [], []
    start = time.perf_counter_ns()

    def elapsed():
        return (time.perf_counter_ns() - start) / 1e9

    for i in range(1, budget+1):
        src = generate(rng)
        row = dict(method=method, seed=seed, index=i, src=src)
        try:
            p = read(src)
        except Invalid as e:
            row.update(status='syntax' if isinstance(e, Syntax) else 'semantic', reason=str(e))
        else:
            ref = observe(p)
            q, hits = opt(p)
            issue = compare(ref, q)
            if issue:
                clean_issues.append(dict(**row, **issue))
            row.update(status='ok', size=len(p)-1, hits=hits, detected={})
            for name, mutant in MUTANTS.items():
                bad, _ = mutant(p)
                failure = compare(ref, bad)
                if failure:
                    row['detected'][name] = failure['kind']
                    if name not in first:
                        first[name] = dict(method=method, seed=seed, index=i, src=src,
                                           mutant=name, seconds=elapsed(), **failure)
        row['t'] = elapsed()
        records.append(row)
        cov = (len(lines), len(arms))
        if not trajectory or trajectory[-1][4:6] != cov or i == budget:
            trajectory.append((method, seed, i, row['t'], *cov))
    duration = records[-1]['t']
    valid = [r for r in records if r['status'] == 'ok']
    n = len(valid)
    count = sum(bool(r['hits']) for r in valid)
    meaningful = sum(bool(set(r['hits']) - {'dead'}) for r in valid)
    rules = {k: sum(k in r['hits'] for r in valid) for k in RULES}
    earliest = min(first.values(), key=lambda x: x['seconds']) if first else {}
    stat = dict(method=method, seed=seed, attempts=budget,
                syntactic=sum(r['status'] != 'syntax' for r in records),
                valid=n, unique_valid=len({r['src'] for r in valid}),
                triggered=count, non_dce=meaningful, valid_rate=n/budget,
                activation=count/n if n else None, non_dce_rate=meaningful/n if n else None,
                line_cov=len(lines)/len(total_lines), branch_cov=len(arms)/len(total_arms),
                rule_cov=sum(bool(z) for z in rules.values())/len(RULES),
                detected=len(first), detection=len(first)/len(MUTANTS),
                first_ms=earliest['seconds']*1000 if earliest else None,
                first_index=earliest.get('index'), seconds=duration, throughput=budget/duration,
                valid_per_sec=n/duration, clean_issues=len(clean_issues),
                **rules, **{k:int(k in first) for k in MUTANTS})
    path = [dict(method=m,seed=s,index=i,seconds=t,lines=l,arms=a,
                 total_lines=len(total_lines),total_arms=len(total_arms)) for m,s,i,t,l,a in trajectory]
    return stat, records, first, clean_issues, path


def summaries(stats):
    rows = []
    for method in sorted({r['method'] for r in stats}):
        group = [r for r in stats if r['method'] == method]
        for metric in list(group[0])[2:]:
            nums = [r[metric] for r in group if r[metric] is not None]
            rows.append(dict(method=method, metric=metric, n=len(nums),
                             mean=statistics.mean(nums) if nums else None,
                             sd=statistics.stdev(nums) if len(nums)>1 else None))
    return rows


def run(out, pilot, repeats, budget):
    out.mkdir(parents=True, exist_ok=False)
    methods = dict(BASE)
    if not pilot:
        from .aware import aware
        methods['D'] = aware
    seeds = [(1700 if pilot else 8100)+i for i in range(repeats)]
    metadata = dict(pilot=pilot, seeds=seeds, budget=budget, points=POINTS, python=sys.version,
                    platform=platform.platform(), clock='perf_counter_ns', versions=list(MUTANTS))
    (out/'config.json').write_text(json.dumps(metadata, indent=2))
    stats, firsts, clean, paths = [], [], [], []
    with gzip.open(out/'cases.jsonl.gz', 'wt', compresslevel=5) as cases:
        for j, seed in enumerate(seeds):
            order = list(methods)
            shift = j % len(order)
            for key in order[shift:]+order[:shift]:
                stat, records, first, issues, path = trial(key, methods[key], seed, budget)
                stats.append(stat)
                firsts.extend(first.values())
                clean.extend(issues)
                paths.extend(path)
                for record in records:
                    cases.write(json.dumps(record, separators=(',', ':'))+'\n')
                print(key, seed, 'valid', stat['valid'], 'detected', list(first),
                      'clean issues', len(issues), flush=True)
    csv_file(out/'trials.csv', stats)
    csv_file(out/'summary.csv', summaries(stats))
    csv_file(out/'coverage.csv', paths)
    for name, rows in [('firsts', firsts), ('clean_issues', clean)]:
        (out/f'{name}.json').write_text(json.dumps(rows, indent=2)+'\n')


def replay(out):
    checked = differences = invalid = 0
    with gzip.open(out/'cases.jsonl.gz', 'rt') as file:
        for line in file:
            record = json.loads(line)
            try:
                rows = read(record['src'])
            except Invalid as e:
                if record['status'] != ('syntax' if isinstance(e, Syntax) else 'semantic'):
                    raise AssertionError(record)
                invalid += 1
                continue
            q, hits = optimize(rows)
            if record['status'] != 'ok' or record['hits'] != hits:
                raise AssertionError(record)
            issue = compare(observe(rows), q)
            if issue:
                differences += 1
                print(record, issue)
            checked += 1
    result = dict(valid=checked, rejected=invalid, input_vectors=checked*len(POINTS),
                  clean_issues=differences)
    (out/'replay.json').write_text(json.dumps(result, indent=2)+'\n')
    print(result)
    if differences:
        raise SystemExit(1)


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['pilot','full','replay'])
    cli.add_argument('directory', type=Path)
    cli.add_argument('--repeats', type=int)
    cli.add_argument('--budget', type=int)
    args = cli.parse_args()
    if args.mode == 'replay':
        replay(args.directory)
    else:
        pilot = args.mode == 'pilot'
        run(args.directory, pilot, args.repeats or (3 if pilot else 8), args.budget or (500 if pilot else 1500))
