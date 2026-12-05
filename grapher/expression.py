"""Transforme une formule texte en fonction NumPy vectorisée.

Exemples acceptés :
    sin(x)            y = x^2 - 3x        2 sin(x) cos(x)
    z = sin(x) * cos(y)                   sqrt(x^2 + y^2)

Si l'expression contient la variable ``y`` (ou commence par ``z =``),
c'est une surface z = f(x, y) ; sinon c'est une courbe y = f(x).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Callable, Mapping, Sequence

import numpy as np
import sympy as sp
from sympy.core.function import AppliedUndef, BadArgumentsError
from grapher.units import rewrite_units
from grapher.matrix import (
    MATRIX_FUNCTIONS,
    MatrixSyntaxError,
    format_matrix,
    function_on_matrix,
    internal_functions,
    is_matrix,
    matrix_error_message,
    mixing_error,
    rewrite_brackets,
)
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

X, Y, T = sp.symbols("x y t", real=True)   # T : le temps des animations

_TRANSFORMS = standard_transformations + (
    implicit_multiplication_application,  # "2x", "sin x"
    convert_xor,                          # "x^2" -> x**2
)

VARIABLES: dict[str, sp.Symbol] = {"x": X, "y": Y, "t": T}

# Paramètres acceptés pour une fonction : courbe, surface, courbe animée.
SIGNATURES: tuple[tuple[str, ...], ...] = (("x",), ("x", "y"), ("x", "t"), ("t",))

CONSTANTS: dict[str, sp.Expr] = {"pi": sp.pi, "π": sp.pi, "e": sp.E}

FUNCTIONS: dict[str, object] = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "exp": sp.exp, "log": sp.log, "ln": sp.log,
    "sqrt": sp.sqrt, "abs": sp.Abs,
    "floor": sp.floor, "ceil": sp.ceiling,
    **MATRIX_FUNCTIONS,   # det, inv, transpose, identite, norme
}

CALL = re.compile(r"\b([^\W\d]\w*)'*\s*\(")   # « f( » ou « f'( » -> f
PRIME = re.compile(r"\b([^\W\d]\w*)('+)")      # f', f''…


class ExpressionError(ValueError):
    """Le texte saisi n'est pas une expression valide.

    ``span`` : (début, fin) de la partie fautive dans le texte analysé, pour la
    souligner dans l'éditeur ; None si l'erreur ne se localise pas.
    """

    def __init__(self, message: str, span: tuple[int, int] | None = None):
        super().__init__(message)
        self.span = span

    def shifted(self, offset: int) -> "ExpressionError":
        """Décale la position (formule extraite d'une ligne -> colonne dans la ligne)."""
        if self.span is not None:
            self.span = (self.span[0] + offset, self.span[1] + offset)
        return self


def name_span(source: str, name: str) -> tuple[int, int] | None:
    """Position du nom ``name`` (mot entier) dans ``source``."""
    match = re.search(rf"(?<![^\W\d]){re.escape(name)}(?!\w)", source)
    return match.span() if match else None


# Caractères permis dans une formule : lettres (tout alphabet), chiffres 0-9, _, espaces
# et opérateurs. « ² » n'en fait pas partie (Python le range parmi les caractères de mot).
_OPERATOR_CHARS = set("0123456789_+-*/^().,'[]; \t")


def _allowed_char(char: str) -> bool:
    return char.isalpha() or char in _OPERATOR_CHARS
_CHAR_HINTS = {
    "·": "utilisez * pour multiplier", "×": "utilisez * pour multiplier",
    "÷": "utilisez / pour diviser", "−": "utilisez - pour soustraire",
    "–": "utilisez - pour soustraire", "²": "utilisez ^2", "³": "utilisez ^3",
    "{": "utilisez des parenthèses ( )", "}": "utilisez des parenthèses ( )",
    "=": "une formule ne contient qu'un seul =",
}


def variant_message(char: str) -> str | None:
    """« ϖ » (variante de π), « ϕ », « ϑ »… : Python lit ces lettres comme leur forme
    usuelle (ϖ_a devient π_a), d'où des résultats faux ou incompréhensibles."""
    usual = unicodedata.normalize("NFKC", char)
    if char.isalpha() and usual != char:
        return (f"« {char} » est une variante de « {usual} » : le programme les confond, "
                f"écrivez « {usual} » ou choisissez une autre lettre")
    return None


def _check_characters(source: str) -> None:
    """Caractère inconnu, parenthèse non fermée ou en trop : erreur localisée."""
    for i, char in enumerate(source):
        if message := variant_message(char):
            raise ExpressionError(message, (i, i + 1))
        if not _allowed_char(char):
            hint = _CHAR_HINTS.get(char, "caractère non accepté dans une formule")
            raise ExpressionError(f"caractère « {char} » non reconnu : {hint}", (i, i + 1))
    names = {"(": ("parenthèse « ( »", "e"), "[": ("crochet « [ »", "")}
    pairs = {")": "(", "]": "["}
    opened: list[int] = []
    for i, char in enumerate(source):
        if char in "([":
            opened.append(i)
        elif char in ")]":
            if not opened or source[opened[-1]] != pairs[char]:
                what = "parenthèse" if char == ")" else "crochet"
                if opened:
                    what, agree = names[source[opened[-1]]]
                    raise ExpressionError(f"{what} fermé{agree} par « {char} »",
                                          (opened[-1], i + 1))
                raise ExpressionError(f"{what} « {char} » sans « {pairs[char]} » correspondant",
                                      (i, i + 1))
            opened.pop()
    if opened:
        what, agree = names[source[opened[-1]]]
        raise ExpressionError(f"{what} jamais fermé{agree}", (opened[-1], opened[-1] + 1))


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
        if item in (X, Y, T):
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
        params = ", ".join(str(v) for v in function.variables)
        raise ExpressionError(
            f"« {primed} » : {name} a deux variables, précisez laquelle "
            f"avec derive({name}({params}), x)"
        )
    (var,) = function.variables
    return sp.Lambda(var, _clean(sp.diff(function.expr, var, order)))


def format_formula(expr: sp.Expr) -> str:
    """Écrit une expression SymPy dans la syntaxe de Grapher : 3*x**2/4 -> 3x^2/4."""
    if is_matrix(expr):
        return format_matrix(expr, format_formula)
    # Décimaux lisibles : 0.5 (et non 0.500000000000000), -1.0 devient -1.
    # (SymPy considère Float(-1.0) != -1 : on teste la valeur flottante.)
    expr = expr.replace(lambda e: e.is_Float and float(e).is_integer(),
                        lambda e: sp.Integer(int(e)))
    text = sp.sstr(expr, full_prec=False)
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
                f"écrivez derive({name}(x), x)", match.span()
            )
        if name not in functions:
            raise ExpressionError(f"fonction inconnue : {name}", match.span())
        internal = f"{name}__d{order}"
        try:
            names[internal] = derivative(functions[name], order, name)
        except ExpressionError as exc:
            exc.span = match.span()
            raise
        return internal

    return PRIME.sub(replace, source)


