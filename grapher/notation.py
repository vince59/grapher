"""Notation mathématique : une ligne du langage traduite en LaTeX, **dans l'ordre tapé**.

    carre(x) = 4/pi somme(sin((2k-1) x)/(2k-1), k, 1, 20)
    ->  \\mathrm{carre}(x) = \\frac{4}{\\pi} \\, \\sum_{k=1}^{20} \\frac{\\sin((2k - 1) \\, x)}{2k - 1}

SymPy n'est pas utilisé : il réordonne et simplifie (4/pi somme(…) deviendrait
4 somme(…)/pi), et le rendu ne ressemblerait plus à la saisie. Un petit analyseur suit les
priorités du langage : comparaisons < décalages < + - < * / et multiplication implicite
< moins unaire < puissance (à droite) < factorielle, appel, indice.

``line_latex(ligne)`` rend une définition (f(x) = …, a = …), un affiche(…) ou un écris(…) ; None pour le
reste (trace, propriétés, commentaires) ou une ligne en cours de frappe.
"""

from __future__ import annotations

import re
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

from grapher.greek import GREEK
from grapher.symboles import LATEX, NOMBRES, PHRASES


class NotationError(ValueError):
    """Ligne que le traducteur ne sait pas lire (souvent : en cours de frappe)."""


# ---------------------------------------------------------------------------- jetons
_TOKEN = re.compile(r"""
    (?P<space>\s+)
  | (?P<number>0[xX][0-9A-Fa-f]+|0[bB][01]+|0[oO][0-7]+
              |\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|\.\d+)
  | (?P<name>[^\W\d]\w*'*)
  | (?P<string>"[^"]*"|«[^»]*»)
  | (?P<op><<|>>|<=|>=|==|!=|[-+*/^!<>(),;\[\]])
""", re.VERBOSE)


@dataclass
class Token:
    kind: str
    text: str


def tokenize(source: str) -> list[Token]:
    tokens, pos = [], 0
    while pos < len(source):
        match = _TOKEN.match(source, pos)
        if not match:
            raise NotationError(f"caractère inattendu : {source[pos]!r}")
        if match.lastgroup != "space":
            tokens.append(Token(match.lastgroup, match.group()))
        pos = match.end()
    return tokens


# ---------------------------------------------------------------------------- arbre
# Nœuds : tuples dont le premier élément est le type.
#   ("num", "3.5")  ("name", "x")  ("str", "texte")  ("paren", n)  ("call", nom, [args])
#   ("matrix", [[…], […]])  ("index", n, [args])  ("bin", op, a, b)  ("neg", n)
#   ("pos", n)  ("fact", n)  ("cmp", [n…], [op…])

VARIABLES = {"x", "y", "t"}
CONSTANTS = {"pi", "π", "e", "i", "infini", "oo"}
_COMPARISONS = {"<", ">", "<=", ">=", "==", "!="}
_BINARY = {"<<": 20, ">>": 20, "+": 30, "-": 30, "*": 40, "/": 40, "^": 60}
_IMPLICIT = 40
_APPLIED = {"sin", "cos", "tan", "sinh", "cosh", "tanh", "asin", "acos", "atan", "exp",
            "log", "ln", "sqrt", "racine", "abs"}   # s'écrivent aussi sans parenthèses : sin x
_UNARY = 50


class Parser:
    BINARY = _BINARY             # opérateur -> priorité
    COMPARISONS = _COMPARISONS

    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Token | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def take(self, text: str | None = None) -> Token:
        token = self.peek()
        if token is None or (text is not None and token.text != text):
            raise NotationError(f"attendu {text!r}")
        self.pos += 1
        return token

    def parse(self):
        node = self.expression()
        if self.peek() is not None:
            raise NotationError(f"en trop : {self.peek().text!r}")
        return node

    def expression(self):
        """Comparaisons enchaînées (0 < x < 1), au niveau le plus bas."""
        first = self.binary(0)
        operands, ops = [first], []
        while (token := self.peek()) is not None and token.text in self.COMPARISONS:
            self.take()
            ops.append(token.text)
            operands.append(self.binary(0))
        return ("cmp", operands, ops) if ops else first

    def _starts_term(self, token: Token | None) -> bool:
        return token is not None and (token.kind in ("number", "name", "string")
                                      or token.text in ("(", "["))

    def binary(self, min_bp: int):
        left = self.prefix()
        while True:
            token = self.peek()
            if token is None:
                return left
            if token.kind != "string" and token.text in self.BINARY:
                bp = self.BINARY[token.text]
                if bp <= min_bp:
                    return left
                self.take()   # ^ : la droite se lit d'abord (2^3^2 = 2^(3^2))
                right = self.binary(bp - 1 if token.text == "^" else bp)
                left = ("bin", token.text, left, right)
            elif self._starts_term(token):   # 2x, (x + 1)(x - 1), 4/pi somme(…)
                if _IMPLICIT <= min_bp:
                    return left
                left = ("bin", "", left, self.binary(_IMPLICIT))
            else:
                return left

    def prefix(self):
        token = self.peek()
        if token is not None and token.text in ("-", "+"):
            self.take()
            operand = self.binary(_UNARY)
            return ("neg" if token.text == "-" else "pos", operand)
        return self.postfix(self.primary())

    def postfix(self, node):
        while (token := self.peek()) is not None:
            if token.text == "!":
                self.take()
                node = ("fact", node)
            elif token.text == "[" and node[0] in ("name", "call", "paren", "index"):
                self.take()
                args = self.arguments("]")
                node = ("index", node, args)
            else:
                return node
        return node

    def arguments(self, closing: str) -> list:
        args = []
        if self.peek() is not None and self.peek().text == closing:
            self.take()
            return args
        while True:
            args.append(self.expression())
            token = self.take()
            if token.text == closing:
                return args
            if token.text != ",":
                raise NotationError(f"attendu « , » ou « {closing} »")

    def primary(self):
        token = self.take()
        if token.kind == "number":
            return ("num", token.text)
        if token.kind == "string":
            return ("str", token.text[1:-1].strip() if token.text[0] == "«" else token.text[1:-1])
        if token.kind == "name":
            name = token.text
            following = self.peek()
            if following is not None and following.text == "(" \
                    and (name.rstrip("'") not in VARIABLES
                         or name.rstrip("'") in _CALLABLE.get()) and name not in CONSTANTS:
                self.take()
                return ("call", name, self.arguments(")"))
            if name in _APPLIED and self._starts_term(following):   # sin x
                return ("call", name, [self.postfix(self.primary())])
            return ("name", name)
        if token.text == "(":
            inner = self.expression()
            self.take(")")
            return ("paren", inner)
        if token.text == "[":
            return self.matrix()
        raise NotationError(f"inattendu : {token.text!r}")

    def matrix(self):
        rows, row = [], []
        while True:
            row.append(self.expression())
            token = self.take()
            if token.text == ",":
                continue
            rows.append(row)
            row = []
            if token.text == "]":
                return ("matrix", rows)
            if token.text != ";":
                raise NotationError("attendu « , », « ; » ou « ] »")


