"""Bases de numération : en_base(255, 2) écrit « 11111111 », depuis_base("FF", 16) vaut 255.

- ``en_base(valeur, b)`` s'utilise dans affiche : c'est une écriture (du texte), pas un nombre.
  Un décimal qui ne tombe pas juste s'écrit avec « … » : en_base(0.1, 2) -> 0,000110011001…
- ``depuis_base("texte", b)`` est un nombre, utilisable partout : il est remplacé par sa
  valeur exacte avant l'analyse de la formule.
- Bases de 2 à 36 : les chiffres 0-9, puis les lettres A = 10 … Z = 35.
- 0b101, 0o17, 0xFF (bases 2, 8, 16) sont compris par Python ; seul « 0x » ou « 0b » sans
  chiffre derrière (0x + 1 : zéro fois x) est réécrit 0*x.
"""

from __future__ import annotations

import re
from fractions import Fraction

import sympy as sp

from grapher.matrix import MatrixSyntaxError
from grapher.units import _arguments

BASE_FUNCTIONS = {"en_base", "depuis_base"}
DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
MIN_FRACTION = 12      # chiffres après la virgule montrés au moins, quand ça ne tombe pas juste
MAX_FRACTION = 40      # et au plus
MAX_INTEGER = 300      # chiffres avant la virgule, au plus (valeur exacte)
MAX_APPROX = 64        # pour une valeur approchée : au-delà, les chiffres ne voudraient rien dire
EN_BASE_USAGE = "affiche(en_base(255, 2))"
DEPUIS_USAGE = 'depuis_base("FF", 16)'

_CALL = re.compile(r"(?<![\w'])(en_base|depuis_base)\s*\(")
# « 0x » ou « 0b » qui n'est pas le début d'un nombre : zéro fois x (ou b).
_ZERO_TIMES = re.compile(r"(?<![\w.])0([xXbBoO])(?![0-9A-Za-z_])")


def _digit_names(base: int) -> str:
    if base <= 10:
        return f"0 à {base - 1}" if base > 2 else "0 et 1"
    return f"0 à 9 puis A à {DIGITS[base - 1]}"


def check_base(value, span) -> int:
    """La base, un entier de 2 à 36 (sinon erreur localisée)."""
    if not (isinstance(value, sp.Integer) or isinstance(value, int)) or not 2 <= int(value) <= 36:
        raise MatrixSyntaxError("la base est un entier de 2 à 36 (2 : binaire, 16 : "
                                "hexadécimal)", span)
    return int(value)


# ---------------------------------------------------------------------------- en_base
def _integer_digits(n: int, base: int) -> str:
    if n == 0:
        return "0"
    out = []
    while n:
        n, r = divmod(n, base)
        out.append(DIGITS[r])
    return "".join(reversed(out))


def _fraction_digits(rest: Fraction, base: int) -> tuple[str, bool]:
    """Chiffres après la virgule d'une fraction 0 ≤ rest < 1, et si l'écriture est complète.

    Une écriture qui ne s'arrête pas finit par se répéter : on montre au moins
    MIN_FRACTION chiffres et deux fois le bloc qui se répète (au plus MAX_FRACTION)."""
    digits, seen = [], {}
    while rest and len(digits) < MAX_FRACTION:
        if rest in seen:   # le bloc qui se répète commence à seen[rest]
            start = seen[rest]
            wanted = max(MIN_FRACTION, start + 2 * (len(digits) - start))
            while len(digits) < min(wanted, MAX_FRACTION):
                rest *= base
                digit = int(rest)
                digits.append(DIGITS[digit])
                rest -= digit
            return "".join(digits), False
        seen[rest] = len(digits)
        rest *= base
        digit = int(rest)
        digits.append(DIGITS[digit])
        rest -= digit
    return "".join(digits), not rest


def base_text(value: sp.Expr, base: int) -> str:
    """Écriture de ``value`` (un réel) en base ``base`` : « 11111111 », « 0,1 »,
    « 0,000110011001… » ; « … » quand l'écriture ne s'arrête pas."""
    exact = value.is_Rational
    if exact:
        number = Fraction(int(value.p), int(value.q))
    else:   # irrationnel (π, sqrt(2)) ou valeur approchée : 60 chiffres suffisent
        number = Fraction(str(sp.Rational(sp.N(value, 60))))
    sign = "-" if number < 0 else ""
    number = abs(number)
    whole = int(number)
    integer = _integer_digits(whole, base)
    limit = MAX_INTEGER if exact else MAX_APPROX
    if len(integer) > limit:
        raise ValueError(f"nombre trop grand : plus de {limit} chiffres en base {base}")
    if exact:
        fraction, complete = _fraction_digits(number - whole, base)
    else:
        fraction, _ = _fraction_digits(number - whole, base)
        fraction, complete = fraction[:16].rstrip("0") or "0", False
    if not fraction and complete:
        return f"{sign}{integer}"
    return f"{sign}{integer},{fraction}{'' if complete else '…'}"