@dataclass(frozen=True)
class Expression:
    text: str
    expr: sp.Expr
    variables: tuple[sp.Symbol, ...]   # (X,), (X, Y), (X, T) ou (T,)
    _func: Callable[..., np.ndarray]

    @property
    def is_surface(self) -> bool:
        return Y in self.variables

    @property
    def is_matrix(self) -> bool:
        """Fonction dont le résultat est une matrice : R(x) = [cos(x), -sin(x); …]."""
        return is_matrix(self.expr)

    @property
    def is_parametric(self) -> bool:
        """Courbe paramétrée : c(t) = [cos(t), sin(t)], un point (x, y) pour chaque t."""
        return self.variables == (T,) and is_matrix(self.expr)

    @property
    def is_animated(self) -> bool:
        """Courbe qui dépend du temps t : dessinée en 2D et animée."""
        return T in self.variables and not self.is_parametric

    def evaluate_xy(self, t: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Points (x, y) d'une courbe paramétrée pour les valeurs ``t`` (NaN si non définis)."""
        t = np.asarray(t, dtype=float)
        with np.errstate(all="ignore"):
            coords = []
            for values in self._func(t):
                out = np.asarray(values)
                if np.iscomplexobj(out):
                    out = np.where(np.abs(out.imag) < 1e-12, out.real, np.nan)
                out = np.broadcast_to(out.astype(float), t.shape).copy()
                out[~np.isfinite(out)] = np.nan
                coords.append(out)
        return coords[0], coords[1]

    def evaluate(self, x: np.ndarray, y: np.ndarray | None = None,
                 t: float | np.ndarray | None = None) -> np.ndarray:
        """Évalue la fonction. Les points non définis (log(-1), 1/0…) valent NaN.

        ``y`` sert aux surfaces, ``t`` (un instant, ou un tableau) aux animations.
        """
        given = {X: x, Y: y, T: t}
        args = []
        for variable in self.variables:
            if given[variable] is None:
                raise ValueError(f"il manque la valeur de {variable}")
            args.append(np.asarray(given[variable], dtype=float))
        shape = np.broadcast(*args).shape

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
    return sp.Lambda(expression.variables, expression.expr)


def parse_constant(
    text: str,
    name: str,
    functions: Mapping[str, sp.Lambda] | None = None,
    constants: Mapping[str, sp.Expr] | None = None,
) -> sp.Expr:
    """Valeur d'une variable « nom = formule » : un nombre réel, sans x ni y."""
    source = text.strip()
    lead = len(text) - len(text.lstrip())
    expr = parse(text, ("x", "y", "t"), functions, constants).expr
    if expr.free_symbols:
        params = ("x, y" if Y in expr.free_symbols
                  else "x, t" if T in expr.free_symbols else "x")
        depends = sorted(str(s) for s in expr.free_symbols)
        raise ExpressionError(
            f"« {name} » dépend de {', '.join(depends)} : pour une fonction, "
            f"écrivez {name}({params}) = {source}",
            name_span(text, depends[0]),
        )
    if not has_real_value(expr):
        raise ExpressionError(f"« {name} » n'a pas de valeur réelle : {source}",
                              (lead, lead + len(source)))
    return expr


def has_real_value(expr: sp.Expr) -> bool:
    """Nombre (ou matrice de nombres) réel et fini."""
    for element in (expr if is_matrix(expr) else [expr]):
        try:
            value = complex(sp.N(element))
        except (TypeError, ValueError):
            return False
        if not np.isfinite(value) or abs(value.imag) > 1e-12:
            return False
    return True


def format_value(value: sp.Expr) -> str:
    """« 2pi ≈ 6.28319 » ; les entiers et décimaux restent tels quels, et une fraction
    qui tombe juste en décimal s'écrit en décimal (5/2 -> 2.5, mais 1/3 ≈ 0.333333).

    Une matrice : « [1, 2; 3, 4] », ou « [sqrt(2)/2, …] ≈ [0.707107, …] »."""
    if is_matrix(value):
        exact = format_matrix(value, _exact_text)
        if all(element.is_Rational or element.is_Float for element in value):
            return exact
        return f"{exact} ≈ {format_matrix(value, lambda e: f'{float(sp.N(e)):.6g}')}"
    exact = _exact_text(value)
    if exact != format_formula(value):    # décimal fini et court : 5/2 -> 2.5
        return exact
    if value.is_Integer or value.is_Float:
        return exact
    return f"{exact} ≈ {float(sp.N(value)):.6g}"


def _exact_text(value: sp.Expr) -> str:
    """Écriture exacte ; une fraction au décimal fini et court s'écrit en décimal."""
    exact = format_formula(value)
    if value.is_Integer or value.is_Float:
        return exact
    if value.is_Rational:
        denominator = int(value.q)
        while denominator % 2 == 0:
            denominator //= 2
        while denominator % 5 == 0:
            denominator //= 5
        decimal = f"{float(value):.6f}".rstrip("0").rstrip(".")
        if denominator == 1 and sp.Rational(decimal) == value:   # décimal fini et court
            return decimal
    return exact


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

    # Les positions d'erreur se rapportent à ``text`` (espaces de tête comprises).
    lead = len(text) - len(text.lstrip())
    original = source
    whole = (0, len(source))

    try:
        return _parse(source, original, text, variables, functions, constants, force_surface, whole)
    except ExpressionError as exc:
        if exc.span is None:
            exc.span = whole   # erreur non localisée : toute la formule
        raise exc.shifted(lead)


def _parse(source, original, text, variables, functions, constants, force_surface, whole):
    # convertir(3.5, km, m) -> ((3.5)*(1000)) : les noms d'unités disparaissent ici.
    try:
        source = rewrite_units(source)
    except MatrixSyntaxError as exc:
        raise ExpressionError(str(exc), exc.span) from exc
    _check_characters(source)

    functions = dict(functions or {})
    names = {**_NAMES, **(constants or {}), **functions}

    # Sans ce contrôle, SymPy lirait « foo(x) » comme f*o*o*(x).
    calls = {m.group(1): m.span(1) for m in reversed(list(CALL.finditer(source)))}
    unknown_calls = [name for name in calls if name not in names]
    if unknown_calls:
        first = min(unknown_calls, key=lambda n: calls[n][0])
        raise ExpressionError(f"fonction inconnue : {first}", calls[first])

    # Matrices : [1, 2; 3, 4] et A[1, 2] deviennent des appels internes.
    try:
        source, bracket_spans = rewrite_brackets(source)
    except MatrixSyntaxError as exc:
        raise ExpressionError(str(exc), exc.span) from exc
    names.update(internal_functions(bracket_spans))

    source = _expand_primes(source, functions, names)

    try:
        expr = parse_expr(source, local_dict=names, transformations=_TRANSFORMS)
    except ExpressionError as exc:
        # Message précis venant de derive(…) : on souligne « derive ».
        exc.span = exc.span or name_span(original, "derive")
        raise
    except MatrixSyntaxError as exc:
        # det(2), A[5, 1]… : on souligne la fonction ou les crochets en cause.
        called = re.match(r"[^\W\d]\w*", str(exc))
        span = exc.span or (name_span(original, called.group()) if called else None)
        raise ExpressionError(str(exc), span) from exc
    except BadArgumentsError as exc:
        user_calls = sorted(calls.keys() & functions.keys(), key=lambda n: calls[n][0])
        expected = ", ".join(f"{n} attend {_arguments(functions[n].nargs)}" for n in user_calls)
        span = calls[user_calls[0]] if user_calls else None
        raise ExpressionError(f"nombre d'arguments incorrect ({expected})", span) from exc
    except (ValueError, TypeError, NotImplementedError) as exc:
        # Calcul matriciel impossible : dimensions, inverse, matrice + nombre, 2 / A.
        message = matrix_error_message(exc) or mixing_error(exc)
        uses_matrix = "__mat" in source or any(is_matrix(v) for v in names.values())
        if message is None and isinstance(exc, NotImplementedError) and uses_matrix:
            message = "on ne peut pas diviser par une matrice : multipliez par inv(A)"
        if message is None:
            raise ExpressionError(f"expression invalide : {original}", whole) from exc
        raise ExpressionError(message, whole) from exc
    except Exception as exc:  # SyntaxError, TokenError…
        raise ExpressionError(f"expression invalide : {original}", whole) from exc

    if not isinstance(expr, sp.Expr):
        raise ExpressionError(f"expression invalide : {original}", whole)

    if (applied := function_on_matrix(expr)) is not None:
        raise ExpressionError(f"{applied} ne s'applique pas à une matrice (seulement à un nombre)",
                              name_span(original, applied))
    if is_matrix(expr):
        expr = sp.ImmutableMatrix(expr)

    undefined = sorted({f.func.__name__ for f in expr.atoms(AppliedUndef)})
    if undefined:
        raise ExpressionError(f"fonction inconnue : {undefined[0]}",
                              name_span(original, undefined[0]))

    if variables is None:
        allowed = {X, Y}
        symbols = (X, Y) if force_surface or Y in expr.free_symbols else (X,)
    else:
        symbols = tuple(VARIABLES[v] for v in variables)
        allowed = set(symbols)

    unknown = sorted(str(s) for s in expr.free_symbols - allowed)
    if unknown:
        # On souligne le premier nom inconnu trouvé tel quel dans la formule.
        spans = sorted(s for s in (name_span(original, n) for n in unknown) if s)
        raise ExpressionError(f"variable inconnue : {', '.join(unknown)}",
                              spans[0] if spans else whole)

    if is_matrix(expr) and symbols == (T,):
        # Courbe paramétrée : c(t) = [x(t), y(t)].
        if len(expr) != 2 or 1 not in expr.shape:
            rows, cols = expr.shape
            raise ExpressionError(
                f"une courbe paramétrée rend un point [x, y] (2 nombres), pas une matrice "
                f"{rows}×{cols}", whole)
        try:
            func = sp.lambdify(symbols, list(expr), modules="numpy")
            expression = Expression(text=text, expr=expr, variables=symbols, _func=func)
            expression.evaluate_xy(np.linspace(-1.0, 1.0, 3))
        except Exception as exc:
            raise ExpressionError(f"impossible de calculer : {original}", whole) from exc
        return expression
    if is_matrix(expr):   # une matrice ne se dessine pas : pas de version NumPy
        return Expression(text=text, expr=expr, variables=symbols, _func=_not_drawable)
    if symbols == (T,):
        raise ExpressionError(
            "une fonction de t seul est une courbe paramétrée : elle rend un point [x, y], "
            "ex. c(t) = [cos(t), sin(t)] ; pour une courbe animée, écrivez f(x, t)", whole)

    # Conversion en NumPy et essai de calcul : détecte ce que NumPy ne sait pas
    # évaluer (fonctions SymPy sans équivalent, infini complexe de 1/0…).
    try:
        func = sp.lambdify(symbols, expr, modules="numpy")
        expression = Expression(text=text, expr=expr, variables=symbols, _func=func)
        sample = np.linspace(-1.0, 1.0, 3)
        expression.evaluate(sample, sample, sample)
    except Exception as exc:
        raise ExpressionError(f"impossible de calculer : {original}", whole) from exc
    return expression


def _not_drawable(*args):
    raise ValueError("une fonction matricielle ne se dessine pas")
