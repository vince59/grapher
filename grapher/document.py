"""Lecture du texte de l'éditeur : variables, fonctions, instruction trace.

Format ::

    # commentaire
    lgt = 2          # variable : un nombre, utilisable dans les formules
    f(x) = sin(x) + lgt
    h(x, y) = sin(x) * cos(y)

    # les fonctions dessinées, dans cet ordre, avec leur rendu entre accolades
    trace(h {palette: plasma}, f {couleur: rouge, épaisseur: 3})

Les définitions décrivent les mathématiques ; trace décrit ce qu'on montre et comment.
Seules les fonctions citées par ``trace`` sont dessinées : sans ``trace``, rien ne l'est.
"""

from __future__ import annotations

import math

import numpy as np
from fractions import Fraction
import re
import unicodedata
from dataclasses import dataclass, field, replace

import sympy as sp
from PySide6.QtGui import QColor

from grapher import ode
from grapher.notation import line_latex, output_latex
from grapher.greek import PYTHON_KEYWORDS, SHORTCUTS
from grapher.matrix import MatrixSyntaxError, format_matrix, is_matrix
from grapher.complexview import BOTH, VIEW_NAMES, VIEWS
from grapher.bases import (BASE_FUNCTIONS, base_text, check_base, en_base_call, mask_strings,
                           rationalize_decimals)
from grapher.units import UNIT_FUNCTIONS, conversion_table, mask_units, tableau_call

from grapher.expression import (
    CALL,
    CONSTANTS,
    FUNCTIONS,
    SIGNATURES,
    SPECIAL_FUNCTIONS,
    VARIABLES,
    lambdify_numpy,
    T,
    X,
    Y,
    Expression,
    ExpressionError,
    Letter,
    letters_in,
    as_function,
    derivative,
    grid,
    format_formula,
    format_value,
    integrale,
    complex_parts,
    evaluate_sums,
    complex_text,
    has_value,
    name_span,
    parse,
    parse_constant,
    variant_message,
)

KEYWORDS = {"trace", "affiche", "print", "écris", "ecris", "format", "animation",
            "lettres"}
VARIABLE_ROLES = {
    "x": "la variable des fonctions",
    "y": "la deuxième variable des surfaces",
    "t": "la variable du temps (animations)",
}
DEFAULT_DURATION = 10.0   # durée d'une boucle d'animation, en unités de t
RESERVED = (FUNCTIONS.keys() | SPECIAL_FUNCTIONS.keys() | CONSTANTS.keys() | UNIT_FUNCTIONS
            | BASE_FUNCTIONS
            | VARIABLES.keys() | KEYWORDS | PYTHON_KEYWORDS)

# lettres a, b : des lettres sans valeur, pour calculer avec.
LETTERS = re.compile(r"^\s*(lettres?)\s+(?![=(\s])(.*)$")
# écris(z^2 + 1 = 0), ou son raccourci 'z^2 + 1 = 0 : la formule est montrée, jamais calculée.
WRITE = re.compile(r"^\s*(?P<word>(?P<call>[ée]cris)|['’])\s*(?(call)\()(?P<content>.*?)"
                   r"(?(call)\))\s*$")
HEADER = re.compile(r"^(?!\s*[ée]cris\s*\(.*\)\s*$)"            # écris(f(x) = 2) n'en est pas une
                    r"\s*([^\W\d]\w*)\s*\(([^)]*)\)\s*=(?!=)(.*)$")   # f(x) = …
VARDEF = re.compile(r"^\s*([^\W\d]\w*)\s*=(?!=)(.*)$")                   # a = …
# Équation différentielle : y''(x) = -y(x) (ou y'' = -y) ; condition de départ : y'(0) = 1.
ODE_LINE = re.compile(r"^\s*([^\W\d]\w*)('+)\s*(?:\(\s*x\s*\))?\s*=(?!=)(.*)$")
CONDITION = re.compile(r"^\s*([^\W\d]\w*)('*)\s*\(([^()]*)\)\s*=(?!=)(.*)$")
TRACE = re.compile(r"^\s*(trace)\s*\((.*)\)\s*$")
# place(z_K {nom: "K"}) : des points ; segment(A, B). Ce ne sont pas des noms réservés :
# « place(x) = 2x » définit toujours une fonction.
PLACE = re.compile(r"^(?!\s*\w+\s*\([\w\s,]*\)\s*=(?!=))\s*(place|segment)\s*\((.*)\)\s*$")
DISPLAY = re.compile(r"^\s*(affiche|print)\s*\((.*)\)\s*$")   # affiche("a = ", a)
FORMAT_LINE = re.compile(r"^\s*(format)\s*\{(.*)\}\s*$")        # format {décimales: 2}
ANIMATION_LINE = re.compile(r"^\s*(animation)\s*\{(.*)\}\s*$")  # animation {durée: 60}
_ANIMATION_START = re.compile(r"^\s*(animation)\s*[({]")
MAX_LOOP = 36000.0   # 10 heures
_FORMAT_START = re.compile(r"^\s*(format)\s*[({]")
_LOCAL_FORMAT = re.compile(r"\s*(format)\s*\((.*)\)\s*", re.S)   # format(a {décimales: 2})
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
    duration: float = DEFAULT_DURATION   # courbes animées : t va de 0 à durée, en boucle
    legend: str | None = None    # explication ajoutée après le nom dans la légende
    view: str | None = None      # fonction complexe : re et im, module, densite, phase…
    # Courbes paramétrées c(t) = [x, y] : t va de start à end ; un point mobile la parcourt
    # (mobile), avec ses ombres sur les axes (shadows).
    start: float = 0.0
    end: float = 2 * math.pi
    mobile: bool = False
    shadows: bool = False
    # Flèche du vecteur vitesse c'(t) accrochée au point mobile, multipliée par velocity
    # (0 : pas de flèche ; 1 : la flèche va là où serait le point une unité de t plus tard
    # s'il continuait tout droit à la même vitesse).
    velocity: float = 0.0
    # trace(z) d'un nombre (complexe) ou d'un vecteur [a; b] : une flèche depuis l'origine.
    vector: bool = False
    # trace(v {intervalle: a à b}) d'un long vecteur : ses points (x, valeur), reliés.
    samples: tuple | None = field(default=None, repr=False)
    stems: bool = False
    cut: bool = False   # nuage ψ(r, θ, φ) : seulement une tranche fine passant par le centre
    sphere_scale: float = 1.0   # surface sphérique : agrandissement appliqué au dessin   # style: bâtons : un trait vertical par nombre, sans les relier
    # place(A) : un point, son nom écrit à côté ("" : aucun) et sa marque (rond, croix).
    point: bool = False
    name: str = ""
    mark: str = "rond"
    segment: bool = False   # segment(A, B)
    # … et son point de départ (départ: u) : pour mettre deux flèches bout à bout.
    origin: tuple[float, float] = (0.0, 0.0)
    # Courbes y = f(x) : aire coloriée sous la courbe, de area[0] à area[1], et son
    # texte pour la légende (« aire de 0 à 2 = 8 »).
    area: tuple[float, float] | None = None
    area_label: str = ""
    # Courbes y = f(x) : tracées seulement pour x de domain[0] à domain[1] (intervalle: 0 à 30).
    domain: tuple[float, float] | None = None


@dataclass(frozen=True)
class NumberFormat:
    """Présentation d'un nombre dans affiche(…) : format {décimales: 2, milliers: oui}."""
    decimals: int | None = None   # None : jusqu'à 6 décimales, sans zéros inutiles
    thousands: str = ""           # séparateur de milliers ("" : aucun)
    point: str = ","              # séparateur décimal
    color: str | None = None      # couleur du nombre affiché


def format_scalar(value: sp.Expr, fmt: NumberFormat) -> str:
    """Un nombre réel ou complexe au format demandé : « 3,00 + 4,00i »."""
    if parts := complex_parts(value):
        return complex_text(*parts, lambda part: format_number(float(sp.N(part)), fmt))
    # exp(i) + exp(-i) est réel, mais son calcul approché garde une partie imaginaire infime.
    return format_number(float(sp.re(sp.N(value))), fmt)


def format_number(value: float, fmt: NumberFormat) -> str:
    """1234567.891 avec {décimales: 2, milliers: oui} -> « 1 234 567,89 »."""
    if fmt.decimals is None:
        digits = f"{abs(value):.6f}".rstrip("0").rstrip(".")
    else:
        digits = f"{abs(value):.{fmt.decimals}f}"
    integer, _, fraction = digits.partition(".")
    if fmt.thousands:
        groups = []
        while len(integer) > 3:
            integer, group = integer[:-3], integer[-3:]
            groups.insert(0, group)
        integer = fmt.thousands.join([integer, *groups])
    text = integer + (fmt.point + fraction if fraction else "")
    negative = value < 0 and any(c in "123456789" for c in digits)   # pas de « -0,00 »
    return ("-" if negative else "") + text


@dataclass
class FunctionDef:
    name: str
    label: str                   # « f(x) », « s(x, y) » : nom affiché dans la légende
    expression: Expression
    line: int                    # numéro de ligne (à partir de 1)
    style: Style = field(default_factory=Style)

    @property
    def is_figure(self) -> bool:
        """Un point ou un segment, posé sur le dessin par place(…) ou segment(…)."""
        return self.style.point or self.style.segment

    @property
    def display_label(self) -> str:
        """Texte de la légende : « f'(x) — compteur de vitesse »."""
        return f"{self.label} — {self.style.legend}" if self.style.legend else self.label


