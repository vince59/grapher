"""Comparaisons et fonctions par morceaux.

- Une comparaison vaut 1 (vrai) ou 0 (faux), comme en algèbre de Boole : (x > 0) est une
  marche, 5 (x > 0) une marche de hauteur 5. Opérateurs : < > <= >= == != ; 0 < x < 1
  s'enchaîne comme en mathématiques.
- ``si(condition, valeur, sinon)`` choisit la valeur selon la condition. Plusieurs cas
  s'enchaînent : si(x < 0, 0, x < 1, 5, 0). Sans « sinon », la fonction n'est pas définie
  ailleurs (la courbe n'y est pas tracée).

Les comparaisons sont réécrites au niveau des jetons Python (``comparisons``) en
__compare(a, '<', b) : Python, lui, les évaluerait en vrai/faux (==) ou planterait (0 < x < 1).
Les deux donnent un ``Piecewise`` SymPy : dérivées, intégrales et tracé fonctionnent tels quels.
"""

from __future__ import annotations

from tokenize import NAME, OP, STRING

import sympy as sp
from sympy.printing.precedence import precedence
from sympy.printing.str import StrPrinter

from grapher.matrix import is_matrix

COMPARE = "__compare"
OPERATORS = {"<": sp.Lt, ">": sp.Gt, "<=": sp.Le, ">=": sp.Ge, "==": sp.Eq, "!=": sp.Ne}
SI_USAGE = "si(x < 0, -x, x)"


class ConditionError(ValueError):
    """Comparaison ou si(…) refusé : ``name`` est l'opérateur ou la fonction à souligner."""

    def __init__(self, message: str, name: str):
        super().__init__(message)
        self.name = name


# ---------------------------------------------------------------------------- calcul
def _indicator(condition) -> sp.Expr:
    return sp.Piecewise((1, condition), (0, True))


def compare(*args) -> sp.Expr:
    """__compare(a, '<', b, '<', c) : 1 si a < b < c, sinon 0."""
    operands, operators = args[0::2], args[1::2]
    relations = []
    for left, op, right in zip(operands, operators, operands[1:]):
        if is_matrix(left) or is_matrix(right):
            raise ConditionError(f"{op} : on compare des nombres, pas des matrices", op)
        try:
            relations.append(OPERATORS[op](left, right))
        except TypeError:
            raise ConditionError(f"{op} : un complexe n'est ni plus grand ni plus petit qu'un "
                                 f"autre nombre ; comparez abs(z) ou re(z)", op) from None
    return _indicator(sp.And(*relations))


def condition_of(value) -> sp.Basic:
    """La condition que représente ``value`` : (x > 0) -> x > 0 ; un nombre -> vrai s'il
    n'est pas nul ; et(x > 0, x < 1) -> différent de 0."""
    if isinstance(value, sp.Piecewise) and len(value.args) == 2 \
            and value.args[0].expr == 1 and value.args[1] == (0, True):
        return value.args[0].cond
    if is_matrix(value):
        raise ConditionError("si : la condition est un nombre ou une comparaison, pas une "
                             "matrice", "si")
    if value.is_number:
        if value.is_real is False:
            raise ConditionError("si : la condition est une comparaison, ex. " + SI_USAGE, "si")
        return sp.true if value != 0 else sp.false
    return sp.Ne(value, 0)


def si(*args) -> sp.Expr:
    """si(c1, v1, c2, v2, …, sinon) : la valeur du premier cas vrai."""
    if len(args) < 2:
        raise ConditionError(f"si : écrivez si(condition, valeur si vrai, valeur sinon), "
                             f"ex. {SI_USAGE}", "si")
    pairs = len(args) - len(args) % 2
    default = args[-1] if len(args) % 2 else sp.nan   # pas de « sinon » : non défini
    pieces = []
    for condition, value in zip(args[0:pairs:2], args[1:pairs:2]):
        if is_matrix(value):
            raise ConditionError("si : les valeurs sont des nombres, pas des matrices", "si")
        pieces.append((value, condition_of(condition)))
    if is_matrix(default):
        raise ConditionError("si : les valeurs sont des nombres, pas des matrices", "si")
    return sp.Piecewise(*pieces, (default, True))


