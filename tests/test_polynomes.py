"""Polynômes (racines, developpe, factorise, hermite), racine carrée et arrondis."""
import numpy as np
import pytest

from grapher.document import parse_document
from grapher.notation import line_latex


@pytest.mark.parametrize("code, text", [
    ("racines(x^4 - 5x^2 + 4, x)", "[-2; -1; 1; 2]"),
    ("racines(x^2 - 2, x)", "[-sqrt(2); sqrt(2)] ≈ [-1.41421; 1.41421]"),
    ("racines((x - 1)^2 (x + 2), x)", "[-2; 1]"),               # racine double : une fois
    ("racines(x^3 - x - 1, x)", "[1.324717957]"),
    ("racines_complexes(x^2 + 1, x)", "[-i; i]"),
    ("racines_complexes(x^2 - 4x + 5, x)", "[2 - i; 2 + i]"),
    ("racines_complexes(x^2 - 3x + 2, x)", "[1; 2]"),
    ("racines_complexes((x^2 + 1)^2 (x - 3), x)", "[-i; i; 3]"),   # chacune une fois
    ("racines_complexes(x^2 + 2i x - 1, x)", "[-i]"),              # coefficients complexes
    ("racines_complexes(x^3 - x - 1, x)", "[-0.6623589786 - 0.5622795121i; "
                                          "-0.6623589786 + 0.5622795121i; 1.324717957]"),
    ("racines(hermite(4, t), t)", "[-1.650680124; -0.5246476233; 0.5246476233; 1.650680124]"),
    ("racine(9)", "3"),                    # sans s : la racine carrée, comme sqrt
    ("racine 9", "3"),
    ("racine(-4)", "2i"),
    ("racine(8) - sqrt(8)", "0"),
    ("racine(8, 3)", "2"),
    ("racine(-8, 3)", "-2"),               # réelle, et non 1 + sqrt(3) i
    ("racine(16, 4)", "2"),
    ("racine(-32, 5)", "-2"),
    ("racine(0, 3)", "0"),
    ("plancher(3.7)", "3"),
    ("plancher(-3.2)", "-4"),
    ("plafond(3.2)", "4"),
    ("hermite(3, 2)", "40"),
    ("hermite(0, 7)", "1"),
])
def test_valeurs(code, text):
    doc = parse_document(f"affiche({code})")
    assert doc.errors == [] and doc.outputs[0][1] == text, doc.errors


def test_formes_affichees():
    doc = parse_document("p(x) = developpe((x + 1)^3)\nq(x) = factorise(x^3 - 7x + 6)\n"
                         "h(x) = hermite(4, x)")
    assert doc.errors == []
    assert doc.describe("p") == "p(x) = x^3 + 3x^2 + 3x + 1"
    assert doc.describe("q") == "q(x) = (x - 2)(x - 1)(x + 3)"
    assert doc.describe("h") == "h(x) = 16x^4 - 48x^2 + 12"


def test_recurrence_et_orthogonalite():
    doc = parse_document(
        "r(x) = 2x hermite(4, x) - 8 hermite(3, x)\nh(x) = hermite(5, x)\naffiche(r(1.5) - h(1.5))\n"
        "affiche(integrale(hermite(2, x) hermite(4, x) exp(-x^2), x, -infini, infini))")
    assert doc.errors == [] and [t for _, t in doc.outputs] == ["0", "0"]


@pytest.mark.parametrize("code, message", [
    ("racines(x^2 + 1, x)", "ne s'annule jamais"),
    ("racines(x^2 + 1, x)", "racines_complexes(x^2 + 1, x)"),
    ("racines_complexes(sin(x), x)", "racines_complexes : la formule doit être un polynôme"),
    ("racines_complexes(3, x)", "ne dépend pas de x"),
    ("racines_complexes(x^2)", "écrivez racines_complexes"),
    ("racines(sin(x), x)", "doit être un polynôme en x"),
    ("racines(5, x)", "ne dépend pas de x"),
    ("racines(x^2)", "écrivez racines"),
    ("racines(9)", "racine(9), sans s"),
    ("racine(x^2 - 9, x)", "écrivez racines(p(x), x), avec un s"),
    ("racine()", "écrivez racine(9)"),
    ("racine(8, 1)", "entier à partir de 2"),
    ("racine(8, 2.5)", "entier à partir de 2"),
    ("racine([1; 2], 3)", "pas une matrice"),
    ("hermite(1.5, x)", "nombre entier de 0 à 60"),
    ("hermite(-1, x)", "nombre entier de 0 à 60"),
])
def test_erreurs(code, message):
    doc = parse_document(f"affiche({code})")
    assert doc.errors and message in doc.errors[0][1], doc.errors


def test_racine_n_ieme_d_une_fonction():
    doc = parse_document(
        "f(x) = racine(x, 3)\ng(x) = racine(x, 3)^3 + racine(x, 4)\np(x) = primitive(f(x), x)\n"
        "h(x) = racine(2x - 1, 3)\nq(x) = primitive(h(x), x)\naffiche(f'(8))\naffiche(f'(-8))\n"
        "affiche(integrale(f(x), x, -8, 8))\naffiche(integrale(f(x), x, 0, 8))\naffiche(p(-8))")
    assert doc.errors == []
    f, g, p, h, q = (func.expression for func in doc.functions)
    xs = np.array([-8.0, -1.0, 0.0, 27.0])
    assert np.allclose(f.evaluate(xs), [-2, -1, 0, 3])   # la courbe existe aussi à gauche de 0
    assert np.allclose(g.evaluate(np.array([16.0])), 18)
    assert doc.describe("f") == "f(x) = racine(x, 3)"
    assert doc.describe("p") == "p(x) = 3x racine(x, 3)/4"
    assert [t for _, t in doc.outputs][:2] == ["1/12 ≈ 0.0833333"] * 2
    assert [float(t.split("≈")[-1]) for _, t in doc.outputs[2:]] == pytest.approx([0, 12, 12], abs=1e-4)
    xs = np.array([-3.0, 0.2, 4.0])
    slope = (q.evaluate(xs + 1e-5) - q.evaluate(xs - 1e-5)) / 2e-5
    assert np.allclose(slope, h.evaluate(xs), atol=1e-5)


def test_notation():
    assert line_latex("f(x) = racine(x + 1)") == r"f(x) = \sqrt{x + 1}"
    assert line_latex("f(x) = racine(x + 1, 3)") == r"f(x) = \sqrt[3]{x + 1}"
    for french, english in (("plancher", "floor"), ("plafond", "ceil")):
        assert line_latex(f"f(x) = {french}(x)") == line_latex(f"f(x) = {english}(x)")
    assert line_latex("h(x) = hermite(3, x)") == r"h(x) = H_{3}\left(x\right)"
