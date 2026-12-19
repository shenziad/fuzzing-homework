"""Pure optimization logic. Tags count only actual rewrites."""
from collections import Counter

RULES = ('fold', 'const', 'alg', 'cse', 'dead', 'copy')


def resolve(value, facts, hits):
    if value in facts:
        replacement = facts[value]
        if isinstance(replacement, int):
            hits['const'] += 1
        else:
            hits['copy'] += 1
        return replacement
    return value


def simplify(a, op, b, hits):
    if op is None:
        return a, None, None
    if isinstance(a, int) and isinstance(b, int):
        if op == '+':
            n = a + b
        elif op == '-':
            n = a - b
        else:
            n = a * b
        hits['fold'] += 1
        # Separate implementation from the interpreter's modular arithmetic.
        n = n & 0xffffffff
        if n >= 0x80000000:
            n -= 0x100000000
        return n, None, None
    if op == '+' and a == 0:
        result = b
    elif op in ('+', '-') and b == 0:
        result = a
    elif op == '-' and a == b:
        result = 0
    elif op == '*' and (a == 0 or b == 0):
        result = 0
    elif op == '*' and a == 1:
        result = b
    elif op == '*' and b == 1:
        result = a
    else:
        return a, op, b
    hits['alg'] += 1
    return result, None, None


def kill(dst, facts, available):
    # A saved copy depends on its source until that source is written.
    facts.pop(dst, None)
    for name, value in list(facts.items()):
        if value == dst:
            del facts[name]
    for key, owner in list(available.items()):
        if dst == owner or dst == key[0] or dst == key[2]:
            del available[key]


def forward(rows, hits):
    facts = {}
    available = {}
    out = []
    for dst, (a, op, b) in rows:
        a = resolve(a, facts, hits)
        b = resolve(b, facts, hits)
        expr = simplify(a, op, b, hits)
        if expr in available:
            hits['cse'] += 1
            expr = (available[expr], None, None)
        out.append((dst, expr))
        if dst is not None:
            kill(dst, facts, available)
            left, symbol, right = expr
            if symbol is None:
                if left != dst:
                    facts[dst] = left
            elif dst != left and dst != right:
                available[expr] = dst
    return tuple(out)


def eliminate(rows, hits):
    live = set()
    kept = []
    for dst, expr in reversed(rows):
        if dst is not None and dst not in live:
            hits['dead'] += 1
            continue
        kept.append((dst, expr))
        live.discard(dst)
        for operand in (expr[0], expr[2]):
            if isinstance(operand, str):
                live.add(operand)
    return tuple(reversed(kept))


def optimize(rows):
    hits = Counter()
    result = eliminate(forward(rows, hits), hits)
    return result, hits