def parse_formula(source: str):
    return Parser(tokenize(source)).parse()


# ---------------------------------------------------------------------------- LaTeX
_GREEK = {g.key: "\\" + g.key for g in GREEK}
_GREEK.update({g.key.capitalize(): "\\" + g.key.capitalize() for g in GREEK
               if not g.latin_upper})                 # Delta, Omega (pas Alpha : c'est A)
_GREEK.update({"pi": "\\pi", "π": "\\pi", "infini": "\\infty", "oo": "\\infty"})
_FUNCTION_NAMES = {
    "sin": "\\sin", "cos": "\\cos", "tan": "\\tan", "sinh": "\\sinh", "cosh": "\\cosh",
    "tanh": "\\tanh", "asin": "\\arcsin", "acos": "\\arccos", "atan": "\\arctan",
    "log": "\\ln", "ln": "\\ln", "arg": "\\arg", "det": "\\det",
    "re": "\\operatorname{Re}", "im": "\\operatorname{Im}",
}
# Dans \text{…}, latex2mathml (utilisé par ziamath) recopie tout tel quel dans du XML, jusqu'à
# la première accolade fermante : les caractères spéciaux s'écrivent donc en entités XML (les
# échappements de LaTeX, comme \^{}, s'afficheraient).
_TEXT_ESCAPES = {c: f"&#{ord(c)};" for c in "\\{}%$#"} | {"<": "&lt;", ">": "&gt;", "&": "&amp;"}


def _text(value: str) -> str:
    return "\\text{" + "".join(_TEXT_ESCAPES.get(c, c) for c in value) + "}"


def _name(name: str) -> str:
    """x -> x ; vitesse -> \\mathrm{vitesse} ; alpha -> \\alpha ; v_max -> v_{\\mathrm{max}} ;
    f'' -> f''."""
    primes = len(name) - len(name.rstrip("'"))
    base = name.rstrip("'")
    if base in _GREEK:
        out = _GREEK[base]
    elif "_" in base and (len(head := base.split("_", 1)[0]) == 1 or head in _GREEK) \
            and base.split("_", 1)[1]:
        sub = base.split("_", 1)[1]
        out = f"{_name(head)}_{{{_name(sub)}}}"      # v_max, x_1, alpha_0
    elif len(base) == 1:
        out = base
    else:
        out = "\\mathrm{" + base.replace("_", "\\_") + "}"
    return out + "'" * primes


def _number(text: str) -> str:
    lower = text.lower()
    if lower.startswith(("0x", "0b", "0o")):
        base = {"x": 16, "b": 2, "o": 8}[lower[1]]
        return f"\\mathrm{{{text[2:].upper()}}}_{{{base}}}"
    mantissa, _, exponent = lower.partition("e")
    out = mantissa.replace(".", "{,}")   # virgule décimale
    if exponent:
        out += f" \\times 10^{{{int(exponent)}}}"
    return out


_TALL = ("\\frac", "\\sum", "\\int", "\\begin", "\\binom", "\\sqrt")


def _parens(text: str) -> str:
    """( … ) : des parenthèses qui grandissent seulement autour d'un contenu haut (une
    fraction, une somme) ; sinon de simples parenthèses, collées au nom : f(x), sin(2x)."""
    if any(mark in text for mark in _TALL):
        return f"\\left({text}\\right)"
    return f"({text})"


# Noms des vecteurs du document (u = [1; 2]) : dessinés avec une flèche, u⃗. Fixé par
# line_latex le temps d'une ligne.
_VECTORS: ContextVar[frozenset] = ContextVar("vectors", default=frozenset())
# Fonctions qui portent un nom de variable : y dans y''(x) = -y(x) (une équation
# différentielle) ; y(x) y est un appel, pas y × x.
_CALLABLE: ContextVar[frozenset] = ContextVar("callable", default=frozenset())


def _is_column(node) -> bool:
    return node[0] == "matrix" and len(node[1]) >= 2 and all(len(row) == 1 for row in node[1])


