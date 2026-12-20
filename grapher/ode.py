"""Équations différentielles : y''(x) = -y(x), y(0) = 1, y'(0) = 0.

La solution se calcule pas à pas (Runge-Kutta de Dormand-Prince, à pas adaptatif), en
partant de x0 vers la droite et vers la gauche, **à la demande** : seulement jusqu'où le
tracé en a besoin, et en gardant les pas déjà faits. Entre deux pas, une interpolation
d'Hermite (valeur et pente connues aux deux bouts) donne la courbe.

Côté SymPy, la solution est une fonction comme les autres : ``y(x)``, ``y'(x)``, ``y(2)``,
``g(x) = 2 y(x)`` et ``trace(y, y')`` marchent. Chaque dérivée est une classe de fonction
dont la version NumPy (``_imp_``) interpole les pas calculés.
"""

from __future__ import annotations

import math
import threading
from functools import lru_cache
from collections import OrderedDict

import numpy as np
import sympy as sp

# Dormand-Prince 5(4) : coefficients du tableau de Butcher.
_C = (0.0, 1 / 5, 3 / 10, 4 / 5, 8 / 9, 1.0, 1.0)
_A = (
    (),
    (1 / 5,),
    (3 / 40, 9 / 40),
    (44 / 45, -56 / 15, 32 / 9),
    (19372 / 6561, -25360 / 2187, 64448 / 6561, -212 / 729),
    (9017 / 3168, -355 / 33, 46732 / 5247, 49 / 176, -5103 / 18656),
    (35 / 384, 0.0, 500 / 1113, 125 / 192, -2187 / 6784, 11 / 84),
)
_B = (35 / 384, 0.0, 500 / 1113, 125 / 192, -2187 / 6784, 11 / 84, 0.0)
_E = (71 / 57600, 0.0, -71 / 16695, 71 / 1920, -17253 / 339200, 22 / 525, -1 / 40)   # B - B*

RTOL, ATOL = 1e-9, 1e-12
MAX_STEP = 0.1          # assez fin pour que l'interpolation entre deux pas soit invisible
MAX_STEPS = 200_000     # par côté : au-delà, la courbe s'arrête (NaN)
BLOW_UP = 1e150         # la solution « explose » : on s'arrête là
MAX_ORDER = 4


class OdeError(ValueError):
    pass


class _Branch:
    """Les pas faits d'un côté de x0 (direction +1 ou -1)."""

    def __init__(self, x0: float, state: np.ndarray, slope: np.ndarray, direction: int):
        self.direction = direction
        self.xs = [x0]
        self.states = [state]
        self.slopes = [slope]   # dérivée de l'état : (y', y'', …, f)
        self.h = 0.01
        self.stopped = False

    @property
    def reach(self) -> float:
        return self.xs[-1]


