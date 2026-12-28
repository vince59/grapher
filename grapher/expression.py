"""Transforme une formule texte en fonction NumPy vectorisée.

Exemples acceptés :
    sin(x)            y = x^2 - 3x        2 sin(x) cos(x)
    z = sin(x) * cos(y)                   sqrt(x^2 + y^2)

Si l'expression contient la variable ``y`` (ou commence par ``z =``),
c'est une surface z = f(x, y) ; sinon c'est une courbe y = f(x).
"""

from __future__ import annotations

import math
from functools import cached_property
import re
import unicodedata
from functools import lru_cache
from concurrent.futures import Future, ThreadPoolExecutor, TimeoutError as FutureTimeout
from dataclasses import dataclass, replace
from typing import Callable, Mapping, Sequence

import numpy as np
import sympy as sp
from sympy.core.function import AppliedUndef, BadArgumentsError
from sympy.utilities.lambdify import implemented_function
from grapher import conditions, exact, logique
from grapher.bases import rewrite_bases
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

exact.install()   # pas de fractions exactes de milliers de chiffres
logique.install()   # x << 2 : décalages des chiffres binaires

X, Y, T = sp.symbols("x y t", real=True)   # T : le temps des animations


class Letter(sp.Symbol):
    """« lettres a, b » : une lettre sans valeur, un nombre réel quelconque. Le calcul la garde
    telle quelle : (a + b)^2 = a^2 + 2ab + b^2."""

    def __new__(cls, name: str):
        return super().__new__(cls, name, real=True)

    def __getnewargs_ex__(self):
        return (self.name,), {}


def letters_in(expr) -> list[str]:
    """Les lettres sans valeur dont dépend une formule, dans l'ordre alphabétique."""
    return sorted(s.name for s in getattr(expr, "free_symbols", ()) if isinstance(s, Letter))


def _is_variable(symbol) -> bool:
    """Ce par rapport à quoi on dérive ou on intègre : x, y, t ou une lettre."""
    return symbol in (X, Y, T) or isinstance(symbol, Letter)



_TRANSFORMS = standard_transformations + (
    implicit_multiplication_application,  # "2x", "sin x"
    convert_xor,                          # "x^2" -> x**2
    conditions.comparisons,               # "x < 1" -> 1 ou 0 (Python dirait vrai/faux)
)

VARIABLES: dict[str, sp.Symbol] = {"x": X, "y": Y, "t": T}


def _factorial_point(n):
    """n! = Γ(n + 1) pour un réel ; non défini (entiers négatifs, complexes…) -> nan."""
    try:
        return math.gamma(float(n) + 1.0)
    except (ValueError, OverflowError, TypeError):
        return math.nan


def _count_point(n, k, exact, ratio):
    """Combinaison ou arrangement : exact (math.comb, math.perm) pour des entiers
    0 ≤ k ≤ n, sinon par la fonction Gamma. 0 si k > n (impossible de choisir)."""
    try:
        n, k = float(n), float(k)
        if n.is_integer() and k.is_integer() and n >= 0 and k >= 0:
            return 0.0 if k > n else float(exact(int(n), int(k)))
        return ratio(n, k)
    except (ValueError, OverflowError, TypeError, ZeroDivisionError):
        return math.nan


def _binomial_point(n, k):
    return _count_point(n, k, math.comb, lambda n, k: math.gamma(n + 1)
                        / (math.gamma(k + 1) * math.gamma(n - k + 1)))


def _falling_point(n, k):
    return _count_point(n, k, math.perm,
                        lambda n, k: math.gamma(n + 1) / math.gamma(n - k + 1))


class OddRoot(sp.Function):
    """Racine n-ième, n impair : la racine réelle, aussi pour x < 0 (racine(-8, 3) = -2, alors
    que (-8)^(1/3) est un nombre complexe)."""
    nargs = 2

    @classmethod
    def eval(cls, x, n):
        if x.is_number:
            return -sp.root(-x, n) if x.is_negative else sp.root(x, n)
        return None

    def fdiff(self, argindex=1):
        x, n = self.args   # comme x^(1/n) : (1/n) x^(1/n - 1)
        return self / (n * x)

    def _eval_is_real(self):
        return self.args[0].is_real

    def _eval_power(self, exponent):   # racine(x, 3)^3 = x
        x, n = self.args
        return x ** (exponent / n) if exponent.is_Integer and exponent % n == 0 else None

    def _sympystr(self, printer):
        return f"racine({printer.doprint(self.args[0])}, {self.args[1]})"


def _odd_root_values(x, n):
    x = np.asarray(x)
    if np.iscomplexobj(x):
        return np.where(x.imag == 0, _odd_root_values(x.real, n), x ** (1 / n))
    return np.cbrt(x) if n == 3 else np.sign(x) * np.abs(x) ** (1 / n)


def _vectorized(point, nargs: int):
    ufunc = np.frompyfunc(point, nargs, 1)
    return lambda *values: np.asarray(ufunc(*values), dtype=float)


# Fonctions de dénombrement que NumPy ne connaît pas : leur version numérique.
_NUMERIC = {
    sp.factorial: implemented_function("factorielle", _vectorized(_factorial_point, 1)),
    sp.binomial: implemented_function("combinaison", _vectorized(_binomial_point, 2)),
    sp.FallingFactorial: implemented_function("arrangement", _vectorized(_falling_point, 2)),
    **{cls: implemented_function(name, _vectorized(point, nargs))
       for cls, name, point, nargs in logique.NUMERIC},   # et, ou, oux, non, << et >>
    OddRoot: implemented_function("racine_impaire", _odd_root_values),
}


def lambdify_numpy(args, expr):
    """sp.lambdify vers NumPy, dénombrement et algèbre de Boole compris."""
    def numeric(e):
        return e.replace(lambda a: type(a) in _NUMERIC, lambda a: _NUMERIC[type(a)](*a.args))
    expr = [numeric(e) for e in expr] if isinstance(expr, list) else numeric(expr)
    return sp.lambdify(args, expr, modules="numpy")

# Paramètres acceptés pour une fonction : courbe, surface, courbe animée.
SIGNATURES: tuple[tuple[str, ...], ...] = (("x",), ("x", "y"), ("x", "t"), ("t",))

CONSTANTS: dict[str, sp.Expr] = {"pi": sp.pi, "π": sp.pi, "e": sp.E, "i": sp.I,
                                 # Borne d'intégrale : integrale(f, x, 0, infini).
                                 "infini": sp.oo, "oo": sp.oo}

HERMITE_MAX = 60


def hermite(n, x):
    """hermite(n, x) : le polynôme d'Hermite de degré n (H0 = 1, H1 = 2x, H2 = 4x² - 2…),
    celui des physiciens : H(n+1) = 2x H(n) - 2n H(n-1)."""
    n = sp.sympify(n)
    if is_matrix(n) or not n.is_Integer or not 0 <= n <= HERMITE_MAX:
        raise ExpressionError(f"hermite : le degré n est un nombre entier de 0 à {HERMITE_MAX}, "
                              f"ex. hermite(3, x)")
    return sp.expand(sp.hermite(int(n), x))


def harmonique(l, m, theta, phi):
    """harmonique(l, m, θ, φ) : l'harmonique sphérique réelle Y(l, m), celle des chimistes
    (orbitales s, p, d…) ; l ≥ 0, -l ≤ m ≤ l."""
    l, m = sp.sympify(l), sp.sympify(m)
    if not (l.is_Integer and m.is_Integer and 0 <= l <= HARMONIC_MAX and abs(m) <= l):
        raise ExpressionError(f"harmonique : l entier de 0 à {HARMONIC_MAX}, m entier entre -l "
                              f"et l, ex. harmonique(1, 0, θ, φ)")
    return _real_harmonic(int(l), int(m))(theta, phi)


HARMONIC_MAX = 8