@dataclass
class Document:
    functions: list[FunctionDef] = field(default_factory=list)
    errors: list[tuple[int, str]] = field(default_factory=list)
    # Partie fautive de chaque erreur localisée : (ligne, colonne de début, colonne de fin).
    error_spans: list[tuple[int, int, int]] = field(default_factory=list)
    # Fonctions citées par trace(...) — y compris f', f''… —, None sans trace.
    traced: list[FunctionDef] | None = None
    # Forme symbolique de chaque fonction valide, pour describe().
    lambdas: dict[str, sp.Lambda] = field(default_factory=dict)
    # Variables « a = 2 » : valeur exacte.
    constants: dict[str, sp.Expr] = field(default_factory=dict)
    # Résultat de chaque affiche(…) / print(…) : (ligne, texte), montré au bout de la ligne.
    outputs: list[tuple[int, str]] = field(default_factory=list)
    # Même résultat découpé en morceaux (texte, couleur ou None) : nombres colorés par format.
    output_parts: dict[int, list[tuple[str, str | None]]] = field(default_factory=dict)
    # La même ligne en notation mathématique (LaTeX), None si elle ne s'y prête pas.
    output_latex: dict[int, str | None] = field(default_factory=dict)
    # Instructions écrites sur plusieurs lignes (matrice dont le crochet reste ouvert) :
    # ligne de début -> [(ligne, colonne de début dans le texte joint, longueur)].
    segments: dict[int, list[tuple[int, int, int]]] = field(default_factory=dict, repr=False)
    # Équations différentielles : nom -> l'équation telle qu'écrite (pour describe).
    odes: dict[str, str] = field(default_factory=dict)
    # Fonctions des angles : « polaire » (r(θ)) ou « spherique » (R(θ, φ)).
    angular: dict[str, str] = field(default_factory=dict)
    # De quoi chercher leur solution en formule, seulement quand on l'affiche (SymPy peut
    # prendre une demi-seconde : pas à chaque frappe).
    ode_inputs: dict[str, tuple] = field(default_factory=dict)

    def ode_formula(self, name: str) -> sp.Expr | None:
        """La solution de l'équation « name » en formule, None si SymPy ne la trouve pas."""
        inputs = self.ode_inputs.get(name)
        return ode.exact_formula(*inputs) if inputs else None
    # Durée de la boucle fixée par une ligne « animation {durée: …} », None sinon.
    loop: float | None = None

    @property
    def vectors(self) -> frozenset[str]:
        """Variables qui valent un vecteur (une colonne) : le bandeau leur met une flèche."""
        return frozenset(name for name, value in self.constants.items()
                         if isinstance(value, sp.MatrixBase) and value.cols == 1
                         and value.rows >= 2)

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
            value = self.constants[token]
            if value == Letter(token):
                return f"{token} : une lettre sans valeur"
            if letters_in(value):
                return f"{token} = {format_formula(value)}"
            return f"{token} = {format_value(value)}"
        match = _TRACE_ARG.fullmatch(token)
        if not match or match.group(1) not in self.lambdas:
            return None
        name, primes = match.groups()
        if name in self.odes:
            order = self.odes[name].index("(") - len(name)
            if len(primes) == order:   # y'' : c'est la règle elle-même
                return self.odes[name]
            formula = self.ode_formula(name)
            if formula is not None:
                return f"{token}(x) = {format_formula(ode.formula_derivative(formula, X, len(primes)))}"
            return (f"{token} : calculée pas à pas, sans formule ; sa règle : "
                    f"{self.odes[name]}")
        function = self.lambdas[name]
        if primes:
            try:
                function = derivative(function, len(primes), name)
            except ExpressionError:
                return None
        expr, variables = function.expr, function.variables
        if name in self.angular:   # écrite avec t (ou x, y) : on remet θ et φ
            names = {"polaire": {X: "θ"}, "spherique": {X: "θ", Y: "φ"},
                     "nuage": {X: "r", Y: "θ", T: "φ"}}[self.angular[name]]
            expr = expr.subs({v: sp.Symbol(names[v]) for v in variables})
            variables = [names[v] for v in variables]
        params = ", ".join(str(v) for v in variables)
        return f"{token}({params}) = {format_formula(expr)}"

    @property
    def curves(self) -> list[FunctionDef]:
        """Courbes 2D à afficher."""
        return [f for f in self.displayed() if not f.expression.is_surface]

    @property
    def surfaces(self) -> list[FunctionDef]:
        """Surfaces 3D à afficher."""
        return [f for f in self.displayed() if f.expression.is_surface]

    @property
    def animation_duration(self) -> float | None:
        """Durée de la boucle d'animation (la plus longue des courbes animées
        affichées), None s'il n'y a rien à animer."""
        durations = [f.style.duration for f in self.curves if f.expression.is_animated]
        durations += [f.style.end - f.style.start for f in self.curves
                      if f.expression.is_parametric and f.style.mobile]
        if not durations:
            return None
        return self.loop if self.loop is not None else max(durations)


@dataclass
class TraceItem:
    """Une fonction citée par trace(...), avec ses propriétés de rendu entre accolades."""
    line: int
    name: str                                  # « f », « f' »…
    span: tuple[int, int]                      # colonnes du nom dans la ligne
    # (clé, valeur, colonnes de la clé, colonnes de la valeur)
    props: list[tuple[str, str, tuple[int, int], tuple[int, int]]] = field(default_factory=list)


_TRACE_ITEM = re.compile(r"\s*([^\W\d]\w*'*)\s*(?:\{(.*)\})?\s*", re.S)   # f {…}
_PLACE_ITEM = re.compile(r"\s*(.*?)\s*(?:\{(.*)\})?\s*", re.S)        # 1 + i {…}
_PROP_ITEM = re.compile(r"\s*([^\W\d]\w*)\s*:\s*(.*?)\s*", re.S)         # clé: valeur


QUOTES = {'"': '"', "«": "»"}   # textes : "…" ou « … »


def split_top_level(text: str) -> list[tuple[str, int]]:
    """Découpe aux virgules hors accolades, parenthèses et textes entre guillemets :
    [(morceau, position)]."""
    pieces, depth, start, closing = [], 0, 0, None
    for i, char in enumerate(text):
        if closing:                       # dans un texte : on attend le guillemet fermant
            if char == closing:
                closing = None
        elif char in QUOTES:
            closing = QUOTES[char]
        elif char in "{([":
            depth += 1
        elif char in "})]":
            depth -= 1
        elif char == "," and depth == 0:
            pieces.append((text[start:i], start))
            start = i + 1
    pieces.append((text[start:], start))
    return pieces


def unquote(value: str) -> str:
    """« "compteur, en km" » -> « compteur, en km » ; un texte sans guillemets reste tel quel."""
    value = value.strip()
    if len(value) >= 2 and QUOTES.get(value[0]) == value[-1]:
        return value[1:-1].strip()
    return value


def _parse_trace(trace: re.Match, number: int, doc: Document) -> list[TraceItem]:
    """Lit « trace(f {couleur: rouge, épaisseur: 2}, g) » ; signale chaque erreur
    à sa place et garde tout ce qui est lisible."""
    content, base = trace.group(2), trace.start(2)
    if not _balanced(content, base, number, doc):
        return []

    items = []
    for piece, start in split_top_level(content):
        if not piece.strip():
            continue
        at = base + start
        match = _TRACE_ITEM.fullmatch(piece)
        if not match:
            text = piece.strip()
            begin = at + len(piece) - len(piece.lstrip())
            _report(doc, number, ExpressionError(
                f"trace : « {text} » n'est pas un nom de fonction "
                "(écrivez trace(f), pas trace(f(x)))", (begin, begin + len(text))))
            continue
        item = TraceItem(number, match.group(1), (at + match.start(1), at + match.end(1)))
        if match.group(2) is not None:
            item.props = _parse_props(match.group(2), at + match.start(2), number, doc)
        items.append(item)
    return items


def _parse_place(place: re.Match, number: int, doc: Document) -> list[TraceItem]:
    """Lit « place(z_K {nom: "K"}, [1; 2]) » ou « segment(A, B {couleur: rouge}) » : comme
    trace, mais chaque point peut être une formule."""
    content, base = place.group(2), place.start(2)
    if not _balanced(content, base, number, doc):
        return []
    items = []
    for piece, start in split_top_level(content):
        match = _PLACE_ITEM.fullmatch(piece)
        if not match or not match.group(1):
            continue
        at = base + start
        item = TraceItem(number, match.group(1), (at + match.start(1), at + match.end(1)))
        if match.group(2) is not None:
            item.props = _parse_props(match.group(2), at + match.start(2), number, doc,
                                      'nom: "K"' if place.group(1) == "place" else "couleur: rouge")
        items.append(item)
    return items


def _balanced(content: str, base: int, number: int, doc: Document) -> bool:
    """Guillemets fermés et accolades équilibrées ? Sinon, signale l'erreur."""
    # Le texte entre guillemets ne compte pas.
    depth, closing, quote_at = 0, None, 0
    for i, char in enumerate(content):
        if closing:
            if char == closing:
                closing = None
        elif char in QUOTES:
            closing, quote_at = QUOTES[char], i
        elif char == "{":
            depth += 1
            opened = i
        elif char == "}":
            depth -= 1
            if depth < 0:
                _report(doc, number, ExpressionError(
                    "accolade « } » sans « { » correspondante", (base + i, base + i + 1)))
                return False
    if closing:
        _report(doc, number, ExpressionError(
            f"guillemet {content[quote_at]} jamais fermé (il manque {closing})",
            (base + quote_at, base + quote_at + 1)))
        return False
    if depth > 0:
        _report(doc, number, ExpressionError(
            "accolade « { » jamais fermée", (base + opened, base + opened + 1)))
        return False
    return True


def _parse_props(content: str, inner: int, number: int, doc: Document,
                 example: str = "épaisseur: 2"):
    """« clé: valeur, clé: valeur » (le contenu des accolades, qui commence à la colonne
    ``inner``) -> [(clé, valeur, colonnes de la clé, colonnes de la valeur)]."""
    props = []
    for prop, pstart in split_top_level(content):
        if not prop.strip():
            continue
        pmatch = _PROP_ITEM.fullmatch(prop)
        if not pmatch:
            text = prop.strip()
            begin = inner + pstart + len(prop) - len(prop.lstrip())
            if text.isdigit():   # « épaisseur: 3,5 » coupé à la virgule
                message = (f"« {text} » : écrivez les décimales avec un point (3.5), "
                           "la virgule sépare les propriétés")
            else:
                message = f"propriété « {text} » : écrivez clé: valeur, ex. {example}"
            _report(doc, number, ExpressionError(message, (begin, begin + len(text))))
            continue
        key_cols = (inner + pstart + pmatch.start(1), inner + pstart + pmatch.end(1))
        value_cols = (inner + pstart + pmatch.start(2), inner + pstart + pmatch.end(2))
        props.append((pmatch.group(1), pmatch.group(2), key_cols, value_cols))
    return props


def strip_comment(raw: str) -> str:
    cut = comment_start(raw)
    return (raw if cut is None else raw[:cut]).rstrip()


def _content_span(match: re.Match, group: int | str) -> tuple[int, int]:
    """Colonnes du groupe ``group`` sans ses espaces de début et de fin."""
    text = match.group(group)
    start = match.start(group) + len(text) - len(text.lstrip())
    return start, start + len(text.strip())


def _open_brackets(line: str) -> int:
    """Crochets ouverts et pas encore fermés (hors textes entre guillemets)."""
    depth, closing = 0, None
    for char in line:
        if closing:
            if char == closing:
                closing = None
        elif char in QUOTES:
            closing = QUOTES[char]
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
    return depth


def _is_statement(line: str) -> bool:
    """Ligne qui commence une nouvelle instruction (et ne prolonge donc pas une matrice)."""
    return any(pattern.match(line) for pattern in (HEADER, VARDEF, TRACE, PLACE, DISPLAY, WRITE, FORMAT_LINE,
                                                    LETTERS,
                                                    ANIMATION_LINE, ODE_LINE))


