from .ir import MIN, MAX, execute, validate, Invalid, render

POINTS = ((0, 0), (1, -1), (-1, 1), (2, 3), (7, 7), (MIN, -1),
          (MAX, 1), (MIN, MAX), (0, MIN), (MAX, MAX), (-13, 31), (65536, 65536))


def observe(rows, points=POINTS):
    return tuple(execute(rows, *p) for p in points)


def compare(expected, candidate, points=POINTS):
    try:
        validate(candidate)
    except Invalid as error:
        return dict(kind='invalid_output', reason=str(error), after=render(candidate))
    actual = observe(candidate, points)
    for p, want, got in zip(points, expected, actual, strict=True):
        if want != got:
            return dict(kind='value', input=p, expected=want, actual=got, after=render(candidate))
    return None
