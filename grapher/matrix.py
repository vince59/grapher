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
from functools import lru_cache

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


def _vector(name: str, value) -> sp.ImmutableMatrix:
    matrix = _need_matrix(name, value)
    if 1 not in matrix.shape:
        rows, cols = matrix.shape
        raise MatrixSyntaxError(f"{name} : il faut des vecteurs, une seule colonne (reçu {rows}×{cols})")
    return matrix


def scalaire(u=None, v=None):
    """Produit scalaire : u1 v1 + u2 v2 + … ; nul quand les flèches sont perpendiculaires.
    Les complexes sont conjugués à gauche (⟨u|v⟩ des physiciens) : scalaire(u, u) = |u|²."""
    if v is None:
        raise MatrixSyntaxError("scalaire(u, v) : deux vecteurs, ex. scalaire([1; 2], [3; 4])")
    u, v = _vector("scalaire", u), _vector("scalaire", v)
    if len(u) != len(v):
        raise MatrixSyntaxError(
            f"scalaire : les deux vecteurs doivent avoir autant de coordonnées ({len(u)} et {len(v)})")
    return sp.simplify(sum(sp.conjugate(a) * b for a, b in zip(u, v)))


# --- Valeurs propres et vecteurs propres -----------------------------------------
#
# Exactes quand elles restent lisibles ([2, 1; 1, 2] : 1 et 3, vecteurs [1; 1] et [-1; 1]) ;
# sinon calculées par NumPy (une matrice 200 × 200 n'a pas de valeurs propres « exactes »
# qu'on saurait écrire). Rangées de la plus petite à la plus grande (partie réelle, puis
# imaginaire) : en physique, les niveaux d'énergie du plus bas au plus haut.
EIGEN_EXACT_SIZE = 3      # au-delà : calcul numérique
EIGEN_MAX_SIZE = 1000
EIGEN_READABLE = 30       # caractères : au-delà, une valeur exacte n'apprend plus rien


def _eigen_matrix(name: str, value) -> sp.ImmutableMatrix:
    matrix = _square(name, value)
    if matrix.free_symbols:
        raise MatrixSyntaxError(f"{name} : la matrice doit contenir des nombres (pas de x ni de t)")
    if matrix.rows > EIGEN_MAX_SIZE:
        raise MatrixSyntaxError(f"{name} : au plus {EIGEN_MAX_SIZE} lignes")
    return matrix


def _order(value) -> tuple[float, float]:
    number = complex(sp.N(value))
    return (round(number.real, 12), round(number.imag, 12))


def _exact_eigen(matrix: sp.ImmutableMatrix):
    """[(valeur, [vecteurs])…] exacts et lisibles, ou None."""
    if matrix.rows > EIGEN_EXACT_SIZE or matrix.has(sp.Float):
        return None
    try:
        found = sp.Matrix(matrix).eigenvects()
    except Exception:
        return None
    pairs = []
    for value, multiplicity, vectors in found:
        value = sp.nsimplify(sp.simplify(value)) if value.is_number else value
        if value.has(sp.CRootOf) or len(str(value)) > EIGEN_READABLE:
            return None
        vectors = [sp.ImmutableMatrix(sp.simplify(v)) for v in vectors]
        pairs += [(value, vectors)] * multiplicity
    return sorted(pairs, key=lambda pair: _order(pair[0]))


def _number(z: complex) -> sp.Expr:
    real = sp.Float(z.real, 15) if abs(z.real) > 1e-12 else sp.Integer(0)
    imag = sp.Float(z.imag, 15) if abs(z.imag) > 1e-12 else 0
    return real + sp.I * imag if imag else real