@lru_cache(maxsize=None)
def _real_harmonic(l: int, m: int) -> sp.Lambda:
    th, ph = sp.Dummy("theta", real=True), sp.Dummy("phi", real=True)
    # Forme réelle : cos(m φ) pour m > 0, sin(|m| φ) pour m < 0 (sans la phase (-1)^m).
    legendre = sp.assoc_legendre(l, abs(m), sp.cos(th)) * (-1) ** abs(m)
    # √(1 - cos²θ) = sin θ, positif pour θ entre 0 et π (sinon SymPy écrit |sin θ|).
    legendre = sp.powdenest(legendre.subs(1 - sp.cos(th) ** 2, sp.sin(th) ** 2), force=True)
    norm = sp.sqrt(sp.Rational(2 * l + 1, 4) / sp.pi
                   * sp.factorial(l - abs(m)) / sp.factorial(l + abs(m)))
    if m == 0:
        formula = norm * legendre
    else:
        angle = sp.cos(m * ph) if m > 0 else sp.sin(-m * ph)
        formula = sp.sqrt(2) * norm * legendre * angle
    formula = sp.simplify(formula).subs(sp.Abs(sp.sin(th)), sp.sin(th))
    return sp.Lambda((th, ph), formula)


def laguerre(n, *rest):
    """laguerre(n, x) : polynôme de Laguerre ; laguerre(n, a, x) : polynôme de Laguerre
    généralisé (celui de l'atome d'hydrogène)."""
    usage = "laguerre(n, x) ou laguerre(n, a, x), ex. laguerre(2, x)"
    if len(rest) not in (1, 2):
        raise ExpressionError(f"laguerre : écrivez {usage}")
    n = sp.sympify(n)
    if is_matrix(n) or not n.is_Integer or not 0 <= n <= HERMITE_MAX:
        raise ExpressionError(f"laguerre : le degré n est un nombre entier de 0 à {HERMITE_MAX}, "
                              f"{usage}")
    if len(rest) == 1:
        return sp.expand(sp.laguerre(int(n), rest[0]))
    alpha = sp.sympify(rest[0])
    if is_matrix(alpha) or not alpha.is_number or not alpha.is_real or alpha < 0:
        raise ExpressionError(f"laguerre : a est un nombre positif, {usage}")
    return sp.expand(sp.assoc_laguerre(int(n), alpha, rest[1]))


def developpe(expr):
    """developpe((x + 1)^2) = x² + 2x + 1 : on distribue tous les produits."""
    return sp.expand(expr)


def factorise(expr):
    """factorise(x^2 - 1) = (x - 1)(x + 1) : l'inverse de developpe."""
    return sp.factor(expr)


def simplifie(expr):
    """simplifie(sin(x)^2 + cos(x)^2) = 1 : la forme la plus courte que SymPy trouve."""
    if is_matrix(expr):
        return expr.applyfunc(sp.simplify)
    return sp.simplify(expr)


def racine(*args):
    """racine(9) = 3 : la racine carrée, comme sqrt ; racine(8, 3) = 2 : la racine cubique,
    racine(x, n) la racine n-ième (à ne pas confondre avec racines)."""
    if len(args) == 1:
        return sp.sqrt(args[0])
    x, n = args if len(args) == 2 else (None, sp.nan)
    n = sp.sympify(n)
    if is_matrix(n) or not (n.is_number and n.is_real and n == int(n) and n >= 2):
        raise MatrixSyntaxError(
            "racine : écrivez racine(9), ou racine(8, 3) pour la racine cubique (le second nombre "
            "est un entier à partir de 2) ; pour les valeurs où un polynôme s'annule, écrivez "
            "racines(p(x), x), avec un s")
    if is_matrix(x):
        raise MatrixSyntaxError("racine : un nombre, pas une matrice")
    n = sp.Integer(int(n))
    return OddRoot(x, n) if n % 2 else sp.root(x, n)


FUNCTIONS: dict[str, object] = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "exp": sp.exp, "log": sp.log, "ln": sp.log,
    "racine": racine, "sqrt": sp.sqrt, "abs": sp.Abs,
    "plancher": sp.floor, "plafond": sp.ceiling, "floor": sp.floor, "ceil": sp.ceiling,
    # Nombres complexes : partie réelle, imaginaire, argument (l'angle), conjugué.
    "re": sp.re, "im": sp.im, "arg": sp.arg, "conj": sp.conjugate,
    # Dénombrement : factorielle(5) = 5!, combinaison(49, 5), arrangement(10, 3).
    "factorielle": sp.factorial, "combinaison": sp.binomial, "arrangement": sp.ff,
    # Algèbre de Boole, chiffre binaire par chiffre binaire : et(12, 10) = 8.
    **logique.LOGIC_FUNCTIONS,
    # Fonctions par morceaux : si(x < 0, -x, x).
    "si": conditions.si,
    # Polynômes : developpe((x + 1)^2), factorise(x^2 - 1), hermite(3, x).
    "developpe": developpe, "factorise": factorise, "simplifie": simplifie,
    "hermite": hermite,
    # Fonctions spéciales de l'atome : harmonique(l, m, θ, φ), laguerre(n, a, x).
    "harmonique": harmonique, "laguerre": laguerre,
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
# ! : factorielle ; << >> : décalages ; < > <= >= == != : comparaisons.
_OPERATOR_CHARS = set("0123456789_+-*/^().,'[]; \t!<>=")


def _allowed_char(char: str) -> bool:
    return char.isalpha() or char in _OPERATOR_CHARS
_CHAR_HINTS = {
    "·": "utilisez * pour multiplier", "×": "utilisez * pour multiplier",
    "÷": "utilisez / pour diviser", "−": "utilisez - pour soustraire",
    "–": "utilisez - pour soustraire", "²": "utilisez ^2", "³": "utilisez ^3",
    "{": "utilisez des parenthèses ( )", "}": "utilisez des parenthèses ( )",
}


_COMPARE_HINTS = {
    "=": "un seul = sert à définir (f(x) = …) ; pour comparer, écrivez ==, ex. si(x == 0, 1, 2)",
    "=<": "écrivez <= (inférieur ou égal)", "=>": "écrivez >= (supérieur ou égal)",
    "<>": "écrivez != pour « différent de »", "===": "écrivez == pour comparer",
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
    # « 3!! » : ambigu (double factorielle ou (3!)!), on impose les parenthèses.
    if (double := re.search(r"!\s*!", source)):
        raise ExpressionError("« !! » non accepté : écrivez (3!)! pour la factorielle "
                              "d'une factorielle", double.span())
    # Comparaisons (< > <= >= == !=) et décalages (<< >>) ; un = seul sert à définir.
    for run in re.finditer(r"[<>=]+", source):
        symbol, span = run.group(), run.span()
        if symbol == "=" and run.start() > 0 and source[run.start() - 1] == "!":
            continue   # !=
        if symbol in _COMPARE_HINTS:
            raise ExpressionError(_COMPARE_HINTS[symbol], span)
        if symbol not in ("<", ">", "<=", ">=", "==", "<<", ">>"):
            raise ExpressionError(f"« {symbol} » non reconnu : comparez avec < > <= >= == !=, "
                                  f"décalez avec << >>", span)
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


def _formula(expr) -> sp.Expr:
    """derive(f, x) comme derive(f(x), x) : le nom seul d'une fonction donne la fonction
    elle-même (un objet, sans x), dont SymPy dirait que la dérivée vaut 0. On la remplace
    par sa formule, écrite avec ses propres variables."""
    expr = sp.sympify(expr)
    if isinstance(expr, sp.Lambda):
        return expr(*expr.variables)
    return expr


def derive(expr, *spec):
    """derive(formule, x) ; derive(formule, x, 2) ; derive(formule, x, y)…"""
    usage = "derive(formule, x), derive(formule, x, 2) ou derive(formule, x, y)"
    if not spec:
        raise ExpressionError(f"derive : indiquez la variable, ex. {usage}")
    args = []
    for item in spec:
        if _is_variable(item):
            args.append(item)
        elif isinstance(item, (int, sp.Integer)) and int(item) >= 1 and args:
            args.append(int(item))
        else:
            raise ExpressionError(f"derive : « {item} » n'est pas accepté, écrivez {usage}")
    return _clean(sp.diff(_formula(expr), *args))


# --- Primitives et intégrales --------------------------------------------------
#
# sp.integrate peut être très long sur une formule compliquée, et le document est
# relu à chaque frappe : le calcul se fait dans un fil à part, avec une limite de
# temps. S'il la dépasse, il continue en arrière-plan et son résultat est gardé :
# il sera disponible à la relecture suivante.
INTEGRATION_TIMEOUT = 3.0
_integration_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="integrale")
_integrations: dict[tuple, Future] = {}

