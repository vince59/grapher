"""Lecture du texte de l'éditeur : fonctions nommées, propriétés, instruction trace.

Format ::

    # commentaire
    lgt = 2          # variable : un nombre, utilisable dans les formules
    f(x) = sin(x) + lgt
        couleur: rouge
        épaisseur: 3
        style: tirets

    h(x, y) = sin(x) * cos(y)
        palette: plasma

    trace(h, f)      # les fonctions dessinées, dans cet ordre

Chaque ligne ``propriété: valeur`` s'applique à la dernière fonction définie.
Seules les fonctions citées par ``trace`` sont dessinées : sans ``trace``, rien ne l'est.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

import sympy as sp
from PySide6.QtGui import QColor

from grapher.greek import PYTHON_KEYWORDS, SHORTCUTS

from grapher.expression import (
    CALL,
    CONSTANTS,
    FUNCTIONS,
    SPECIAL_FUNCTIONS,
    VARIABLES,
    Expression,
    ExpressionError,
    as_function,
    derivative,
    format_formula,
    format_value,
    parse,
    parse_constant,
)

KEYWORDS = {"trace"}
RESERVED = (FUNCTIONS.keys() | SPECIAL_FUNCTIONS.keys() | CONSTANTS.keys()
            | VARIABLES.keys() | KEYWORDS | PYTHON_KEYWORDS)

HEADER = re.compile(r"^\s*([^\W\d]\w*)\s*\(([^)]*)\)\s*=(.*)$")   # f(x) = …
VARDEF = re.compile(r"^\s*([^\W\d]\w*)\s*=(.*)$")                   # a = …
TRACE = re.compile(r"^\s*(trace)\s*\((.*)\)\s*$")
_TRACE_ARG = re.compile(r"([^\W\d]\w*)('*)")   # f, f', f''…
_NAME_USE = re.compile(r"(?<![^\W\d])([^\W\d]\w*)")   # noms utilisés dans une formule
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


@dataclass
class FunctionDef:
    name: str
    label: str                   # « f(x) », « s(x, y) » : texte de la légende
    expression: Expression
    line: int                    # numéro de ligne (à partir de 1)
    style: Style = field(default_factory=Style)


@dataclass
class Document:
    functions: list[FunctionDef] = field(default_factory=list)
    errors: list[tuple[int, str]] = field(default_factory=list)
    # Fonctions citées par trace(...) — y compris f', f''… —, None sans trace.
    traced: list[FunctionDef] | None = None
    # Forme symbolique de chaque fonction valide, pour describe().
    lambdas: dict[str, sp.Lambda] = field(default_factory=dict)
    # Variables « a = 2 » : valeur exacte.
    constants: dict[str, sp.Expr] = field(default_factory=dict)

    @property
    def names(self) -> set[str]:
        return {f.name for f in self.functions}

    def displayed(self) -> list[FunctionDef]:
        """Fonctions à dessiner : celles de trace(...), dans leur ordre (aucune sans trace)."""
        return list(self.traced or [])

    def describe(self, token: str) -> str | None:
        """Formule calculée de « f » ou « f' » : « f'(x) = 3x^2/4 - 3 », None si inconnue.

        Pour une variable : sa valeur, « a = 2pi ≈ 6.28319 ».
        """
        if token in self.constants:
            return f"{token} = {format_value(self.constants[token])}"
        match = _TRACE_ARG.fullmatch(token)
        if not match or match.group(1) not in self.lambdas:
            return None
        name, primes = match.groups()
        function = self.lambdas[name]
        if primes:
            try:
                function = derivative(function, len(primes), name)
            except ExpressionError:
                return None
        params = ", ".join(str(v) for v in function.variables)
        return f"{token}({params}) = {format_formula(function.expr)}"

    @property
    def curves(self) -> list[FunctionDef]:
        """Courbes 2D à afficher."""
        return [f for f in self.displayed() if not f.expression.is_surface]

    @property
    def surfaces(self) -> list[FunctionDef]:
        """Surfaces 3D à afficher."""
        return [f for f in self.displayed() if f.expression.is_surface]


_SKIP = object()      # propriétés d'une fonction en erreur : ignorées
_TRACE = object()     # propriétés placées sous un trace(...) : erreur
_VARIABLE = object()  # propriétés placées sous une variable : erreur


def strip_comment(raw: str) -> str:
    cut = comment_start(raw)
    return (raw if cut is None else raw[:cut]).rstrip()


def parse_document(text: str) -> Document:
    doc = Document()
    lines = [strip_comment(raw) for raw in text.splitlines()]

    # Toutes les fonctions et variables déclarées (pour signaler « définie plus bas »).
    declared: dict[str, int] = {}
    for number, line in enumerate(lines, start=1):
        definition = HEADER.match(line) or VARDEF.match(line)
        if definition and definition.group(1) not in RESERVED:
            declared.setdefault(definition.group(1), number)

    functions: dict[str, sp.Lambda] = {}   # fonctions utilisables par la suite
    constants: dict[str, sp.Expr] = {}     # variables utilisables par la suite
    failed: dict[str, int] = {}            # fonctions et variables en erreur -> ligne
    traces: list[tuple[int, str]] = []     # (ligne, argument) de chaque trace(...)
    current: FunctionDef | object | None = None

    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue

        name = None
        try:
            if prop := PROPERTY.match(line):
                if current is None:
                    raise ExpressionError("propriété sans fonction au-dessus")
                if current is _TRACE:
                    raise ExpressionError(
                        "propriété sous trace(…) : placez-la sous la fonction concernée"
                    )
                if current is _VARIABLE:
                    raise ExpressionError(
                        "propriété sous une variable : les propriétés s'appliquent aux fonctions"
                    )
                if current is not _SKIP:
                    _apply_property(current, prop.group(1), prop.group(2))
                continue

            if trace := TRACE.match(line):
                current = _TRACE
                args = [a.strip() for a in trace.group(2).split(",")]
                if args == [""]:
                    raise ExpressionError("trace : indiquez au moins une fonction, ex. trace(f, g)")
                traces.extend((number, arg) for arg in args)
                continue

            current = _SKIP
            definition = HEADER.match(line) or VARDEF.match(line)
            if not definition:
                raise ExpressionError(_unnamed_hint(line))   # formule sans nom
            new_name = definition.group(1)
            if definition.re is VARDEF and new_name in VARIABLES:
                # « y = 2x + 1 » : une fonction sans nom ; « x = 2 » : x ne prend pas de valeur.
                source = definition.group(2).strip()
                if _uses(source, "x") or _uses(source, "y"):
                    raise ExpressionError(_unnamed_hint(source))
                raise ExpressionError(
                    f"« {new_name} » est la variable des fonctions, elle ne peut pas recevoir "
                    f"de valeur : choisissez un autre nom, ex. {new_name}0 = {source}"
                )
            if new_name in RESERVED:
                raise ExpressionError(_reserved_message(new_name))
            if new_name in functions or new_name in constants or new_name in failed:
                raise ExpressionError(f"« {new_name} » est déjà définie")
            name = new_name   # à partir d'ici, une erreur marque ce nom « en erreur »

            if definition.re is VARDEF:
                current = _VARIABLE
                source = definition.group(2)
                _check_names(source, name, number, functions, constants, failed, declared)
                constants[name] = parse_constant(source, name, functions, constants)
                continue

            _, params, source = definition.groups()
            variables = tuple(p.strip() for p in params.split(","))
            if variables not in (("x",), ("x", "y")):
                raise ExpressionError("variables acceptées : (x) ou (x, y)")

            _check_names(source, name, number, functions, constants, failed, declared)
            expression = parse(source, variables, functions, constants)
            functions[name] = as_function(expression)

            label = f"{name}({', '.join(variables)})"
            current = FunctionDef(name=name, label=label, expression=expression, line=number)
            doc.functions.append(current)
        except ExpressionError as exc:
            doc.errors.append((number, str(exc)))
            if name:
                failed[name] = number

    doc.lambdas = functions
    doc.constants = constants
    if traces:
        doc.traced = _resolve_traces(traces, doc, failed)
    doc.errors.sort(key=lambda e: e[0])
    return doc


def _unnamed_hint(line: str) -> str:
    """Message pour une ligne qui n'est ni une fonction, ni une propriété, ni trace."""
    formula = line.strip()
    if re.match(r"^[yz]\s*=", formula):
        formula = formula.split("=", 1)[1].strip()
    if "=" in formula or not formula:
        return "ligne non reconnue : attendu « nom(x) = formule », « propriété: valeur » ou trace(…)"
    params = "x, y" if _uses(formula, "y") else "x"
    return f"donnez un nom à la fonction : f({params}) = {formula}"


