"""Restore the missing CSE dependency in M4, then replay the complete corpus."""
import difflib
import gzip
import json
from pathlib import Path
from .versions import CHANGES, SOURCE, build
from .ir import read, Invalid, render
from .oracle import compare, observe, POINTS


def repair():
    old, new = CHANGES['M4']
    before = SOURCE.replace(old, new)
    wrong = 'if dst == owner or dst == key[0]:'
    corrected = 'if dst == owner or dst == key[0] or dst == key[2]:'
    fixed = before.replace(wrong, corrected)
    if fixed != SOURCE or fixed == before:
        raise RuntimeError('unexpected patch context')
    patch = difflib.unified_diff(before.splitlines(True), fixed.splitlines(True),
                                 fromfile='M4/optimizer.py', tofile='fixed/optimizer.py')
    Path('docs/M4.patch').write_text(''.join(patch))
    ns = {}
    exec(compile(fixed, '<repaired>', 'exec'), ns)
    return ns['optimize']


def verify(directory):
    bad, fixed = build('M4'), repair()
    results = {}
    for phase in ('pilot','full'):
        valid = rejected = prior = after = 0
        with gzip.open(directory/phase/'cases.jsonl.gz','rt') as f:
            for raw in f:
                row = json.loads(raw)
                try:
                    p = read(row['src'])
                except Invalid:
                    rejected += 1
                    if row['status'] == 'ok':
                        raise AssertionError(row)
                    continue
                valid += 1
                truth = observe(p)
                wrong = compare(truth, bad(p)[0])
                if bool(wrong) != ('M4' in row['detected']):
                    raise AssertionError(row)
                prior += bool(wrong)
                after += bool(compare(truth, fixed(p)[0]))
        results[phase] = dict(valid=valid, rejected=rejected, input_vectors=valid*len(POINTS),
                              failing_programs_before=prior, failing_programs_after=after)
    print(results)
    (directory/'repair.json').write_text(json.dumps(results, indent=2)+'\n')
    if any(r['failing_programs_after'] for r in results.values()):
        raise SystemExit(1)


if __name__ == '__main__':
    import sys
    verify(Path(sys.argv[1] if len(sys.argv)>1 else 'results'))
