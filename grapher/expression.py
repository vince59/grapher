"""Transforme une formule texte en fonction NumPy vectorisée.

Exemples acceptés :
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

CONSTANTS: dict[str, sp.Expr] = {"pi": sp.pi, "π": sp.pi, "e": sp.E}

FUNCTIONS: dict[str, object] = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "exp": sp.exp, "log": sp.log, "ln": sp.log,
    "sqrt": sp.sqrt, "abs": sp.Abs,
    "floor": sp.floor, "ceil": sp.ceiling,
}

CALL = re.compile(r"\b([^\W\d]\w*)'*\s*\(")   # « f( » ou « f'( » -> f
PRIME = re.compile(r"\b([^\W\d]\w*)('+)")      # f', f''…


class ExpressionError(ValueError):
    """Le texte saisi n'est pas une expression valide."""


def _clean(expr: sp.Expr) -> sp.Expr:
    """Dérivées que NumPy ne sait pas calculer -> 0.

    La dérivée de floor / ceil est nulle partout sauf aux sauts, que SymPy
    laisse sous forme Derivative(…) ou DiracDelta.
    """
    return expr.replace(lambda e: isinstance(e, (sp.Derivative, sp.DiracDelta)),
                        lambda e: sp.S.Zero)


def derive(expr, *spec):
    """derive(formule, x) ; derive(formule, x, 2) ; derive(formule, x, y)…"""
    usage = "derive(formule, x), derive(formule, x, 2) ou derive(formule, x, y)"
    if not spec:
        raise ExpressionError(f"derive : indiquez la variable, ex. {usage}")
    args = []
    for item in spec:
        if item in (X, Y):
            args.append(item)
        elif isinstance(item, (int, sp.Integer)) and int(item) >= 1 and args:
            args.append(int(item))
        else:
            raise ExpressionError(f"derive : « {item} » n'est pas accepté, écrivez {usage}")
    return _clean(sp.diff(sp.sympify(expr), *args))


SPECIAL_FUNCTIONS: dict[str, object] = {"derive": derive}

_NAMES = {**VARIABLES, **CONSTANTS, **FUNCTIONS, **SPECIAL_FUNCTIONS}


def derivative(function: sp.Lambda, order: int, name: str = "f") -> sp.Lambda:
    """Dérivée d'ordre ``order`` d'une fonction d'une variable : f -> f'."""
    if len(function.variables) != 1:
        primed = name + "'" * order
        raise ExpressionError(
            f"« {primed} » : {name} a deux variables, précisez laquelle "
            f"avec derive({name}(x, y), x)"
        )
    (var,) = function.variables
    return sp.Lambda(var, _clean(sp.diff(function.expr, var, order)))


def format_formula(expr: sp.Expr) -> str:
    """Écrit une expression SymPy dans la syntaxe de Grapher : 3*x**2/4 -> 3x^2/4."""
    text = sp.sstr(expr)
    text = text.replace("**", "^")
    text = re.sub(r"\bE\b", "e", text)
    text = re.sub(r"\bAbs\(", "abs(", text)
    text = re.sub(r"\bceiling\(", "ceil(", text)
    # 3*x -> 3x, 2*pi -> 2pi, 2*sin(x) -> 2 sin(x) : multiplication implicite après
    # un coefficient (pas après un exposant ou un dénominateur : x^2*cos(x) reste tel quel).
    def implicit(match: re.Match) -> str:
        rest = match.string[match.end():]
        spaced = re.match(r"[^\W\d]\w*\(|e\b", rest)   # fonction, ou e (≠ notation 2e3)
        return match.group(1) + (" " if spaced else "")

    text = re.sub(r"(?<![\w.^/])(\d+(?:\.\d+)?)\*(?=[^\W\d]|\()", implicit, text)
    return text


def _expand_primes(source: str, functions: Mapping[str, sp.Lambda], names: dict) -> str:
    """Remplace f', f''… par des fonctions dérivées (noms internes f__d1, f__d2…)."""

    def replace(match: re.Match) -> str:
        name, order = match.group(1), len(match.group(2))
        if name in FUNCTIONS or name in SPECIAL_FUNCTIONS:
            raise ExpressionError(
                f"« {name}' » : la notation prime s'applique à vos fonctions ; "
                f"écrivez derive({name}(x), x)"
            )
        if name not in functions:
            raise ExpressionError(f"fonction inconnue : {name}")
        internal = f"{name}__d{order}"
        names[internal] = derivative(functions[name], order, name)
        return internal

    return PRIME.sub(replace, source)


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