def _resolve_traces(traces, doc: Document, failed) -> list[FunctionDef]:
    """Vérifie les noms cités par trace(...) ; renvoie les fonctions à tracer.

    Une dérivée (« f' ») est construite à la volée, avec le style par défaut.
    """
    by_name = {f.name: f for f in doc.functions}
    traced: list[FunctionDef] = []
    seen: dict[str, int] = {}
    for number, arg in traces:
        match = _TRACE_ARG.fullmatch(arg)
        name = match.group(1) if match else None
        error = None
        if not match:
            error = f"« {arg} » n'est pas un nom de fonction (écrivez trace(f), pas trace(f(x)))"
        elif arg in seen:
            error = f"« {arg} » est déjà cité (ligne {seen[arg]})"
        elif name in failed:
            error = f"« {name} » est en erreur (ligne {failed[name]})"
        elif name in doc.constants:
            error = f"« {name} » est une variable, pas une fonction : elle ne se dessine pas"
        elif name not in by_name:
            error = f"« {name} » n'est pas définie"
        elif arg == name:
            traced.append(by_name[name])
        else:
            try:
                expression = parse(f"{arg}(x)", ("x",), doc.lambdas)
            except ExpressionError as exc:
                error = str(exc)
            else:
                traced.append(FunctionDef(name=arg, label=f"{arg}(x)",
                                          expression=expression, line=number))
        if error:
            doc.errors.append((number, f"trace : {error}"))
        else:
            seen[arg] = number
    return traced


