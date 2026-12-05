"""Transforme le texte saisi par l'utilisateur en fonction NumPy vectorisée.

Exemples acceptés :
    sin(x)            y = x^2 - 3x        2 sin(x) cos(x)
    z = sin(x) * cos(y)                   sqrt(x^2 + y^2)

Si l'expression contient la variable ``y`` (ou commence par ``z =``),
c'est une surface z = f(x, y) ; sinon c'est une courbe y = f(x).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

X, Y = sp.symbols("x y", real=True)

_TRANSFORMS = standard_transformations + (
    implicit_multiplication_application,  # "2x", "sin x"
    convert_xor,                          # "x^2" -> x**2
)

_NAMES: dict[str, object] = {
    "x": X,
    "y": Y,
    "pi": sp.pi,
    "e": sp.E,
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "exp": sp.exp, "log": sp.log, "ln": sp.log,
    "sqrt": sp.sqrt, "abs": sp.Abs,
    "floor": sp.floor, "ceil": sp.ceiling,
}


class ExpressionError(ValueError):
    """Le texte saisi n'est pas une expression valide."""


@dataclass(frozen=True)
class Expression:
    text: str
    expr: sp.Expr
    is_surface: bool
    _func: Callable[..., np.ndarray]

    def evaluate(self, x: np.ndarray, y: np.ndarray | None = None) -> np.ndarray:
        """Évalue la fonction. Les points non définis (log(-1), 1/0…) valent NaN."""
        if self.is_surface:
            if y is None:
                raise ValueError("une surface a besoin de x et de y")
            args, shape = (x, y), np.broadcast(x, y).shape
        else:
            args, shape = (x,), np.shape(x)

        with np.errstate(all="ignore"):
            out = np.asarray(self._func(*args))
            if np.iscomplexobj(out):
                out = np.where(np.abs(out.imag) < 1e-12, out.real, np.nan)
            out = np.broadcast_to(out.astype(float), shape).copy()
        out[~np.isfinite(out)] = np.nan
        return out


def parse(text: str) -> Expression:
    source = text.strip()
    force_surface = False

    # Accepte "y = ..." ou "z = ..." : on ne garde que la partie droite.
    if "=" in source:
        left, _, right = source.partition("=")
        left = left.strip().lower()
        if left not in ("y", "z", "f(x)", "f(x,y)", "f(x, y)"):
            raise ExpressionError(f"partie gauche non reconnue : « {left} »")
        force_surface = left in ("z", "f(x,y)", "f(x, y)")
        source = right.strip()

    if not source:
        raise ExpressionError("expression vide")

    try:
        expr = parse_expr(source, local_dict=dict(_NAMES), transformations=_TRANSFORMS)
    except Exception as exc:  # SyntaxError, TypeError, TokenError…
        raise ExpressionError(f"expression invalide : {source}") from exc

    if not isinstance(expr, sp.Expr):
        raise ExpressionError(f"expression invalide : {source}")

    unknown = sorted(str(s) for s in expr.free_symbols - {X, Y})
    if unknown:
        raise ExpressionError(f"variable inconnue : {', '.join(unknown)}")

    is_surface = force_surface or Y in expr.free_symbols
    variables = (X, Y) if is_surface else (X,)
    func = sp.lambdify(variables, expr, modules="numpy")
    return Expression(text=text, expr=expr, is_surface=is_surface, _func=func)
