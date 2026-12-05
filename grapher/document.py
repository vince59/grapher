"""Lecture du texte de l'éditeur : fonctions nommées et propriétés de rendu.

Format ::

    # commentaire
    f(x) = sin(x)
        couleur: rouge
        épaisseur: 3
        style: tirets

    h(x, y) = sin(x) * cos(y)
        palette: plasma

    x^2 - 1          # une formule seule marche aussi (nom automatique)

Chaque ligne ``propriété: valeur`` s'applique à la dernière fonction définie.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

import sympy as sp
from PySide6.QtGui import QColor

from grapher.expression import (
    CALL,
    CONSTANTS,
    FUNCTIONS,
    VARIABLES,
    Expression,
    ExpressionError,
    as_function,
    parse,
)

RESERVED = FUNCTIONS.keys() | CONSTANTS.keys() | VARIABLES.keys()

HEADER = re.compile(r"^\s*([A-Za-z_]\w*)\s*\(([^)]*)\)\s*=(.*)$")
PROPERTY = re.compile(r"^\s*([^\W\d]\w*)\s*:(.*)$")
_INLINE_COMMENT = re.compile(r"\s#(?=\s|$)")

COLORS = {
    "rouge": "#d62728", "bleu": "#1f77b4", "vert": "#2ca02c",
    "orange": "#ff7f0e", "violet": "#9467bd", "rose": "#e377c2",
    "marron": "#8c564b", "gris": "#7f7f7f", "noir": "#000000",
    "jaune": "#e6c300", "cyan": "#17becf", "blanc": "#ffffff",
}
LINE_STYLES = ("plein", "tirets", "pointilles")
PALETTES = ("viridis", "plasma", "inferno", "magma", "cividis", "turbo")


def normalize(word: str) -> str:
    """Minuscules sans accents : « Épaisseur » -> « epaisseur »."""
    decomposed = unicodedata.normalize("NFD", word.strip().lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def comment_start(line: str) -> int | None:
    """Position du « # » qui commence un commentaire, ou None.

    Un commentaire commence par « # » en début de ligne, ou par « # » suivi
    d'un espace : « #ff0000 » reste donc une couleur.
    """
    if line.lstrip().startswith("#"):
        return line.index("#")
    match = _INLINE_COMMENT.search(line)
    return match.start() + 1 if match else None


def resolve_color(value: str) -> str | None:
    """« rouge », « red » ou « #ff0000 » -> « #rrggbb » ; None si inconnue."""
    name = normalize(value)
    if name in COLORS:
        return COLORS[name]
    if QColor.isValidColorName(value.strip()):
        return QColor(value.strip()).name()
    return None


@dataclass
class Style:
    color: str | None = None     # None : couleur automatique
    width: float = 2.0           # courbes 2D
    line: str = "plein"          # courbes 2D
    palette: str = "viridis"     # surfaces 3D (si pas de couleur)
    visible: bool = True         # « visible: non » pour une fonction intermédiaire


@dataclass
class FunctionDef:
    label: str
    expression: Expression
    line: int                    # numéro de ligne (à partir de 1)
    name: str | None = None      # None pour une formule sans nom
    style: Style = field(default_factory=Style)


@dataclass
class Document:
    functions: list[FunctionDef] = field(default_factory=list)
    errors: list[tuple[int, str]] = field(default_factory=list)

    @property
    def names(self) -> set[str]:
        return {f.name for f in self.functions if f.name}

    @property
    def curves(self) -> list[FunctionDef]:
        """Courbes 2D à afficher."""
        return [f for f in self.functions if f.style.visible and not f.expression.is_surface]

    @property
    def surfaces(self) -> list[FunctionDef]:
        """Surfaces 3D à afficher."""
        return [f for f in self.functions if f.style.visible and f.expression.is_surface]


_SKIP = object()  # propriétés d'une fonction en erreur : ignorées


def _strip_comment(raw: str) -> str:
    cut = comment_start(raw)
    return (raw if cut is None else raw[:cut]).rstrip()


