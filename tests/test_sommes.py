"""Sommes : somme(formule, n, a, b)."""
import time

import numpy as np
import pytest

from grapher.document import parse_document
from grapher.expression import format_formula, parse


def shown(code: str) -> str:
    doc = parse_document(f"affiche({code})")
    assert doc.errors == [], doc.errors
    return doc.outputs[0][1]


@pytest.mark.parametrize("code, value", [
    ("somme(n, n, 1, 100)", "5050"), ("somme(k^2, k, 1, 10)", "385"),
    ("somme(2^n, n, 0, 10)", "2047"), ("somme(1/n, n, 1, 10)", "7381/2520 ≈ 2.92897"),
    ("somme(n, n, 5, 1)", "0"),                      # aucun terme
    ("somme(i^n, n, 0, 3)", "0"),
])
def test_exactes(code, value):
    assert shown(code) == value


@pytest.mark.parametrize("code, value", [
    ("somme(1/n, n, 1, 100)", 5.18737751763962),        # fraction trop longue : approchée
    ("somme(1/n^2, n, 1, 1000000)", 1.64493306684873),  # beaucoup de termes
    ("4 somme((-1)^n/(2n + 1), n, 0, 1000)", 3.14259165433954),
])
def test_approchees(code, value):
    assert float(shown(code)) == pytest.approx(value, rel=1e-12)


def test_fonction_de_x():
    expr = parse("somme(sin(n x)/n, n, 1, 5)").expr
    assert format_formula(expr) == "somme(sin(n*x)/n, n, 1, 5)"
    xs = np.array([0.0, 1.0])
    expected = sum(np.sin(k * xs) / k for k in range(1, 6))
    assert np.allclose(parse("somme(sin(n x)/n, n, 1, 5)").evaluate(xs), expected)


def test_derivee_primitive_integrale_rapides():
    start = time.perf_counter()
    doc = parse_document(
        "carre(x) = 4/pi somme(sin((2k-1) x)/(2k-1), k, 1, 20)\n"
        "d(x) = carre'(x)\nP(x) = primitive(carre(x), x)\n"
        "affiche(carre(1))\naffiche(d(0))\naffiche(P(0))\n"
        "affiche(integrale(carre(x), x, 0, 1))\n"
        "Q(x) = primitive(somme(x^n, n, 0, 5), x)\naffiche(Q(1))")
    assert doc.errors == []
    out = [o for _, o in doc.outputs]
    assert float(out[0]) == pytest.approx(1.01237492991592)
    assert out[1] == "80/pi ≈ 25.4648" and out[2] == "0"
    assert float(out[3]) == pytest.approx(0.983727, rel=1e-5)
    assert out[4] == "2.45"
    assert time.perf_counter() - start < 2


@pytest.mark.parametrize("code, message", [
    ("somme(n, n, 1, 2.5)", "les bornes sont des entiers"),
    ("somme(n, x, 1, 3)", "le compteur est un nom libre"),
    ("somme(n, n, 1)", "écrivez somme(formule, n, a, b)"),
    ("somme(1/n, n, 0, 3)", "n'a pas de valeur"),
    ("somme(n, n, 1, 10^7)", "au plus 1000000 termes"),
])
def test_erreurs(code, message):
    doc = parse_document(f"affiche({code})")
    assert doc.errors and message in doc.errors[0][1], doc.errors


def test_compteur_deja_defini():
    doc = parse_document("n = 5\naffiche(somme(k, k, 1, n))\naffiche(somme(n, n, 1, 3))")
    assert doc.outputs[0][1] == "15"
    assert "le compteur est un nom libre" in doc.errors[0][1]
