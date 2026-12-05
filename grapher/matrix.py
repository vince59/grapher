"""Matrices : saisie entre crochets, fonctions matricielles, messages d'erreur.

Saisie ::

    A = [1, 2; 3, 4]        # virgule : colonnes ; point-virgule : lignes
    B = [[1, 2], [3, 4]]    # forme Python, acceptée aussi
    v = [1; 2]              # vecteur colonne
    A[1, 2]                 # élément ligne 1, colonne 2 (indices à partir de 1)

Les crochets sont réécrits en appels internes avant SymPy :
``[1, 2; 3, 4]`` -> ``__mat(0, [[1, 2], [3, 4]])`` et ``A[1, 2]`` -> ``__idx(1, A, 1, 2)``.
Le premier argument repère la position des crochets dans la formule, pour souligner
l'endroit fautif quand le calcul échoue (indice hors de la matrice…).
"""

from __future__ import annotations

import re

import sympy as sp
from sympy.matrices.exceptions import NonInvertibleMatrixError, NonSquareMatrixError, ShapeError

MAX_SIZE = 50   # identite(n) : n au plus


class MatrixSyntaxError(ValueError):
    """Crochets mal écrits (même rôle qu'ExpressionError, sans dépendance circulaire)."""

    def __init__(self, message: str, span: tuple[int, int] | None = None):
        super().__init__(message)
        self.span = span


_IDENTIFIER_END = re.compile(r"([^\W\d]\w*)'*$")
_NUMBER_END = re.compile(r"(?<![^\W\d])\d+\.?\d*$")


def rewrite_brackets(source: str) -> tuple[str, list[tuple[int, int]]]:
    """Réécrit les crochets en appels internes ; renvoie (texte, positions des crochets)."""
    spans: list[tuple[int, int]] = []

    def sequence(i: int, stops: str) -> tuple[str, int]:
        """Copie jusqu'à un caractère de ``stops`` (hors parenthèses et crochets)."""
        out = ""
        while i < len(source) and source[i] not in stops:
            char = source[i]
            if char == "(":
                inner, j = sequence(i + 1, ")")
                out += "(" + inner + ")"
                i = j + 1
            elif char == "[":
                ident = _IDENTIFIER_END.search(out) if out and not out[-1].isspace() else None
                if ident and not _NUMBER_END.search(out):
                    text, i = _index(i, ident.group(1))
                    out = out[:ident.start()] + text
                elif out and (out[-1] in ")]" or out[-1].isalnum()):
                    raise MatrixSyntaxError(
                        "indice : écrivez-le après le nom d'une matrice, ex. A[1, 2]", (i, i + 1))
                else:
                    text, i = _literal(i)
                    out += text
            else:
                out += char
                i += 1
        return out, i

    def elements(i: int, stops: str, closing: str) -> tuple[list[tuple[str, int, int]], str, int]:
        """Éléments séparés par des virgules jusqu'à « ; » ou au crochet fermant."""
        found = []
        while True:
            text, j = sequence(i, "," + stops)
            if j >= len(source):
                raise MatrixSyntaxError(f"crochet « [ » jamais fermé (il manque {closing})")
            found.append((text, i, j))
            if source[j] != ",":
                return found, source[j], j + 1
            i = j + 1

    def check_element(text: str, start: int, end: int) -> None:
        if not text.strip():
            at = min(start, len(source) - 1)
            raise MatrixSyntaxError("élément vide dans la matrice", (at, max(end, at + 1)))

    def _literal(start: int) -> tuple[str, int]:
        """« [1, 2; 3, 4] » ou « [[1, 2], [3, 4]] » à partir du crochet ouvrant."""
        i = start + 1
        rows: list[list[tuple[str, int, int]]] = []
        if source[i:].lstrip().startswith("["):     # forme Python : une liste de lignes
            while True:
                i += len(source[i:]) - len(source[i:].lstrip())
                if source[i:i + 1] != "[":
                    end = i + 1
                    raise MatrixSyntaxError(
                        "forme [[…], […]] : chaque ligne s'écrit entre crochets", (i, end))
                row, _, i = elements(i + 1, "]", "]")
                rows.append(row)
                i += len(source[i:]) - len(source[i:].lstrip())
                if source[i:i + 1] == ",":
                    i += 1
                elif source[i:i + 1] == "]":
                    i += 1
                    break
                else:
                    raise MatrixSyntaxError("crochet « [ » jamais fermé (il manque ])",
                                            (start, start + 1))
        else:
            while True:
                row, stop, i = elements(i, ";]", "]")
                rows.append(row)
                if stop == "]":
                    break
            # « [1, 2;] » ou une ligne finie par « ; » avant le crochet : toléré.
            if len(rows) > 1 and len(rows[-1]) == 1 and not rows[-1][0][0].strip():
                rows.pop()
        for row in rows:
            for text, s, e in row:
                check_element(text, s, e)
        width = len(rows[0])
        for number, row in enumerate(rows[1:], start=2):
            if len(row) != width:
                first = row[0][1] + len(row[0][0]) - len(row[0][0].lstrip())
                last = row[-1][1] + len(row[-1][0].rstrip())
                raise MatrixSyntaxError(
                    f"matrice : la ligne {number} a {len(row)} élément{'s' * (len(row) > 1)}, "
                    f"la ligne 1 en a {width}", (first, last))
        spans.append((start, i))
        body = ", ".join("[" + ", ".join(text for text, _, _ in row) + "]" for row in rows)
        return f"__mat({len(spans) - 1}, [{body}])", i

    def _index(start: int, name: str) -> tuple[str, int]:
        """« A[1, 2] » ou « v[3] » à partir du crochet ouvrant."""
        found, _, i = elements(start + 1, "]", "]")
        for text, s, e in found:
            check_element(text, s, e)
        if len(found) > 2:
            raise MatrixSyntaxError("indice : A[ligne, colonne] ou v[position]", (start, i))
        spans.append((start - len(name), i))
        args = ", ".join(text for text, _, _ in found)
        return f"__idx({len(spans) - 1}, {name}, {args})", i

    text, _ = sequence(0, "")
    return text, spans


