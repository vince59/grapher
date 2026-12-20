"""Algèbre de Boole : et, ou, oux (ou exclusif), non, et les décalages << et >>.

- ``et(a, b)``, ``ou(a, b)``, ``oux(a, b)`` agissent chiffre binaire par chiffre binaire sur
  des entiers positifs ou nuls : et(12, 10) = 8 (1100 ET 1010 = 1000). Sur 0 et 1 (faux et
  vrai), ce sont les opérations logiques.
- ``non(a)`` n'accepte que 0 et 1 : sur un entier, « inverser tous les chiffres » n'aurait
  pas de fin (les zéros à gauche sont infinis).
- ``a << n`` et ``a >> n`` décalent les chiffres binaires de n crans : a × 2^n, et la partie
  entière de a / 2^n. ``a`` peut être un décimal (2,5 = 10,1 en binaire, 2,5 << 1 = 101 = 5),
  ``n`` est un entier positif ou nul. Python les connaît pour les entiers ; install() les
  étend aux expressions (x << 2), pour les tracer.

Ces fonctions restent symboliques tant qu'un argument n'est pas un nombre (et(x, 5)) ; avec
des nombres, elles se calculent, ou lèvent LogicError (un message en français).
"""

from __future__ import annotations

import math
import operator

import sympy as sp
from sympy.core.expr import Expr
from sympy.core.numbers import Integer


class LogicError(ValueError):
    """Argument refusé : ``name`` est la fonction (ou l'opérateur) à souligner."""

    def __init__(self, message: str, name: str):
        super().__init__(message)
        self.name = name


def _natural(value, name: str, usage: str):
    """L'entier positif ou nul ``value`` ; None s'il n'est pas encore un nombre (x)."""
    if not getattr(value, "is_number", False):
        return None
    if value.is_Integer and value >= 0:
        return int(value)
    if value.is_Float and value >= 0 and float(value).is_integer():
        return int(value)
    raise LogicError(f"{name} : des entiers positifs ou nuls, ex. {usage}", name)


class _Bitwise(sp.Function):
    """et, ou, oux : une opération chiffre binaire par chiffre binaire."""

    nargs = 2
    _op = None
    _usage = ""

    @classmethod
    def eval(cls, a, b):
        name = cls.__name__
        left, right = _natural(a, name, cls._usage), _natural(b, name, cls._usage)
        if left is not None and right is not None:
            return sp.Integer(cls._op(left, right))
        return None


class et(_Bitwise):          # noqa: N801 (nom du langage)
    _op = staticmethod(operator.and_)
    _usage = "et(12, 10) = 8"


class ou(_Bitwise):          # noqa: N801
    _op = staticmethod(operator.or_)
    _usage = "ou(12, 10) = 14"


class oux(_Bitwise):         # noqa: N801
    _op = staticmethod(operator.xor)
    _usage = "oux(12, 10) = 6"


class non(sp.Function):      # noqa: N801
    nargs = 1

    @classmethod
    def eval(cls, a):
        if not getattr(a, "is_number", False):
            return None
        if a in (0, 1):
            return sp.Integer(1 - int(a))
        raise LogicError("non : seulement 0 (faux) ou 1 (vrai) ; pour un nombre, inverser "
                         "tous ses chiffres binaires n'aurait pas de fin", "non")


class _Shift(sp.Function):
    nargs = 2
    _symbol = ""

    @classmethod
    def eval(cls, a, n):
        try:
            count = _natural(n, cls._symbol, "")
        except LogicError:
            raise LogicError(f"{cls._symbol} : le nombre de crans est un entier positif ou nul, "
                             f"ex. 3 {cls._symbol} 2", cls._symbol) from None
        if count is None or not getattr(a, "is_number", False):
            return None
        if a.is_real is not True:
            raise LogicError(f"{cls._symbol} : un nombre réel, pas un complexe", cls._symbol)
        return cls._shift(a, sp.Integer(2) ** count)

    def _sympystr(self, printer):
        a, n = (printer.parenthesize(arg, 100) for arg in self.args)   # toujours entre ( )
        return f"({a} {self._symbol} {n})"


class DecaleGauche(_Shift):
    _symbol = "<<"
    _shift = staticmethod(lambda a, power: a * power)


class DecaleDroite(_Shift):
    _symbol = ">>"
    _shift = staticmethod(lambda a, power: sp.floor(a / power))


LOGIC_FUNCTIONS = {"et": et, "ou": ou, "oux": oux, "non": non}


# ---------------------------------------------------------------------------- calcul numérique
def _natural_point(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return int(number) if number >= 0 and number.is_integer() else None


def _binary_point(op):
    def point(a, b):
        left, right = _natural_point(a), _natural_point(b)
        if left is None or right is None:
            return math.nan
        try:
            return float(op(left, right))
        except OverflowError:
            return math.inf
    return point


def _shift_point(shift):
    def point(a, n):
        count = _natural_point(n)
        try:
            return math.nan if count is None else float(shift(float(a), 2.0 ** count))
        except (OverflowError, TypeError, ValueError):
            return math.nan
    return point


def _non_point(a):
    return {0.0: 1.0, 1.0: 0.0}.get(float(a), math.nan)


# Pour lambdify_numpy : (classe SymPy, nom, fonction d'un point, nombre d'arguments).
NUMERIC = [
    (et, "et", _binary_point(operator.and_), 2),
    (ou, "ou", _binary_point(operator.or_), 2),
    (oux, "oux", _binary_point(operator.xor), 2),
    (non, "non", _non_point, 1),
    (DecaleGauche, "decale_gauche", _shift_point(lambda a, power: a * power), 2),
    (DecaleDroite, "decale_droite", _shift_point(lambda a, power: math.floor(a / power)), 2),
]


# ---------------------------------------------------------------------------- << et >>
def install() -> None:
    """x << 2, 2.5 >> 1 : les décalages passent par DecaleGauche / DecaleDroite (une seule fois)."""
    if getattr(Expr, "_grapher_shifts", False):
        return
    for cls in (Expr, Integer):
        cls.__lshift__ = lambda a, n: DecaleGauche(a, n)
        cls.__rshift__ = lambda a, n: DecaleDroite(a, n)
        cls.__rlshift__ = lambda n, a: DecaleGauche(a, n)
        cls.__rrshift__ = lambda n, a: DecaleDroite(a, n)
    Expr._grapher_shifts = True