class OdeSolution:
    """Solution de y^(n) = f(x, y, y', …, y^(n-1)[, t]) avec y^(k)(x0) = initial[k]."""

    def __init__(self, rhs, order: int, x0: float, initial: list[float], uses_t: bool):
        self.rhs = rhs           # rhs(x, s0, …, s_{n-1}, t) -> y^(n), sur des nombres ou tableaux
        self.order = order
        self.x0 = x0
        self.initial = np.array(initial, dtype=float)
        self.uses_t = uses_t
        self._runs: OrderedDict = OrderedDict()   # t -> (branche droite, branche gauche, cache)

    # --- intégration -------------------------------------------------------------
    def _slope(self, x: float, state, t: float) -> list[float]:
        """Dérivée de l'état (y, y', …) : (y', …, y^(n)). Nombres Python : sur de si petits
        états, les tableaux NumPy coûtent plus qu'ils ne rapportent."""
        top = self.rhs(x, *state, t)
        if type(top) is not float:
            top = complex(top)
            if abs(top.imag) > 1e-12 * (1 + abs(top.real)):
                raise OdeError("l'équation donne un nombre complexe : seules les solutions "
                               "réelles sont calculées")
            top = top.real
        return [*state[1:], top]

    def _run(self, t):
        key = None if not self.uses_t else round(float(t), 12)
        if key in self._runs:
            self._runs.move_to_end(key)
            return self._runs[key]
        tt = 0.0 if key is None else key
        initial = [float(v) for v in self.initial]
        with np.errstate(all="ignore"):
            slope = self._slope(self.x0, initial, tt)
        run = [_Branch(self.x0, initial, slope, +1), _Branch(self.x0, initial, slope, -1), None]
        self._runs[key] = run
        if len(self._runs) > 64:
            self._runs.popitem(last=False)
        return run

    def _extend(self, branch: _Branch, target: float, t: float) -> bool:
        """Avance la branche jusqu'à target ; True si elle a bougé."""
        d = branch.direction
        n = self.order
        moved = False
        x, y, k1 = branch.xs[-1], branch.states[-1], branch.slopes[-1]
        h = branch.h
        slope, sqrt, isfinite = self._slope, math.sqrt, math.isfinite
        with np.errstate(all="ignore"):
            while not branch.stopped and (target - x) * d > 0:
                if len(branch.xs) > MAX_STEPS:
                    branch.stopped = True
                    break
                h = min(h, MAX_STEP, abs(target - x) + 1e-12)
                hs = h * d
                ks = [k1]
                try:
                    for i in range(1, 7):
                        row = _A[i]
                        yi = [y[j] + hs * sum(a * k[j] for a, k in zip(row, ks)) for j in range(n)]
                        ks.append(slope(x + _C[i] * hs, yi, t))
                    y_new = [y[j] + hs * sum(b * k[j] for b, k in zip(_B, ks) if b)
                             for j in range(n)]
                    total = 0.0
                    for j in range(n):
                        error = hs * sum(e * k[j] for e, k in zip(_E, ks) if e)
                        scale = ATOL + RTOL * max(abs(y[j]), abs(y_new[j]))
                        total += (error / scale) ** 2
                    norm = sqrt(total / n)
                except Exception:   # sqrt(y) avec y < 0, 1/0… : la courbe s'arrête là
                    branch.stopped = True
                    break
                if not isfinite(norm) or not all(isfinite(v) for v in y_new):
                    if h < 1e-12:
                        branch.stopped = True
                        break
                    h *= 0.25
                    continue
                if norm <= 1.0:
                    x, y, k1 = x + hs, y_new, ks[6]
                    branch.xs.append(x)
                    branch.states.append(y)
                    branch.slopes.append(k1)
                    moved = True
                    if max(abs(v) for v in y) > BLOW_UP:
                        branch.stopped = True
                h *= min(5.0, max(0.2, 0.9 * norm ** -0.2)) if norm > 0 else 5.0
                if h < 1e-12:
                    branch.stopped = True
        branch.h = h
        return moved

    # --- lecture ---------------------------------------------------------------
    def values(self, x, k: int, t=None) -> np.ndarray:
        """y^(k) aux points x (NaN là où la solution n'a pas pu être calculée)."""
        x = np.asarray(x, dtype=float)
        if self.uses_t and np.ndim(t) and np.size(t) > 1:
            t = np.broadcast_to(np.asarray(t, dtype=float), np.broadcast(x, t).shape)
            x = np.broadcast_to(x, t.shape)
            out = np.full(x.shape, np.nan)
            for value in np.unique(t):
                mask = t == value
                out[mask] = self.values(x[mask], k, float(value))
            return out
        t = 0.0 if t is None else float(np.asarray(t, dtype=float).reshape(-1)[0])
        run = self._run(t)
        finite = x[np.isfinite(x)]
        if finite.size:
            right, left, _ = run
            moved = self._extend(right, float(finite.max()), t)
            moved = self._extend(left, float(finite.min()), t) or moved
            if moved or run[2] is None:
                run[2] = self._tables(left, right)
        xs, states, slopes = run[2]
        return self._interpolate(x, k, xs, states, slopes, t)

    @staticmethod
    def _tables(left: _Branch, right: _Branch):
        xs = np.array(left.xs[:0:-1] + right.xs)
        states = np.array(left.states[:0:-1] + right.states)
        slopes = np.array(left.slopes[:0:-1] + right.slopes)
        return xs, states, slopes

    def _interpolate(self, x, k, xs, states, slopes, t):
        out = np.full(x.shape, np.nan)
        inside = np.isfinite(x) & (x >= xs[0]) & (x <= xs[-1])
        if not inside.any():
            return out
        xi = x[inside]
        if k == self.order:   # y^(n) : l'équation elle-même, sur l'état interpolé
            state = [self._hermite(xi, j, xs, states, slopes) for j in range(self.order)]
            with np.errstate(all="ignore"):
                top = np.asarray(self.rhs(xi, *state, t), dtype=complex)
            out[inside] = np.broadcast_to(np.where(np.abs(top.imag) < 1e-12, top.real, np.nan),
                                          xi.shape)
            return out
        out[inside] = self._hermite(xi, k, xs, states, slopes)
        return out

    @staticmethod
    def _hermite(xi, k, xs, states, slopes):
        if len(xs) == 1:
            return np.full(xi.shape, states[0, k])
        i = np.clip(np.searchsorted(xs, xi) - 1, 0, len(xs) - 2)
        x0, x1 = xs[i], xs[i + 1]
        h = x1 - x0
        s = (xi - x0) / h
        y0, y1 = states[i, k], states[i + 1, k]
        d0, d1 = slopes[i, k] * h, slopes[i + 1, k] * h
        s2, s3 = s * s, s * s * s
        return ((2 * s3 - 3 * s2 + 1) * y0 + (s3 - 2 * s2 + s) * d0
                + (-2 * s3 + 3 * s2) * y1 + (s3 - s2) * d1)