def is_matrix(value) -> bool:
    return isinstance(value, sp.MatrixBase)


def _need_matrix(name: str, value) -> sp.ImmutableMatrix:
    if not is_matrix(value):
        raise MatrixSyntaxError(f"{name} s'applique à une matrice, ex. {name}([1, 2; 3, 4])")
    return value


def _square(name: str, value) -> sp.ImmutableMatrix:
    matrix = _need_matrix(name, value)
    if not matrix.is_square:
        rows, cols = matrix.shape
        raise MatrixSyntaxError(f"{name} : la matrice doit être carrée (elle est {rows}×{cols})")
    return matrix


def det(value):
    return sp.simplify(_square("det", value).det())


def inv(value):
    matrix = _square("inv", value)
    if sp.simplify(matrix.det()) == 0:
        raise MatrixSyntaxError("inv : matrice non inversible (son déterminant est nul)")
    return sp.ImmutableMatrix(sp.simplify(matrix.inv()))


def transpose(value):
    return sp.ImmutableMatrix(_need_matrix("transpose", value).T)


def identite(n):
    if not (isinstance(n, (int, sp.Integer)) and 1 <= int(n) <= MAX_SIZE):
        raise MatrixSyntaxError(f"identite(n) : n entier de 1 à {MAX_SIZE}, ex. identite(3)")
    return sp.ImmutableMatrix(sp.eye(int(n)))


def norme(value):
    matrix = _need_matrix("norme", value)
    return sp.sqrt(sum(element ** 2 for element in matrix))


MATRIX_FUNCTIONS = {"det": det, "inv": inv, "transpose": transpose,
                    "identite": identite, "norme": norme}