def _reserved_message(name: str) -> str:
    if name in PYTHON_KEYWORDS:
        greek = SHORTCUTS.get(name)   # « lambda » : la lettre existe
        advice = (f"écrivez {greek} (tapez \\{name} puis espace)" if greek
                  else "choisissez un autre nom")
        return f"« {name} » est un mot réservé de Python, le langage du programme : {advice}"
    if name in CONSTANTS:
        kind = "une constante prédéfinie"
    elif name in KEYWORDS or name in SPECIAL_FUNCTIONS:
        kind = "un mot du langage"
    elif name in VARIABLES:
        kind = "la variable des fonctions"
    else:
        kind = "une fonction prédéfinie"
    return f"« {name} » est {kind} (nom réservé) : choisissez un autre nom"


def _uses(source: str, variable: str) -> bool:
    """La formule utilise-t-elle x (ou y) ? Vrai pour « 2x », faux pour « x2 » ou « max »."""
    return re.search(rf"(?<![^\W\d]){variable}(?!\w)", source) is not None


def _check_names(source, name, number, functions, constants, failed, declared) -> None:
    """Messages clairs pour les fonctions et variables de l'utilisateur utilisées
    dans une formule : auto-référence, nom en erreur, nom défini plus bas,
    variable écrite comme une fonction."""
    # « a(x) » avec a = 2 serait lu comme 2 × x : on refuse l'ambiguïté.
    for called in dict.fromkeys(m.group(1) for m in CALL.finditer(source)):
        if called in constants:
            raise ExpressionError(
                f"« {called} » est une variable, pas une fonction : "
                f"pour multiplier, écrivez {called} x ou {called}*(…)"
            )
    for used in dict.fromkeys(m.group(1) for m in _NAME_USE.finditer(source)):
        if used == name:
            raise ExpressionError(f"« {name} » ne peut pas s'utiliser elle-même")
        if used in failed:
            raise ExpressionError(f"« {used} » est en erreur (ligne {failed[used]})")
        if used not in functions and used not in constants and declared.get(used, 0) > number:
            raise ExpressionError(
                f"« {used} » est définie plus bas (ligne {declared[used]}) : "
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
        raise ExpressionError(
            "« visible » n'existe plus : seules les fonctions citées dans trace(…) sont dessinées"
        )
    else:
        raise ExpressionError(
            f"propriété inconnue : {key} (couleur, épaisseur, style, palette)"
        )