def _is_vector(node) -> bool:
    """Le nœud désigne-t-il visiblement un vecteur : u, [1; 2], 2u, u + v, -u, (u) ?"""
    kind = node[0]
    if kind == "name":
        return node[1] in _VECTORS.get()
    if kind == "paren" or kind in ("neg", "pos"):
        return _is_vector(node[1])
    if kind == "arrow" or _is_column(node):
        return True
    if kind == "bin" and node[1] in ("+", "-"):
        return _is_vector(node[2]) or _is_vector(node[3])
    if kind == "bin" and node[1] in ("*", "", "/"):
        return _is_vector(node[2]) or _is_vector(node[3])
    return False


def _arrow(name: str) -> str:
    """u -> \\vec{u} ; AB, vitesse -> une longue flèche."""
    out = _name(name)
    return f"\\vec{{{out}}}" if len(name) == 1 or out.startswith("\\") and "{" not in out \
        else f"\\overrightarrow{{{out}}}"


def _strip(node):
    """Les parenthèses tapées autour d'un numérateur, d'un exposant ou d'un argument ne se
    dessinent pas : la barre de fraction, la hauteur de l'exposant les remplacent."""
    while node[0] == "paren":
        node = node[1]
    return node


def _is_atom(node) -> bool:
    """Se lit sans parenthèses devant un exposant ou une factorielle."""
    return node[0] in ("num", "name", "paren", "call", "matrix", "index", "fact",
                       "sets", "set", "vide", "interval", "arrow") \
        and not (node[0] == "num" and node[1].lower().startswith(("0x", "0b", "0o")))


def _wrap(node) -> str:
    """Le nœud, entre parenthèses s'il ne se lit pas d'un bloc."""
    text = latex(node)
    return text if _is_atom(node) else _parens(text)


def _sum_body(node) -> str:
    """Ce qui suit Σ ou ∫ : entre parenthèses si c'est une somme de termes."""
    inner = _strip(node)
    if inner[0] in ("bin",) and inner[1] in ("+", "-") or inner[0] in ("neg", "cmp"):
        return _parens(latex(inner))
    return latex(inner)


def _call(name: str, args: list) -> str:
    n = len(args)
    a = [latex(_strip(arg)) for arg in args]
    if name in ("sqrt", "racine") and n == 1:
        return f"\\sqrt{{{a[0]}}}"
    if name == "racine" and n == 2:
        return f"\\sqrt[{a[1]}]{{{a[0]}}}"
    if name == "abs" and n == 1:
        return f"\\left|{a[0]}\\right|"
    if name == "exp" and n == 1:
        return f"e^{{{a[0]}}}"
    if name in ("floor", "plancher") and n == 1:
        return f"\\left\\lfloor {a[0]} \\right\\rfloor"
    if name in ("ceil", "plafond") and n == 1:
        return f"\\left\\lceil {a[0]} \\right\\rceil"
    if name == "factorielle" and n == 1:
        return f"{_wrap(_strip(args[0]))}!"
    if name == "combinaison" and n == 2:
        return f"\\binom{{{a[0]}}}{{{a[1]}}}"
    if name == "arrangement" and n == 2:
        return f"A_{{{a[0]}}}^{{{a[1]}}}"
    if name == "hermite" and n == 2:
        return f"H_{{{a[0]}}}\\left({a[1]}\\right)"
    if name == "conj" and n == 1:
        return f"\\overline{{{a[0]}}}"
    if name == "inv" and n == 1:
        return f"{{{_wrap(_strip(args[0]))}}}^{{-1}}"
    if name == "transpose" and n == 1:
        return f"{{{_wrap(_strip(args[0]))}}}^{{\\mathsf{{T}}}}"
    if name == "scalaire" and n == 2:
        return f"{_wrap(_strip(args[0]))} \\cdot {_wrap(_strip(args[1]))}"
    if name == "norme" and n == 1:
        return f"\\left\\lVert {a[0]} \\right\\rVert"
    if name == "identite" and n == 1:
        return f"I_{{{a[0]}}}"
    if name == "si" and n >= 2:
        rows = [f"{a[i + 1]} & \\text{{si }} {a[i]}" for i in range(0, n - n % 2, 2)]
        if n % 2:
            rows.append(f"{a[-1]} & \\text{{sinon}}")
        return "\\begin{cases} " + " \\\\ ".join(rows) + " \\end{cases}"
    if name == "somme" and n == 4:
        return f"\\sum_{{{a[1]}={a[2]}}}^{{{a[3]}}} {_sum_body(args[0])}"
    if name == "integrale" and n == 4:
        return f"\\int_{{{a[2]}}}^{{{a[3]}}} {_sum_body(args[0])} \\, d{a[1]}"
    if name == "limite" and n in (3, 4):
        point = a[2]
        if n == 4 and _strip(args[3])[0] == "name" and _strip(args[3])[1] in ("droite", "gauche"):
            point = f"{{{point}}}^{{{'+' if _strip(args[3])[1] == 'droite' else '-'}}}"
        return f"\\lim_{{{a[1]} \\to {point}}} {_sum_body(args[0])}"
    if name == "primitive" and n in (2, 4):
        out = f"\\int {_sum_body(args[0])} \\, d{a[1]}"
        if n == 4:
            out += f" \\quad \\text{{(valant }} {a[3]} \\text{{ en }} {a[1]} = {a[2]}\\text{{)}}"
        return out
    if name == "derive" and n >= 2:
        variables = a[1:]
        if n == 3 and _strip(args[2])[0] == "num":   # derive(f, x, 2)
            order = a[2]
            return f"\\frac{{d^{{{order}}}}}{{d{a[1]}^{{{order}}}}} {_wrap(_strip(args[0]))}"
        if len(variables) == 1:
            return f"\\frac{{d}}{{d{a[1]}}} {_wrap(_strip(args[0]))}"
        bottom = " \\, ".join(f"\\partial {v}" for v in variables)
        return f"\\frac{{\\partial^{{{len(variables)}}}}}{{{bottom}}} {_wrap(_strip(args[0]))}"
    if name == "depuis_base" and n == 2 and _strip(args[0])[0] == "str":
        return f"\\mathrm{{{_strip(args[0])[1].upper()}}}_{{{a[1]}}}"
    if name == "en_base" and n == 2:
        return f"{_wrap(_strip(args[0]))}_{{10}} \\to \\text{{base }} {a[1]}"
    if name == "convertir" and n == 3:
        return f"{a[0]} \\, \\mathrm{{{a[1]}}} \\to \\mathrm{{{a[2]}}}"
    if name == "tableau" and n == 2:
        return f"\\text{{tableau de }} {a[0]} \\, \\mathrm{{{a[1]}}}"
    if name in _FUNCTION_NAMES:
        return f"{_FUNCTION_NAMES[name]}{_parens(', '.join(a))}"
    head = f"\\operatorname{{{name}}}" if name in ("et", "ou", "oux", "non") else _name(name)
    return f"{head}{_parens(', '.join(a))}"


