"""Unités : convertir(3.5, km, m) et tableau(3.5, km).

Les noms d'unités ne sont reconnus qu'à l'intérieur de convertir(…) et tableau(…) :
ailleurs, « m » reste une variable comme les autres (la masse de la Terre…).

convertir(valeur, de, vers) est réécrit avant la lecture de la formule en
« ((valeur)*(facteur)) », avec un facteur exact (fraction). tableau(valeur, unité)
ne s'utilise que seul dans affiche : il produit le tableau de conversion de l'école.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction

from grapher.matrix import MatrixSyntaxError


@dataclass(frozen=True)
class Unit:
    name: str          # écriture affichée : km, m², dm³, L
    quantity: str      # longueur, aire, volume, masse (contenances = volumes)
    factor: Fraction   # valeur dans l'unité de base : m, m², m³, g


@dataclass(frozen=True)
class Table:
    """Tableau de conversion : colonnes (en-tête, unité), chiffres par colonne."""
    title: str
    columns: tuple[tuple[str, str | None], ...]   # (en-tête, nom de l'unité de la colonne)
    width: int                                    # 1 ; 2 pour les aires ; 3 pour les volumes


QUANTITY_LABELS = {"longueur": "une longueur", "aire": "une aire",
                   "volume": "un volume ou une contenance", "masse": "une masse"}

_PREFIXES = [("k", 3), ("h", 2), ("da", 1), ("", 0), ("d", -1), ("c", -2), ("m", -3)]


def _build() -> dict[str, Unit]:
    units: dict[str, Unit] = {}

    def add(unit: Unit, *spellings: str) -> None:
        for spelling in spellings:
            units[spelling] = unit

    for prefix, power in _PREFIXES:
        length = f"{prefix}m"
        add(Unit(length, "longueur", Fraction(10) ** power), length)
        add(Unit(f"{length}²", "aire", Fraction(10) ** (2 * power)), f"{length}2", f"{length}²")
        add(Unit(f"{length}³", "volume", Fraction(10) ** (3 * power)), f"{length}3", f"{length}³")
        # 1 L = 1 dm³ = 1/1000 m³
        litre = Unit(f"{prefix}L", "volume", Fraction(10) ** power / 1000)
        add(litre, f"{prefix}L", f"{prefix}l")
        add(Unit(f"{prefix}g", "masse", Fraction(10) ** power), f"{prefix}g")
    add(Unit("ha", "aire", Fraction(10_000)), "ha")
    add(Unit("a", "aire", Fraction(100)), "a")
    add(Unit("ca", "aire", Fraction(1)), "ca")
    add(Unit("t", "masse", Fraction(1_000_000)), "t")
    add(Unit("q", "masse", Fraction(100_000)), "q")
    return units


UNITS: dict[str, Unit] = _build()

TABLES: dict[str, Table] = {
    "longueur": Table("longueurs", tuple((u, u) for u in
                                         ("km", "hm", "dam", "m", "dm", "cm", "mm")), 1),
    "aire": Table("aires", (("km²", "km²"), ("hm² (ha)", "hm²"), ("dam² (a)", "dam²"),
                            ("m² (ca)", "m²"), ("dm²", "dm²"), ("cm²", "cm²"), ("mm²", "mm²")), 2),
    "volume": Table("volumes", tuple((u, u) for u in
                                     ("km³", "hm³", "dam³", "m³", "dm³", "cm³", "mm³")), 3),
    "contenance": Table("contenances", tuple((u, u) for u in
                                             ("kL", "hL", "daL", "L", "dL", "cL", "mL")), 1),
    "masse": Table("masses", (("t", "t"), ("q", "q"), ("", None), ("kg", "kg"), ("hg", "hg"),
                              ("dag", "dag"), ("g", "g"), ("dg", "dg"), ("cg", "cg"),
                              ("mg", "mg")), 1),
}

UNIT_FUNCTIONS = {"convertir", "tableau"}
UNIT_EXAMPLES = "km, m, cm, mm, m2, ha, m3, L, mL, kg, g…"

_UNIT_CALL = re.compile(r"(?<![\w'])(convertir|tableau)\s*\(")


def find_unit(name: str, span: tuple[int, int]) -> Unit:
    unit = UNITS.get(name.strip())
    if unit is None:
        text = name.strip()
        hint = ""
        if text.lower() in UNITS and text.lower() != text:
            hint = f" (vouliez-vous {text.lower()} ?)"
        elif text.upper() in UNITS and text.upper() != text:
            hint = f" (vouliez-vous {text.upper()} ?)"
        message = (f"indiquez l'unité, ex. {UNIT_EXAMPLES}" if not text
                   else f"unité inconnue : « {text} »{hint} ; unités : {UNIT_EXAMPLES}")
        raise MatrixSyntaxError(message, span)
    return unit


def table_kind(unit: Unit) -> str:
    if unit.quantity == "volume" and unit.name.endswith("L"):
        return "contenance"
    return unit.quantity


def _arguments(source: str, opening: int) -> tuple[list[tuple[str, int, int]], int] | None:
    """Arguments de l'appel dont la parenthèse ouvrante est en ``opening`` :
    [(texte, début, fin)], position de la parenthèse fermante ; None si non fermée."""
    depth, start, args = 0, opening + 1, []
    for i in range(opening, len(source)):
        char = source[i]
        if char in "([":
            depth += 1
        elif char in ")]":
            depth -= 1
            if depth == 0:
                args.append((source[start:i], start, i))
                return args, i
        elif char in ",;" and depth == 1:
            args.append((source[start:i], start, i))
            start = i + 1
    return None


def _unit_args(args, count: int, name: str, name_span, usage: str):
    if len(args) != count or not args[0][0].strip():
        raise MatrixSyntaxError(f"{name} : écrivez {usage}", name_span)
    units = []
    for text, start, end in args[1:]:
        lead = len(text) - len(text.lstrip())
        span = (start + lead, start + lead + len(text.strip())) if text.strip() else (start, end)
        units.append((find_unit(text, span), span))
    return units


def unit_calls(source: str):
    """Chaque appel convertir / tableau : (nom, colonnes du nom, arguments, fermante)."""
    calls = []
    for match in _UNIT_CALL.finditer(source):
        found = _arguments(source, match.end() - 1)
        if found is not None:
            calls.append((match.group(1), match.span(1), *found))
    return calls


def mask_units(source: str) -> str:
    """Le texte, avec les noms d'unités remplacés par des espaces (même longueur) :
    pour chercher les noms de variables sans prendre « m » (mètre) pour une variable."""
    chars = list(source)
    for _, _, args, _ in unit_calls(source):
        for _, start, end in args[1:]:
            chars[start:end] = " " * (end - start)
    return "".join(chars)


def unit_spans(source: str) -> list[tuple[int, int]]:
    """Colonnes des noms d'unités reconnus (pour la coloration de l'éditeur)."""
    spans = []
    for _, _, args, _ in unit_calls(source):
        for text, start, _ in args[1:]:
            if text.strip() in UNITS:
                lead = len(text) - len(text.lstrip())
                spans.append((start + lead, len(text.strip())))
    return spans


def rewrite_units(source: str) -> str:
    """convertir(v, km, m) -> ((v)*(1000)) ; erreurs localisées (MatrixSyntaxError)."""
    for name, name_span, args, closing in reversed(unit_calls(source)):
        if name == "tableau":
            raise MatrixSyntaxError(
                "tableau(…) s'utilise seul dans affiche : affiche(tableau(3.5, km))", name_span)
        (source_unit, from_span), (target_unit, to_span) = _unit_args(
            args, 3, name, name_span, "convertir(valeur, unité de départ, unité d'arrivée), "
                                      "ex. convertir(3.5, km, m)")
        if source_unit.quantity != target_unit.quantity:
            raise MatrixSyntaxError(
                f"convertir : on ne convertit pas {QUANTITY_LABELS[source_unit.quantity]} "
                f"({source_unit.name}) en {QUANTITY_LABELS[target_unit.quantity]} "
                f"({target_unit.name})", (from_span[0], to_span[1]))
        factor = source_unit.factor / target_unit.factor
        value = args[0][0]
        start = name_span[0]
        source = f"{source[:start]}(({value})*({factor}))" + source[closing + 1:]
    return source


def tableau_call(source: str):
    """« tableau(3.5, km) » (tout le morceau) -> (texte de la valeur, colonnes de la
    valeur, unité) ; None si le morceau n'est pas un appel à tableau seul."""
    calls = unit_calls(source)
    if not calls or calls[0][0] != "tableau":
        return None
    name, name_span, args, closing = calls[0]
    if source[:name_span[0]].strip() or source[closing + 1:].strip():
        return None
    ((unit, _),) = _unit_args(args, 2, name, name_span,
                              "tableau(valeur, unité), ex. tableau(3.5, km)")
    text, start, end = args[0]
    return text, (start, end), unit