# ---------------------------------------------------------------------------- jetons
def _rewrite_segment(segment: list) -> list:
    """a < b <= c (jetons) -> __compare((a), '<', (b), '<=', (c))."""
    cuts = [i for i, (kind, value) in enumerate(segment)
            if kind == OP and value in OPERATORS]
    if not cuts:
        return segment
    out = [(NAME, COMPARE), (OP, "(")]
    start = 0
    for cut in cuts:
        out += [(OP, "("), *segment[start:cut], (OP, ")"), (OP, ","),
                (STRING, repr(segment[cut][1])), (OP, ",")]
        start = cut + 1
    out += [(OP, "("), *segment[start:], (OP, ")"), (OP, ")")]
    return out


def comparisons(tokens, local_dict, global_dict):
    """Transformation SymPy : chaque comparaison devient un appel à __compare, à l'intérieur
    de chaque parenthèse et de chaque argument (les comparaisons passent après + - * /)."""
    frames = [[[]]]   # pile de niveaux ; chaque niveau : liste de morceaux séparés par ,
    for token in tokens:
        kind, value = token[0], token[1]
        if kind == OP and value in "([":
            frames[-1][-1].append(token)
            frames.append([[]])
        elif kind == OP and value in ")]" and len(frames) > 1:
            inner = frames.pop()
            joined = []
            for n, segment in enumerate(inner):
                joined += ([(OP, ",")] if n else []) + _rewrite_segment(segment)
            frames[-1][-1] += [*joined, token]
        elif kind == OP and value == "," and len(frames) > 1:
            frames[-1].append([])
        else:
            frames[-1][-1].append(token)
    while len(frames) > 1:   # parenthèse non fermée : on laisse Python le signaler
        inner = frames.pop()
        frames[-1][-1] += [t for segment in inner for t in segment]
    top = frames[0]
    result = []
    for n, segment in enumerate(top):
        result += ([(OP, ",")] if n else []) + _rewrite_segment(segment)
    return result


# ---------------------------------------------------------------------------- écriture
class GrapherPrinter(StrPrinter):
    """Comme sstr, mais les comparaisons et si(…) s'écrivent dans la syntaxe de Grapher."""

    def _print_Function(self, expr):
        # Solution d'une équation différentielle : y__ode1(x) s'écrit y'(x).
        if hasattr(expr.func, "ode_name"):
            args = ", ".join(self._print(a) for a in expr.args)
            return f"{expr.func.ode_name}{chr(39) * expr.func.ode_order}({args})"
        return super()._print_Function(expr)

    def _print_Relational(self, expr):
        prec = precedence(expr)
        return (f"{self.parenthesize(expr.lhs, prec)} {expr.rel_op} "
                f"{self.parenthesize(expr.rhs, prec)}")

    def _print_And(self, expr):
        # 0 < x et x < 1 -> 0 < x < 1 quand les comparaisons s'enchaînent (SymPy range
        # 0 < x en x > 0 : on remet chaque comparaison dans le sens <).
        def ascending(r):
            if not r.is_Relational or r.rel_op not in ("<", "<=", ">", ">="):
                return None
            if r.rel_op in (">", ">="):
                return r.rhs, r.rel_op.replace(">", "<"), r.lhs
            return r.lhs, r.rel_op, r.rhs

        parts = [ascending(r) for r in expr.args]
        if len(parts) == 2 and None not in parts:
            for a, b in (parts, parts[::-1]):
                if a[2] == b[0]:
                    return (f"{self._print(a[0])} {a[1]} {self._print(a[2])} "
                            f"{b[1]} {self._print(b[2])}")
        return "et(" + ", ".join(f"({self._print(r)})" for r in expr.args) + ")"

    def _print_Or(self, expr):
        return "ou(" + ", ".join(f"({self._print(r)})" for r in expr.args) + ")"

    def _print_Not(self, expr):
        return f"non({self._print(expr.args[0])})"

    def _print_BooleanTrue(self, expr):
        return "1"

    def _print_BooleanFalse(self, expr):
        return "0"

    def _print_Sum(self, expr):
        (index, a, b), = expr.limits
        return f"somme({self._print(expr.function)}, {index}, {a}, {b})"

    def _print_Piecewise(self, expr):
        pieces = list(expr.args)
        if len(pieces) == 2 and pieces[0].expr == 1 and pieces[1] == (0, True):
            return f"({self._print(pieces[0].cond)})"
        out = []
        default = None
        if pieces and pieces[-1].cond == sp.true:
            default = pieces.pop().expr
        for value, condition in pieces:
            out += [self._print(condition), self._print(value)]
        if default is not None and default is not sp.nan:
            out.append(self._print(default))
        return "si(" + ", ".join(out) + ")"