_OPERATOR = {"+": "+", "-": "-", "±": "\\pm", "<<": "\\ll", ">>": "\\gg"}
_COMPARE = {"<": "<", ">": ">", "<=": "\\leq", ">=": "\\geq", "==": "=", "!=": "\\neq"} \
    | {sign: LATEX[sign] for sign in "∈∉⊂⊄"}


_TIGHT = {LATEX[sign] for sign in "⊂⊄∪∩∖"}


def _spaced(left: str, sign: str, right: str) -> str:
    """« a = b » ; ziamath colle ⊂, ∪, ∩ et ∖ à leurs voisins : on les écarte."""
    gap = " \\; " if sign in _TIGHT else " "
    return f"{left}{gap}{sign}{gap}{right}"


def latex(node) -> str:
    kind = node[0]
    if kind == "num":
        return _number(node[1])
    if kind == "name":
        return _arrow(node[1]) if node[1] in _VECTORS.get() else _name(node[1])
    if kind == "str":
        return _text(node[1])
    if kind == "paren":
        return _parens(latex(node[1]))
    if kind == "call":
        return _call(node[1], node[2])
    if kind == "matrix":
        rows = " \\\\ ".join(" & ".join(latex(_strip(c)) for c in row) for row in node[1])
        # Un vecteur (une colonne) entre parenthèses, comme on l'écrit en France.
        kind = "pmatrix" if _is_column(node) else "bmatrix"
        return f"\\begin{{{kind}}} {rows} \\end{{{kind}}}"
    if kind == "index":
        if node[1][0] == "name" and node[1][1] in _VECTORS.get():   # u[1] : la coordonnée u₁
            return f"{_name(node[1][1])}_{{{', '.join(latex(_strip(a)) for a in node[2])}}}"
        return f"{{{latex(node[1])}}}_{{{', '.join(latex(_strip(a)) for a in node[2])}}}"
    if kind == "neg":   # {-} : un signe, pas une soustraction (pas d'espace après « = »)
        return f"{{-}}{latex(node[1])}"
    if kind == "pos":
        return f"{{+}}{latex(node[1])}"
    if kind == "fact":
        return f"{_wrap(node[1])}!"
    if kind == "cmp":
        out = latex(node[1][0])
        for op, operand in zip(node[2], node[1][1:]):
            out = _spaced(out, _COMPARE[op], latex(operand))
        return out
    if kind != "bin":
        return _write_latex(node)
    op, left, right = node[1], node[2], node[3]
    if op in _SET_OPERATORS:
        return _spaced(latex(left), LATEX[op], latex(right))
    if op == "/":
        return f"\\frac{{{latex(_strip(left))}}}{{{latex(_strip(right))}}}"
    if op == "^":
        base = latex(left) if _is_atom(left) else _parens(latex(left))
        return f"{{{base}}}^{{{latex(_strip(right))}}}"
    if op in ("*", ""):
        l, r = latex(left), latex(right)
        # Le × tapé reste visible ; la multiplication implicite (2x) est une juxtaposition,
        # sauf entre deux nombres (2 × 3 et non 23).
        if _is_vector(left) and _is_vector(right):   # u * v : refusé au calcul ; pas de ×,
            return f"{l} \\, {r}"                     # qui serait le produit vectoriel
        if op == "*" or r[:1].isdigit() or r.startswith(("-", "+")):
            return f"{l} \\times {r}"
        if left[0] == "num":   # 2k, 2\pi, 3\sin(x) : collés, comme on l'écrit à la main
            return f"{l}{r}" if r[:1].isalpha() or r.startswith("\\") else f"{l} {r}"
        return f"{l} \\, {r}"
    return f"{latex(left)} {_OPERATOR[op]} {latex(right)}"


def formula_latex(source: str) -> str:
    return latex(parse_formula(source))


# ---------------------------------------------------------------------------- écris(…)
# Mêmes formules, plus ce qui ne se calcule pas : = et ses voisins, ensembles, logique.
_WRITE_TOKEN = re.compile(r"""
    (?P<string>"[^"]*"|«[^»]*»)
  | (?P<sym><=>|=>|∃!|[∈∉⊂⊄∪∩∖\\∅∀∃⇒⇔±ℕℤ𝔻ℚℝℂ{}|])
  | (?P<op>[≤≥≠∞]|(?<![=<>!])=(?![=>]))
""", re.VERBOSE)
_SAME = {"<=>": "⇔", "=>": "⇒", "\\": "∖", "≤": "<=", "≥": ">=", "≠": "!=", "=": "==",
         "∞": "infini"}