def _logical_lines(lines: list[str], doc: Document) -> list[tuple[int, str]]:
    """Joint les lignes d'une matrice écrite sur plusieurs lignes :

        M = [1, 2;
             3, 4]

    tant que le crochet reste ouvert, les lignes suivantes (non vides, qui ne
    commencent pas une autre instruction) prolongent la première.
    """
    logical, i = [], 0
    while i < len(lines):
        number, text = i + 1, lines[i]
        segments = [(number, 0, len(text))]
        while (_open_brackets(text) > 0 and not WRITE.match(text) and i + 1 < len(lines) and lines[i + 1].strip()
               and not _is_statement(lines[i + 1])):
            i += 1
            segments.append((i + 1, len(text) + 1, len(lines[i])))
            text = f"{text} {lines[i]}"
        if len(segments) > 1:
            doc.segments[number] = segments
        logical.append((number, text))
        i += 1
    return logical


def parse_document(text: str, redefine: bool = False) -> Document:
    """``redefine`` (cahiers) : une nouvelle définition d'un nom remplace l'ancienne, comme dans
    Jupyter ; ce qui a été défini avant avec l'ancienne la garde. Sinon : « déjà définie »."""
    doc = Document()
    lines = _logical_lines([strip_comment(raw) for raw in text.splitlines()], doc)

    # Toutes les fonctions et variables déclarées (pour signaler « définie plus bas »).
    declared: dict[str, int] = {}
    # Équations différentielles (nom -> ligne) et leurs conditions de départ.
    odes: dict[str, int] = {}
    for number, line in lines:
        if (ode_line := ODE_LINE.match(line)) and ode_line.group(1) not in ("x", "t"):
            odes.setdefault(ode_line.group(1), number)
            declared.setdefault(ode_line.group(1), number)
    starts: dict[str, list[tuple[int, re.Match]]] = {}
    for number, line in lines:
        condition = CONDITION.match(line)
        if condition and condition.group(1) in odes and condition.group(3).strip() != "x":
            starts.setdefault(condition.group(1), []).append((number, condition))
    start_lines = {number for found in starts.values() for number, _ in found}
    for number, line in lines:
        if letters := LETTERS.match(line):
            for name in _WORD.findall(letters.group(2)):
                declared.setdefault(name, number)
        definition = HEADER.match(line) or VARDEF.match(line)
        if definition and definition.group(1) not in RESERVED:
            declared.setdefault(definition.group(1), number)

    functions: dict[str, sp.Lambda] = {}   # fonctions utilisables par la suite
    constants: dict[str, sp.Expr] = {}     # variables utilisables par la suite
    failed: dict[str, int] = {}            # fonctions et variables en erreur -> ligne
    traces: list[TraceItem] = []           # chaque fonction citée par trace(...)
    figures: list[tuple[re.Match, int, list[TraceItem]]] = []   # place(…) et segment(…)
    # Chaque affiche(...), évalué à la fin, avec le format par défaut en vigueur à sa ligne.
    # Le dernier élément : les définitions qui dépendent alors de lettres sans valeur.
    displays: list[tuple[int, re.Match, NumberFormat | None, tuple[dict, dict]]] = []
    number_format: NumberFormat | None = None   # fixé par une ligne « format {…} »
    animation: list[tuple[int, list]] = []  # lignes « animation {…} », évaluées à la fin
    last_function: str | None = None       # pour suggérer où placer une propriété

    for number, line in lines:
        if not line.strip():
            continue

        name = None
        try:
            if display := DISPLAY.match(line):
                if not display.group(2).strip():
                    raise ExpressionError(
                        f'{display.group(1)} : indiquez quoi afficher, ex. affiche("a = ", a)',
                        (display.start(1), len(line)))
                displays.append((number, display, number_format,
                                 _with_letters(functions, constants)))
                continue

            if write := WRITE.match(line):
                word = write.group("call") or "écris"
                example = f"{word}(2x + 1 = 7)" if write.group("call") else "'2x + 1 = 7"
                if not write.group("content").strip():
                    raise ExpressionError(f"{word} : indiquez quoi écrire, ex. {example}",
                                          (write.start("word"), len(line)))
                if line_latex(line) is None:
                    raise ExpressionError(
                        f"{word} : formule illisible, vérifiez les parenthèses et les signes, "
                        f"ex. {example}", _content_span(write, "content"))
                continue

            if letters := LETTERS.match(line):
                _declare_letters(letters, doc, functions, constants, failed, redefine)
                continue

            if fmt_line := FORMAT_LINE.match(line):
                # Format par défaut des nombres de affiche, pour les lignes suivantes ;
                # « format {} » revient à l'affichage automatique.
                props = _parse_props(fmt_line.group(2), fmt_line.start(2), number, doc,
                                     "décimales: 2")
                number_format = (_number_format(NumberFormat(), props, number, doc)
                                 if fmt_line.group(2).strip() else None)
                continue
            if anim := ANIMATION_LINE.match(line):
                # Réglage de la barre de lecture, évalué à la fin (variables connues).
                animation.append((number, _parse_props(anim.group(2), anim.start(2), number,
                                                       doc, "durée: 60")))
                continue
            if anim_start := _ANIMATION_START.match(line):
                raise ExpressionError("animation : écrivez animation {durée: 60} sur sa ligne",
                                      (anim_start.start(1), len(line)))
            if fmt_start := _FORMAT_START.match(line):
                raise ExpressionError(
                    "format : écrivez format {décimales: 2, milliers: oui} sur sa ligne, "
                    "ou affiche(format(a {décimales: 2}))", (fmt_start.start(1), len(line)))

            if prop := PROPERTY.match(line):
                # Ancienne écriture : les propriétés se donnent maintenant dans trace.
                key, value = prop.group(1), prop.group(2).strip()
                example = last_function or "f"
                raise ExpressionError(
                    f"les propriétés se placent dans trace : "
                    f"trace({example} {{{key}: {value}}})",
                    (prop.start(1), len(line)),
                )

            if trace := TRACE.match(line):
                if not trace.group(2).strip():
                    raise ExpressionError("trace : indiquez au moins une fonction, ex. trace(f, g)",
                                          (trace.start(1), len(line)))
                traces.extend(_parse_trace(trace, number, doc))
                continue

            if place := PLACE.match(line):
                items = _parse_place(place, number, doc)
                if not items and not place.group(2).strip():
                    raise ExpressionError(
                        "place : indiquez au moins un point, ex. place(A) ou place(1 + 2i)"
                        if place.group(1) == "place" else
                        "segment : indiquez ses deux extrémités, ex. segment(A, B)",
                        (place.start(1), len(line)))
                if items:
                    figures.append((place, number, items))
                continue

            if number in start_lines:
                continue   # condition de départ : lue avec son équation
            if (ode_line := ODE_LINE.match(line)) and ode_line.group(1) in odes:
                new_name, name_cols = ode_line.group(1), ode_line.span(1)
                if odes[new_name] != number or new_name in functions or new_name in constants \
                        or new_name in failed:
                    raise ExpressionError(f"« {new_name} » est déjà définie", name_cols)
                if new_name in RESERVED and new_name != "y":
                    raise ExpressionError(_reserved_message(new_name), name_cols)
                name = new_name
                last_function = name
                func = _ode_function(ode_line, number, starts.get(name, []), doc, functions,
                                     constants, failed, declared)
                functions[name] = as_function(func.expression)
                doc.functions.append(func)
                continue

            definition = HEADER.match(line) or VARDEF.match(line)
            if not definition:
                content = len(line) - len(line.lstrip())
                raise ExpressionError(_unnamed_hint(line), (content, len(line)))   # sans nom
            new_name = definition.group(1)
            name_cols = definition.span(1)
            if definition.re is VARDEF and new_name in VARIABLES:
                # « y = 2x + 1 » : une fonction sans nom ; « x = 2 » : x ne prend pas de valeur.
                source = definition.group(2).strip()
                if any(_uses(source, v) for v in VARIABLES):
                    raise ExpressionError(_unnamed_hint(source), name_cols)
                raise ExpressionError(
                    f"« {new_name} » est {VARIABLE_ROLES[new_name]}, elle ne peut pas recevoir "
                    f"de valeur : choisissez un autre nom, ex. {new_name}0 = {source}", name_cols
                )
            if definition.re is HEADER and not re.search(r"[^\W\d]", definition.group(2)):
                raise ExpressionError(
                    f"{new_name}({definition.group(2).strip()}) = … ressemble à une condition de "
                    f"départ : il faut aussi l'équation, ex. {new_name}'(x) = -{new_name}(x) "
                    "(voir la fiche « Les équations différentielles »)",
                    _bad_parameter_span(definition))
            if new_name in RESERVED:
                raise ExpressionError(_reserved_message(new_name), name_cols)
            for i, char in enumerate(new_name):
                if message := variant_message(char):
                    raise ExpressionError(message, (name_cols[0] + i, name_cols[0] + i + 1))
            # « a = 3 » après « lettres a » : la lettre reçoit une valeur.
            letter = constants.get(new_name) if definition.re is VARDEF else None
            letter = letter if isinstance(letter, Letter) and letter.name == new_name else None
            if new_name in functions or new_name in constants or new_name in failed:
                if letter is not None:
                    pass
                elif not redefine:
                    raise ExpressionError(f"« {new_name} » est déjà définie", name_cols)
                _forget(new_name, doc, functions, constants, failed)
            name = new_name   # à partir d'ici, une erreur marque ce nom « en erreur »

            if definition.re is VARDEF:
                source, offset = definition.group(2), definition.start(2)
                try:
                    _check_names(source, name, number, functions, constants, failed, declared)
                    value = parse_constant(source, name, functions, constants)
                    if letter is not None:
                        _give_value(letter, value, doc, functions, constants)
                    constants[name] = value
                except ExpressionError as exc:
                    raise exc.shifted(offset)
                continue

            last_function = name
            _, params, source = definition.groups()
            variables = tuple(p.strip() for p in params.split(","))
            angles = _ANGLE_SIGNATURES.get(tuple(_ANGLE_NAMES.get(v, v) for v in variables))
            if angles:   # r(θ) = … : polaire ; R(θ, φ) = … : sphérique
                offset = definition.start(3)
                try:
                    bare = _ANGLE_WORD.sub("", source)
                    if angles == "nuage":
                        if _XYT_WORD.search(bare):
                            raise ExpressionError(
                                f"{name}(r, θ, φ) : la formule s'écrit avec r, θ et φ "
                                "(pas x, y ni t)")
                        bare = _R_WORD.sub("", bare)
                    _check_names(bare, name, number, functions, constants, failed, declared)
                    function, drawn = _angular(source, angles, functions, constants)
                except ExpressionError as exc:
                    raise exc.shifted(offset) if exc.span else exc
                functions[name] = as_function(function)
                label = f"{name}({', '.join(variables)})"
                doc.functions.append(
                    FunctionDef(name=name, label=label, expression=drawn, line=number))
                doc.angular[name] = angles
                continue
            if variables not in SIGNATURES:
                raise ExpressionError(
                    "variables acceptées : (x) pour une courbe, (x, y) pour une surface, "
                    "(x, t) pour une courbe animée, (t) pour une courbe paramétrée, "
                    "(θ) en coordonnées polaires, (θ, φ) en coordonnées sphériques, "
                    "(r, θ, φ) pour un nuage en 3D",
                    _bad_parameter_span(definition)
                )

            offset = definition.start(3)
            try:
                _check_names(source, name, number, functions, constants, failed, declared)
                expression = parse(source, variables, functions, constants)
            except ExpressionError as exc:
                raise exc.shifted(offset)
            functions[name] = as_function(expression)

            label = f"{name}({', '.join(variables)})"
            doc.functions.append(
                FunctionDef(name=name, label=label, expression=expression, line=number)
            )
        except ExpressionError as exc:
            _report(doc, number, exc)
            if name:
                failed[name] = number

    doc.lambdas = functions
    doc.constants = constants
    if traces:
        doc.traced = _resolve_traces(traces, doc, failed)
    if figures:   # après les courbes, les points au-dessus des segments
        drawn = _resolve_figures(figures, doc, failed)
        doc.traced = (doc.traced or []) + sorted(drawn, key=lambda f: f.style.point)
    for number, props in animation:
        _set_animation(props, number, doc)
    for number, display, number_format, (own_functions, own_constants) in displays:
        # Au-dessus de « a = 3 », affiche(…) garde la lettre a.
        known = replace(doc, lambdas={**functions, **own_functions},
                        constants={**constants, **own_constants})
        evaluated = _evaluate_display(display, number, known, failed, number_format)
        if evaluated is not None:
            parts, latex = evaluated
            doc.outputs.append((number, "".join(text for text, _ in parts)))
            doc.output_parts[number] = parts
            doc.output_latex[number] = latex
    doc.errors.sort(key=lambda e: e[0])
    return doc