# Même équation, mêmes conditions : la même solution, d'une frappe à l'autre (le document
# est relu à chaque touche ; on ne recalcule pas les pas déjà faits).
_SOLUTIONS: OrderedDict = OrderedDict()


def solution(rhs_expr: sp.Expr, state: tuple[sp.Symbol, ...], x: sp.Symbol, t: sp.Symbol,
             x0: float, initial: list[float]) -> OdeSolution:
    from grapher.expression import lambdify_numpy
    uses_t = t in rhs_expr.free_symbols
    key = (sp.srepr(rhs_expr), state, x0, tuple(initial))
    if key in _SOLUTIONS:
        _SOLUTIONS.move_to_end(key)
        return _SOLUTIONS[key]
    rhs = lambdify_numpy((x, *state, t), rhs_expr)
    found = OdeSolution(rhs, len(state), x0, initial, uses_t)
    found._run(0.0)   # erreur immédiate si l'équation ne se calcule pas au départ
    _SOLUTIONS[key] = found
    if len(_SOLUTIONS) > 32:
        _SOLUTIONS.popitem(last=False)
    return found


def functions(name: str, found: OdeSolution) -> list[type]:
    """Les classes SymPy y, y', y''… (jusqu'à l'ordre de l'équation)."""
    classes: list[type] = []

    def make(k: int) -> type:
        def numeric(x, t=None, _k=k):
            return found.values(x, _k, t)

        def fdiff(self, argindex=1, _k=k):
            if argindex != 1:
                raise OdeError(f"{name} : seule la dérivée en x est connue")
            if _k + 1 >= len(classes):
                raise OdeError(f"{name} : dérivées connues jusqu'à l'ordre {found.order}")
            return classes[_k + 1](*self.args)

        def value_at(args):
            value = numeric(np.array([float(args[0])]),
                            float(args[1]) if len(args) > 1 else None)[0]
            # 8 chiffres : ceux que le calcul pas à pas garantit (y(π) = -1, pas -0.9999999996).
            return sp.Float(float(f"{value:.8g}")) if np.isfinite(value) else sp.nan

        def evalf(self, prec):
            return value_at(self.args) if all(arg.is_number for arg in self.args) else None

        @classmethod
        def evaluate(cls, *args):
            # y(2) : directement un nombre (calculé, pas exact) ; y(x) reste une fonction.
            if all(arg.is_number and arg.is_real for arg in args):
                return value_at(args)
            return None

        # Nom interne : « y » seul entrerait en conflit avec la variable y des surfaces
        # dans le code NumPy généré ; l'affichage remet y, y', y'' (GrapherPrinter).
        internal = f"{name}__ode{k}"
        return type(internal, (sp.Function,), {
            "nargs": 2 if found.uses_t else 1,
            "_imp_": staticmethod(numeric),
            "fdiff": fdiff,
            "_eval_evalf": evalf,
            "eval": evaluate,
            "ode_name": name,
            "ode_order": k,
        })

    for k in range(found.order + 1):
        classes.append(make(k))
    return classes


# --- La formule exacte, quand elle existe ------------------------------------------------

EXACT_TIMEOUT = 3.0
# Recettes de dsolve essayées, dans l'ordre. Les autres (séries, groupes de Lie, équation
# « autonome conservée » du pendule…) peuvent calculer sans fin ou rendent une forme implicite.
SAFE_HINTS = ("nth_linear_constant_coeff_homogeneous",
              "nth_linear_constant_coeff_undetermined_coefficients",
              "1st_linear", "Bernoulli", "1st_rational_riccati", "separable",
              "nth_linear_euler_eq_homogeneous",
              "nth_linear_constant_coeff_variation_of_parameters", "1st_exact", "factorable")
