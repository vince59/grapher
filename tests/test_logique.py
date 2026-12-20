"""Algèbre de Boole : et, ou, oux, non, et les décalages << et >>."""
import numpy as np
import pytest

from grapher.document import parse_document
from grapher.expression import format_formula, parse


def shown(code: str) -> str:
    doc = parse_document(f"affiche({code})")
    assert doc.errors == [], doc.errors
    return doc.outputs[0][1]


def error(code: str) -> str:
    doc = parse_document(f"affiche({code})")
    assert doc.errors, doc.outputs
    return doc.errors[0][1]


@pytest.mark.parametrize("a, b", [(0, 0), (0, 1), (1, 0), (1, 1)])
def test_tables_de_verite(a, b):
    assert shown(f"et({a}, {b})") == str(a & b)
    assert shown(f"ou({a}, {b})") == str(a | b)
    assert shown(f"oux({a}, {b})") == str(a ^ b)


@pytest.mark.parametrize("code, value", [
    ("et(12, 10)", "8"), ("ou(12, 10)", "14"), ("oux(12, 10)", "6"), ("non(0)", "1"),
    ("non(1)", "0"), ("oux(oux(42, 13), 13)", "42"), ("et(0xFF8000 >> 8, 0xFF)", "128"),
    ("3 << 2", "12"), ("13 >> 2", "3"), ("1 << 10", "1024"), ("2.5 << 1", "5"),
    ("-3 >> 1", "-2"), ("1 + 2 << 1", "6"), ("1 + (2 << 1)", "5"),
    ("en_base(et(12, 10), 2)", "1000"),
])
def test_valeurs(code, value):
    assert shown(code) == value


@pytest.mark.parametrize("code, message", [
    ("et(2.5, 1)", "entiers positifs ou nuls"), ("ou(-1, 3)", "entiers positifs ou nuls"),
    ("non(3)", "seulement 0 (faux) ou 1 (vrai)"), ("3 << -1", "nombre de crans"),
    ("3 << 1.5", "nombre de crans"), ("i << 1", "pas un complexe"),
    ("3 < 2", "écrivez << ou >>"), ("3 <<< 2", "écrivez << ou >>"),
    ("et(12)", "et attend 2 arguments"),
])
def test_erreurs(code, message):
    assert message in error(code)


@pytest.mark.parametrize("line, expected", [
    ("a = et(2.5, 1)", "et"), ("a = non(3)", "non"), ("a = 3 << -1", "<<"), ("a = 3 > 2", ">"),
])
def test_erreur_soulignee(line, expected):
    doc = parse_document(line)
    assert len(doc.error_spans) == 1, doc.errors
    _, start, end = doc.error_spans[0]
    assert line[start:end] == expected


def test_courbes():
    xs = np.array([0.0, 1.0, 2.5, 6.0, -1.0])
    assert np.allclose(parse("x << 1").evaluate(xs), [0, 2, 5, 12, -2])
    assert np.allclose(parse("x >> 1").evaluate(xs), [0, 0, 1, 3, -1])
    values = parse("et(x, 5)").evaluate(xs)
    assert np.allclose(values[[0, 1, 3]], [0, 1, 4]) and np.isnan(values[[2, 4]]).all()
    assert format_formula(parse("x << 2").expr) == "(x << 2)"
    doc = parse_document("f(x) = x << 2\naffiche(f(3))\ntrace(f)")
    assert doc.errors == [] and doc.outputs[0][1] == "12"