_SETS = set(NOMBRES.values())
_SET_OPERATORS = {"∪", "∩", "∖"}
_RELATIONS = {"∈", "∉", "⊂", "⊄"}
_ARROW_WORDS = {"vecteur", "vec"}   # vecteur(AB) : AB sous une flèche
_LOGIC = [("⇔",), ("⇒",), ("ou",), ("et",)]   # du moins au plus serré


def _write_tokens(source: str) -> list[Token]:
    raw, pos = [], 0
    while pos < len(source):
        match = _WRITE_TOKEN.match(source, pos) or _TOKEN.match(source, pos)
        if not match:
            raise NotationError(f"caractère inattendu : {source[pos]!r}")
        if match.lastgroup != "space":
            text = match.group()
            kind = "name" if text == "∞" else match.lastgroup
            raw.append(Token(kind, text if kind == "string" else _SAME.get(text, text)))
        pos = match.end()
    tokens, i = [], 0
    while i < len(raw):
        for words, sign in PHRASES:   # « pour tout » -> ∀
            if tuple(t.text for t in raw[i:i + len(words)] if t.kind == "name") == words:
                tokens.append(Token("sym", sign))
                i += len(words)
                break
        else:
            token = raw[i]
            before = tokens[-1] if tokens else None
            # « x = 2 ou x = 3 » : le mot entre deux énoncés ; ou(1, 0) reste la fonction.
            if token.text in ("et", "ou") and before is not None and (
                    before.kind in ("number", "name", "string")
                    or before.text in {")", "]", "[", "}", "!", "∅"} | _SETS
                    or before.text in ("*", "+", "-")   # x dans R* et x > 0
                    and not (i + 1 < len(raw) and raw[i + 1].text == "(")):
                token = Token("sym", token.text)
            tokens.append(token)
            i += 1
    return tokens


def _like(node, other):
    """``node`` lu comme son voisin d'égalité : à côté d'un ensemble, [1; 2] est un intervalle ;
    à côté de ℝ*, la lettre R est ℝ."""
    if other[0] == "sets":
        if node[0] == "name" and node[1] in NOMBRES:
            return ("sets", NOMBRES[node[1]], "")
        if node[0] == "bin" and node[1] in _SET_OPERATORS:
            return ("bin", node[1], _like(node[2], other), _like(node[3], other))
    is_set = other[0] in ("sets", "interval", "set", "vide") \
        or other[0] == "bin" and other[1] in _SET_OPERATORS
    if is_set and _is_column(node) and len(node[1]) == 2:
        return ("interval", "[", node[1][0][0], node[1][1][0], "]")
    return node