def _digits(value: Fraction, decimals: int = 9) -> tuple[str, str]:
    """Partie entière et décimales (sans zéros inutiles) d'un nombre positif."""
    scaled = round(value * 10 ** decimals)
    integer, frac = divmod(scaled, 10 ** decimals)
    frac_text = str(frac).rjust(decimals, "0").rstrip("0")
    return str(integer), frac_text


def decimal_text(value: Fraction) -> str:
    """Écriture décimale exacte (arrondie au-delà de 15 décimales), virgule décimale et
    espace entre les milliers : 3 500 000 ; 0,00000000075."""
    integer, frac = _digits(value, 15)
    groups = []
    while len(integer) > 3:
        integer, group = integer[:-3], integer[-3:]
        groups.insert(0, group)
    text = " ".join([integer, *groups])
    return f"{text},{frac}" if frac else text


def conversion_table(value: Fraction, unit: Unit) -> str:
    """Le tableau de conversion, sur plusieurs lignes :

         km | hm | dam |  m | dm | cm | mm
          3,|  5 |     |    |    |    |
        3,5 km = 35 hm = 350 dam = 3 500 m = 35 000 dm = 350 000 cm = 3 500 000 mm

    """
    table = TABLES[table_kind(unit)]
    width = table.width
    column = next(i for i, (_, name) in enumerate(table.columns)
                  if name and UNITS[name].factor == unit.factor)
    integer, frac = _digits(value)
    slots = [[" "] * width for _ in table.columns]
    # Chiffres de la partie entière : le chiffre des unités dans la dernière case de la
    # colonne de l'unité, les autres vers la gauche (le surplus dans la première case).
    position = column * width + width - 1
    prefix = ""
    for i, digit in enumerate(reversed(integer)):
        slot = position - i
        if slot < 0:
            prefix = integer[: len(integer) - i]
            break
        slots[slot // width][slot % width] = digit
    suffix = ""
    for i, digit in enumerate(frac):
        slot = position + 1 + i
        if slot >= len(table.columns) * width:
            suffix = frac[i:]
            break
        slots[slot // width][slot % width] = digit
    cells = []
    for i, ((header, _), cell) in enumerate(zip(table.columns, slots)):
        content = "".join(cell)
        if i == 0:
            content = prefix + content
        if i == len(table.columns) - 1:
            content += suffix
        content += "," if i == column and frac else " "
        cells.append((header, content))
    widths = [max(len(header), len(content)) for header, content in cells]
    header_line = " | ".join(h.center(w) for (h, _), w in zip(cells, widths))
    digit_line = " | ".join(c.rjust(w) for (_, c), w in zip(cells, widths))

    # Les égalités : la même valeur dans chaque unité du tableau.
    equalities = []
    for _, name in table.columns:
        if name is None:
            continue
        other = UNITS[name]
        equalities.append(f"{decimal_text(value * unit.factor / other.factor)} {name}")
    if unit.quantity == "volume":   # le pont : 1 L = 1 dm³
        bridge = "L" if table_kind(unit) == "volume" else "dm³"
        equalities.append(f"{decimal_text(value * unit.factor / UNITS[bridge].factor)} {bridge}")
    return f"{header_line}\n{digit_line}\n" + " = ".join(equalities)
