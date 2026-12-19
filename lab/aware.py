"""Generate opportunities paired with perturbations of their preconditions."""
from .generators import LOCALS, VALUES, OPS, expr


def aware(rng):
    pick = rng.choice
    x, y = rng.sample(['x', 'y'], 2)
    a, b, c, d, e, f = rng.sample(LOCALS, 6)
    rows = []

    def emit(dst, rhs):
        rows.append(f'{dst} = {rhs}')

    def binary(u, v):
        return f'{u} {pick(OPS)} {v}'

    for _ in range(rng.randrange(3)):
        emit(f, expr(rng, (x, y)))
    family = rng.randrange(6)
    if family == 0:  # literal evaluation and subsequent uses
        emit(a, binary(pick(VALUES), pick(VALUES)))
        emit(b, binary(a, pick(VALUES)))
        result = b
    elif family == 1:  # constant definition, optionally overwritten
        emit(a, pick(VALUES))
        emit(b, binary(a, x))
        if rng.random() < .5:
            emit(a, binary(x, y))
        result = binary(b, a)
    elif family == 2:  # identities, with both operand orders
        op = pick(OPS)
        identity = '1' if op == '*' else '0'
        u, v = rng.sample([identity, x], 2)
        emit(a, f'{u} {op} {v}')
        emit(b, f'{a} * 1')
        result = b
    elif family == 3:  # reuse, with/without a write to a dependency or result
        emit(a, binary(x, y))
        emit(b, binary(y, pick(('2','3','5'))))
        shared = binary(a, b)
        emit(c, shared)
        if rng.random() < .5:
            emit(pick((a, b, c)), binary(y, x))
        emit(d, shared)
        result = binary(c, d)
    elif family == 4:  # live recurrence interleaved with unused definitions
        emit(a, binary(x, y))
        emit(b, binary(a, y))
        emit(a, binary(a, x))
        emit(b, binary(y, a))
        result = a
    else:  # copy and source lifetime
        emit(a, binary(x, y))
        emit(b, a)
        emit(c, b)
        if rng.random() < .5:
            emit(a, binary(y, x))
        result = binary(c, a)
    if rng.random() < .6:
        emit(e, result)
        result = binary(e, pick((x, y, '1')))
    return '\n'.join([*rows, 'return ' + result])
