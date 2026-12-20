"""Comparaisons (1 vrai, 0 faux) et fonctions par morceaux : si(…)."""
import numpy as np
import pytest

from grapher.document import parse_document
from grapher.expression import format_formula, parse


def shown(code: str) -> str:
    doc = parse_document(f"affiche({code})")
    assert doc.errors == [], doc.errors
    return doc.outputs[0][1]


@pytest.mark.parametrize("code, value", [
    ("3 < 2", "0"), ("3 > 2", "1"), ("2 <= 2", "1"), ("2 >= 3", "0"), ("2 == 2", "1"),
    ("2 != 2", "0"), ("0 < 0.5 < 1", "1"), ("0 < 2 < 1", "0"), ("5 (2 > 0)", "5"),
    ("3! == 6", "1"), ("(2 << 1) < 5", "1"), ("et(1 < 2, 3 < 4)", "1"), ("non(1 > 2)", "1"),
    ("si(2 > 1, 5, 6)", "5"), ("si(0, 5, 6)", "6"),
    ("si(0.5 < 0, 0, 0.5 < 1, 5, 0)", "5"), ("si(3 < 0, 0, 3 < 1, 5, 0)", "0"),
])
def test_valeurs(code, value):
    assert shown(code) == value


@pytest.mark.parametrize("formula, values", [
    ("x > 0", [0, 0, 1, 1, 1]),
    ("0 < x < 1", [0, 0, 1, 0, 0]),
    ("si(x < 0, -x, x)", [1, 0, 0.5, 1, 3]),
    ("si(x < 0, 0, x < 1, 5, 0)", [0, 5, 5, 0, 0]),
    ("si(abs(x) <= 1, 1 - x^2, 0)", [0, 1, 0.75, 0, 0]),
])
def test_courbes(formula, values):
    xs = np.array([-1.0, 0.0, 0.5, 1.0, 3.0])
    assert np.allclose(parse(formula).evaluate(xs), values)


def test_sans_sinon_non_defini():
    values = parse("si(x > 0, sqrt(x))").evaluate(np.array([-1.0, 4.0]))
    assert np.isnan(values[0]) and values[1] == 2


@pytest.mark.parametrize("formula, text", [
    ("0 < x < 1", "(0 < x < 1)"), ("x == 0", "(x == 0)"),
    ("si(x < 0, -x, x)", "si(x < 0, -x, x)"), ("si(x > 0, sqrt(x))", "si(x > 0, sqrt(x))"),
])
def test_ecriture(formula, text):
    assert format_formula(parse(formula).expr) == text


def test_derivee_primitive_integrale():
    doc = parse_document("f(x) = si(x < 0, -x, x)\nF(x) = primitive(f(x), x)\n"
                         "affiche(f'(-2), \" \", f'(3), \" \", F(-2), \" \", F(2))\n"
                         "affiche(integrale(si(abs(x) < 1, 0, 5), x, -3, 3))")
    assert doc.errors == []
    assert [o for _, o in doc.outputs] == ["-1 1 -2 2", "20"]


def test_egal_dans_affiche_n_est_pas_une_definition():
    doc = parse_document("f(x) = x^2\naffiche(f(2) == 4)")
    assert doc.errors == [] and doc.outputs[0][1] == "1"


@pytest.mark.parametrize("line, expected, message", [
    ("a = 3 = 2", "=", "pour comparer, écrivez =="),
    ("a = 3 => 2", "=>", "écrivez >="), ("a = 3 =< 2", "=<", "écrivez <="),
    ("a = 3 <> 2", "<>", "écrivez !="),
    ("a = i < 1", "<", "un complexe"), ("a = [1, 2] < 3", "<", "pas des matrices"),
    ("a = si(1)", "si", "si(condition, valeur si vrai, valeur sinon)"),
])
def test_erreurs(line, expected, message):
    doc = parse_document(line)
    assert len(doc.error_spans) == 1 and message in doc.errors[0][1], doc.errors
    _, start, end = doc.error_spans[0]
    assert line[start:end] == expected
