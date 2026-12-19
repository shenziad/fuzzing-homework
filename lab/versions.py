"""Single-change teaching versions. Neither generators nor clean optimizer read these."""
import ast
from pathlib import Path
from . import optimizer

SOURCE = Path(optimizer.__file__).read_text(encoding='utf-8')
CHANGES = {
    'M1': ('n = a - b', 'n = b - a'),
    'M2': ('facts.pop(dst, None)', 'if not isinstance(facts.get(dst), int):\n        facts.pop(dst, None)'),
    'M3': ("if op == '+' and a == 0:", "if op in ('+', '-') and a == 0:"),
    'M4': (' or dst == key[2]', ''),
    'M5': ('live.discard(dst)\n        for operand in (expr[0], expr[2]):\n            if isinstance(operand, str):\n                live.add(operand)',
           'for operand in (expr[0], expr[2]):\n            if isinstance(operand, str):\n                live.add(operand)\n        live.discard(dst)'),
    'M6': ('if value == dst:', 'if False:'),
}


def build(name):
    old, new = CHANGES[name]
    if SOURCE.count(old) != 1:
        raise RuntimeError(f'outdated patch {name}')
    namespace = {}
    exec(compile(SOURCE.replace(old, new), f'<{name}>', 'exec'), namespace)
    return namespace['optimize']


class Probe(ast.NodeTransformer):
    """Count executed statement lines and the two outcomes of every if/elif."""
    def __init__(self):
        self.lines = set()
        self.arms = set()

    def visit(self, node):
        node = super().visit(node)
        if isinstance(node, ast.stmt) and not isinstance(node, ast.FunctionDef):
            self.lines.add(node.lineno)
            probe = ast.parse(f'_lines.add({node.lineno})').body[0]
            return [probe, node]
        return node

    def visit_If(self, node):
        self.generic_visit(node)
        self.arms.update([(node.lineno, True), (node.lineno, False)])
        node.test = ast.Call(ast.Name('_branch', ast.Load()), [ast.Constant(node.lineno), node.test], [])
        return node


def instrument():
    tree = ast.parse(SOURCE)
    probe = Probe()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            probe.visit(node)
    lines, arms = set(), set()

    def branch(line, value):
        arms.add((line, bool(value)))
        return value

    ns = dict(_lines=lines, _branch=branch)
    exec(compile(ast.fix_missing_locations(tree), '<coverage>', 'exec'), ns)
    return ns['optimize'], lines, arms, probe.lines, probe.arms