_WORD = re.compile(r"[^\W\d]\w*")


def _declare_letters(line: re.Match, doc: Document, functions, constants, failed,
                     redefine: bool) -> None:
    """« lettres a, b » : chaque nom devient une lettre sans valeur."""
    for part in re.finditer(r"[^,;\s]+", line.group(2)):
        name = part.group()
        span = (line.start(2) + part.start(), line.start(2) + part.end())
        if not _WORD.fullmatch(name):
            raise ExpressionError(
                f"lettres : « {name} » n'est pas un nom, écrivez par exemple lettres a, b", span)
        if name in VARIABLES:
            raise ExpressionError(f"lettres : « {name} » se calcule déjà sans valeur, inutile de "
                                  "l'écrire ici", span)
        if name in RESERVED:
            raise ExpressionError(_reserved_message(name), span)
        for i, char in enumerate(name):
            if message := variant_message(char):
                raise ExpressionError(message, (span[0] + i, span[0] + i + 1))
        if constants.get(name) == Letter(name):
            continue
        if name in functions or name in constants or name in failed:
            if not redefine:
                raise ExpressionError(f"« {name} » est déjà définie", span)
            _forget(name, doc, functions, constants, failed)
        constants[name] = Letter(name)


def _with_letters(functions, constants) -> tuple[dict, dict]:
    """Les fonctions et les variables qui dépendent, à cet endroit, de lettres sans valeur."""
    if not any(isinstance(value, Letter) for value in constants.values()):
        return {}, {}
    return tuple({name: value for name, value in known.items() if letters_in(value)}
                 for known in (functions, constants))


def _give_value(letter: Letter, value: sp.Expr, doc: Document, functions, constants) -> None:
    """« a = 3 » : ce qui a été défini avec la lettre a prend cette valeur."""
    def check(name: str, expr) -> None:
        if expr.has(sp.zoo, sp.nan):
            raise ExpressionError(f"avec {letter.name} = {format_formula(value)}, "
                                  f"« {name} » n'a plus de valeur")

    if is_matrix(value):
        if any(letter in v.free_symbols for n, v in (*functions.items(), *constants.items())
               if n != letter.name):
            raise ExpressionError(f"« {letter.name} » sert déjà de nombre dans une formule : elle "
                                  "ne peut pas devenir une matrice")
        return
    new_functions = {name: sp.Lambda(f.variables, f.expr.subs(letter, value))
                     for name, f in functions.items() if letter in f.free_symbols}
    new_constants = {name: v.subs(letter, value) for name, v in constants.items()
                     if name != letter.name and letter in v.free_symbols}
    for name, f in new_functions.items():
        check(name, f.expr)
    for name, v in new_constants.items():
        check(name, v)
    functions.update(new_functions)
    constants.update(new_constants)
    doc.functions = [replace(f, expression=f.expression.with_value(letter, value))
                     if letter in f.expression.expr.free_symbols else f for f in doc.functions]


def _without_value(name: str, letters: list[str]) -> str:
    """Pourquoi une formule à lettres ne se dessine pas."""
    what = (f"est une lettre" if letters == [name] else
            f"contient {', '.join(letters)}, {'une lettre' if len(letters) == 1 else 'des lettres'}")
    return (f"« {name} » {what} sans valeur : pour la dessiner, écrivez "
            f"par exemple {letters[0]} = 2")


def _set_animation(props, number: int, doc: Document) -> None:
    """« animation {durée: 12 * 10} » : longueur de la boucle de la barre de lecture,
    commune à toutes les courbes animées (en unités de t, une formule est permise)."""
    for key, value, key_span, value_span in props:
        try:
            if normalize(key) not in ("duree", "duration"):
                raise ExpressionError(f"propriété inconnue : {key} (animation : durée)", "key")
            try:
                loop = float(sp.N(parse_constant(value, "durée", doc.lambdas, doc.constants)))
            except (ExpressionError, TypeError) as exc:
                raise ExpressionError("durée : une valeur de t, ex. 60 ou 10 * 2π") from exc
            if not 0 < loop <= MAX_LOOP:
                raise ExpressionError(f"durée : un nombre entre 0 et {MAX_LOOP:g} (unités de t)")
            doc.loop = loop
        except ExpressionError as exc:
            exc.span = key_span if exc.span == "key" or not value.strip() else value_span
            _report(doc, number, exc)


def _forget(name: str, doc: Document, functions, constants, failed) -> None:
    """Oublie l'ancienne définition de ``name`` (cahier : elle va être remplacée)."""
    functions.pop(name, None)
    constants.pop(name, None)
    failed.pop(name, None)
    doc.functions = [f for f in doc.functions if f.name != name]
    doc.angular.pop(name, None)
    doc.odes.pop(name, None)


def _report(doc: Document, number: int, exc: ExpressionError) -> None:
    doc.errors.append((number, str(exc)))
    if exc.span is None or exc.span[1] <= exc.span[0]:
        return
    start, end = exc.span
    # Instruction sur plusieurs lignes : la partie fautive est répartie sur ses lignes.
    for line, offset, length in doc.segments.get(number, [(number, 0, end)]):
        first, last = max(start, offset) - offset, min(end, offset + length) - offset
        if last > first:
            doc.error_spans.append((line, first, last))


_ANGLE_NAMES = {"θ": "θ", "theta": "θ", "φ": "φ", "ϕ": "φ", "phi": "φ"}
_ANGLE_NAMES["r"] = "r"
_ANGLE_SIGNATURES = {("θ",): "polaire", ("θ", "φ"): "spherique", ("r", "θ", "φ"): "nuage"}
_R_WORD = re.compile(r"(?<![^\W\d])(?<![_'])r(?![\w'])")
_XYT_WORD = re.compile(r"(?<![^\W\d])(?<![_'])[xyt](?![\w'])")
# θ seul ou collé à un nombre (3θ), pas dans un nom (atheta) ni après une prime.
_ANGLE_WORD = re.compile(r"(?<![^\W\d])(?<![_'])(θ|theta|φ|ϕ|phi)(?![\w'])")


def _angular(source: str, kind: str, functions, constants) -> tuple[Expression, Expression]:
    """r(θ) = 1 + cos(θ) -> (la fonction r, écrite avec x ; la courbe [r cos θ, r sin θ]) ;
    R(θ, φ) -> (la fonction, avec x pour θ et y pour φ ; la surface sphérique)."""
    if kind == "polaire":
        text = _ANGLE_WORD.sub(lambda m: "x" if _ANGLE_NAMES[m.group(1)] == "θ" else "φ", source)
        function = parse(text, ("x",), functions, constants)
        if function.is_matrix:
            raise ExpressionError("r(θ) : la formule donne la distance au centre, un nombre")
        along = _ANGLE_WORD.sub(lambda m: "t" if _ANGLE_NAMES[m.group(1)] == "θ" else "φ", source)
        curve = parse(f"[({along}) cos(t), ({along}) sin(t)]", ("t",), functions, constants)
        return function, replace(curve, text=source, coords="polaire")
    if kind == "nuage":   # ψ(r, θ, φ) : r -> x, θ -> y, φ -> t
        text = _ANGLE_WORD.sub(lambda m: "y" if _ANGLE_NAMES[m.group(1)] == "θ" else "t",
                               _R_WORD.sub("x", source))
        function = parse(text, ("x", "y", "t"), functions, constants)
        if function.is_matrix:
            raise ExpressionError("ψ(r, θ, φ) : la formule donne un nombre en chaque point")
        return function, replace(function, text=source, coords="nuage")
    text = _ANGLE_WORD.sub(lambda m: "x" if _ANGLE_NAMES[m.group(1)] == "θ" else "y", source)
    function = parse(text, ("x", "y"), functions, constants)
    if function.is_matrix:
        raise ExpressionError("R(θ, φ) : la formule donne la distance au centre, un nombre")
    return function, replace(function, text=source, coords="spherique")


def _bad_parameter_span(header: re.Match) -> tuple[int, int]:
    """Colonnes du premier paramètre refusé de « f(x, t) = … » (ici t)."""
    offset = header.start(2)
    # (x) ou (t) seul ; à deux paramètres : x d'abord, puis y ou t.
    single = "," not in header.group(2)
    expected = (("x", "t"),) if single else (("x",), ("y", "t"))
    for index, part in enumerate(re.finditer(r"[^,]+", header.group(2))):
        param = part.group().strip()
        if index >= len(expected) or param not in expected[index]:
            start = offset + part.start() + len(part.group()) - len(part.group().lstrip())
            return start, start + max(len(param), 1)
    return _content_span(header, 2)