class WriteParser(Parser):
    """Le contenu de écris(…). Nœuds en plus :
      ("lead", "⇔", n)  ("list", [n…], [séparateur…])  ("logic", op, a, b)  ("quant", "∀", n)
      ("set", n ou None)  ("interval", "[", a, b, "[")  ("sets", "ℝ", "*+")  ("vide",)
      ("pm", n)  ("arrow", n) : vecteur(AB)"""

    BINARY = _BINARY | {"∪": 10, "∩": 12, "∖": 10, "±": 30}
    COMPARISONS = _COMPARISONS | _RELATIONS

    def __init__(self, tokens: list[Token]):
        super().__init__(tokens)
        self.letters = False     # N, R… désignent les ensembles de nombres (après « dans »)
        self.after_set = False   # [0; 1] est un intervalle, pas un vecteur
        self.in_bounds = False   # dans ]a; b[, le crochet ferme l'intervalle

    def parse(self):
        # « équivaut 2x = 6 » : la suite de la ligne du dessus.
        lead = self.take().text if self._at("⇔", "⇒") else None
        node = self.items(None)
        if lead:
            node = ("lead", lead, node)
        if self.peek() is not None:
            raise NotationError(f"en trop : {self.peek().text!r}")
        return node

    def prefix(self):
        if self._at("±"):   # b = ±1
            self.take()
            return ("pm", self.binary(_UNARY))
        return super().prefix()

    def _with(self, reader, letters=False, after_set=False, in_bounds=False):
        saved = self.letters, self.after_set, self.in_bounds
        self.letters, self.after_set, self.in_bounds = letters, after_set, in_bounds
        try:
            return reader()
        finally:
            self.letters, self.after_set, self.in_bounds = saved

    def _at(self, *texts: str) -> bool:
        token = self.peek()
        return token is not None and token.kind != "string" and token.text in texts

    def items(self, closing: str | None):
        """Énoncés à la suite : séparés par « , », ou enchaînés (… tel que …, … il existe …)."""
        nodes, separators = [self.logic(0)], []
        while self.peek() is not None and not (closing and self._at(closing)):
            if self._at(",", ";", "|"):
                separators.append(self.take().text)
            elif self._at("∀", "∃", "∃!"):
                separators.append("")
            else:
                raise NotationError(f"en trop : {self.peek().text!r}")
            nodes.append(self.logic(0))
        return ("list", nodes, separators) if separators else nodes[0]

    def logic(self, level: int):
        if level == len(_LOGIC):
            if self._at("∀", "∃", "∃!"):
                return ("quant", self.take().text, self.logic(level))
            return self.relation()
        node = self.logic(level + 1)
        while self._at(*_LOGIC[level]) and self.peek().kind == "sym":
            node = ("logic", self.take().text, node, self.logic(level + 1))
        return node

    def expression(self):   # entre parenthèses, arguments d'une fonction
        return self._with(lambda: self.logic(0))

    def relation(self):
        operands, ops = [self.binary(0)], []
        while self._at(*self.COMPARISONS):
            op = self.take().text
            ops.append(op)
            within = op in _RELATIONS
            operands.append(self._with(lambda: self.binary(0), letters=within,
                                       after_set=within))
        for i in range(len(ops) - 1, -1, -1):   # N inclus dans Z : ℕ ⊂ ℤ
            left = operands[i]
            if ops[i] in ("⊂", "⊄") and operands[i + 1][0] == "sets" \
                    and left[0] == "name" and left[1] in NOMBRES:
                operands[i] = ("sets", NOMBRES[left[1]], "")
        for i, op in enumerate(ops):   # R* = R privé de {0} ; [0; 2] inter [1; 5] = [1; 2]
            if op in ("==", "!="):
                left, right = operands[i:i + 2]
                operands[i:i + 2] = _like(left, right), _like(right, left)
        return ("cmp", operands, ops) if ops else operands[0]

    def _starts_term(self, token) -> bool:
        if self.in_bounds and token is not None and token.text == "[":
            return False
        return super()._starts_term(token)

    def postfix(self, node):
        if self.in_bounds and self._at("["):
            return node
        if node[0] in ("sets", "interval", "set", "vide"):
            return node
        return super().postfix(node)

    def primary(self):
        token = self.peek()
        if token is None or token.kind == "string":
            return super().primary()
        if token.text == "∅":
            self.take()
            return ("vide",)
        if token.text == "{":
            self.take()
            inside = None if self._at("}") else self._with(lambda: self.items("}"))
            self.take("}")
            return ("set", inside)
        if token.text == "(":   # (x, y) dans R^2 ; x dans (N union Z)
            self.take()
            inner = self.binary(0) if self.letters else self._with(lambda: self.items(")"))
            self.take(")")
            return ("paren", inner)
        following = self.tokens[self.pos + 1] if self.pos + 1 < len(self.tokens) else None
        if token.text in _ARROW_WORDS and following is not None and following.text == "(":
            self.take()
            self.take("(")
            inside = self.expression()
            self.take(")")
            return ("arrow", inside)
        if token.text in _SETS or self.letters and token.text in NOMBRES \
                and not (following is not None and following.text == "("):
            self.take()
            return ("sets", NOMBRES.get(token.text, token.text), self._marks())
        if token.text in NOMBRES:   # R* = … : la marque suffit
            self.take()
            if marks := self._marks():
                return ("sets", NOMBRES[token.text], marks)
            self.pos -= 1
        if token.text == "]":
            return self.interval()
        if token.text == "[":
            return self.bracket()
        return super().primary()

    def _marks(self) -> str:
        """« *+ » de R*+ ; dans R + 1, le + n'en est pas un."""
        end = self.pos
        while end < len(self.tokens) and self.tokens[end].text in ("*", "+", "-"):
            end += 1
        after = self.tokens[end] if end < len(self.tokens) else None
        if after is not None and (after.kind in ("number", "name", "string")
                                  or after.text in {"(", "[", "{", "∅"} | _SETS):
            return ""
        marks = "".join(t.text for t in self.tokens[self.pos:end])
        self.pos = end
        return marks

    def interval(self):
        opening = self.take().text
        low = self._with(lambda: self.binary(0), in_bounds=True)
        if not self._at(";", ","):
            raise NotationError("attendu « ; »")
        self.take()
        high = self._with(lambda: self.binary(0), in_bounds=True)
        if not self._at("[", "]"):
            raise NotationError("attendu « [ » ou « ] »")
        return ("interval", opening, low, high, self.take().text)

    def bracket(self):
        """« [ » ouvre un intervalle après « dans », à côté d'une union, ou s'il finit par
        « [ » ; sinon un vecteur ou une matrice."""
        start = self.pos
        united = start > 0 and self.tokens[start - 1].text in _SET_OPERATORS
        try:
            interval = self.interval()
            if self.after_set or united or interval[4] == "[" or self._at(*_SET_OPERATORS):
                return interval
        except NotationError:
            pass
        self.pos = start
        self.take("[")
        return self._with(self.matrix)


def _write_latex(node) -> str:
    """Les nœuds propres à écris(…)."""
    kind = node[0]
    if kind == "pm":
        return f"{{\\pm}}{latex(node[1])}"
    if kind == "arrow":
        inside = _strip(node[1])
        return _arrow(inside[1]) if inside[0] == "name" \
            else f"\\overrightarrow{{{latex(inside)}}}"
    if kind == "vide":
        return LATEX["∅"]
    if kind == "sets":
        low = "".join(c for c in node[2] if c in "+-")
        return LATEX[node[1]] + (f"_{{{low}}}" if low else "") + ("^{*}" if "*" in node[2] else "")
    if kind == "lead":
        return f"{LATEX[node[1]]} \\; {latex(node[2])}"
    if kind == "quant":
        return f"{LATEX[node[1]]} {latex(node[2])}"
    if kind == "logic":
        sign = LATEX.get(node[1]) or _text(node[1])
        return f"{latex(node[2])} \\; {sign} \\; {latex(node[3])}"
    if kind == "interval":
        _, opening, low, high, closing = node
        return f"\\left{opening}{latex(low)} \\,;\\, {latex(high)}\\right{closing}"
    if kind == "set":
        if node[1] is None:
            return "\\{ \\}"
        inside = node[1]
        if inside[0] != "list":
            return f"\\{{{latex(inside)}\\}}"
        return f"\\{{{_list_latex(inside, chr(92) + 'mid')}\\}}"
    return _list_latex(node, _text("tel que"))