def parse_document(text: str) -> Document:
    doc = Document()
    lines = [_strip_comment(raw) for raw in text.splitlines()]

    # Toutes les fonctions déclarées (pour signaler « définie plus bas »).
    declared: dict[str, int] = {}
    for number, line in enumerate(lines, start=1):
        if header := HEADER.match(line):
            declared.setdefault(header.group(1), number)

    functions: dict[str, sp.Lambda] = {}   # fonctions utilisables par la suite
    failed: dict[str, int] = {}            # fonctions en erreur -> ligne
    current: FunctionDef | object | None = None

    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue

        name = None
        try:
            if prop := PROPERTY.match(line):
                if current is None:
                    raise ExpressionError("propriété sans fonction au-dessus")
                if current is not _SKIP:
                    _apply_property(current, prop.group(1), prop.group(2))
                continue

            current = _SKIP
            if header := HEADER.match(line):
                header_name, params, source = header.groups()
                if header_name in RESERVED:
                    raise ExpressionError(f"« {header_name} » est un nom réservé")
                if header_name in functions or header_name in failed:
                    raise ExpressionError(f"« {header_name} » est déjà définie")
                name = header_name
                variables = tuple(p.strip() for p in params.split(","))
                if variables not in (("x",), ("x", "y")):
                    raise ExpressionError("variables acceptées : (x) ou (x, y)")
                label = f"{name}({', '.join(variables)})"
            else:
                source, variables, label = line, None, line.strip()

            _check_calls(source, name, number, functions, failed, declared)
            expression = parse(source, variables, functions)
            if name:
                functions[name] = as_function(expression)

            current = FunctionDef(label=label, expression=expression, line=number, name=name)
            doc.functions.append(current)
        except ExpressionError as exc:
            doc.errors.append((number, str(exc)))
            if name:
                failed[name] = number

    return doc


def _check_calls(source, name, number, functions, failed, declared) -> None:
    """Messages clairs pour les appels à des fonctions de l'utilisateur."""
    for called in dict.fromkeys(m.group(1) for m in CALL.finditer(source)):
        if called == name:
            raise ExpressionError(f"« {name} » ne peut pas s'appeler elle-même")
        if called in failed:
            raise ExpressionError(f"« {called} » est en erreur (ligne {failed[called]})")
        if called not in functions and declared.get(called, 0) > number:
            raise ExpressionError(
                f"« {called} » est définie plus bas (ligne {declared[called]}) : "
                "définissez-la avant de l'utiliser"
            )


def _apply_property(func: FunctionDef, key: str, value: str) -> None:
    key, value = normalize(key), value.strip()
    surface = func.expression.is_surface

    if key in ("couleur", "color"):
        color = resolve_color(value)
        if color is None:
            raise ExpressionError(f"couleur inconnue : {value} (ex. rouge, #ff8800)")
        func.style.color = color
    elif key in ("epaisseur", "width"):
        if surface:
            raise ExpressionError("« épaisseur » ne s'applique qu'aux courbes 2D")
        try:
            width = float(value.replace(",", "."))
        except ValueError:
            width = 0
        if not 0 < width <= 20:
            raise ExpressionError("épaisseur : un nombre entre 0 et 20")
        func.style.width = width
    elif key == "style":
        if surface:
            raise ExpressionError("« style » ne s'applique qu'aux courbes 2D")
        if normalize(value) not in LINE_STYLES:
            raise ExpressionError("style : plein, tirets ou pointillés")
        func.style.line = normalize(value)
    elif key == "palette":
        if not surface:
            raise ExpressionError("« palette » ne s'applique qu'aux surfaces 3D")
        if normalize(value) not in PALETTES:
            raise ExpressionError(f"palette : {', '.join(PALETTES)}")
        func.style.palette = normalize(value)
    elif key == "visible":
        answer = normalize(value)
        if answer not in ("oui", "non", "yes", "no", "true", "false"):
            raise ExpressionError("visible : oui ou non")
        func.style.visible = answer in ("oui", "yes", "true")
    else:
        raise ExpressionError(
            f"propriété inconnue : {key} (couleur, épaisseur, style, palette, visible)"
        )