def _evaluate_display(display: re.Match, number: int, doc: Document, failed,
                      number_format: NumberFormat | None = None):
    """Texte produit par « affiche("a = ", a, " m") », en morceaux (texte, couleur) ;
    None (et erreur signalée) si un morceau est invalide. Les morceaux sont séparés
    par une espace, comme print en Python. ``number_format`` : format par défaut des
    nombres (None : valeur exacte, « 100pi ≈ 314.159 »)."""
    content, base = display.group(2), display.start(2)
    keyword = display.group(1)

    # Guillemet jamais fermé ?
    closing, quote_at = None, 0
    for i, char in enumerate(content):
        if closing:
            if char == closing:
                closing = None
        elif char in QUOTES:
            closing, quote_at = QUOTES[char], i
    if closing:
        _report(doc, number, ExpressionError(
            f"guillemet {content[quote_at]} jamais fermé (il manque {closing})",
            (base + quote_at, base + quote_at + 1)))
        return None

    pieces: list[tuple[str, str | None]] = []
    kinds: list[str] = []   # text (entre guillemets), value (nombre, formule), definition, raw
    for piece, start in split_top_level(content):
        if not piece.strip():
            continue
        lead = len(piece) - len(piece.lstrip())
        span = (base + start + lead, base + start + lead + len(piece.strip()))
        if piece.strip()[0] in QUOTES:          # texte : affiché tel quel
            inner = piece.strip()[1:-1]
            # « … » s'écrit avec des espaces intérieures, qui ne font pas partie du texte.
            pieces.append((inner.strip() if piece.strip()[0] == "«" else inner, None))
            kinds.append("text")
            continue
        try:
            try:
                table = tableau_call(piece)
            except MatrixSyntaxError as exc:
                raise ExpressionError(str(exc), exc.span) from exc
            if table is not None:
                if len([p for p, _ in split_top_level(content) if p.strip()]) > 1:
                    raise ExpressionError(
                        "tableau(…) s'utilise seul dans affiche : affiche(tableau(3.5, km))")
                pieces.append((_conversion_table(table, piece, doc, failed), None))
                kinds.append("raw")
                continue
            try:
                written = en_base_call(piece)
            except MatrixSyntaxError as exc:
                raise ExpressionError(str(exc), exc.span) from exc
            if written is not None:
                color = number_format.color if number_format else None
                pieces.append((_written_in_base(written, doc, failed), color))
                kinds.append("raw")
                continue
            # affiche(f), affiche(f') : la fonction elle-même, « f(x) = x^2 ».
            if (named := _TRACE_ARG.fullmatch(piece.strip())) and named.group(1) in doc.lambdas \
                    and named.group(1) not in failed:
                described = doc.describe(piece.strip())
                if described:
                    pieces.append((described, None))
                    kinds.append("definition")
                    continue
            source, fmt = piece, number_format
            if local := _LOCAL_FORMAT.fullmatch(piece):
                source, fmt = _local_format(local, base + start, number, doc, number_format)
            expr = _display_value(source, doc, failed, formula=local is None)
            if expr.free_symbols:   # une formule : affiche(developpe(f(x)))
                expr = _exact_odes(expr, doc)
                pieces.append((format_formula(expr), None))
                kinds.append("value")
            elif fmt is None:
                pieces.append((format_value(expr), None))
                kinds.append("value")
            elif is_matrix(expr):   # chaque élément au format demandé
                text = format_matrix(expr, lambda e: format_scalar(e, fmt))
                pieces.append((text, fmt.color))
                kinds.append("raw")
            else:
                pieces.append((format_scalar(expr, fmt), fmt.color))
                kinds.append("raw")
        except ExpressionError as exc:
            if exc.span is None:
                exc.span = span
            else:
                exc.shifted(base + start)
            exc.args = (f"{keyword} : {exc}",)
            _report(doc, number, exc)
            return None

    parts: list[tuple[str, str | None]] = []
    text = ""
    for piece, color in pieces:   # une espace entre deux morceaux, sauf s'il y en a déjà une
        if text and not text[-1].isspace() and not piece[:1].isspace():
            parts.append((" ", None))
            text += " "
        parts.append((piece, color))
        text += piece
    latex = output_latex([(piece, color, kind) for (piece, color), kind in zip(pieces, kinds)])
    return parts, latex


def _local_format(local: re.Match, at: int, number: int, doc: Document,
                  default: NumberFormat | None) -> tuple[str, NumberFormat]:
    """« format(a {décimales: 2}) » (morceau de affiche commençant à la colonne ``at``)
    -> (formule, à la même position dans le morceau ; format). Les propriétés données
    remplacent celles du format par défaut, les autres sont gardées."""
    inner, inner_at = local.group(2), local.start(2)
    props = []
    if "{" in inner or "}" in inner:
        opening, closing = inner.find("{"), inner.rfind("}")
        if opening < 0 or closing < opening or inner[closing + 1:].strip():
            bad = opening if opening >= 0 and closing < opening else max(opening, closing)
            raise ExpressionError(
                "format : écrivez format(valeur {décimales: 2}), propriétés entre accolades "
                "après la valeur", (inner_at + bad, inner_at + bad + 1))
        props = _parse_props(inner[opening + 1:closing], at + inner_at + opening + 1,
                             number, doc, "décimales: 2")
        inner = inner[:opening]
    if not inner.strip():
        raise ExpressionError("format : indiquez la valeur, ex. format(a {décimales: 2})",
                              local.span(1))
    # Des espaces à la place de « format( » : les erreurs gardent leur position.
    source = " " * inner_at + inner
    return source, _number_format(default or NumberFormat(), props, number, doc)


def _number_format(fmt: NumberFormat, props, number: int, doc: Document) -> NumberFormat:
    """Applique les propriétés {décimales, milliers, virgule, couleur} ; une propriété
    fausse est signalée (soulignée) et ignorée."""
    separators = None   # dernière propriété milliers / virgule : là où signaler un conflit
    for key, value, key_span, value_span in props:
        try:
            changed = _set_format_property(fmt, normalize(key), value.strip())
        except ExpressionError as exc:
            wrong_key = exc.span == "key" or not value.strip()
            exc.span = key_span if wrong_key else value_span
            _report(doc, number, exc)
            continue
        if (changed.thousands, changed.point) != (fmt.thousands, fmt.point):
            separators = value_span
        fmt = changed
    if fmt.thousands == fmt.point:
        # « milliers: "," » seul : la virgule décimale devient un point (1,234.5).
        if fmt.point == "," and not any(normalize(k) in ("virgule", "decimal") for k, *_ in props):
            return replace(fmt, point=".")
        _report(doc, number, ExpressionError(
            f"milliers et virgule utilisent le même séparateur « {fmt.point} »", separators))
        return replace(fmt, thousands="")
    return fmt


def _separator(value: str) -> str:
    """« " " » -> « », « "." » -> « . », « . » -> « . » (guillemets facultatifs)."""
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        return value[1:-1]
    if len(value) >= 2 and value[0] == "«" and value[-1] == "»":
        return value[1:-1].strip() or " "
    return value


def _set_format_property(fmt: NumberFormat, key: str, value: str) -> NumberFormat:
    if key in ("decimales", "decimals"):
        if not value.isdigit() or int(value) > 15:
            raise ExpressionError("décimales : un nombre entier de 0 à 15")
        return replace(fmt, decimals=int(value))
    if key in ("milliers", "thousands"):
        word = normalize(value)
        if word in ("oui", "yes"):
            separator = " "
        elif word in ("non", "no"):
            separator = ""
        else:
            separator = _separator(value)
            if len(separator) != 1 or separator not in " .,'’_":
                raise ExpressionError(
                    "milliers : oui, non, ou un séparateur entre guillemets : "
                    "\" \", \".\", \",\", \"'\"")
        return replace(fmt, thousands=separator)
    if key in ("virgule", "decimal"):
        word = normalize(value)
        point = {"virgule": ",", "point": "."}.get(word, _separator(value))
        if point not in (",", "."):
            raise ExpressionError('virgule : "," ou "." (ou les mots virgule, point)')
        return replace(fmt, point=point)
    if key in ("couleur", "color"):
        color = resolve_color(value)
        if color is None:
            raise ExpressionError(f"couleur inconnue : {value} (ex. rouge, #ff8800)")
        return replace(fmt, color=color)
    raise ExpressionError(
        f"propriété inconnue : {key} (décimales, milliers, virgule, couleur)", "key")


def _conversion_table(table, piece: str, doc: Document, failed) -> str:
    """« tableau(3.5, km) » -> le tableau de conversion (plusieurs lignes)."""
    text, (start, _), unit = table
    value = _display_value(" " * start + text, doc, failed)
    if is_matrix(value) or complex_parts(value):
        raise ExpressionError("tableau : un nombre réel, pas une matrice ni un complexe",
                              (start, start + len(text)))
    number = float(sp.N(value))
    if number < 0:
        raise ExpressionError("tableau : une valeur positive", (start, start + len(text)))
    exact = Fraction(str(sp.Rational(value))) if value.is_Rational else Fraction(repr(number))
    return conversion_table(exact, unit)


def _written_in_base(call, doc: Document, failed) -> str:
    """« en_base(0.1, 2) » -> « 0,000110011001… » : l'écriture de la valeur dans la base."""
    value_text, value_span, base_source, base_span = call
    try:   # 0.1 écrit dans la formule est exact : 1/10, et non son arrondi binaire
        value = _display_value(rationalize_decimals(value_text), doc, failed)
    except ExpressionError as exc:
        exc.span = value_span   # le texte a pu changer de longueur : toute la valeur
        exc.args = (f"en_base : {exc}",)
        raise
    if is_matrix(value) or complex_parts(value):
        raise ExpressionError("en_base : un nombre réel, pas une matrice ni un complexe",
                              value_span)
    try:
        base = _display_value(base_source, doc, failed)
    except ExpressionError as exc:
        exc.span = base_span
        raise
    try:
        number_base = check_base(base, base_span)
    except MatrixSyntaxError as exc:
        raise ExpressionError(f"en_base : {exc}", exc.span) from exc
    try:
        return base_text(value, number_base)
    except ValueError as exc:
        raise ExpressionError(f"en_base : {exc}", value_span) from exc


def _exact_odes(expr: sp.Expr, doc: Document) -> sp.Expr:
    """T(x) (solution d'une équation différentielle) -> sa formule, 20 + 70 exp(-x/10) ;
    sans formule, un message plutôt qu'un « T(x) » qui ne dit rien."""
    def is_ode(e) -> bool:
        return hasattr(type(e), "ode_name") and not all(a.is_number for a in e.args)

    for call in expr.atoms(sp.Function):
        if not is_ode(call):
            continue
        name, k = type(call).ode_name, type(call).ode_order
        formula = doc.ode_formula(name)
        if formula is None:
            raise ExpressionError(
                f"« {name} » est calculée pas à pas : elle n'a pas de formule à afficher "
                f"(sa règle : {doc.odes[name]}) ; affichez une valeur, ex. {name}(10)")
        expr = expr.subs(call, ode.formula_derivative(formula, X, k).subs(X, call.args[0]))
    return expr