def _numeric_eigen(matrix: sp.ImmutableMatrix):
    """(valeurs, vecteurs en colonnes NumPy) : les vecteurs ne deviennent des nombres SymPy
    qu'à la demande (200 vecteurs de 200 nombres : trop long pour rien)."""
    import numpy as np
    try:   # nombres réels (le cas courant) : float() est bien plus rapide que complex()
        values = np.array(matrix.tolist(), dtype=float).astype(complex)
    except TypeError:
        values = np.array(matrix.tolist(), dtype=complex)
    if np.allclose(values, values.conj().T):   # symétrique : valeurs réelles (eigh, sûr)
        eigenvalues, eigenvectors = np.linalg.eigh(values)
        eigenvalues = eigenvalues.astype(complex)
    else:
        eigenvalues, eigenvectors = np.linalg.eig(values)
    order = sorted(range(len(eigenvalues)),
                   key=lambda k: (round(eigenvalues[k].real, 12), round(eigenvalues[k].imag, 12)))
    return [_number(eigenvalues[k]) for k in order], eigenvectors[:, order]


def _eigen(name: str, value):
    """(valeurs, vecteurs) : vecteurs est une liste de listes exactes, ou un tableau NumPy."""
    return _eigen_of(_eigen_matrix(name, value))


@lru_cache(maxsize=32)
def _eigen_of(matrix: sp.ImmutableMatrix):
    """Mémorisé par matrice : valeurs_propres(H) puis vecteur_propre(H, 1) ne calculent
    qu'une fois."""
    exact = _exact_eigen(matrix)
    if exact is not None:
        return [v for v, _ in exact], [vectors for _, vectors in exact]
    return _numeric_eigen(matrix)


def etape_qr(value):
    """Une étape de l'algorithme QR : A = Q R (Q tourne, R est triangulaire), puis R Q.
    Répétée, elle rend la matrice triangulaire avec les valeurs propres sur la diagonale ;
    c'est ce que fait valeurs_propres, en plus rusé."""
    import numpy as np
    matrix = _eigen_matrix("etape_qr", value)
    try:
        numbers = np.array(matrix.tolist(), dtype=float)
    except TypeError:
        raise MatrixSyntaxError("etape_qr : la matrice doit contenir des nombres réels")
    q, r = np.linalg.qr(numbers)
    result = r @ q
    result[np.abs(result) < 1e-12] = 0.0
    return sp.ImmutableMatrix(result.tolist()).applyfunc(
        lambda v: sp.Integer(0) if v == 0 else sp.Float(v, 15))


def valeurs_propres(value):
    """Les valeurs propres, en ligne : valeurs_propres([2, 1; 1, 2]) = [1, 3]."""
    return sp.ImmutableMatrix([_eigen("valeurs_propres", value)[0]])


def vecteur_propre(value, k=None):
    """Le vecteur propre de la k-ième valeur propre (dans l'ordre de valeurs_propres)."""
    usage = "vecteur_propre(A, k), ex. vecteur_propre([2, 1; 1, 2], 1)"
    if k is None:
        raise MatrixSyntaxError(f"vecteur_propre : précisez lequel, {usage}")
    values, vectors = _eigen("vecteur_propre", value)
    if not (isinstance(k, (int, sp.Integer)) and 1 <= int(k) <= len(values)):
        raise MatrixSyntaxError(f"vecteur_propre : k est un entier de 1 à {len(values)}, {usage}")
    k = int(k) - 1
    if not isinstance(vectors, list):   # calcul numérique : la colonne k, premier élément > 0
        import numpy as np
        column = vectors[:, k]
        lead = column[np.argmax(np.abs(column) > 1e-9)]
        column = column * (abs(lead) / lead) if lead else column
        return sp.ImmutableMatrix([_number(c) for c in column])
    # Valeur propre double : vecteur_propre(A, 1) et (A, 2) donnent ses vecteurs l'un après
    # l'autre ; s'il en manque, la matrice cisaille au lieu d'étirer.
    same = [i for i, v in enumerate(values) if v == values[k]]
    index = same.index(k)
    if index >= len(vectors[k]):
        raise MatrixSyntaxError(
            "vecteur_propre : cette valeur propre est double, mais la matrice n'a qu'une "
            "direction propre pour elle (elle cisaille au lieu d'étirer)")
    return vectors[k][index]