def _arguments(nargs: sp.FiniteSet) -> str:
    count = min(nargs)
    return f"{count} argument{'s' if count > 1 else ''}"


def as_function(expression: Expression) -> sp.Lambda:
    """Rend une expression appelable dans d'autres formules : f(2x), f(x) + g(x)…"""
    return sp.Lambda((X, Y) if expression.is_surface else (X,), expression.expr)


def parse_constant(
    text: str,
    name: str,
    functions: Mapping[str, sp.Lambda] | None = None,
    constants: Mapping[str, sp.Expr] | None = None,
) -> sp.Expr:
    """Valeur d'une variable « nom = formule » : un nombre réel, sans x ni y."""
    source = text.strip()
    expr = parse(source, ("x", "y"), functions, constants).expr
    if expr.free_symbols:
        params = "x, y" if Y in expr.free_symbols else "x"
        depends = ", ".join(sorted(str(s) for s in expr.free_symbols))
        raise ExpressionError(
            f"« {name} » dépend de {depends} : pour une fonction, écrivez {name}({params}) = {source}"
        )
    try:
        value = complex(sp.N(expr))
    except (TypeError, ValueError):
        value = complex("nan")
    if not np.isfinite(value) or abs(value.imag) > 1e-12:
        raise ExpressionError(f"« {name} » n'a pas de valeur réelle : {source}")
    return expr


def format_value(value: sp.Expr) -> str:
    """« 2pi ≈ 6.28319 » ; les entiers et décimaux restent tels quels."""
    exact = format_formula(value)
    if value.is_Integer or value.is_Float:
        return exact
    return f"{exact} ≈ {float(sp.N(value)):.6g}"


def parse(
    text: str,
    variables: Sequence[str] | None = None,
    functions: Mapping[str, sp.Lambda] | None = None,
    constants: Mapping[str, sp.Expr] | None = None,
) -> Expression:
    """Analyse une formule.

    ``variables`` vaut ("x",) ou ("x", "y") quand la fonction est déclarée
    explicitement (``f(x, y) = …``). Sinon, le type est déduit de la formule
    et une partie gauche ``y =`` / ``z =`` est acceptée.

    ``functions`` : fonctions définies plus haut par l'utilisateur, utilisables
    dans la formule (voir ``as_function``). ``constants`` : variables définies
    plus haut (``a = 2``), remplacées par leur valeur exacte.
    """
    source = text.strip()
    force_surface = False

    if variables is None and "=" in source:
        left, _, right = source.partition("=")
        left = left.strip().lower()
        if left not in ("y", "z"):
            raise ExpressionError(f"partie gauche non reconnue : « {left} »")
        force_surface = left == "z"
        source = right.strip()

    if not source:
        raise ExpressionError("expression vide")

    functions = dict(functions or {})
    names = {**_NAMES, **(constants or {}), **functions}

    # Sans ce contrôle, SymPy lirait « foo(x) » comme f*o*o*(x).
    called = {m.group(1) for m in CALL.finditer(source)}
    unknown_calls = sorted(called - names.keys())
    if unknown_calls:
        raise ExpressionError(f"fonction inconnue : {', '.join(unknown_calls)}")

    source = _expand_primes(source, functions, names)

    try:
        expr = parse_expr(source, local_dict=names, transformations=_TRANSFORMS)
    except ExpressionError:
        raise  # message précis venant de derive(…)
    except BadArgumentsError as exc:
        expected = ", ".join(
            f"{name} attend {_arguments(functions[name].nargs)}"
            for name in sorted(called & functions.keys())
        )
        raise ExpressionError(f"nombre d'arguments incorrect ({expected})") from exc
    except Exception as exc:  # SyntaxError, TypeError, TokenError…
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

    # Conversion en NumPy et essai de calcul : détecte ce que NumPy ne sait pas
    # évaluer (fonctions SymPy sans équivalent, infini complexe de 1/0…).
    try:
        func = sp.lambdify((X, Y) if is_surface else (X,), expr, modules="numpy")
        expression = Expression(text=text, expr=expr, is_surface=is_surface, _func=func)
        sample = np.linspace(-1.0, 1.0, 3)
        expression.evaluate(sample, sample if is_surface else None)
    except Exception as exc:
        raise ExpressionError(f"impossible de calculer : {source}") from exc
    return expression