def _display_value(source: str, doc: Document, failed, formula: bool = False) -> sp.Expr:
    """Valeur exacte d'une expression de affiche(…) : un nombre ou une matrice ; avec
    ``formula``, une formule qui dépend encore de x est acceptée (developpe(f(x)))."""
    for match in CALL.finditer(source):
        if match.group(1) == "format":
            raise ExpressionError(
                "format(…) s'utilise seul dans affiche : affiche(format(a {décimales: 2}))",
                match.span(1))
    for match in _NAME_USE.finditer(mask_strings(mask_units(source))):
        if match.group(1) in failed:
            used = match.group(1)
            raise ExpressionError(f"« {used} » est en erreur (ligne {failed[used]})",
                                  match.span(1))
    expr = evaluate_sums(parse(source, ("x", "y", "t"), doc.lambdas, doc.constants).expr)
    if expr.free_symbols:
        if formula:
            return expr
        variables = sorted(str(s) for s in expr.free_symbols)
        if letters_in(expr):
            raise ExpressionError(f"format s'applique à un nombre : « {source.strip()} » contient "
                                  f"{variables[0]}, qui n'a pas de valeur",
                                  name_span(source, variables[0]))
        raise ExpressionError(
            f"« {source.strip()} » dépend de {', '.join(variables)} : affichez une valeur "
            f"précise, ex. f(2) plutôt que f(x)", name_span(source, variables[0])
        )
    if expr in (sp.oo, -sp.oo):   # limite(1/x, x, 0, droite) : +infini, une réponse valable
        return expr
    if not has_value(expr):
        raise ExpressionError(f"« {source.strip()} » n'a pas de valeur (infinie ou non définie)")
    return expr


def _unnamed_hint(line: str) -> str:
    """Message pour une ligne qui n'est ni une fonction, ni une propriété, ni trace."""
    formula = line.strip()
    if re.match(r"^[yz]\s*=", formula):
        formula = formula.split("=", 1)[1].strip()
    if "=" in formula or not formula:
        return "ligne non reconnue : attendu « nom(x) = formule », « nom = valeur » ou trace(…)"
    params = "x, y" if _uses(formula, "y") else "x, t" if _uses(formula, "t") else "x"
    return f"donnez un nom à la fonction : f({params}) = {formula}"


def _resolve_traces(traces: list[TraceItem], doc: Document, failed) -> list[FunctionDef]:
    """Vérifie les fonctions citées par trace(...) et leur applique leurs propriétés.

    Chaque fonction tracée reçoit son propre style (celui de ses accolades) ; une
    dérivée (« f' ») est construite à la volée.
    """
    by_name = {f.name: f for f in doc.functions}
    traced: list[FunctionDef] = []
    seen: dict[str, int] = {}
    for item in traces:
        arg, number = item.name, item.line
        name = _TRACE_ARG.fullmatch(arg).group(1)
        func, error = None, None
        if arg in seen:
            error = f"« {arg} » est déjà cité (ligne {seen[arg]})"
        elif name in failed:
            error = f"« {name} » est en erreur (ligne {failed[name]})"
        elif free := letters_in(doc.constants.get(name) if name in doc.constants
                                else doc.lambdas.get(name)):
            error = _without_value(name, free)
        elif name in doc.constants and arg == name and _is_long_vector(doc.constants[name]):
            func, error = _sampled_function(name, doc.constants[name], item, number, doc)
        elif name in doc.constants:
            func = _vector_function(name, doc.constants[name], number) if arg == name else None
            if func is None:
                error = (f"« {name} » est une variable : seuls un nombre (complexe) ou un vecteur "
                         f"[a; b] se dessinent, en flèche depuis l'origine")
        elif name not in by_name:
            error = f"« {name} » n'est pas définie"
        elif by_name[name].expression.is_matrix and not by_name[name].expression.is_parametric:
            error = (f"« {name} » donne une matrice : elle ne se dessine pas, "
                     f"affichez-la avec affiche({name}(1))")
        elif arg == name:
            func = replace(by_name[name], style=Style())
        elif doc.angular.get(name) == "polaire":
            # r' : elle aussi une distance selon l'angle, dessinée en polaire.
            try:
                expression = parse(f"[{arg}(t) cos(t), {arg}(t) sin(t)]", ("t",), doc.lambdas)
            except ExpressionError as exc:
                error = str(exc)
            else:
                func = FunctionDef(name=arg, label=f"{arg}(θ)",
                                   expression=replace(expression, coords="polaire"), line=number)
        elif doc.angular.get(name):
            error = f"« {arg} » : pas de dérivée pour une fonction de θ et φ"
        else:
            # f' (courbe) ou c' (courbe paramétrée : le vecteur vitesse, fonction de t).
            var = "t" if by_name[name].expression.is_parametric else "x"
            try:
                expression = parse(f"{arg}({var})", (var,), doc.lambdas)
            except ExpressionError as exc:
                error = str(exc)
            else:
                func = FunctionDef(name=arg, label=f"{arg}({var})", expression=expression,
                                   line=number)
        if error:
            _report(doc, number, ExpressionError(f"trace : {error}", item.span))
            continue

        seen[arg] = number
        for key, value, key_cols, value_cols in item.props:
            try:
                _apply_property(func, key, value, key_cols, value_cols, doc)
            except ExpressionError as exc:
                _report(doc, number, exc)   # propriété ignorée, la fonction reste tracée
        if func.style.start >= func.style.end:
            _report(doc, number, ExpressionError(
                f"trace : début ({func.style.start:g}) doit être avant fin ({func.style.end:g})",
                item.span))
            func.style.start, func.style.end = Style.start, Style.end
        traced.append(func)
    return traced


POINT_COLOR = "#d62728"
SEGMENT_COLOR = "#1f2328"
MARKS = ("rond", "croix")
_PLACE_PROPERTIES = ("couleur", "color", "legende", "legend")
_SEGMENT_PROPERTIES = (*_PLACE_PROPERTIES, "epaisseur", "width", "style")


def _resolve_figures(figures, doc: Document, failed) -> list[FunctionDef]:
    """Les points de place(…) et les segments de segment(…), prêts à dessiner."""
    drawn = []
    for place, number, items in figures:
        word = place.group(1)
        try:
            if word == "segment" and len(items) != 2:
                raise ExpressionError(
                    "segment : deux extrémités, ex. segment(A, B) ; une ligne par segment",
                    _content_span(place, 2))
            points = []
            for item in items:
                try:
                    points.append(_figure_point(word, item, doc, failed))
                except ExpressionError as exc:
                    if word == "segment":
                        raise
                    points.append(None)   # les autres points sont placés quand même
                    _report(doc, number, exc)
        except ExpressionError as exc:
            _report(doc, number, exc)
            continue
        if word == "segment":
            (a, b), names = points, [item.name for item in items]
            func = _figure(f"segment({', '.join(names)})", a + (b - a) * T, number,
                           Style(color=SEGMENT_COLOR, end=1.0, segment=True))
            _figure_properties(func, [p for item in items for p in item.props], doc)
            drawn.append(func)
            continue
        for item, point in zip(items, points):
            if point is None:
                continue
            # Le nom d'une variable s'écrit à côté du point ; une formule, non.
            name = item.name if _WORD.fullmatch(item.name) else ""
            func = _figure(item.name, point, number,
                           Style(color=POINT_COLOR, end=1.0, point=True, name=name))
            _figure_properties(func, item.props, doc)
            func.name = func.style.name or func.name
            func.label = f"point {func.name}"
            drawn.append(func)
    return drawn


def _figure(name: str, expr: sp.Expr, number: int, style: Style) -> FunctionDef:
    expression = Expression(text=name, expr=expr, variables=(T,), _func=lambdify_numpy(T, expr))
    return FunctionDef(name=name, label=name, expression=expression, line=number, style=style)


def _figure_point(word: str, item: TraceItem, doc: Document, failed) -> sp.Expr:
    """Le point de « A », « 1 + 2i » ou « [1; 2] », en nombre complexe x + iy."""
    for used in _NAME_USE.finditer(item.name):
        if (name := used.group(1)) in failed:
            raise ExpressionError(f"{word} : « {name} » est en erreur (ligne {failed[name]})",
                                  item.span)
    if item.name in doc.lambdas:
        raise ExpressionError(
            f"{word} : « {item.name} » est une fonction ; un point de sa courbe s'écrit par "
            f"exemple [2; {item.name}(2)]", item.span)
    try:
        value = parse_constant(item.name, word, doc.lambdas, doc.constants)
    except ExpressionError as exc:
        raise exc.shifted(item.span[0]) if exc.span else ExpressionError(str(exc), item.span)
    if free := letters_in(value):
        raise ExpressionError(f"{word} : {_without_value(item.name, free)}", item.span)
    usage = (f"{word} : « {item.name} » n'est pas un point : attendu un nombre complexe a + bi "
             "ou des coordonnées [x; y]")
    if is_matrix(value):
        if len(value) != 2 or any(complex_parts(e) for e in value):
            raise ExpressionError(usage, item.span)
        value = value[0] + sp.I * value[1]
    try:
        z = complex(sp.N(value))
    except TypeError as exc:
        raise ExpressionError(usage, item.span) from exc
    if not (math.isfinite(z.real) and math.isfinite(z.imag)):
        raise ExpressionError(usage, item.span)
    return value


def _figure_properties(func: FunctionDef, props, doc: Document) -> None:
    for key, value, key_cols, value_cols in props:
        try:
            _set_figure_property(func, normalize(key), key, value.strip(), doc)
        except ExpressionError as exc:
            exc.span = key_cols if exc.span == "key" or not value.strip() else value_cols
            _report(doc, func.line, exc)   # propriété ignorée, le dessin reste


def _set_figure_property(func: FunctionDef, key: str, typed: str, value: str,
                         doc: Document) -> None:
    if func.style.point and key == "nom":
        text = unquote(value)
        if value[:1] in QUOTES and text == value:
            raise ExpressionError("nom : guillemet fermant manquant")
        if not value:
            raise ExpressionError('nom : le texte à écrire près du point, ex. nom: "K"')
        func.style.name = text
    elif func.style.point and key == "marque":
        if normalize(value) not in MARKS:
            raise ExpressionError(f"marque : {' ou '.join(MARKS)}")
        func.style.mark = normalize(value)
    elif key in (_PLACE_PROPERTIES if func.style.point else _SEGMENT_PROPERTIES):
        _set_property(func, key, value, doc)
    else:
        what = ("un point : nom, marque, couleur, légende" if func.style.point
                else "un segment : couleur, épaisseur, style, légende")
        raise ExpressionError(f"« {typed} » ne s'applique pas à {what}", "key")