def derivee_seconde(n=None, a=None, b=None):
    """La matrice n × n qui, appliquée aux valeurs d'une fonction en n points (ceux
    d'echantillon), donne les valeurs approchées de sa dérivée seconde :
    (f(x - h) - 2 f(x) + f(x + h)) / h², avec h = (b - a) / (n + 1) et f nulle aux bords."""
    usage = "derivee_seconde(n, a, b), ex. derivee_seconde(9, 0, pi)"
    if b is None:
        raise MatrixSyntaxError(f"derivee_seconde : écrivez {usage}")
    if not (isinstance(n, (int, sp.Integer)) and 2 <= int(n) <= 500):
        raise MatrixSyntaxError(f"derivee_seconde : n est un nombre entier de points, de 2 à "
                                f"500 ; écrivez {usage}")
    a, b = sp.sympify(a), sp.sympify(b)
    if is_matrix(a) or is_matrix(b) or a.free_symbols or b.free_symbols \
            or not (a.is_real and b.is_real) or not a < b:
        raise MatrixSyntaxError(f"derivee_seconde : deux bornes réelles, la première plus "
                                f"petite ; écrivez {usage}")
    n = int(n)
    h = (b - a) / (n + 1)
    if not h.is_Rational:   # pi / 10 : on passe en décimal (le calcul sera numérique)
        h = sp.Float(float(h))
    scale = 1 / h ** 2
    # Creuse : seules les 3n cases non nulles sont stockées (une matrice 300 × 300 pleine
    # coûterait une seconde à fabriquer, puis à chaque calcul).
    entries = {(i, i): -2 * scale for i in range(n)}
    entries.update({(i, i + 1): scale for i in range(n - 1)})
    entries.update({(i + 1, i): scale for i in range(n - 1)})
    return sp.ImmutableSparseMatrix(n, n, entries)


def diagonale(value):
    """diagonale([1; 2; 3]) : la matrice avec ces nombres sur la diagonale, 0 ailleurs."""
    matrix = _vector("diagonale", value)
    return sp.ImmutableSparseMatrix(len(matrix), len(matrix),
                                    {(k, k): v for k, v in enumerate(matrix) if v != 0})


MATRIX_FUNCTIONS = {"det": det, "inv": inv, "transpose": transpose,
                    "identite": identite, "norme": norme,
                    "scalaire": scalaire, "derivee_seconde": derivee_seconde,
                    "diagonale": diagonale, "etape_qr": etape_qr,
                    "valeurs_propres": valeurs_propres, "vecteur_propre": vecteur_propre}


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
            if op == "*" and c1 == c2 == "1" and r1 == r2:
                return ("deux vecteurs ne se multiplient pas ; pour le produit scalaire, "
                        "écrivez scalaire(u, v)")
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


SHOWN = 12   # au-delà, une matrice s'affiche en abrégé : les premiers, « … », les derniers


def _kept(count: int) -> list[int | None]:
    """Indices montrés : tous, ou 0, 1, 2, None (pour « … »), avant-dernier, dernier."""
    return list(range(count)) if count <= SHOWN else [0, 1, 2, None, count - 2, count - 1]


def format_matrix(matrix: sp.MatrixBase, element) -> str:
    """« [1, 2; 3, 4] » ; ``element`` écrit chaque élément. Avec une virgule décimale,
    les colonnes sont séparées par deux espaces : « [1,5  2; 3  4] ».

    Une grande matrice (un vecteur de 200 valeurs d'une fonction) s'abrège :
    « [0.0156; 0.0313; 0.0469; …; 0.0156] (200 nombres) »."""
    rows, cols = _kept(matrix.rows), _kept(matrix.cols)
    texts = [["…" if r is None or c is None else element(matrix[r, c]) for c in cols]
             for r in rows]
    decimal_comma = any("," in text for row in texts for text in row)
    separator = "  " if decimal_comma else ", "
    out = "[" + "; ".join(separator.join(row) for row in texts) + "]"
    if None in rows or None in cols:
        size = (f"{len(matrix)} nombres" if 1 in matrix.shape
                else f"matrice {matrix.rows}×{matrix.cols}")
        out += f" ({size})"
    return out