def internal_functions(spans: list[tuple[int, int]]) -> dict[str, object]:
    """__mat et __idx, qui situent leurs erreurs grâce aux positions des crochets."""

    def located(k, message):
        return MatrixSyntaxError(message, spans[int(k)])

    def make(k, rows):
        flat = [element for row in rows for element in row]
        for element in flat:
            if is_matrix(element):
                raise located(k, "une matrice contient des nombres, pas d'autres matrices")
        try:
            return sp.ImmutableMatrix(rows)
        except Exception as exc:
            raise located(k, "matrice invalide") from exc

    def index(k, matrix, *indices):
        if not is_matrix(matrix):
            if isinstance(matrix, sp.Symbol) and str(matrix) not in ("x", "y", "t"):
                raise located(k, f"variable inconnue : {matrix}")
            raise located(k, f"indice : « {matrix} » n'est pas une matrice")
        rows, cols = matrix.shape
        if len(indices) == 1:
            if rows != 1 and cols != 1:
                raise located(k, f"indice : la matrice est {rows}×{cols}, écrivez A[ligne, colonne]")
            indices = (indices[0], 1) if cols == 1 else (1, indices[0])
        position = []
        for value, size, kind in zip(indices, (rows, cols), ("ligne", "colonne")):
            if not isinstance(value, (int, sp.Integer)):
                raise located(k, f"indice : un entier, à partir de 1 (reçu {value})")
            if not 1 <= int(value) <= size:
                raise located(k, f"indice : {kind} {value} hors de la matrice {rows}×{cols} "
                                 "(les indices commencent à 1)")
            position.append(int(value) - 1)
        return matrix[position[0], position[1]]

    return {"__mat": make, "__idx": index}


def matrix_error_message(exc: Exception) -> str | None:
    """Message français pour une erreur de calcul matriciel de SymPy, None sinon."""
    if isinstance(exc, NonSquareMatrixError):
        return "puissance : la matrice doit être carrée"
    if isinstance(exc, NonInvertibleMatrixError):
        return "matrice non inversible (son déterminant est nul)"
    if isinstance(exc, ShapeError):
        sizes = re.search(r"\((\d+), (\d+)\) ([*+]) \((\d+), (\d+)\)", str(exc))
        if sizes:
            r1, c1, op, r2, c2 = sizes.groups()
            hint = ("les colonnes de la première doivent égaler les lignes de la seconde"
                    if op == "*" else "il faut deux matrices de même taille")
            return f"dimensions incompatibles : ({r1}×{c1}) {op} ({r2}×{c2}), {hint}"
        return "dimensions incompatibles"
    return None


def mixing_error(exc: Exception) -> str | None:
    """« A + 2 », « 2 / A » : opérations impossibles entre matrice et nombre."""
    text = str(exc)
    if "Matrix" in text and isinstance(exc, TypeError):
        return "on ne peut pas additionner ou soustraire une matrice et un nombre"
    return None


def function_on_matrix(expr: sp.Basic) -> str | None:
    """Nom d'une fonction appliquée à une matrice (« sin(A) »), None sinon."""
    for call in expr.atoms(sp.Function):
        if any(is_matrix(arg) for arg in call.args):
            return getattr(call.func, "__name__", str(call.func))
    return None


def format_matrix(matrix: sp.MatrixBase, element) -> str:
    """« [1, 2; 3, 4] » ; ``element`` écrit chaque élément. Avec une virgule décimale,
    les colonnes sont séparées par deux espaces : « [1,5  2; 3  4] »."""
    texts = [[element(matrix[r, c]) for c in range(matrix.cols)] for r in range(matrix.rows)]
    decimal_comma = any("," in text for row in texts for text in row)
    separator = "  " if decimal_comma else ", "
    return "[" + "; ".join(separator.join(row) for row in texts) + "]"
