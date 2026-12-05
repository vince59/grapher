"""Matrices : saisie entre crochets, opérations, affichage, erreurs soulignées."""

import pytest

from grapher.document import parse_document
from grapher.expression import ExpressionError, parse_constant


def outputs(text: str) -> dict[int, str]:
    return dict(parse_document(text).outputs)


def errors(text: str):
    doc = parse_document(text)
    lines = text.splitlines()
    marks = {n: lines[n - 1][s:e] for n, s, e in doc.error_spans}
    return dict(doc.errors), marks


def test_saisie_et_operations():
    result = outputs(
        "A = [1, 2; 3, 4]\n"
        "B = [[1, 2], [3, 4]]\n"
        "v = [1; 2]\n"
        'affiche("det = ", det(A))\n'
        "affiche(inv(A))\n"
        "affiche(A * v, A^2, 2 A - B, transpose(v))\n"
        "affiche(A[1, 2], v[2], A^-1 * A)\n"
        "affiche(identite(2), norme([3, 4]))\n"
    )
    assert result == {
        4: "det = -2",
        5: "[-2, 1; 1.5, -0.5]",
        6: "[5; 11] [7, 10; 15, 22] [1, 2; 3, 4] [1, 2]",
        7: "2 2 [1, 0; 0, 1]",
        8: "[1, 0; 0, 1] 5",
    }


def test_matrice_sur_plusieurs_lignes():
    text = (
        "M = [ 1,  2,  3;   # commentaire autorisé\n"
        "      4,  5,  6;\n"
        "      7,  8, 10]\n"
        "affiche(det(M), M[3, 3])\n"
    )
    assert outputs(text) == {4: "-3 10"}


def test_erreur_dans_une_matrice_sur_plusieurs_lignes():
    text = (
        "M = [1, 2;\n"
        "     3, 4, 5]\n"
        "affiche(1)\n"
    )
    messages, marks = errors(text)
    assert "la ligne 2 a 3 éléments" in messages[1]
    assert marks == {2: "3, 4, 5"}
    assert outputs(text) == {3: "1"}


def test_crochet_non_ferme_ne_mange_pas_la_suite():
    text = "N = [1, 2;\n     3, 4\naffiche(2)\n"
    messages, marks = errors(text)
    assert "crochet « [ » jamais fermé" in messages[1] and marks[1] == "["
    assert outputs(text) == {3: "2"}


def test_fonction_matricielle():
    text = (
        "R(x) = [cos(x), -sin(x); sin(x), cos(x)]\n"
        "affiche(R(π/2) * [1; 0])\n"
        "affiche(R(π/4))\n"
        "f(x) = det([x, 1; 1, x])\n"
        "trace(f, R)\n"
    )
    doc = parse_document(text)
    assert dict(doc.outputs) == {
        2: "[0; 1]",
        3: "[sqrt(2)/2, -sqrt(2)/2; sqrt(2)/2, sqrt(2)/2] ≈ "
           "[0.707107, -0.707107; 0.707107, 0.707107]",
    }
    assert [f.name for f in doc.curves] == ["f"]          # det(...) donne une courbe
    assert "ne se dessine pas" in dict(doc.errors)[5]


def test_format_des_elements():
    assert outputs("A = [1, 2; 3, 4]\naffiche(format(inv(A) {décimales: 2}))\n") == {
        2: "[-2,00  1,00; 1,50  -0,50]"}
    assert outputs("affiche(format([1.5, 2] {virgule: \".\"}))\n") == {1: "[1.5, 2]"}


@pytest.mark.parametrize("line, message, mark", [
    ("affiche(A + 1)", "une matrice et un nombre", "A + 1"),
    ("affiche(A * [1, 2, 3])", "dimensions incompatibles : (2×2) * (1×3)", "A * [1, 2, 3]"),
    ("affiche(A[3, 1])", "ligne 3 hors de la matrice 2×2", "A[3, 1]"),
    ("affiche(A[0, 1])", "hors de la matrice", "A[0, 1]"),
    ("affiche([1, 2; 3])", "la ligne 2 a 1 élément, la ligne 1 en a 2", "3"),
    ("affiche([1, , 2])", "élément vide", " "),
    ("affiche(sin(A))", "sin ne s'applique pas à une matrice", "sin"),
    ("affiche(inv([1, 1; 1, 1]))", "non inversible", "inv"),
    ("affiche(det(2))", "det s'applique à une matrice", "det"),
    ("affiche(det([1, 2]))", "doit être carrée", "det"),
    ("affiche(2 / A)", "diviser par une matrice", "2 / A"),
    ("affiche([1, 2)", "crochet « [ » jamais fermé", "["),
    ("affiche(([1, 2)])", "crochet « [ » fermé par « ) »", "[1, 2)"),
    ("affiche(k[1])", "variable inconnue : k", "k[1]"),
    ("affiche(x[1])", "« x » n'est pas une matrice", "x[1]"),
])
def test_erreurs(line, message, mark):
    messages, marks = errors(f"A = [1, 2; 3, 4]\n{line}\n")
    assert message in messages[2], messages
    assert marks[2] == mark


def test_variable_matrice_sans_valeur():
    with pytest.raises(ExpressionError, match="pas de valeur"):
        parse_constant("[log(0), 1]", "A")
    # un complexe est une valeur : sqrt(-1) = i
    assert parse_constant("[sqrt(-1), 1]", "A")[0] == parse_constant("i", "j")


def test_info_bulle():
    doc = parse_document("A = [1, 2; 3, 4]\nR(x) = [x, 0; 0, x]\n")
    assert doc.describe("A") == "A = [1, 2; 3, 4]"
    assert doc.describe("R") == "R(x) = [x, 0; 0, x]"


def test_exemple_matrices_format():
    from pathlib import Path
    path = Path(__file__).resolve().parent.parent / "example" / "matrices_format.graph"
    doc = parse_document(path.read_text(encoding="utf-8"))
    assert doc.errors == []
    outputs = dict(doc.outputs)
    assert outputs[25] == "croissant : 1,30 €" and outputs[26] == "pain au chocolat : 1,50 €"
    assert [f.name for f in doc.curves] == ["f", "g"]