_EXACT: OrderedDict = OrderedDict()


def _exact_number(value: float) -> sp.Expr:
    """90.0 -> 90, 1.5 -> 3/2, 3.14159… -> pi : les conditions de départ, en exact."""
    guess = sp.nsimplify(value, [sp.pi, sp.E], tolerance=1e-12)
    return guess if abs(float(guess) - value) <= 1e-12 * (1 + abs(value)) \
        else sp.Rational(repr(value))


def _solve_exact(rhs_expr, state, x, x0: float, initial: list[float]):
    exact = sp.nsimplify(rhs_expr, rational=True)   # -0.1 -> -1/10 : dsolve préfère l'exact
    unknown = sp.Function("Y")
    order = len(state)
    equation = sp.Eq(unknown(x).diff(x, order),
                     exact.subs({state[k]: unknown(x).diff(x, k) for k in range(order)}))
    point = _exact_number(x0)
    conditions = {(unknown(x).diff(x, k) if k else unknown(x)).subs(x, point): _exact_number(v)
                  for k, v in enumerate(initial)}
    hints = sp.classify_ode(equation, unknown(x))
    for hint in (h for h in SAFE_HINTS if h in hints):
        try:
            found = sp.dsolve(equation, unknown(x), ics=conditions, hint=hint)
        except Exception:
            continue
        formula = _usable(found, unknown, x)
        if formula is not None:
            return formula
    return None


def _usable(found, unknown, x):
    """La formule de « Y(x) = … », ou None : plusieurs solutions, équation implicite,
    intégrale non calculée, constante restée inconnue, nombres complexes."""
    if isinstance(found, list) or found.lhs != unknown(x):
        return None
    formula = found.rhs
    if formula.has(unknown, sp.Integral) or formula.free_symbols - {x}:
        return None
    if formula.has(sp.I):
        formula = sp.simplify(formula.rewrite(sp.cos))
        if formula.has(sp.I):
            return None
    return formula


def exact_formula(rhs_expr: sp.Expr, state: tuple[sp.Symbol, ...], x: sp.Symbol,
                  x0: float, initial: list[float], found: OdeSolution) -> sp.Expr | None:
    """La solution en formule (20 + 70 exp(-x/10)) si SymPy sait résoudre l'équation, None
    sinon (le pendule : aucune formule usuelle n'existe). Vérifiée contre le calcul pas à pas,
    et abandonnée au-delà de quelques secondes."""
    from grapher.expression import lambdify_numpy
    key = (sp.srepr(rhs_expr), state, x0, tuple(initial))
    if key in _EXACT:
        _EXACT.move_to_end(key)
        return _EXACT[key]
    result: list = []

    def run():
        try:
            result.append(_solve_exact(rhs_expr, state, x, x0, initial))
        except Exception:   # équation que dsolve ne sait pas classer
            result.append(None)

    # Un fil « démon » : s'il calcule encore après le délai, on l'abandonne sans bloquer
    # ni les autres calculs ni la fermeture de Grapher.
    worker = threading.Thread(target=run, daemon=True, name="formule-exacte")
    worker.start()
    worker.join(EXACT_TIMEOUT)
    formula = result[0] if result else None
    if formula is not None:   # la formule doit redonner les valeurs calculées pas à pas
        try:
            xs = x0 + np.array([0.0, 0.25, 0.5, 1.0, 2.0, 3.0])
            computed = found.values(xs, 0, None)
            keep = np.isfinite(computed)   # au-delà d'une explosion (y' = y²) : rien à comparer
            with np.errstate(all="ignore"):
                exact_values = np.broadcast_to(lambdify_numpy((x,), formula)(xs[keep]),
                                               computed[keep].shape)
            if keep.sum() < 2 or not np.allclose(exact_values, computed[keep], rtol=1e-6,
                                                 atol=1e-8):
                formula = None
        except Exception:
            formula = None
    _EXACT[key] = formula
    if len(_EXACT) > 32:
        _EXACT.popitem(last=False)
    return formula


@lru_cache(maxsize=64)
def formula_derivative(formula: sp.Expr, x: sp.Symbol, k: int) -> sp.Expr:
    """La dérivée k-ième de la formule exacte, simplifiée (sinon y' s'étale sur trois lignes)."""
    return sp.simplify(sp.diff(formula, x, k)) if k else formula