# Fonctions qu'une primitive peut contenir : celles du langage (et leurs cousines,
# asinh…), que NumPy sait calculer. erf, Si, li… (« fonctions spéciales ») sont exclues.
_ELEMENTARY = (sp.sin, sp.cos, sp.tan, sp.asin, sp.acos, sp.atan, sp.sinh, sp.cosh,
               sp.tanh, sp.asinh, sp.acosh, sp.atanh, sp.exp, sp.log, sp.Abs, sp.floor,
               sp.ceiling, sp.sign, sp.Heaviside, sp.Piecewise, sp.Min, sp.Max, OddRoot)


def _integrate(name: str, expr: sp.Expr, *args) -> sp.Expr:
    key = (expr, args)
    future = _integrations.get(key)
    if future is None:
        future = _integrations[key] = _integration_pool.submit(sp.integrate, expr, *args)
    try:
        return future.result(timeout=INTEGRATION_TIMEOUT)
    except FutureTimeout:
        raise ExpressionError(
            f"{name} : calcul trop long ({INTEGRATION_TIMEOUT:g} s), la formule est peut-être "
            "trop compliquée ; le calcul continue en arrière-plan") from None
    except Exception:   # SymPy ne sait pas faire : comme une intégrale non calculée
        return sp.Integral(expr, *args)


