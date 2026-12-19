"""The three baseline samplers. All use the same upper bound of 12 assignments."""
from pathlib import Path
from .ir import MIN, MAX

LOCALS = tuple('abcdef')
VALUES = ('0', '1', '-1', '2', '3', '5', str(MIN), str(MAX))
OPS = ('+', '-', '*')
LIMIT = 12
SEEDS = tuple(p.read_text().strip().splitlines() for p in
              sorted((Path(__file__).resolve().parents[1] / 'examples').glob('*.tac')))


def expr(rng, names):
    def one():
        return rng.choice(names) if rng.random() < .68 else rng.choice(VALUES)
    a = one()
    if rng.random() < .22:
        return a
    return f'{a} {rng.choice(OPS)} {one()}'


def random_input(rng):
    # Independent tokens in line slots. No symbol table, no rejection or retry.
    pool = ('x', 'y', *LOCALS)
    rows = [f'{rng.choice(LOCALS)} = {expr(rng, pool)}' for _ in range(rng.randint(1, LIMIT))]
    rows.append('return ' + expr(rng, pool))
    i = rng.randrange(len(rows))
    tokens = rows[i].split()
    tokens[rng.randrange(len(tokens))] = rng.choice((*pool, *VALUES, *OPS, '=', 'return'))
    rows[i] = ' '.join(tokens)
    return '\n'.join(rows)


def mutation(rng):
    rows = list(rng.choice(SEEDS))
    for _ in range(rng.randint(1, 4)):
        i = rng.randrange(len(rows)-1)
        mode = rng.randrange(5)
        if mode == 0 and len(rows) > 2:
            rows.pop(i)
        elif mode == 1 and len(rows) <= LIMIT:
            rows.insert(rng.randrange(len(rows)), rows[i])
        elif mode == 2:
            j = rng.randrange(len(rows)-1)
            rows[i], rows[j] = rows[j], rows[i]
        else:
            j = rng.randrange(len(rows))
            tokens = rows[j].split()
            k = rng.choice([n for n, t in enumerate(tokens) if t not in ('=', 'return')])
            t = tokens[k]
            family = OPS if t in OPS else (LOCALS if k == 0 else (*LOCALS, 'x', 'y', *VALUES))
            tokens[k] = rng.choice([v for v in family if v != t])
            rows[j] = ' '.join(tokens)
    return '\n'.join(rows)


def grammar(rng):
    names = ['x', 'y']
    rows = []
    for _ in range(rng.randint(1, LIMIT)):
        dst = rng.choice(LOCALS)
        rows.append(f'{dst} = {expr(rng, names)}')
        if dst not in names:
            names.append(dst)
    return '\n'.join([*rows, 'return ' + expr(rng, names)])


BASE = {'A': random_input, 'B': mutation, 'C': grammar}