def _list_latex(node, such_that: str) -> str:
    out = latex(node[1][0])
    for i, separator in enumerate(node[2]):
        after = node[1][i + 1]
        beside_text = node[1][i][0] == "str" or after[0] == "str"
        sign = {",": "" if beside_text else ",", ";": " \\,; \\,", "|": f" \\; {such_that}"}.get(separator, "")
        out += f"{sign} {latex(after)}" if separator == ";" else f"{sign} \\; {latex(after)}"
    return out


def write_latex(source: str) -> str:
    return latex(WriteParser(_write_tokens(source)).parse())


def _up_to_sign(node) -> str | None:
    """« 2x + 1 = » : le début de la formule jusqu'à son premier =, <, ≤…, None sans signe."""
    while node[0] in ("list", "logic"):   # 2x = 6 ⇔ x = 3 : le premier énoncé
        node = node[1][0] if node[0] == "list" else node[2]
    if node[0] == "cmp" and node[2][0] in _COMPARISONS:
        return f"{latex(node[1][0])} {_COMPARE[node[2][0]]}"
    return None


def write_parts(line: str, vectors=frozenset(),
                functions=frozenset()) -> tuple[str | None, str, str | None] | None:
    """Une ligne écris(…) prête à être alignée avec ses voisines : le ⇔ ou ⇒ du début (ou
    None), la formule, et son début jusqu'au signe à aligner (ou None). None si la ligne n'est
    pas un écris lisible."""
    write = _WRITE.match(_without_comment(line).strip())
    if not write:
        return None
    with _names(line, vectors, functions):
        try:
            node = WriteParser(_write_tokens(write.group("content"))).parse()
            lead = None
            if node[0] == "lead":
                lead, node = LATEX[node[1]], node[2]
            return lead, latex(node), _up_to_sign(node)
        except (NotationError, IndexError, KeyError, ValueError):
            return None

# ---------------------------------------------------------------------------- lignes
_HEADER = re.compile(r"^\s*([^\W\d]\w*'*)\s*\(([^)]*)\)\s*=(?!=)(.*)$")
_VARDEF = re.compile(r"^\s*([^\W\d]\w*'*)\s*=(?!=)(.*)$")   # a = …, y'' = -y
_DISPLAY = re.compile(r"^\s*(?:affiche|print)\s*\((.*)\)\s*$")
# écris(…), ou une ligne qui commence par une apostrophe.
_WRITE = re.compile(r"^\s*(?:(?P<call>[ée]cris)|['’])\s*(?(call)\()(?P<content>.*?)"
                    r"(?(call)\))\s*$")
_LETTERS = re.compile(r"^(lettres?)\s+(?![=(\s])([\w\s,;]*)$")
_COMMENT = re.compile(r"\s#(?=\s|$)|^\s*#")


def _without_comment(line: str) -> str:
    match = _COMMENT.search(line)
    return line[:match.start()] if match else line


def _display_pieces(content: str) -> list[str]:
    """Arguments de affiche(…) : un texte, une formule, format(formule {…})."""
    pieces, depth, start, quote = [], 0, 0, None
    for i, char in enumerate(content):
        if quote:
            if char == quote:
                quote = None
            continue
        if char in "\"«":
            quote = "\"" if char == "\"" else "»"
        elif char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif char == "," and depth == 0:
            pieces.append(content[start:i])
            start = i + 1
    pieces.append(content[start:])
    out = []
    for piece in pieces:
        piece = re.sub(r"\{[^{}]*\}\s*\)?\s*$", lambda m: ")" if ")" in m.group() else "",
                       piece).strip()                     # {décimales: 2} : la mise en forme
        piece = re.sub(r"^format\s*\((.*)\)$", r"\1", piece).strip()
        if not piece:
            continue
        node = parse_formula(piece)
        out.append(latex(node))
    return out


# Une définition qui les emploie a une formule calculée différente de ce qui est écrit.
_COMPUTING = re.compile(r"\b(developpe|factorise|simplifie|derive|primitive|hermite|limite|somme|"
                        r"integrale)\s*\(|[^\W\d]\w*'+\s*\(")


def with_result(latex: str | None, line: str, described: str | None,
                vectors=frozenset(), functions=frozenset()) -> str | None:
    """p(x) = developpe((x + 1)^3) -> « p(x) = developpe(…) = x^3 + 3x^2 + 3x + 1 » : on
    ajoute le résultat calculé (``described``, « p(x) = x^3 + … ») quand la formule écrite
    le transforme (développer, dériver…). Sinon, ``latex`` tel quel."""
    if not latex or not described or " = " not in latex:
        return latex
    typed = line.split("=", 1)[1] if "=" in line else ""
    if not _COMPUTING.search(typed):
        return latex
    # Rien n'a été calculé (une somme avec x reste une somme) : pas de « = » qui la recopie.
    if _COMPUTING.search(described.split(" = ", 1)[-1]):
        return latex
    # x^3*cos(x) -> x^3 cos(x) : au tableau, pas de × devant une lettre.
    result = line_latex(re.sub(r"\*(?=[^\W\d])", " ", described), vectors, functions)
    if not result or " = " not in result:
        return latex
    computed = result.split(" = ", 1)[1]
    if computed == latex.split(" = ", 1)[1]:
        return latex
    return f"{latex} = {computed}"


