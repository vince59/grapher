"""Transforme une formule texte en fonction NumPy vectorisÃ©e.

Exemples acceptÃ©s :
    sin(x)            y = x^2 - 3x        2 sin(x) cos(x)
    z = sin(x) * cos(y)                   sqrt(x^2 + y^2)

Si l'expression contient la variable ``y`` (ou commence par ``z =``),
c'est une surface z = f(x, y) ; sinon c'est une courbe y = f(x).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Mapping, Sequence

import numpy as np
import sympy as sp
from sympy.core.function import AppliedUndef, BadArgumentsError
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

VARIABLES: dict[str, sp.Symbol] = {"x": X, "y": Y}

CONSTANTS: dict[str, sp.Expr] = {"pi": sp.pi, "e": sp.E}

FUNCTIONS: dict[str, object] = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "exp": sp.exp, "log": sp.log, "ln": sp.log,
    "sqrt": sp.sqrt, "abs": sp.Abs,
    "floor": sp.floor, "ceil": sp.ceiling,
}

_NAMES = {**VARIABLES, **CONSTANTS, **FUNCTIONS}
CALL = re.compile(r"\b([A-Za-z_]\w*)\s*\(")


class ExpressionError(ValueError):
    """Le texte saisi n'est pas une expression valide."""


@dataclass(frozen=True)
class Expression:
    text: str
    expr: sp.Expr
    is_surface: bool
    _func: Callable[..., np.ndarray]

    def evaluate(self, x: np.ndarray, y: np.ndarray | None = None) -> np.ndarray:
        """Ã‰value la fonction. Les points non dÃ©finis (log(-1), 1/0â€¦) valent NaN."""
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


def _arguments(nargs: sp.FiniteSet) -> str:
    count = min(nargs)
    return f"{count} argument{'s' if count > 1 else ''}"


def as_function(expression: Expression) -> sp.Lambda:
    """Rend une expression appelable dans d'autres formules : f(2x), f(x) + g(x)â€¦"""
    return sp.Lambda((X, Y) if expression.is_surface else (X,), expression.expr)


def parse(
    text: str,
    variables: Sequence[str] | None = None,
    functions: Mapping[str, sp.Lambda] | None = None,
) -> Expression:
    """Analyse une formule.

    ``variables`` vaut ("x",) ou ("x", "y") quand la fonction est dÃ©clarÃ©e
    explicitement (``f(x, y) = â€¦``). Sinon, le type est dÃ©duit de la formule
    et une partie gauche ``y =`` / ``z =`` est acceptÃ©e.

    ``functions`` : fonctions dÃ©finies plus haut par l'utilisateur, utilisables
    dans la formule (voir ``as_function``).
    """
    source = text.strip()
    force_surface = False

    if variables is None and "=" in source:
        left, _, right = source.partition("=")
        left = left.strip().lower()
        if left not in ("y", "z"):
            raise ExpressionError(f"partie gauche non reconnue : Â« {left} Â»")
        force_surface = left == "z"
        source = right.strip()

    if not source:
        raise ExpressionError("expression vide")

    functions = dict(functions or {})
    names = {**_NAMES, **functions}

    # Sans ce contrÃ´le, SymPy lirait Â« foo(x) Â» comme f*o*o*(x).
    called = {m.group(1) for m in CALL.finditer(source)}
    unknown_calls = sorted(called - names.keys())
    if unknown_calls:
        raise ExpressionError(f"fonction inconnue : {', '.join(unknown_calls)}")

    try:
        expr = parse_expr(source, local_dict=names, transformations=_TRANSFORMS)
    except BadArgumentsError as exc:
        expected = ", ".join(
            f"{name} attend {_arguments(functions[name].nargs)}"
            for name in sorted(called & functions.keys())
        )
        raise ExpressionError(f"nombre d'arguments incorrect ({expected})") from exc
    except Exception as exc:  # SyntaxError, TypeError, TokenErrorâ€¦
        raise ExpressionError(f"expression invalide : {source}") from exc

    if not isinstance(expr, sp.Expr):
        raise ExpressionError(f"expression invalide : {source}")

    undefined = sorted({f.func.__name__ for f in expr.atoms(AppliedUndef)})
    if undefined:
        raise ExpressionError(f"fonction inconnue : {', '.join(undefined)}")

    if variables is None:
        allowed = {X, Y}
        is_surface = force_surface or Y in expr.free_symbols
    else:
        allowed = {VARIABLES[v] for v in variables}
        is_surface = "y" in variables

    unknown = sorted(str(s) for s in expr.free_symbols - allowed)
    if unknown:
        raise ExpressionError(f"variable inconnue : {', '.join(unknown)}")

    func = sp.lambdify((X, Y) if is_surface else (X,), expr, modules="numpy")
    expression = Expression(text=text, expr=expr, is_surface=is_surface, _func=func)

    # Essai de calcul : dÃ©tecte les fonctions SymPy que NumPy ne sait pas Ã©valuer.
    try:
        sample = np.linspace(-1.0, 1.0, 3)
        expression.evaluate(sample, sample if is_surface else None)
    except Exception as exc:
        raise ExpressionError(f"impossible de calculer : {source}") from exc
    return expression