def _is_long_vector(value) -> bool:
    """Un vecteur de plus de 3 nombres : trop long pour une flèche, il se trace en courbe."""
    return is_matrix(value) and 1 in value.shape and len(value) > 3


def _sampled_function(name: str, value, item: TraceItem, number: int, doc: Document):
    """trace(v {intervalle: a à b}) : un vecteur de n nombres dessiné comme une courbe, ses n
    points répartis à l'intérieur de [a, b] comme ceux d'echantillon."""
    n = len(value)
    usage = (f"« {name} » a {n} nombres : il se trace comme une courbe, en disant sur quel "
             f"intervalle répartir ses points, ex. trace({name} {{intervalle: 0 à pi}})")
    bounds = next((v for k, v, _, _ in item.props if normalize(k) == "intervalle"), None)
    if bounds is None:
        return None, usage
    try:
        a, b = _domain_bounds(bounds, doc)
    except ExpressionError as exc:
        return None, str(exc)
    try:
        ys = np.array([complex(sp.N(v)) for v in value])
    except TypeError:
        return None, f"« {name} » doit contenir des nombres"
    if np.any(np.abs(ys.imag) > 1e-12 * (1 + np.abs(ys.real))):
        return None, f"« {name} » contient des nombres complexes : il ne se trace pas en courbe"
    xs = grid(a, b, n)
    ys = ys.real

    def numeric(x):
        return np.interp(np.asarray(x, dtype=float), xs, ys, left=np.nan, right=np.nan)

    curve = type(f"{name}__points", (sp.Function,), {"nargs": 1, "_imp_": staticmethod(numeric)})
    expr = curve(X)
    expression = Expression(text=name, expr=expr, variables=(X,), _func=lambdify_numpy((X,), expr))
    style = Style(samples=(xs, ys))
    return FunctionDef(name=name, label=f"{name} ({n} points)", expression=expression,
                       line=number, style=style), None


_VECTOR_ONLY = ("couleur", "color", "epaisseur", "width", "style", "legende", "legend",
                "depart", "origin")


def _vector_function(name: str, value: sp.Expr, number: int) -> FunctionDef | None:
    """trace(z) : le nombre z = a + bi (ou le vecteur [a; b]) dessiné en flèche de
    l'origine au point (a, b) ; None si la variable n'est pas dessinable ainsi."""
    if is_matrix(value):
        if len(value) != 2 or any(complex_parts(e) for e in value):
            return None
        tip = value[0] + sp.I * value[1]
    else:
        tip = value
    expr = tip * T   # de 0 (t = 0) à la pointe (t = 1)
    expression = Expression(text=name, expr=expr, variables=(T,),
                            _func=lambdify_numpy(T, expr))
    return FunctionDef(name=name, label=f"{name} = {format_value(value)}", expression=expression,
                       line=number, style=Style(start=0.0, end=1.0, vector=True))


def _ode_function(ode_line: re.Match, number: int, starts, doc: Document, functions,
                  constants, failed, declared) -> FunctionDef:
    """y''(x) = -y(x) avec y(0) = 1, y'(0) = 0 : la solution, calculée pas à pas."""
    name, order = ode_line.group(1), len(ode_line.group(2))
    source, offset = ode_line.group(3), ode_line.start(3)
    if order > ode.MAX_ORDER:
        raise ExpressionError(f"équation d'ordre {order} : au plus {ode.MAX_ORDER} primes",
                              ode_line.span(2))
    # y, y', y(x), y'(x) dans l'équation -> les symboles de l'état (y, y', …).
    state = tuple(sp.Symbol(f"__s{k}") for k in range(order))
    pattern = re.compile(rf"(?<![\w']){re.escape(name)}('*)(\s*\(([^()]*)\))?(?![\w'])")

    def substitute(match: re.Match) -> str:
        k = len(match.group(1))
        span = (offset + match.start(), offset + match.end())
        if match.group(2) and match.group(3).strip() != "x":
            raise ExpressionError(f"dans l'équation, {name} s'écrit {name}(x) (ou {name})", span)
        if k >= order:
            primes = "'" * order
            raise ExpressionError(
                f"à droite du =, seules les dérivées plus petites que {name}{primes} servent "
                f"(c'est elle qu'on calcule)", span)
        return f"__s{k}"

    rhs = pattern.sub(substitute, source)
    try:
        _check_names(pattern.sub("", source), name, number, functions, constants, failed,
                     declared)
        equation = parse(rhs, ("x", "t"), functions, constants,
                         state={str(s): s for s in state})
        if free := letters_in(equation.expr):
            raise ExpressionError(
                f"une équation différentielle se calcule pas à pas, avec des nombres : donnez "
                f"d'abord une valeur à {free[0]}, ex. {free[0]} = 2")
    except ExpressionError as exc:
        if rhs != source:   # positions décalées par le remplacement : toute la formule
            exc.span = None
        exc = exc.shifted(offset) if exc.span else ExpressionError(
            str(exc), (offset, offset + len(source)))
        raise exc

    # Conditions de départ : y(x0) = …, y'(x0) = …, une par dérivée plus petite que l'ordre.
    values: dict[int, float] = {}
    x0 = None
    ok = True
    for line, condition in starts:
        k = len(condition.group(2))
        cond_name = f"{name}{condition.group(2)}"
        try:
            if k >= order:
                raise ExpressionError(
                    f"{cond_name}(…) : une équation d'ordre {order} se donne avec "
                    f"{_needed(name, order)}", condition.span(2) if k else condition.span(1))
            if k in values:
                raise ExpressionError(f"{cond_name}(…) est donnée deux fois", condition.span(1))
            point = _real_number(condition.group(3), "le point de départ", functions, constants,
                                 condition.span(3))
            value = _real_number(condition.group(4), cond_name, functions, constants,
                                 condition.span(4))
            if x0 is not None and point != x0:
                raise ExpressionError(
                    f"toutes les conditions se donnent au même point (ici x = {x0:g})",
                    condition.span(3))
            x0 = point
            values[k] = value
        except ExpressionError as exc:
            _report(doc, line, exc)
            ok = False
    if not ok:
        raise ExpressionError(f"{name} : une condition de départ est en erreur",
                              ode_line.span(1))
    missing = [k for k in range(order) if k not in values]
    if missing:
        example = ", ".join(f"{name}{chr(39) * k}({x0 if x0 is not None else 0:g}) = …"
                            for k in missing)
        raise ExpressionError(
            f"il manque la condition de départ : {example} (une équation d'ordre {order} "
            f"part de {_needed(name, order)})", ode_line.span(1))
    try:
        found = ode.solution(equation.expr, state, X, T, x0, [values[k] for k in range(order)])
    except Exception as exc:
        message = str(exc) if isinstance(exc, ode.OdeError) else \
            f"impossible de calculer l'équation au départ (x = {x0:g})"
        raise ExpressionError(message, (offset, offset + len(source))) from exc
    classes = ode.functions(name, found)
    args = (X, T) if found.uses_t else (X,)
    expr = classes[0](*args)
    expression = Expression(text=source, expr=expr, variables=args,
                            _func=lambdify_numpy(args, expr))
    equation_text = f"{name}{chr(39) * order}(x) = {source.strip()}"
    doc.odes[name] = equation_text
    if not found.uses_t:
        doc.ode_inputs[name] = (equation.expr, state, X, x0, [values[k] for k in range(order)],
                                found)
    label = f"{name}({', '.join(str(a) for a in args)})"
    return FunctionDef(name=name, label=label, expression=expression, line=number)


def _needed(name: str, order: int) -> str:
    """« y(x0) et y'(x0) » : ce qu'il faut connaître au départ."""
    parts = [f"{name}{chr(39) * k}(x0)" for k in range(order)]
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " et " + parts[-1]


def _real_number(source: str, what: str, functions, constants, span) -> float:
    try:
        value = complex(sp.N(parse_constant(source, what, functions, constants)))
    except (ExpressionError, TypeError, ValueError) as exc:
        raise ExpressionError(f"{what} : un nombre, ex. 0 ou 1.5", span) from exc
    if value.imag or not math.isfinite(value.real):
        raise ExpressionError(f"{what} : un nombre réel", span)
    return value.real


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
        kind = VARIABLE_ROLES[name]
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
    # « m » dans convertir(3, km, m) est le mètre ; « FF » dans depuis_base("FF", 16), des chiffres.
    source = mask_strings(mask_units(source))
    # « a(x) » avec a = 2 serait lu comme 2 × x : on refuse l'ambiguïté.
    for match in CALL.finditer(source):
        called = match.group(1)
        if called == "format":
            raise ExpressionError(
                "format(…) s'utilise seulement dans affiche : affiche(format(a {décimales: 2}))",
                match.span(1))
        if called in constants:
            raise ExpressionError(
                f"« {called} » est une variable, pas une fonction : "
                f"pour multiplier, écrivez {called} x ou {called}*(…)", match.span(1)
            )
    for match in _NAME_USE.finditer(source):
        used, span = match.group(1), match.span(1)
        if used == name:
            raise ExpressionError(f"« {name} » ne peut pas s'utiliser elle-même", span)
        if used in failed:
            raise ExpressionError(f"« {used} » est en erreur (ligne {failed[used]})", span)
        if used not in functions and used not in constants and declared.get(used, 0) > number:
            raise ExpressionError(
                f"« {used} » est définie plus bas (ligne {declared[used]}) : "
                "définissez-la avant de l'utiliser", span
            )


def _apply_property(func: FunctionDef, key: str, value: str,
                    key_span: tuple[int, int], value_span: tuple[int, int],
                    doc: Document | None = None) -> None:
    """Applique « clé: valeur » ; une erreur souligne la clé ou la valeur fautive."""
    try:
        _set_property(func, normalize(key), value.strip(), doc or Document())
    except ExpressionError as exc:
        # Propriété inconnue, ou qui ne s'applique pas à ce type : la clé est en cause.
        wrong_key = exc.span == "key" or not value.strip()
        exc.span = key_span if wrong_key else value_span
        raise


_AREA_BOUNDS = re.compile(r"^(.+?)\s+(?:à|a)\s+(.+)$")