def rationalize_decimals(source: str) -> str:
    """0.1 -> (1/10) : un décimal écrit est exact (sinon 0.1 serait déjà arrondi en binaire)."""
    def exact(match: re.Match) -> str:
        whole, decimals = match.group(1), match.group(2)
        return f"({int(whole + decimals)}/{10 ** len(decimals)})"
    return re.sub(r"(?<![\w.])(\d+)\.(\d+)(?![\w.])", exact, source)


def en_base_call(source: str):
    """« en_base(valeur, b) » (tout le morceau) -> (valeur, colonnes, b, colonnes) ;
    None si le morceau n'est pas un appel à en_base seul."""
    calls = [c for c in base_calls(source) if c[0] == "en_base"]
    if not calls:
        return None
    _, name_span, args, closing = calls[0]
    if source[:name_span[0]].strip() or source[closing + 1:].strip():
        return None
    if len(args) != 2 or not args[0][0].strip() or not args[1][0].strip():
        raise MatrixSyntaxError(f"en_base : écrivez en_base(valeur, base), ex. {EN_BASE_USAGE}",
                                name_span)
    (value, v_start, v_end), (base, b_start, b_end) = args
    return value, (v_start, v_end), base, (b_start, b_end)


# ---------------------------------------------------------------------------- depuis_base
def _quoted_arguments(source: str, opening: int):
    """Comme units._arguments, mais une virgule entre guillemets ne sépare pas : "1,1"."""
    masked = re.sub(r'"[^"]*"', lambda m: '"' + "_" * (len(m.group()) - 2) + '"', source)
    found = _arguments(masked, opening)
    if found is None:
        return None
    args, closing = found
    return [(source[s:e], s, e) for _, s, e in args], closing


def base_calls(source: str):
    calls = []
    for match in _CALL.finditer(source):
        found = _quoted_arguments(source, match.end() - 1)
        if found is not None:
            calls.append((match.group(1), match.span(1), *found))
    return calls


def from_base(text: str, base: int, span: tuple[int, int]) -> Fraction:
    """« -1A,8 » en base 16 -> la valeur exacte. ``span`` : colonnes du texte (guillemets
    exclus), pour souligner un chiffre fautif."""
    body = text.strip()
    lead = span[0] + len(text) - len(text.lstrip())
    sign = 1
    if body[:1] in "+-":
        sign = -1 if body[0] == "-" else 1
        body, lead = body[1:], lead + 1
    if not body or body in {",", "."}:
        raise MatrixSyntaxError(f"depuis_base : écrivez les chiffres entre guillemets, ex. "
                                f"{DEPUIS_USAGE}", span)
    value, scale, after_point = Fraction(0), Fraction(1), False
    for i, char in enumerate(body):
        if char in ",." and not after_point:
            after_point = True
            continue
        digit = DIGITS.find(char.upper())
        if digit < 0 or digit >= base:
            where = (lead + i, lead + i + 1)
            if char in ",.":
                raise MatrixSyntaxError("depuis_base : une seule virgule", where)
            raise MatrixSyntaxError(f"depuis_base : « {char} » n'est pas un chiffre de la base "
                                    f"{base} (chiffres : {_digit_names(base)})", where)
        if after_point:
            scale /= base
            value += digit * scale
        else:
            value = value * base + digit
    return sign * value


def rewrite_bases(source: str) -> str:
    """depuis_base("FF", 16) -> (255) ; 0x + 1 -> 0*x + 1 ; en_base hors de affiche : erreur."""
    for name, name_span, args, closing in reversed(base_calls(source)):
        if name == "en_base":
            raise MatrixSyntaxError(
                f"en_base(…) est une écriture, pas un nombre : il s'utilise seul dans affiche, "
                f"ex. {EN_BASE_USAGE}", name_span)
        if len(args) != 2:
            raise MatrixSyntaxError(f"depuis_base : écrivez depuis_base(\"chiffres\", base), ex. "
                                    f"{DEPUIS_USAGE}", name_span)
        (text, t_start, t_end), (base_text_, b_start, b_end) = args
        quoted = re.fullmatch(r'(\s*)"([^"]*)"\s*', text)
        if not quoted:
            raise MatrixSyntaxError(f"depuis_base : les chiffres s'écrivent entre guillemets, ex. "
                                    f"{DEPUIS_USAGE}", (t_start, t_end))
        try:
            base = sp.Integer(int(base_text_.strip()))
        except ValueError:
            base = None
        try:
            check_base(base, (b_start, b_end))
        except MatrixSyntaxError as exc:
            raise MatrixSyntaxError(f"depuis_base : {exc}", exc.span) from exc
        inner = t_start + len(quoted.group(1)) + 1
        value = from_base(quoted.group(2), int(base), (inner, inner + len(quoted.group(2))))
        replacement = f"({value.numerator}/{value.denominator})" if value.denominator != 1 \
            else f"({value.numerator})"
        source = source[:name_span[0]] + replacement + source[closing + 1:]
    return _ZERO_TIMES.sub(r"0*\1", source)


def mask_strings(source: str) -> str:
    """Les textes entre guillemets de depuis_base remplacés par des espaces (même longueur) :
    « FF » n'est pas un nom de variable."""
    chars = list(source)
    for name, _, args, _ in base_calls(source):
        if name == "depuis_base" and args:
            _, start, end = args[0]
            chars[start:end] = " " * (end - start)
    return "".join(chars)