def _integrate_odd_root(expr: sp.Expr, var: sp.Symbol) -> sp.Expr | None:
    """Primitive d'une formule qui contient u = racine(a x + b, n), n impair, que SymPy ne sait
    pas faire : on la calcule en u, avec x = (u^n - b)/a. None si elle n'est pas de cette forme."""
    roots = expr.atoms(OddRoot)
    if len(roots) != 1:
        return None
    (root,) = roots
    inside, n = root.args
    a = sp.diff(inside, var)
    if a == 0 or a.has(var):
        return None
    u = sp.Dummy("u", real=True)
    x = (u ** n - inside.subs(var, 0)) / a
    result = _integrate("primitive", sp.expand(expr.subs(root, u).subs(var, x) * n * u ** (n - 1) / a),
                        u)
    if not _is_elementary(result):
        return None
    # u^4 -> (a x + b) u : les puissances entières de la racine redeviennent des x.
    result = sp.expand(result).replace(
        lambda e: e.is_Pow and e.base == u and e.exp.is_Integer and e.exp >= n,
        lambda e: inside ** (e.exp // n) * u ** (e.exp % n))
    return result.subs(u, root)


def _is_elementary(expr: sp.Expr) -> bool:
    return not expr.has(sp.Integral) and all(
        isinstance(f, _ELEMENTARY) for f in expr.atoms(sp.Function))


def _number(value, name: str, usage: str, infinite: bool = False,
            letters: bool = False) -> sp.Expr:
    """``letters`` : une lettre sans valeur convient aussi (integrale(x, x, 0, a))."""
    value = sp.sympify(value)
    if letters and not is_matrix(value) and value.free_symbols \
            and len(letters_in(value)) == len(value.free_symbols):
        return value
    if infinite and value in (sp.oo, -sp.oo):
        return value
    if is_matrix(value) or value.free_symbols or not value.is_finite:
        raise ExpressionError(f"{name} : « {format_formula(value)} » n'est pas un nombre, "
                              f"écrivez {usage}")
    return value


def _generic(expr: sp.Expr) -> sp.Expr:
    """exp(a x) a pour primitive exp(a x)/a, sauf si a = 0 : pour une lettre quelconque, on
    garde le cas général plutôt qu'une formule par morceaux."""
    def general(piecewise):
        for value, condition in piecewise.args:
            if condition == sp.true or isinstance(condition, (sp.Ne, sp.And, sp.Or)) \
                    and letters_in(condition) and not condition.free_symbols & {X, Y, T}:
                return value
        return piecewise
    if not letters_in(expr):
        return expr
    return expr.replace(lambda e: isinstance(e, sp.Piecewise), general)


def primitive(expr, *spec):
    """primitive(formule, x) : celle qui vaut 0 en 0 (si elle y est définie) ;
    primitive(formule, x, x0, y0) : celle qui vaut y0 en x = x0."""
    usage = "primitive(formule, x) ou primitive(formule, x, 0, 5) (celle qui vaut 5 en x = 0)"
    if not spec or not _is_variable(spec[0]) or len(spec) not in (1, 3):
        raise ExpressionError(f"primitive : écrivez {usage}")
    var, expr = spec[0], _formula(expr)
    if is_matrix(expr):
        raise ExpressionError("primitive : la formule doit être un nombre, pas une matrice")
    if expr.has(sp.Sum):
        result = _integrate_sums("primitive", expr, var)
    else:
        result = _integrate_odd_root(expr, var) or _integrate("primitive", expr, var)
    result = _generic(result)
    if not _is_elementary(result.replace(lambda e: isinstance(e, sp.Sum), lambda e: e.function)):
        raise ExpressionError(
            f"primitive : « {format_formula(expr)} » n'a pas de primitive qui s'écrive avec "
            f"les fonctions usuelles ; l'aire entre deux bornes se calcule quand même : "
            f"integrale({format_formula(expr)}, {var}, 0, 1)")
    if len(spec) == 3:
        x0, y0 = (_number(v, "primitive", usage) for v in spec[1:])
        at = evaluate_sums(result.subs(var, x0))
        if not (at.is_finite and at.is_real):
            raise ExpressionError(f"primitive : elle n'est pas définie en {var} = "
                                  f"{format_formula(x0)}, choisissez un autre point")
        return result - at + y0
    at = evaluate_sums(result.subs(var, 0))
    if at.is_finite and at.is_real and at != 0:   # celle qui vaut 0 en 0
        return result - at
    return result


def integrale(expr, *spec):
    """integrale(formule, x, a, b) : l'aire (comptée en négatif sous l'axe) entre a et b."""
    usage = "integrale(formule, x, a, b), ex. integrale(x^2, x, 0, 3)"
    if len(spec) != 3 or not _is_variable(spec[0]):
        raise ExpressionError(f"integrale : écrivez {usage}")
    var, expr = spec[0], _formula(expr)
    if is_matrix(expr):
        raise ExpressionError("integrale : la formule doit être un nombre, pas une matrice")
    a, b = (_number(v, "integrale", usage, infinite=True, letters=True) for v in spec[1:])
    if expr.has(sp.Sum):   # valeur approchée directe (voir _integrate_numeric)
        if expr.free_symbols - {var}:
            raise ExpressionError("integrale : avec une somme, la formule ne doit dépendre que "
                                  f"de {var}")
        result = _integrate_numeric(expr, var, a, b)
    elif expr.free_symbols - {var} or a.free_symbols or b.free_symbols:
        # integrale(f(x, y), x, 0, 1) : une fonction de y, exacte seulement
        result = _generic(_integrate("integrale", expr, (var, a, b)))
        if result.has(sp.Integral):
            raise ExpressionError(f"integrale : impossible de calculer {usage}")
        return result
    else:
        result = _integrate("integrale", expr, (var, a, b))
        if result.has(sp.Integral) or not _is_elementary(result):
            result = sp.Integral(expr, (var, a, b)).evalf(6)   # valeur approchée
    between = f"entre {_bound_text(a)} et {_bound_text(b)}"
    unbounded = not (a.is_finite and b.is_finite)
    if result in (sp.oo, -sp.oo, sp.zoo) or result.has(sp.oo, -sp.oo, sp.zoo):
        why = ("la courbe ne descend pas assez vite vers 0 : l'aire s'accumule sans fin"
               if unbounded else "la courbe part à l'infini")
        raise ExpressionError(f"integrale : l'aire est infinie {between} ({why})")
    if result.has(sp.AccumBounds):
        raise ExpressionError(f"integrale : pas de valeur {between} : l'aire oscille sans se "
                              "fixer (la courbe ne tend pas vers 0)")
    if not (result.is_number and result.is_finite and result.is_real):
        raise ExpressionError(f"integrale : pas de valeur {between} (la fonction n'y est pas "
                              "définie partout ?)")
    return result


def _bound_text(value: sp.Expr) -> str:
    return {sp.oo: "l'infini", -sp.oo: "moins l'infini"}.get(value, format_formula(value))


SUM_EXACT_TERMS = 200        # au-delà, une somme de nombres est calculée en valeur approchée
SUM_MAX_TERMS = 1_000_000    # somme de nombres
SUM_FRACTION_DIGITS = 20     # une fraction plus longue est donnée en valeur approchée
SUM_MAX_CURVE_TERMS = 10_000 # somme qui dépend de x (recalculée à chaque point du tracé)


def _readable(value: sp.Expr) -> sp.Expr:
    """1/1 + 1/2 + … + 1/100 : une fraction de 40 chiffres n'apprend rien, sa valeur si.
    (Seulement sur le résultat final : 4/pi × S - 4/pi × S doit rester exactement 0.)"""
    digits = lambda n: int(abs(int(n)).bit_length() * 0.30103) + 1   # sans str() : 4300 chiffres max
    if value.is_Rational and (digits(value.q) > SUM_FRACTION_DIGITS
                              or digits(value.p) > exact.MAX_DIGITS):
        return sp.Float(value, 15)
    if value.is_number and value.has(sp.Float):
        return value.evalf(15)
    return value


def _sum_numbers(term, index, a: int, b: int) -> sp.Expr:
    """Valeur de la somme d'une formule sans x : exacte si elle est courte et lisible,
    approchée sinon (H(10000) serait une fraction de milliers de chiffres)."""
    if b - a + 1 <= SUM_EXACT_TERMS:
        result = sp.Sum(term, (index, a, b)).doit()
        if result.has(sp.zoo, sp.nan, sp.oo, -sp.oo):
            raise ExpressionError("somme : un des termes n'a pas de valeur (division par 0 ?)")
        if result.is_Add and len(result.args) > 10:   # sin(1) + sin(2) + … : la valeur
            return result.evalf(15)
        return result
    point = lambdify_numpy([index], term)
    with np.errstate(all="ignore"):
        values = np.broadcast_to(np.asarray(point(np.arange(a, b + 1, dtype=float)),
                                            dtype=complex), (b - a + 1,))
    if not np.isfinite(values).all():
        raise ExpressionError("somme : un des termes n'a pas de valeur (division par 0 ?)")
    real = math.fsum(values.real)
    imag = math.fsum(values.imag)
    return sp.Float(real, 15) + (sp.I * sp.Float(imag, 15) if imag else 0)


def somme(expr, *spec):
    """somme(formule, n, a, b) : formule(a) + formule(a + 1) + … + formule(b)."""
    usage = "somme(formule, n, a, b), ex. somme(n^2, n, 1, 10)"
    if len(spec) != 3:
        raise ExpressionError(f"somme : écrivez {usage}")
    index = spec[0]
    if not isinstance(index, sp.Symbol) or index in (X, Y, T):
        raise ExpressionError(
            "somme : le compteur est un nom libre, comme n ou k (pas x, y, t, i ni une "
            f"variable qui a déjà une valeur) ; écrivez {usage}")
    expr = sp.sympify(expr)
    if is_matrix(expr):
        raise ExpressionError("somme : la formule doit être un nombre, pas une matrice")
    bounds = []
    for bound in spec[1:]:
        bound = _number(bound, "somme", usage)
        if not (bound.is_integer or (bound.is_Float and float(bound).is_integer())):
            raise ExpressionError(f"somme : les bornes sont des entiers, écrivez {usage}")
        bounds.append(int(bound))
    a, b = bounds
    # Le signe du compteur aide SymPy : n ≥ 1 n'est jamais nul (primitive de sin(n x)/n).
    sign = {"positive": True} if a >= 1 else {"nonnegative": True} if a >= 0 else {}
    counter = sp.Symbol(index.name, integer=True, **sign)
    term = expr.xreplace({index: counter})
    if b < a:
        return sp.Integer(0)   # aucun terme
    count = b - a + 1
    if term.free_symbols - {counter}:
        if count > SUM_MAX_CURVE_TERMS:
            raise ExpressionError(f"somme : au plus {SUM_MAX_CURVE_TERMS} termes pour une "
                                  f"formule qui dépend de x (ici {count})")
        return sp.Sum(term, (counter, a, b))
    if count > SUM_MAX_TERMS:
        raise ExpressionError(f"somme : au plus {SUM_MAX_TERMS} termes (ici {count})")
    return _readable(_sum_numbers(term, counter, a, b))


def evaluate_sums(expr: sp.Expr) -> sp.Expr:
    """Les sommes devenues sans x (f(2) avec f(x) = somme(…)) remplacées par leur valeur."""
    if not expr.has(sp.Sum):
        return expr
    result = expr.replace(
        lambda e: isinstance(e, sp.Sum) and not e.free_symbols,
        lambda e: _sum_numbers(e.function, e.limits[0][0], int(e.limits[0][1]),
                               int(e.limits[0][2])))
    return _readable(result)   # 4/pi × 3.18… : une valeur approchée rend tout approché


def _integrate_sums(name: str, expr: sp.Expr, var: sp.Symbol) -> sp.Expr:
    """Primitive terme à terme : (4/pi) somme(sin(n x)/n, …) -> (4/pi) somme(-cos(n x)/n², …).
    SymPy, lui, chercherait longtemps une primitive de la somme entière."""
    total = sp.Integer(0)
    for part in sp.Add.make_args(sp.expand(expr, deep=False)):
        sums = [f for f in sp.Mul.make_args(part) if isinstance(f, sp.Sum)]
        rest = sp.Mul(*[f for f in sp.Mul.make_args(part) if not isinstance(f, sp.Sum)])
        if not sums:
            total += _integrate(name, part, var)
        elif len(sums) == 1 and not rest.has(var) and not rest.has(sp.Sum):
            inner = _integrate(name, sums[0].function, var)
            total += rest * sp.Sum(inner, *sums[0].limits)
        else:
            raise ExpressionError(f"{name} : seulement pour un nombre fois une somme, "
                                  f"ex. 2 somme(sin(n x)/n, n, 1, 10)")
    return total


def _integrate_numeric(expr: sp.Expr, var: sp.Symbol, a, b) -> sp.Expr:
    """Intégrale approchée à partir de la fonction rapide du tracé (une somme de 300 sinus :
    SymPy mettrait des minutes, mpmath quelques centièmes de seconde)."""
    import mpmath
    point = lambdify_numpy([var], expr)
    try:
        value = complex(mpmath.quad(lambda v: complex(point(float(v))), [float(a), float(b)]))
    except (ValueError, TypeError, ZeroDivisionError, OverflowError):
        return sp.nan
    if not (math.isfinite(value.real) and math.isfinite(value.imag)):
        return sp.nan
    return sp.Float(value.real, 6) + (sp.I * sp.Float(value.imag, 6) if value.imag else 0)


_SIDES = {"droite": "+", "gauche": "-"}
_limits: dict[tuple, Future] = {}


def _one_side(expr, var, point, direction):
    """si(…) -> la branche active juste à côté du point, du côté demandé. SymPy se trompe
    sur les morceaux : même limite des deux côtés d'un saut, et la valeur au point exact
    (si(x == 0, 5, x^2)) prise pour la limite. Or seul le voisinage compte."""
    if not expr.has(sp.Piecewise):
        return expr
    if point.is_finite:
        probe = point + (1 if direction == "+" else -1) * sp.Rational(1, 10 ** 9)
    else:
        probe = sp.Integer(10 ** 9) * (1 if point == sp.oo else -1)
    unknown = object()

    def branch(piecewise):
        for value, condition in piecewise.args:
            test = condition.subs(var, probe)
            if test == sp.true:
                return value
            if test != sp.false:
                return unknown   # la condition dépend d'autre chose : on laisse SymPy faire
        return unknown

    def pick(piecewise):
        found = branch(piecewise)
        return piecewise if found is unknown else found

    return expr.replace(lambda e: isinstance(e, sp.Piecewise), pick)


def _limit(expr, var, point, direction):
    expr = _one_side(expr, var, point, direction)
    key = (expr, var, point, direction)
    future = _limits.get(key)
    if future is None:
        future = _limits[key] = _integration_pool.submit(sp.limit, expr, var, point, direction)
    try:
        return future.result(timeout=INTEGRATION_TIMEOUT)
    except FutureTimeout:
        raise ExpressionError(
            f"limite : calcul trop long ({INTEGRATION_TIMEOUT:g} s) ; le calcul continue en "
            "arrière-plan") from None
    except Exception:
        return sp.nan


def _limit_text(value) -> str:
    return {sp.oo: "+infini", -sp.oo: "-infini"}.get(value, format_formula(value))


def limite(expr, *spec):
    """limite(formule, x, a) : la valeur dont la formule s'approche quand x s'approche de a ;
    limite(…, x, a, droite) ou gauche : en arrivant d'un seul côté."""
    usage = "limite(formule, x, a), ex. limite(sin(x)/x, x, 0) ou limite(1/x, x, 0, droite)"
    # La variable : x, ou n'importe quel nom libre (h pour un petit pas, n pour un compteur).
    if len(spec) not in (2, 3) or not isinstance(spec[0], sp.Symbol) or str(spec[0]) in _WORDS:
        raise ExpressionError(f"limite : écrivez {usage}")
    var, expr = spec[0], _formula(expr)
    if is_matrix(expr):
        raise ExpressionError("limite : la formule doit être un nombre, pas une matrice")
    point = _number(spec[1], "limite", usage, infinite=True)
    side = None
    if len(spec) == 3:
        side = _SIDES.get(str(spec[2]))
        if side is None or not isinstance(spec[2], sp.Symbol):
            raise ExpressionError("limite : le côté s'écrit droite ou gauche, "
                                  "ex. limite(1/x, x, 0, droite)")
        if not point.is_finite:
            raise ExpressionError("limite : droite ou gauche n'a de sens qu'en un nombre ; "
                                  "vers l'infini, on n'arrive que d'un côté")
    at = _limit_text(point)
    if side or not point.is_finite:
        result = _limit(expr, var, point, side or "+")
    else:
        left, right = _limit(expr, var, point, "-"), _limit(expr, var, point, "+")
        if left != right and not (left.has(sp.AccumBounds) or right.has(sp.AccumBounds)
                                  or sp.nan in (left, right)):
            raise ExpressionError(
                f"limite : pas de limite en {at} : la formule s'approche de {_limit_text(left)} "
                f"à gauche et de {_limit_text(right)} à droite ; précisez le côté, "
                f"ex. limite(…, {var}, {at}, droite)")
        result = right if left == right else (left if right is sp.nan else right)
    if isinstance(result, sp.AccumBounds) or result.has(sp.AccumBounds):
        bounds = result if isinstance(result, sp.AccumBounds) else None
        between = (f" entre {_limit_text(bounds.min)} et {_limit_text(bounds.max)}"
                   if bounds is not None else "")
        raise ExpressionError(f"limite : pas de limite en {at} : la formule oscille{between} "
                              "sans se fixer")
    if result is sp.zoo or result is sp.nan or result.has(sp.Limit, sp.nan, sp.zoo):
        raise ExpressionError(f"limite : impossible de trouver la limite en {at}")
    return result


SAMPLE_MAX = 500   # points d'un échantillon (une matrice 500 × 500 reste rapide)


def grid(a: float, b: float, n: int) -> np.ndarray:
    """Les n points intérieurs de [a, b] : on coupe en n + 1 morceaux égaux et on garde les
    points de coupe (a et b exclus : aux bords, la fonction est supposée nulle, comme une
    corde attachée ; c'est ce qui rend derivee_seconde exacte sur les sinus)."""
    return a + (b - a) * np.arange(1, n + 1) / (n + 1)


def _sample_count(n, name: str, usage: str) -> int:
    if not (isinstance(n, (int, sp.Integer)) and 2 <= int(n) <= SAMPLE_MAX):
        raise ExpressionError(f"{name} : n est un nombre entier de points, de 2 à {SAMPLE_MAX} ; "
                              f"écrivez {usage}")
    return int(n)


def _float_bounds(a, b, name: str, usage: str) -> tuple[float, float]:
    a, b = (_number(v, name, usage) for v in (a, b))
    if not (a.is_real and b.is_real) or not a < b:
        raise ExpressionError(f"{name} : deux bornes réelles, la première plus petite ; {usage}")
    return float(a), float(b)


def echantillon(expr, *spec):
    """echantillon(f(x), x, a, b, n) : le vecteur des valeurs de f en n points régulièrement
    répartis à l'intérieur de [a, b] (une fonction vue comme un vecteur)."""
    usage = "echantillon(f(x), x, a, b, n), ex. echantillon(sin(x), x, 0, pi, 9)"
    if len(spec) != 4 or not isinstance(spec[0], sp.Symbol):
        raise ExpressionError(f"echantillon : écrivez {usage}")
    var, expr = spec[0], _formula(expr)
    if is_matrix(expr):
        raise ExpressionError("echantillon : la formule doit donner un nombre")
    a, b = _float_bounds(spec[1], spec[2], "echantillon", usage)
    n = _sample_count(spec[3], "echantillon", usage)
    if expr.free_symbols - {var}:
        raise ExpressionError(f"echantillon : la formule ne doit dépendre que de {var}")
    xs = grid(a, b, n)
    with np.errstate(all="ignore"):
        values = np.broadcast_to(np.asarray(lambdify_numpy([var], expr)(xs), dtype=complex),
                                 xs.shape)
    bad = ~np.isfinite(values)
    if bad.any():
        raise ExpressionError(f"echantillon : la formule n'a pas de valeur en {var} = "
                              f"{xs[bad][0]:.6g}")

    def number(z: complex) -> sp.Expr:   # 10 chiffres : bien assez, et lisible
        real = sp.Float(float(f"{z.real:.10g}")) if z.real else sp.Integer(0)
        if abs(z.imag) > 1e-12 * (1 + abs(z.real)):
            return real + sp.I * sp.Float(float(f"{z.imag:.10g}"))
        return real
    return sp.ImmutableMatrix([number(z) for z in values])


def _polynomial(name: str, expr, spec, usage: str) -> tuple[sp.Poly, sp.Expr, sp.Symbol]:
    """Le polynôme de racines(p(x), x) et racines_complexes(p(x), x), ou l'erreur qui l'explique."""
    if len(spec) != 1 or not isinstance(spec[0], sp.Symbol) or str(spec[0]) in _WORDS:
        raise ExpressionError(f"{name} : écrivez {usage}")
    var, expr = spec[0], _formula(expr)
    if is_matrix(expr):
        raise ExpressionError(f"{name} : la formule doit donner un nombre")
    try:
        poly = sp.Poly(sp.expand(expr), var)
    except sp.PolynomialError:
        poly = None
    if missing := [letter for letter in letters_in(expr) if letter != var.name]:
        raise ExpressionError(f"{name} : la formule contient {missing[0]}, une lettre sans "
                              f"valeur ; donnez-lui en une, ex. {missing[0]} = 2")
    if poly is None or poly.free_symbols - {var} or not poly.is_univariate and poly.degree() > 0:
        raise ExpressionError(f"{name} : la formule doit être un polynôme en {var} (des "
                              f"puissances entières de {var}, comme {var}^3 - 2{var} + 1)")
    if poly.is_zero:
        raise ExpressionError(f"{name} : le polynôme nul s'annule partout")
    if poly.degree() == 0:
        raise ExpressionError(f"{name} : {format_formula(expr)} ne dépend pas de {var} et ne "
                              f"s'annule jamais")
    return poly, expr, var


def racines(expr, *spec):
    """racines(p(x), x) : les nombres réels où le polynôme p s'annule, du plus petit au plus
    grand, dans un vecteur (exacts quand c'est possible, sinon à 10 chiffres)."""
    usage = "racines(p(x), x), ex. racines(x^2 - 2, x)"
    if not spec:
        usage += " ; pour la racine carrée : racine(9), sans s"
    poly, expr, var = _polynomial("racines", expr, spec, usage)
    found = []
    for root in sp.real_roots(poly):
        if isinstance(root, sp.CRootOf):   # pas d'écriture exacte simple
            root = sp.Float(float(f"{float(root.evalf(15)):.10g}"))
        if not found or root != found[-1]:   # une racine double ne compte qu'une fois
            found.append(root)
    if not found:
        raise ExpressionError(f"racines : {format_formula(expr)} ne s'annule jamais pour un "
                              f"nombre réel (la courbe ne coupe pas l'axe) ; pour les solutions "
                              f"complexes : racines_complexes({format_formula(expr)}, {var})")
    return sp.ImmutableMatrix(found)


ROOT_READABLE = 60   # au-delà, l'écriture exacte d'une racine ne se lit plus : valeur approchée


def racines_complexes(expr, *spec):
    """racines_complexes(p(x), x) : toutes les solutions de p(x) = 0, réelles ou non, rangées par
    partie réelle puis par partie imaginaire ; une racine double ne compte qu'une fois."""
    poly, _, _ = _polynomial("racines_complexes", expr, spec,
                             "racines_complexes(p(x), x), ex. racines_complexes(x^2 + 1, x)")
    z = sp.Dummy("z")   # une inconnue complexe : x, lui, est supposé réel
    unknown = sp.Poly(poly.as_expr().subs(poly.gen, z), z)
    found = []
    if not unknown.has(sp.Float):
        exact = sp.roots(unknown)
        if sum(exact.values()) == unknown.degree():
            found = [sp.expand_complex(root) for root in exact]
    if not found or any(len(str(root)) > ROOT_READABLE for root in found):
        def number(value: float) -> sp.Expr:
            return sp.Float(float(f"{value:.10g}")) if abs(value) > 1e-12 else sp.Integer(0)
        found = []
        square_free = sp.Poly(sp.quo(unknown, sp.gcd(unknown, unknown.diff(z))), z)
        for root in square_free.nroots(n=20, maxsteps=200):
            real, imag = (float(part) for part in root.as_real_imag())
            found.append(number(real) + sp.I * number(imag))
    def place(root) -> tuple[float, float]:
        value = complex(sp.N(root))
        return round(value.real, 9), round(value.imag, 9)
    return sp.ImmutableMatrix(sorted(found, key=place))


SPECIAL_FUNCTIONS: dict[str, object] = {"derive": derive, "primitive": primitive,
                                        "integrale": integrale, "somme": somme,
                                        "limite": limite, "echantillon": echantillon,
                                        "racines": racines,
                                        "racines_complexes": racines_complexes}

# Mots compris seulement comme côté d'une limite : limite(1/x, x, 0, droite). Sans eux, SymPy
# lirait « droite » comme d × r × o × i × t × e. Une fonction ou une variable de
# l'utilisateur du même nom les remplace.
_WORDS = {"droite": sp.Symbol("droite"), "gauche": sp.Symbol("gauche")}
_NAMES = {**_WORDS, **VARIABLES, **CONSTANTS, **FUNCTIONS, **SPECIAL_FUNCTIONS}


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
    # Seulement pour un entier lisible : 1e-900 et 1e300 restent en écriture scientifique.
    expr = expr.replace(lambda e: e.is_Float and abs(e) < 1e15 and float(e).is_integer()
                        and e == float(e),
                        lambda e: sp.Integer(int(e)))
    text = conditions.GrapherPrinter({"full_prec": False}).doprint(expr)
    text = text.replace("**", "^")
    text = re.sub(r"\bE\b", "e", text)
    text = re.sub(r"(?<!\w)I(?!\w)", "i", text)   # le i des nombres complexes
    text = re.sub(r"\bAbs\(", "abs(", text)
    text = re.sub(r"\bceiling\(", "ceil(", text)
    text = re.sub(r"\bfactorial\(", "factorielle(", text)
    text = re.sub(r"\bbinomial\(", "combinaison(", text)
    text = re.sub(r"\bFallingFactorial\(", "arrangement(", text)
    # Produits de facteurs (factorise) : (x - 1)*(x + 1) -> (x - 1)(x + 1), x*(x - 1) -> x (x - 1).
    text = text.replace(")*(", ")(")
    text = re.sub(r"(?<![\w.])(?!(?:pi|e|i)\*)([^\W\d]\w*)\*\(", r"\1 (", text)
    # 3*x -> 3x, 2*pi -> 2pi, 2*sin(x) -> 2 sin(x) : multiplication implicite après
    # un coefficient (pas après un exposant ou un dénominateur : x^2*cos(x) reste tel quel).
    def implicit(match: re.Match) -> str:
        rest = match.string[match.end():]
        spaced = re.match(r"[^\W\d]\w*\(|e\b", rest)   # fonction, ou e (≠ notation 2e3)
        return match.group(1) + (" " if spaced else "")

    text = re.sub(r"(?<![\w.^/])(\d+(?:\.\d+)?)\*(?=[^\W\d]|\()", implicit, text)
    # -2x*exp(…) -> -2x exp(…) : une fonction après une variable.
    text = re.sub(r"(?<![\w.^/])(\d*[^\W\d]\w*)\*(?=[^\W\d]\w*\()", r"\1 ", text)
    # sqrt(3)*cos(θ) -> sqrt(3) cos(θ) : une fonction après une parenthèse fermante.
    text = re.sub(r"\)\*(?=[^\W\d])", ") ", text)
    # Le i des complexes aussi : 2i*exp(2i*x) -> 2i exp(2i x).
    text = re.sub(r"(?<![\w.^/])((?:\d+(?:\.\d+)?)?i)\*(?=[^\W\d]|\()", r"\1 ", text)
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


@lru_cache(maxsize=256)
def _velocity_function(expr: sp.Expr) -> Callable:
    """c(t) = [x, y] -> fonction NumPy de c'(t) = [x', y'] (chaque coordonnée dérivée) ;
    z(t) complexe -> z'(t), complexe lui aussi."""
    if is_matrix(expr):
        return lambdify_numpy(T, [_clean(sp.diff(e, T)) for e in expr])
    return lambdify_numpy(T, _clean(sp.diff(expr, T)))


def _evaluate_pair(func: Callable, t) -> tuple[np.ndarray, np.ndarray]:
    """(x, y) d'une courbe paramétrée : [x(t), y(t)], ou z(t) complexe -> (Re z, Im z)."""
    t = np.asarray(t, dtype=float)
    with np.errstate(all="ignore"):
        coords = []
        values = func(t)
        if not isinstance(values, (list, tuple)):   # un nombre complexe par instant
            z = np.asarray(values, dtype=complex)
            values = [z.real, z.imag]
        for values in values:
            out = np.asarray(values)
            if np.iscomplexobj(out):
                out = np.where(np.abs(out.imag) < 1e-12, out.real, np.nan)
            out = np.broadcast_to(out.astype(float), t.shape).copy()
            out[~np.isfinite(out)] = np.nan
            coords.append(out)
    return coords[0], coords[1]


@dataclass(frozen=True)
class Expression:
    text: str
    expr: sp.Expr
    variables: tuple[sp.Symbol, ...]   # (X,), (X, Y), (X, T) ou (T,)
    _func: Callable[..., np.ndarray]
    # « polaire » : r(θ), dessinée comme la courbe [r cos t, r sin t] ; « spherique » :
    # R(θ, φ), écrite avec x pour θ et y pour φ, dessinée comme une surface autour du centre ;
    # « nuage » : ψ(r, θ, φ), écrite avec x, y, t, dessinée en nuage de points (densité |ψ|²).
    coords: str = ""

    @property
    def is_surface(self) -> bool:
        return Y in self.variables

    @property
    def is_matrix(self) -> bool:
        """Fonction dont le résultat est une matrice : R(x) = [cos(x), -sin(x); …]."""
        return is_matrix(self.expr)

    @property
    def is_parametric(self) -> bool:
        """Courbe paramétrée : c(t) = [cos(t), sin(t)], un point (x, y) pour chaque t ;
        ou z(t) = exp(i t), un nombre complexe : le point (Re z, Im z)."""
        return self.variables == (T,)

    @property
    def is_complex_curve(self) -> bool:
        return self.variables == (T,) and not is_matrix(self.expr)

    @property
    def is_animated(self) -> bool:
        """Courbe qui dépend du temps t : dessinée en 2D et animée."""
        return T in self.variables and not self.is_parametric and self.coords != "nuage"

    def with_value(self, letter: Letter, value: sp.Expr) -> Expression:
        """La même fonction, une fois que la lettre a reçu une valeur."""
        expr = self.expr.subs(letter, value)
        if letters_in(expr) or is_matrix(expr) and self.variables != (T,):
            func = _not_drawable
        else:
            func = lambdify_numpy(self.variables, list(expr) if is_matrix(expr) else expr)
        return replace(self, expr=expr, _func=func)

    def evaluate_xy(self, t: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Points (x, y) d'une courbe paramétrée pour les valeurs ``t`` (NaN si non définis)."""
        return _evaluate_pair(self._func, t)

    def evaluate_velocity(self, t: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Vecteur vitesse c'(t) = [x'(t), y'(t)] d'une courbe paramétrée."""
        return _evaluate_pair(_velocity_function(self.expr), t)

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

    def evaluate_complex(self, x: np.ndarray, y: np.ndarray | None = None,
                         t: float | np.ndarray | None = None) -> np.ndarray:
        """Comme evaluate, mais la partie imaginaire est gardée : exp(i x) -> cos x + i sin x.
        (evaluate, lui, rend NaN là où la valeur n'est pas réelle.)"""
        given = {X: x, Y: y, T: t}
        args = []
        for variable in self.variables:
            if given[variable] is None:
                raise ValueError(f"il manque la valeur de {variable}")
            args.append(np.asarray(given[variable], dtype=float))
        shape = np.broadcast(*args).shape
        with np.errstate(all="ignore"):
            out = np.broadcast_to(np.asarray(self._func(*args), dtype=complex), shape).copy()
        out[~np.isfinite(out)] = np.nan
        return out

    @cached_property
    def is_complex_valued(self) -> bool:
        """La fonction prend des valeurs non réelles : exp(i x), mais pas exp(i x) exp(-i x).
        On regarde d'abord si i apparaît, puis on vérifie sur quelques points."""
        if self.is_matrix or self.is_parametric or not self.expr.has(sp.I):
            return False
        sample = np.linspace(-4.7, 5.3, 41)
        values = {X: sample, Y: sample[::-1], T: np.full_like(sample, 0.37)}
        try:
            z = self.evaluate_complex(*(values[v] for v in (X,)),
                                      y=values[Y] if Y in self.variables else None,
                                      t=values[T] if T in self.variables else None)
        except Exception:
            return False
        z = z[np.isfinite(z)]
        return bool(z.size) and bool((np.abs(z.imag) > 1e-9 * (1 + np.abs(z.real))).any())


_SYMPY_ARGUMENTS = re.compile(
    r"(\w+) takes (exactly|at least|at most) (\d+) arguments? \(\d+ given\)")
_HOW_MANY = {"exactly": "", "at least": "au moins ", "at most": "au plus "}


def _wrong_argument_count(exc: Exception, calls: dict, names: dict):
    """combinaison(5), sin(1, 2) : (message, position) en français, ou None.

    SymPy écrit « binomial takes exactly 2 arguments (1 given) » : on retrouve le
    nom Grapher (combinaison) parmi les fonctions appelées dans la formule."""
    match = _SYMPY_ARGUMENTS.fullmatch(str(exc))
    if not isinstance(exc, TypeError) or not match:
        return None
    sympy_name, how, count = match.groups()
    called = sorted((n for n in calls if getattr(names.get(n), "__name__", None) == sympy_name),
                    key=lambda n: calls[n][0])
    if not called:
        return None
    count = int(count)
    expected = f"{_HOW_MANY[how]}{count} argument{'s' if count > 1 else ''}"
    return f"nombre d'arguments incorrect ({called[0]} attend {expected})", calls[called[0]]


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
    infinite: bool = False,
) -> sp.Expr:
    """Valeur d'une variable « nom = formule » : un nombre réel, sans x ni y.
    infinite : accepte aussi infini et -infini (une borne d'aire)."""
    source = text.strip()
    lead = len(text) - len(text.lstrip())
    expr = parse(text, ("x", "y", "t"), functions, constants).expr
    if expr.free_symbols and len(letters_in(expr)) == len(expr.free_symbols):
        return expr   # Δ = b^2 - 4 a c : une formule sur des lettres sans valeur
    if expr.free_symbols:
        params = ("x, y" if Y in expr.free_symbols
                  else "x, t" if T in expr.free_symbols else "x")
        depends = sorted(str(s) for s in expr.free_symbols)
        raise ExpressionError(
            f"« {name} » dépend de {', '.join(depends)} : pour une fonction, "
            f"écrivez {name}({params}) = {source}",
            name_span(text, depends[0]),
        )
    if infinite and expr in (sp.oo, -sp.oo):
        return expr
    if not has_value(expr):
        raise ExpressionError(f"« {name} » n'a pas de valeur (infinie ou non définie) : {source}",
                              (lead, lead + len(source)))
    return expr


def has_value(expr: sp.Expr) -> bool:
    """Nombre (ou matrice de nombres) fini, réel ou complexe."""
    for element in (expr if is_matrix(expr) else [expr]):
        if isinstance(element, sp.Number):   # déjà un nombre (grandes matrices : rapide)
            if element.is_finite is not True:
                return False
            continue
        # Pas de complex() : il rendrait l'infini pour 10^400, qui a bien une valeur.
        value = sp.N(element)
        if not value.is_number or value.is_finite is not True:
            return False
    return True


def complex_parts(value) -> tuple[sp.Expr, sp.Expr] | None:
    """(partie réelle, partie imaginaire), exactes, d'un nombre complexe non réel ;
    None pour un nombre réel (ou ce qui n'est pas un nombre)."""
    if not isinstance(value, sp.Expr) or is_matrix(value) or not value.is_number:
        return None
    if value.is_real:
        return None
    try:
        approx = complex(sp.N(value))
    except (TypeError, ValueError):
        return None
    if abs(approx.imag) <= 1e-12 * max(1.0, abs(approx.real)):
        return None
    real, imag = sp.expand_complex(value).as_real_imag()
    return sp.simplify(real), sp.simplify(imag)


def complex_text(real: sp.Expr, imag: sp.Expr, part: Callable[[sp.Expr], str]) -> str:
    """« 3 + 4i », « -2i », « sqrt(2)/2 + sqrt(2)/2 i » : ``part`` écrit chaque partie."""
    negative = bool(imag.is_negative) or (imag.is_negative is None and float(sp.N(imag)) < 0)
    size = -imag if negative else imag
    text = part(size)
    if text == "1":
        imaginary = "i"
    elif re.fullmatch(r"[\d.,\s\u202f'’_]+", text):   # un nombre écrit en chiffres : 4i
        imaginary = f"{text}i"
    elif any(char in text for char in "+-"):
        imaginary = f"({text}) i"
    else:
        imaginary = f"{text} i"
    if real.is_zero:
        return f"-{imaginary}" if negative else imaginary
    return f"{part(real)} {'-' if negative else '+'} {imaginary}"


def _simplify_complex(value: sp.Expr) -> sp.Expr:
    if not value.is_number:
        return value
    real, imag = sp.expand_complex(value).as_real_imag()
    return sp.simplify(real) + sp.I * sp.simplify(imag)


def _is_plain(value: sp.Expr) -> bool:
    """Nombre écrit sans approximation utile : 3, 2.5, 3 + 4i."""
    parts = complex_parts(value) or (value,)
    return all(p.is_Rational or p.is_Float for p in parts)


def _approx_text(value: sp.Expr) -> str:
    """Valeur approchée (6 chiffres significatifs), réelle ou complexe."""
    if parts := complex_parts(value):
        return complex_text(*(sp.Float(float(sp.N(p))) for p in parts),
                            _six_digits)
    return _six_digits(value)


def _six_digits(value: sp.Expr) -> str:
    """6 chiffres significatifs, même au-delà de 1e308 : exp(1000) ≈ 1.97007e+434."""
    number = sp.N(value, 6)
    if number == 0 or 1e-300 < abs(number) < 1e300:   # float() suffit
        return f"{float(number):.6g}"
    mantissa, exponent = f"{sp.Float(number, 6):.5e}".split("e")
    return f"{float(mantissa):.6g}e{int(exponent):+03d}"


def format_value(value: sp.Expr) -> str:
    """« 2pi ≈ 6.28319 » ; les entiers et décimaux restent tels quels, et une fraction
    qui tombe juste en décimal s'écrit en décimal (5/2 -> 2.5, mais 1/3 ≈ 0.333333).

    Une matrice : « [1, 2; 3, 4] », ou « [sqrt(2)/2, …] ≈ [0.707107, …] »."""
    if value in (sp.oo, -sp.oo):   # une limite infinie
        return "+infini" if value == sp.oo else "-infini"
    if is_matrix(value):
        if value.has(sp.I):
            value = value.applyfunc(_simplify_complex)
        exact = format_matrix(value, _exact_text)
        if all(_is_plain(element) for element in value):
            return exact
        return f"{exact} ≈ {format_matrix(value, _approx_text)}"
    if value.has(sp.I):   # (1 + i)^8 -> 16 ; (3 + 4i)(1 - 2i) -> 11 - 2i
        value = _simplify_complex(value)
    if parts := complex_parts(value):
        exact = complex_text(*parts, _exact_text)
        if all(p.is_Rational or p.is_Float for p in parts):
            return exact
        return f"{exact} ≈ {_approx_text(value)}"
    exact = _exact_text(value)
    if exact != format_formula(value):    # décimal fini et court : 5/2 -> 2.5
        return exact
    if value.is_Integer or value.is_Float:
        return exact
    return f"{exact} ≈ {_six_digits(value)}"


def _exact_text(value: sp.Expr) -> str:
    """Écriture exacte ; une fraction au décimal fini et court s'écrit en décimal."""
    if parts := complex_parts(value):
        return complex_text(*parts, _exact_text)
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
    state: Mapping[str, sp.Symbol] | None = None,
) -> Expression:
    """Analyse une formule.

    ``variables`` vaut ("x",) ou ("x", "y") quand la fonction est déclarée
    explicitement (``f(x, y) = …``). Sinon, le type est déduit de la formule
    et une partie gauche ``y =`` / ``z =`` est acceptée.

    ``functions`` : fonctions définies plus haut par l'utilisateur, utilisables
    dans la formule (voir ``as_function``). ``constants`` : variables définies
    plus haut (``a = 2``), remplacées par leur valeur exacte. ``state`` : symboles
    supplémentaires permis (y, y'… d'une équation différentielle) ; la formule rendue
    n'a alors pas de version NumPy (l'appelant s'en charge).
    """
    source = text.strip()
    force_surface = False

    lone_equal = re.search(r"(?<![<>=!])=(?!=)", source)   # y = …, mais pas x == 1
    if variables is None and lone_equal:
        left, right = source[:lone_equal.start()], source[lone_equal.end():]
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
        return _parse(source, original, text, variables, functions, constants, force_surface,
                      whole, state)
    except ExpressionError as exc:
        if exc.span is None:
            exc.span = whole   # erreur non localisée : toute la formule
        raise exc.shifted(lead)


def _parse(source, original, text, variables, functions, constants, force_surface, whole,
           state=None):
    # convertir(3.5, km, m) -> ((3.5)*(1000)) : les noms d'unités disparaissent ici ;
    # depuis_base("FF", 16) -> (255) : les chiffres entre guillemets aussi.
    try:
        source = rewrite_bases(rewrite_units(source))
    except MatrixSyntaxError as exc:
        raise ExpressionError(str(exc), exc.span) from exc
    _check_characters(source)

    functions = dict(functions or {})
    names = {**_NAMES, **(constants or {}), **functions, conditions.COMPARE: conditions.compare}
    names.update(state or {})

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
        # Message précis venant de derive(…), primitive(…), integrale(…) : on souligne
        # le nom de la fonction (le premier mot du message).
        special = str(exc).split(" ", 1)[0]
        exc.span = exc.span or name_span(original, special if special in SPECIAL_FUNCTIONS
                                         else "derive")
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
    except conditions.ConditionError as exc:   # si(x), i < 1, [1, 2] < 3
        if exc.name == "si":
            span = name_span(original, "si")
        else:
            found = re.search(rf"(?<![<>=!]){re.escape(exc.name)}(?![<>=])", original)
            span = found.span() if found else None
        raise ExpressionError(str(exc), span) from exc
    except logique.LogicError as exc:   # et(2.5, 1), non(3), 3 << -1
        if exc.name[0].isalpha():
            span = name_span(original, exc.name)
        else:   # << ou >>
            at = original.find(exc.name)
            span = (at, at + len(exc.name)) if at >= 0 else None
        raise ExpressionError(str(exc), span) from exc
    except (ValueError, TypeError, NotImplementedError) as exc:
        if wrong := _wrong_argument_count(exc, calls, names):
            raise ExpressionError(*wrong) from exc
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
    allowed |= set((state or {}).values())

    unknown = sorted(str(s) for s in expr.free_symbols - allowed if not isinstance(s, Letter))
    # SymPy lit un mot inconnu lettre par lettre (vitese = v i t e s e) : on cite le mot tapé.
    if words := _misread_words(source, names, unknown):
        unknown = words
    if unknown:
        # On souligne le premier nom inconnu trouvé tel quel dans la formule.
        spans = sorted(s for s in (name_span(original, n) for n in unknown) if s)
        advice = ""
        if all(len(name) == 1 for name in unknown):
            advice = (f" (pour un calcul avec des lettres sans valeur, écrivez au-dessus : "
                      f"lettres {', '.join(unknown)})")
        raise ExpressionError(f"variable inconnue : {', '.join(unknown)}{advice}",
                              spans[0] if spans else whole)
    if state:
        if is_matrix(expr):
            raise ExpressionError("l'équation doit donner un nombre, pas une matrice", whole)
        return Expression(text=text, expr=expr, variables=symbols, _func=_not_drawable)

    if letters_in(expr):   # se calcule, mais ne se dessine pas tant qu'une lettre est libre
        return Expression(text=text, expr=expr, variables=symbols, _func=_not_drawable)

    if is_matrix(expr) and symbols == (T,):
        # Courbe paramétrée : c(t) = [x(t), y(t)].
        if len(expr) != 2 or 1 not in expr.shape:
            rows, cols = expr.shape
            raise ExpressionError(
                f"une courbe paramétrée rend un point [x, y] (2 nombres), pas une matrice "
                f"{rows}×{cols}", whole)
        try:
            func = lambdify_numpy(symbols, list(expr))
            expression = Expression(text=text, expr=expr, variables=symbols, _func=func)
            expression.evaluate_xy(np.linspace(-1.0, 1.0, 3))
        except Exception as exc:
            raise ExpressionError(f"impossible de calculer : {original}", whole) from exc
        return expression
    if is_matrix(expr):   # une matrice ne se dessine pas : pas de version NumPy
        return Expression(text=text, expr=expr, variables=symbols, _func=_not_drawable)
    if symbols == (T,):
        # z(t) = exp(i t) : un nombre complexe par instant, le point (Re z, Im z).
        try:
            func = lambdify_numpy(symbols, expr)
            with np.errstate(all="ignore"):
                values = np.asarray(func(np.linspace(-1.0, 1.0, 7)), dtype=complex)
        except Exception as exc:
            raise ExpressionError(f"impossible de calculer : {original}", whole) from exc
        if not np.any(np.abs(values.imag) > 1e-12):
            raise ExpressionError(
                "une fonction de t seul est une courbe paramétrée : elle rend un point [x, y], "
                "ex. c(t) = [cos(t), sin(t)], ou un nombre complexe, ex. z(t) = exp(i t) ; "
                "pour une courbe animée, écrivez f(x, t)", whole)
        return Expression(text=text, expr=expr, variables=symbols, _func=func)

    # Conversion en NumPy et essai de calcul : détecte ce que NumPy ne sait pas
    # évaluer (fonctions SymPy sans équivalent, infini complexe de 1/0…).
    try:
        func = lambdify_numpy(symbols, expr)
        expression = Expression(text=text, expr=expr, variables=symbols, _func=func)
        sample = np.linspace(-1.0, 1.0, 3)
        expression.evaluate(sample, sample, sample)
    except Exception as exc:
        raise ExpressionError(f"impossible de calculer : {original}", whole) from exc
    return expression


def _misread_words(source: str, names: Mapping, unknown: list[str]) -> list[str]:
    """Les mots inconnus que SymPy a découpés : ceux qui donnent une variable inconnue, ou qui
    mêlent une lettre déclarée à autre chose que des lettres et x, y, t (« ab » reste a × b)."""
    words = []
    for word in re.findall(r"(?<!\w)[^\W\d_]{2,}(?!\w)", source):
        if word in names or word in words:
            continue
        declared = [isinstance(names.get(char), Letter) for char in word]
        free = [known or char in "xyt" for known, char in zip(declared, word)]
        if any(char in unknown for char in word) or any(declared) and not all(free):
            words.append(word)
    return words


def _not_drawable(*args):
    raise ValueError("une fonction matricielle ne se dessine pas")
