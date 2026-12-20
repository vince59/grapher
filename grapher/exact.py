"""Garde-fou du calcul exact : pas de nombres gigantesques.

SymPy calcule (1 + 1/10000)^10000 en fraction exacte : des dizaines de milliers de
chiffres, que Python refuse ensuite d'écrire (limite de 4300 chiffres), et pour
(1 + 1/10^9)^(10^9) des milliards de chiffres, qui saturent la mémoire. Au-delà
d'environ MAX_DIGITS chiffres, puissances, factorielles, combinaisons et arrangements
rendent donc une valeur approchée (calculée sur PRECISION chiffres, gardée sur SHOWN)
au lieu de la valeur exacte : 2^10 reste 1024, mais 2^100000 devient 9.99…e30102.
"""

from __future__ import annotations

import math

import sympy as sp
from sympy.core.numbers import Integer, Rational

MAX_DIGITS = 300    # au-delà : valeur approchée (NumPy ne dépasse pas 1.8e308)
PRECISION = 30                                      # chiffres du calcul
SHOWN = 15                                          # chiffres gardés dans le résultat
_MAX_BITS = int(MAX_DIGITS * math.log2(10))


def _too_big_power(base: Rational, expt) -> bool:
    """base^expt (expt entier) aurait-il plus de MAX_DIGITS chiffres ?"""
    if not isinstance(expt, Integer) or abs(base.p) <= 1 and base.q == 1:
        return False   # 0, 1, -1 : rien à craindre
    size = max(abs(base.p).bit_length(), base.q.bit_length())
    return abs(expt.p) * size > _MAX_BITS


def _guard_power(original):
    def _eval_power(self, expt):
        if _too_big_power(self, expt):
            return sp.Float(sp.Float(self, PRECISION) ** expt, SHOWN)
        return original(self, expt)
    _eval_power.__wrapped__ = original
    return _eval_power


def _gamma(value: int) -> sp.Float:
    return sp.gamma(sp.Float(value + 1, PRECISION))      # value! approché


# Pour chaque fonction de dénombrement : ln du résultat (ou None : rien à craindre) et
# valeur approchée, pour des arguments entiers n ≥ k ≥ 0.
_COUNTING = {
    sp.factorial: (lambda n: math.lgamma(n + 1),
                   lambda n: _gamma(n)),
    sp.binomial: (lambda n, k: math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1),
                  lambda n, k: _gamma(n) / (_gamma(k) * _gamma(n - k))),
    sp.FallingFactorial: (lambda n, k: math.lgamma(n + 1) - math.lgamma(n - k + 1),
                          lambda n, k: _gamma(n) / _gamma(n - k)),
}


def _countable(args) -> bool:
    return all(isinstance(a, Integer) for a in args) and (
        args[0].p >= 0 and (len(args) == 1 or 0 <= args[1].p <= args[0].p))


def _guard_counting(function, original):
    log_size, approx = _COUNTING[function]

    def eval(cls, *args):
        args = [sp.sympify(a) for a in args]
        if _countable(args):
            values = [int(a) for a in args]
            if log_size(*values) / math.log(2) > _MAX_BITS:
                return sp.Float(approx(*values), SHOWN)
        return original.__func__(cls, *args)
    eval._guarded = True
    return classmethod(eval)


def install() -> None:
    """Pose les garde-fous (une seule fois)."""
    for cls in (Rational, Integer):
        current = cls.__dict__["_eval_power"]
        if not hasattr(current, "__wrapped__"):
            cls._eval_power = _guard_power(current)
    for function in _COUNTING:
        current = function.__dict__["eval"]
        if not getattr(current.__func__, "_guarded", False):
            function.eval = _guard_counting(function, current)