@contextmanager
def _names(line: str, vectors, functions):
    """Le sens des noms le temps d'une ligne : les vecteurs, et les fonctions comme y."""
    own = re.match(r"\s*([^\W\d]\w*)'", line)   # y'' = … : y est ici une fonction
    callable_names = frozenset(functions) | ({own.group(1)} if own else set())
    if _WRITE.match(_without_comment(line)):   # écris(y'' + y = 0) : pareil, n'importe où
        callable_names |= set(re.findall(r"([^\W\d]\w*)'", line))
    tokens = _VECTORS.set(frozenset(vectors)), _CALLABLE.set(callable_names)
    try:
        yield
    finally:
        _VECTORS.reset(tokens[0])
        _CALLABLE.reset(tokens[1])


def line_latex(line: str, vectors=frozenset(), functions=frozenset()) -> str | None:
    """La ligne en LaTeX, ou None (rien à montrer, ou ligne en cours de frappe).
    vectors : les noms de vecteurs du document, dessinés avec une flèche ; functions : les
    fonctions nommées comme une variable (y d'une équation différentielle)."""
    with _names(line, vectors, functions):
        return _line_latex(line)


def _line_latex(line: str) -> str | None:
    text = _without_comment(line).strip()
    if not text:
        return None
    try:
        if write := _WRITE.match(text):   # écris(z^2 + 1 = 0) : « = » y est un signe écrit
            return write_latex(write.group("content"))
        if letters := _LETTERS.match(text):
            names = re.findall(r"[^\W\d]\w*", letters.group(2))
            return f"{_text(letters.group(1))} \\; {', '.join(_name(n) for n in names)}"
        if header := _HEADER.match(text):
            name, params, body = header.groups()
            params = ", ".join(_name(p.strip()) for p in params.split(",") if p.strip())
            return f"{_name(name)}({params}) = {formula_latex(body)}"
        if display := _DISPLAY.match(text):
            pieces = _display_pieces(display.group(1))
            return " \\; ".join(pieces) if pieces else None
        if vardef := _VARDEF.match(text):
            name, body = vardef.groups()
            node = parse_formula(body)
            target = _arrow(name) if name in _VECTORS.get() or _is_vector(node) else _name(name)
            return f"{target} = {latex(node)}"
    except (NotationError, IndexError, KeyError, ValueError):
        return None
    return None


_ABRIDGED = re.compile(r"^(\[.*\]) (\((?:\d+ nombres|matrice \d+×\d+)\))$")
_DOTS = "\\mathrm{zzdots}"


def _abridged_latex(text: str) -> str | None:
    """« [0.1; 0.2; …; 0.9] (20 nombres) » : la matrice avec ⋮, ⋯ et ⋱ à la place des « … »."""
    match = _ABRIDGED.match(text)
    latex = line_latex(f"affiche({match.group(1).replace('…', 'zzdots')})")
    if latex is None:
        return None
    head, _, body = latex.partition("} ")
    body, _, tail = body.rpartition(" \\end{")
    rows = [row.split(" & ") for row in body.split(" \\\\ ")]
    dotted_columns = {j for j in range(len(rows[0])) if all(r[j] == _DOTS for r in rows)}
    for row in rows:
        across = all(cell == _DOTS for cell in row)
        for j, cell in enumerate(row):
            if cell == _DOTS:
                row[j] = ("\\ddots" if across and j in dotted_columns and len(row) > 1
                          else "\\vdots" if across else "\\cdots")
    body = " \\\\ ".join(" & ".join(row) for row in rows)
    return f"{head}}} {body} \\end{{{tail} \\; {_text(match.group(2))}"


_STAR = re.compile(r"\*(?=[^\W\d])")


def _value_latex(text: str) -> str | None:
    """« sqrt(2)/2 ≈ 0.707107 » -> \\frac{\\sqrt{2}}{2} \\approx 0{,}707107."""
    sides = []
    for side in text.split(" ≈ "):
        if _ABRIDGED.match(side):
            latex = _abridged_latex(side)
            if latex is None:
                return None
            sides.append(latex)
            continue
        if side in ("+infini", "-infini"):
            sides.append(f"{side[0]}\\infty")
            continue
        # 2a*b -> 2a b : au tableau, pas de × devant une lettre.
        latex = line_latex(f"affiche({_STAR.sub(' ', side)})")
        if latex is None:
            return None
        sides.append(latex)
    return " \\approx ".join(sides)


def output_latex(pieces: list[tuple[str, str | None, str]]) -> str | None:
    """Un résultat de affiche(…) en notation mathématique. Chaque morceau : (texte, couleur,
    nature) ; nature « text » (entre guillemets), « value » (nombre ou formule calculés),
    « definition » (« f(x) = x^2 »), « raw » (nombre mis en forme, écrit tel quel).
    None si le résultat tient sur plusieurs lignes (tableau de conversion)."""
    out = []
    for text, color, kind in pieces:
        if "\n" in text:
            return None
        if not text.strip():
            continue
        latex = None
        if kind == "value":
            latex = _value_latex(text)
        elif kind == "definition" and " ; sa règle : " in text:   # calculée pas à pas
            before, rule = text.split(" ; sa règle : ", 1)
            rule_latex = line_latex(rule)
            latex = (f"{_text(before + ' ; sa règle :')} \\; {rule_latex}" if rule_latex
                     else None)
        elif kind == "definition":
            latex = line_latex(re.sub(r"\*(?=[^\W\d])", " ", text))
        if latex is None:
            latex = _text(text.strip())
        if color:
            latex = f"\\color{{{color}}}{{{latex}}}"
        out.append(latex)
    return " \\; ".join(out) if out else None

