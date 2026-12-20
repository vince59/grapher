"""Valeurs propres et vecteurs propres."""
import time

import pytest
import sympy as sp

from grapher.document import parse_document
from grapher.matrix import valeurs_propres, vecteur_propre


def shown(code: str) -> str:
    doc = parse_document(f"affiche({code})")
    assert doc.errors == [], doc.errors
    return doc.outputs[0][1]


@pytest.mark.parametrize("code, text", [
    ("valeurs_propres([2, 1; 1, 2])", "[1, 3]"),                 # rangées : plus petite d'abord
    ("vecteur_propre([2, 1; 1, 2], 1)", "[-1; 1]"),
    ("vecteur_propre([2, 1; 1, 2], 2)", "[1; 1]"),
    ("valeurs_propres([0, -1; 1, 0])", "[-i, i]"),               # rotation : complexes
    ("valeurs_propres([1, 2; 2, 4])", "[0, 5]"),                 # une direction écrasée
    ("valeurs_propres(identite(3))", "[1, 1, 1]"),
    ("vecteur_propre(identite(2), 2)", "[0; 1]"),                # valeur double, 2 directions
    ("valeurs_propres([2, 1, 0; 1, 2, 1; 0, 1, 2])", "[2 - sqrt(2), 2, sqrt(2) + 2] ≈ [0.585786, 2, 3.41421]"),
])
def test_exactes(code, text):
    assert shown(code) == text


def test_numeriques():
    values = valeurs_propres(sp.ImmutableMatrix([[1, 2, 3], [4, 5, 6], [7, 8, 10]]))
    assert [float(v) for v in values] == pytest.approx([-0.905740, 0.198247, 16.707493], abs=1e-5)
    v = vecteur_propre(sp.ImmutableMatrix([[1, 2, 3], [4, 5, 6], [7, 8, 10]]), 3)
    assert float(v[0]) > 0     # premier élément positif : un choix stable d'un affichage à l'autre


def test_produit_egal_au_determinant():
    doc = parse_document("A = [3, 1; 2, 4]\nL = valeurs_propres(A)\naffiche(L[1] L[2], \" \", det(A))")
    assert doc.errors == [] and doc.outputs[0][1] == "10 10"


def test_grande_matrice_rapide():
    n = 200   # la forme des matrices de Schrödinger : 2 sur la diagonale, -1 à côté
    h = sp.ImmutableMatrix(n, n, lambda i, j: 2 if i == j else (-1 if abs(i - j) == 1 else 0))
    start = time.perf_counter()
    values = valeurs_propres(h)
    assert time.perf_counter() - start < 2
    assert float(values[0]) == pytest.approx(2 - 2 * sp.cos(sp.pi / (n + 1)).evalf(), rel=1e-9)


@pytest.mark.parametrize("code, message", [
    ("valeurs_propres([1, 2, 3])", "la matrice doit être carrée"),
    ("valeurs_propres(3)", "s'applique à une matrice"),
    ("valeurs_propres([x, 1; 1, x])", "pas de x ni de t"),
    ("vecteur_propre([2, 1; 1, 2])", "précisez lequel"),
    ("vecteur_propre([2, 1; 1, 2], 3)", "k est un entier de 1 à 2"),
    ("vecteur_propre([1, 1; 0, 1], 2)", "n'a qu'une direction propre"),
])
def test_erreurs(code, message):
    doc = parse_document(f"affiche({code})")
    assert doc.errors and message in doc.errors[0][1], doc.errors
