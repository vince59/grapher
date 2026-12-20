"""Arithmétique des vecteurs et produit scalaire."""
import pytest

from grapher.document import parse_document

DEFS = "u = [1; 2]\nv = [3; -1]\n"


def shown(code: str) -> str:
    doc = parse_document(DEFS + f"affiche({code})")
    assert doc.errors == [], doc.errors
    return doc.outputs[0][1]


@pytest.mark.parametrize("code, text", [
    ("u + v", "[4; 1]"), ("u - v", "[-2; 3]"), ("2 u", "[2; 4]"), ("-v", "[-3; 1]"),
    ("u / 2", "[0.5; 1]"), ("2 u + 3 v", "[11; 1]"),
    ("scalaire(u, v)", "1"),                       # 1×3 + 2×(-1)
    ("scalaire([1; 2], [-2; 1])", "0"),            # perpendiculaires
    ("scalaire(u, u)", "5"), ("norme(u)^2", "5"),  # u·u = |u|²
    ("scalaire([1; i], [1; i])", "2"),             # complexes : conjugué à gauche
    ("scalaire([1; 2; 3], [4; 5; 6])", "32"),
])
def test_calculs(code, text):
    assert shown(code) == text


@pytest.mark.parametrize("code, message", [
    ("u v", "deux vecteurs ne se multiplient pas"),
    ("u * v", "scalaire(u, v)"),
    ("u + 1", "une matrice et un nombre"),
    ("scalaire(u)", "deux vecteurs"),
    ("scalaire(u, [1; 2; 3])", "autant de coordonnées (2 et 3)"),
    ("scalaire([1, 2; 3, 4], u)", "une seule colonne"),
])
def test_erreurs(code, message):
    doc = parse_document(DEFS + f"affiche({code})")
    assert doc.errors and message in doc.errors[0][1], doc.errors


def test_depart_bout_a_bout():
    doc = parse_document(DEFS + "trace(u, v {départ: u})")
    assert doc.errors == []
    assert [f.style.origin for f in doc.displayed()] == [(0.0, 0.0), (1.0, 2.0)]


@pytest.mark.parametrize("code, message", [
    ("trace(v {départ: [1; 2; 3]})", "départ : un point"),
    ("f(x) = x\ntrace(f {départ: u})", "s'applique aux flèches"),
])
def test_depart_erreurs(code, message):
    doc = parse_document(DEFS + code)
    assert doc.errors and message in doc.errors[0][1], doc.errors
