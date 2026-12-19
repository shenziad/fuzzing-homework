"""Straight-line TAC. An expression is (left, operator, right), or (atom, None, None)."""
import re

NAME = r'[A-Za-z_][A-Za-z_0-9]*'
ATOM = rf'(?:{NAME}|-?[0-9]+)'
LINE = re.compile(rf'(?:(return)\s+|({NAME})\s*=\s*)({ATOM})(?:\s*([+*-])\s*({ATOM}))?')
INPUTS = ('x', 'y')
MIN, MAX = -(1 << 31), (1 << 31) - 1


class Invalid(ValueError):
    pass


class Syntax(Invalid):
    pass


def wrap(n):
    return (n + 2**31) % 2**32 - 2**31


def atom(s):
    if s is None or re.fullmatch(NAME, s):
        return s
    try:
        return int(s)
    except ValueError as error:
        raise Invalid('integer too long') from error


def parse(src):
    rows = []
    for line in src.splitlines():
        if not line.strip():
            continue
        m = LINE.fullmatch(line.strip())
        if not m:
            raise Syntax(line)
        _, dst, a, op, b = m.groups()
        if 'return' in (dst, a, b):
            raise Syntax(line)
        rows.append((dst, (atom(a), op, atom(b))))
    if not rows or rows[-1][0] is not None or any(d is None for d, _ in rows[:-1]):
        raise Syntax('expected one final return')
    return tuple(rows)


def validate(rows):
    defined = set(INPUTS)
    if not rows or rows[-1][0] is not None:
        raise Invalid('missing return')
    for i, (dst, (a, op, b)) in enumerate(rows):
        if dst is None and i != len(rows)-1:
            raise Invalid('early return')
        if dst is not None and (dst in (*INPUTS, 'return') or not re.fullmatch(NAME, dst)):
            raise Invalid('illegal destination')
        if op not in (None, '+', '-', '*') or (op is None) != (b is None):
            raise Invalid('invalid expression')
        for v in (a,) if op is None else (a, b):
            if type(v) is int:
                if not MIN <= v <= MAX:
                    raise Invalid('literal outside i32')
            elif v not in defined:
                raise Invalid(f'undefined {v}')
        if dst is not None:
            defined.add(dst)
    return rows


def read(src):
    return validate(parse(src))


def render(rows):
    return '\n'.join(('return ' if dst is None else f'{dst} = ') +
                     (str(a) if op is None else f'{a} {op} {b}')
                     for dst, (a, op, b) in rows)


def execute(rows, x, y):
    env = dict(x=wrap(x), y=wrap(y))
    for dst, (a, op, b) in rows:
        value = env[a] if isinstance(a, str) else a
        if op is not None:
            rhs = env[b] if isinstance(b, str) else b
            if op == '+':
                value += rhs
            elif op == '-':
                value -= rhs
            elif op == '*':
                value *= rhs
            else:
                raise Invalid('operator')
            value = wrap(value)
        if dst is None:
            return value
        env[dst] = value
    raise Invalid('missing return')