def _set_area(func: FunctionDef, value: str, doc: Document) -> None:
    """« aire: 0 à 2 » : colorie l'aire sous la courbe entre 0 et 2 et en donne la valeur."""
    expression = func.expression
    if expression.is_surface or expression.is_parametric or expression.is_animated:
        raise ExpressionError("« aire » s'applique aux courbes y = f(x)", "key")
    bounds = _AREA_BOUNDS.match(value.strip())
    if not bounds:
        raise ExpressionError("aire : écrivez les bornes, ex. aire: 0 à 2")
    texts = [bounds.group(1).strip(), bounds.group(2).strip()]
    try:
        a, b = (parse_constant(text, "aire", doc.lambdas, doc.constants, infinite=True)
                for text in texts)
        floats = (float(sp.N(a)), float(sp.N(b)))
    except (ExpressionError, TypeError) as exc:
        raise ExpressionError("aire : des bornes en nombres, ex. aire: 0 à 2 ou aire: -π à π") from exc
    if any(math.isnan(f) for f in floats) or floats[0] == floats[1]:
        raise ExpressionError("aire : deux bornes différentes, ex. aire: 0 à 2")
    value = integrale(expression.expr, X, a, b)
    func.style.area = _drawn_bounds(expression, *floats)
    equals = "≈" if value.is_Float else "="
    text = format_value(value).split(" ≈ ")[-1] if equals == "≈" else format_value(value)
    func.style.area_label = f"aire de {texts[0]} à {texts[1]} {equals} {text}"


def _drawn_bounds(expression: Expression, a: float, b: float) -> tuple[float, float]:
    """aire: 0 à infini : on colorie jusqu'où la courbe se voit encore (moins de 1 % de sa
    hauteur au-delà, entre 3 et 50 unités) ; la valeur, elle, porte sur tout l'intervalle."""
    def reach(start: float, direction: int) -> float:
        x = start + direction * np.geomspace(0.01, 1000, 4000)
        with np.errstate(all="ignore"):
            y = np.abs(np.broadcast_to(expression.evaluate(x), x.shape))
        y = np.where(np.isfinite(y), y, 0)
        visible = np.nonzero(y > 0.01 * y.max())[0] if y.max() > 0 else []
        distance = abs(x[visible[-1]] - start) if len(visible) else 3
        return float(start + direction * min(max(distance * 1.2, 3), 50))

    if math.isinf(a) and math.isinf(b):
        return reach(0.0, -1), reach(0.0, 1)
    if math.isinf(a):
        a = reach(b, 1 if a > 0 else -1)
    if math.isinf(b):
        b = reach(a, 1 if b > 0 else -1)
    return a, b


def _set_domain(func: FunctionDef, value: str, doc: Document) -> None:
    """« intervalle: 0 à 30 » : la courbe n'est tracée que pour x entre 0 et 30."""
    expression = func.expression
    if expression.is_surface or expression.is_parametric:
        raise ExpressionError("« intervalle » s'applique aux courbes y = f(x) ; pour une courbe "
                              "paramétrée, réglez début et fin", "key")
    func.style.domain = _domain_bounds(value, doc)


def _domain_bounds(value: str, doc: Document) -> tuple[float, float]:
    """« 0 à 30 » -> (0.0, 30.0)."""
    bounds = _AREA_BOUNDS.match(value.strip())
    if not bounds:
        raise ExpressionError("intervalle : écrivez les bornes, ex. intervalle: 0 à 30")
    try:
        floats = tuple(float(sp.N(parse_constant(text.strip(), "intervalle", doc.lambdas,
                                                 doc.constants)))
                       for text in bounds.groups())
    except (ExpressionError, TypeError) as exc:
        raise ExpressionError("intervalle : des bornes en nombres, ex. intervalle: 0 à 30 "
                              "ou intervalle: -π à π") from exc
    if not all(math.isfinite(f) for f in floats) or floats[0] == floats[1]:
        raise ExpressionError("intervalle : deux bornes différentes, ex. intervalle: 0 à 30")
    return min(floats), max(floats)


def _yes_no(key: str, value: str) -> bool:
    word = normalize(value)
    if word in ("oui", "yes", "vrai", "true"):
        return True
    if word in ("non", "no", "faux", "false"):
        return False
    raise ExpressionError(f"{key} : oui ou non")


def _set_property(func: FunctionDef, key: str, value: str, doc: Document) -> None:
    surface = func.expression.is_surface
    parametric = func.expression.is_parametric

    if func.style.vector and key not in _VECTOR_ONLY:
        raise ExpressionError(
            f"« {key} » ne s'applique pas à une flèche (nombre ou vecteur) : "
            "couleur, épaisseur, style, légende ou départ", "key")
    if key in ("depart", "origin"):
        if not func.style.vector:
            raise ExpressionError("« départ » s'applique aux flèches : trace(v {départ: u}) "
                                  "avec v un vecteur [a; b] ou un nombre complexe", "key")
        usage = "départ : un point, vecteur [a; b] ou complexe a + bi, ex. départ: u"
        try:
            point = parse_constant(value, "départ", doc.lambdas, doc.constants)
        except ExpressionError as exc:
            raise ExpressionError(usage) from exc
        if is_matrix(point):
            if len(point) != 2:
                raise ExpressionError(usage)
            point = point[0] + sp.I * point[1]
        try:
            z = complex(sp.N(point))
        except TypeError as exc:
            raise ExpressionError(usage) from exc
        func.style.origin = (z.real, z.imag)
        return

    if key in ("debut", "fin", "start", "end", "mobile", "ombres", "shadows", "vitesse",
               "velocity") and not parametric:
        raise ExpressionError(
            f"« {key} » ne s'applique qu'aux courbes paramétrées, ex. c(t) = [cos(t), sin(t)]",
            "key")
    if key in ("debut", "fin", "start", "end"):
        try:
            bound = float(sp.N(parse_constant(value, key, doc.lambdas, doc.constants)))
        except (ExpressionError, TypeError) as exc:
            raise ExpressionError(f"{key} : une valeur de t, ex. 0, 2π ou 3.5") from exc
        if key in ("debut", "start"):
            func.style.start = bound
        else:
            func.style.end = bound
        return
    if key == "mobile":
        func.style.mobile = _yes_no("mobile", value)
        return
    if key == "coupe":
        if func.expression.coords != "nuage":
            raise ExpressionError("« coupe » s'applique aux nuages ψ(r, θ, φ) : "
                                  "trace(psi {coupe: oui})", "key")
        func.style.cut = _yes_no("coupe", value)
        return
    if key in ("ombres", "shadows"):
        func.style.shadows = _yes_no("ombres", value)
        func.style.mobile = func.style.mobile or func.style.shadows   # les ombres d'un point
        return
    if key in ("vitesse", "velocity"):
        # oui / non, ou un nombre : l'échelle de la flèche (0.5 : deux fois plus courte).
        word = normalize(value)
        if word in ("oui", "yes", "vrai", "true", "non", "no", "faux", "false"):
            scale = 1.0 if _yes_no("vitesse", value) else 0.0
        else:
            try:
                scale = float(sp.N(parse_constant(value, "vitesse", doc.lambdas, doc.constants)))
            except (ExpressionError, TypeError) as exc:
                raise ExpressionError("vitesse : oui, non, ou l'échelle de la flèche "
                                      "(ex. 0.5 pour une flèche deux fois plus courte)") from exc
            if not 0 < scale <= 1e6:
                raise ExpressionError("vitesse : une échelle positive, ex. 0.5 ou 2")
        func.style.velocity = scale
        func.style.mobile = func.style.mobile or scale > 0   # la flèche part du point
        return

    if key in ("couleur", "color"):
        color = resolve_color(value)
        if color is None:
            raise ExpressionError(f"couleur inconnue : {value} (ex. rouge, #ff8800)")
        func.style.color = color
    elif key in ("epaisseur", "width"):
        if surface:
            raise ExpressionError("« épaisseur » ne s'applique qu'aux courbes 2D", "key")
        try:
            width = float(value.replace(",", "."))
        except ValueError:
            width = 0
        if not 0 < width <= 20:
            raise ExpressionError("épaisseur : un nombre entre 0 et 20")
        func.style.width = width
    elif key == "style":
        if surface:
            raise ExpressionError("« style » ne s'applique qu'aux courbes 2D", "key")
        if normalize(value) == "batons":   # un vecteur tracé : un bâton par nombre (spectre)
            if func.style.samples is None:
                raise ExpressionError("style bâtons : pour un vecteur tracé, "
                                      "ex. trace(v {intervalle: 0 à 10, style: bâtons})")
            func.style.stems = True
            return
        if normalize(value) not in LINE_STYLES:
            raise ExpressionError("style : plein, tirets ou pointillés (bâtons pour un vecteur)")
        func.style.line = normalize(value)
    elif key == "palette":
        if not surface:
            raise ExpressionError("« palette » ne s'applique qu'aux surfaces 3D", "key")
        if normalize(value) not in PALETTES:
            raise ExpressionError(f"palette : {', '.join(PALETTES)}")
        func.style.palette = normalize(value)
    elif key in ("duree", "duration"):
        if parametric:
            raise ExpressionError(
                "« durée » : le point mobile d'une courbe paramétrée parcourt t de début à fin, "
                "en fin - début secondes ; réglez début et fin", "key")
        if not func.expression.is_animated:
            raise ExpressionError(
                "« durée » ne s'applique qu'aux courbes animées, définies avec (x, t)", "key"
            )
        try:   # 10, 2,5 ou une formule : 2π/3 (une période)
            duration = float(value.replace(",", ".")) if re.fullmatch(r"\s*\d+,\d+\s*", value) \
                else float(sp.N(parse_constant(value, "durée", doc.lambdas, doc.constants)))
        except (ExpressionError, TypeError, ValueError):
            duration = 0
        if not 0 < duration <= 3600:
            raise ExpressionError("durée : un nombre entre 0 et 3600 (unités de t)")
        func.style.duration = duration
    elif key in ("legende", "legend"):
        text = unquote(value)
        if not text:
            raise ExpressionError('légende vide : écrivez par ex. légende: "compteur de vitesse"')
        if value.strip()[:1] in QUOTES and unquote(value) == value.strip():
            raise ExpressionError("légende : guillemet fermant manquant")
        func.style.legend = text
    elif key == "vue":
        if surface or parametric:
            raise ExpressionError("« vue » s'applique aux courbes y = f(x) ou f(x, t) à valeurs "
                                  "complexes", "key")
        view = re.sub(r"\s+", " ", normalize(unquote(value)))
        if view not in (BOTH, *VIEWS):
            raise ExpressionError(f"vue : {VIEW_NAMES}")
        func.style.view = view
    elif key == "aire":
        _set_area(func, value, doc)
    elif key in ("intervalle", "domain"):
        _set_domain(func, value, doc)
    elif key == "visible":
        raise ExpressionError(
            "« visible » n'existe plus : seules les fonctions citées dans trace(…) sont dessinées",
            "key",
        )
    else:
        raise ExpressionError(
            f"propriété inconnue : {key} (couleur, épaisseur, style, palette, durée, légende, aire, intervalle, vue, départ, début, fin, mobile, ombres, vitesse, coupe)",
            "key",
        )
