"""Tracer une fonction à valeurs complexes : ψ(x) = exp(i x) n'est pas un nombre réel, on
choisit ce qu'on en montre avec la propriété ``vue`` de trace(…).

    re et im   (par défaut) partie réelle en trait plein, partie imaginaire en tirets
    re, im     une seule des deux
    module     |ψ|, la longueur du nombre complexe
    densité    |ψ|², la probabilité de présence en physique quantique
    argument   arg ψ, l'angle du nombre complexe, entre -π et π
    phase      |ψ|² rempli, colorié selon l'angle (la phase) : la couleur tourne avec ψ

Chaque fonction complexe devient une ou deux courbes réelles (``expand``) : le graphique les
trace, les cadre et les suit au curseur comme les autres.
"""

from __future__ import annotations

import colorsys
from dataclasses import dataclass, replace
from typing import Callable

import numpy as np

VIEWS: dict[str, tuple[str, Callable[[np.ndarray], np.ndarray]]] = {
    # nom (sans accent) : (étiquette, valeur réelle tirée du complexe)
    "re": ("Re {}", np.real),
    "im": ("Im {}", np.imag),
    "module": ("|{}|", np.abs),
    "densite": ("|{}|²", lambda z: np.abs(z) ** 2),
    "argument": ("arg {}", np.angle),
    "phase": ("|{}|², couleur = phase", lambda z: np.abs(z) ** 2),
}
BOTH = "re et im"
VIEW_NAMES = "re et im, re, im, module, densité, argument, phase"


def view_of(func) -> str | None:
    """La vue d'une courbe : celle demandée, « re et im » pour une fonction complexe, sinon
    None (une fonction réelle se trace telle quelle)."""
    if func.style.view:
        return func.style.view
    expression = func.expression
    if expression.is_parametric or expression.is_surface or expression.is_matrix:
        return None
    return BOTH if expression.is_complex_valued else None


@dataclass(frozen=True)
class PartExpression:
    """Une partie réelle d'une expression complexe, avec l'interface d'Expression que le
    graphique 2D utilise (evaluate et les indicateurs)."""

    source: object                     # Expression
    part: Callable[[np.ndarray], np.ndarray]

    is_parametric = False
    is_surface = False
    is_matrix = False
    is_complex_valued = False

    @property
    def is_animated(self) -> bool:
        return self.source.is_animated

    @property
    def variables(self):
        return self.source.variables

    @property
    def text(self) -> str:
        return self.source.text

    def evaluate(self, x: np.ndarray, y=None, t=None) -> np.ndarray:
        with np.errstate(all="ignore"):
            out = np.asarray(self.part(self.source.evaluate_complex(x, t=t)), dtype=float)
        out = out.copy()
        out[~np.isfinite(out)] = np.nan
        return out


def expand(func, color: str) -> list:
    """Les courbes réelles à dessiner pour ``func`` (elle-même si elle est réelle)."""
    view = view_of(func)
    if view is None:
        return [func]
    names = ("re", "im") if view == BOTH else (view,)
    parts = []
    for name in names:
        label, part = VIEWS[name]
        style = replace(func.style, color=color)
        if name == "im" and view == BOTH:
            style.line = "tirets"   # Im en tirets, de la même couleur que Re
        parts.append(replace(func, name=label.format(func.name), label=label.format(func.label),
                             expression=PartExpression(func.expression, part), style=style))
    return parts


def phase_colors(z: np.ndarray, alpha: int = 200) -> list[tuple[int, int, int, int]]:
    """Une couleur par point selon l'angle de z : rouge pour 0, puis jaune, vert, cyan,
    bleu, magenta en tournant (π : cyan)."""
    hues = (np.angle(z) / (2 * np.pi)) % 1.0
    colors = []
    for hue in hues:
        if not np.isfinite(hue):
            colors.append((0, 0, 0, 0))
            continue
        r, g, b = colorsys.hsv_to_rgb(float(hue), 0.85, 0.95)
        colors.append((int(r * 255), int(g * 255), int(b * 255), alpha))
    return colors
