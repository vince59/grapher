"""Polynômes (racines, developpe, factorise, hermite), racine carrée et arrondis."""
import pytest

from grapher.document import parse_document
from grapher.notation import line_latex


@pytest.mark.parametrize("code, text", [
    ("racines(x^4 - 5x^2 + 4, x)", "[-2; -1; 1; 2]"),
    ("racines(x^2 - 2, x)", "[-sqrt(2); sqrt(2)] ≈ [-1.41421; 1.41421]"),
    ("racines((x - 1)^2 (x + 2), x)", "[-2; 1]"),               # racine double : une fois
    ("racines(x^3 - x - 1, x)", "[1.324717957]"),
    ("racines(hermite(4, t), t)", "[-1.650680124; -0.5246476233; 0.5246476233; 1.650680124]"),
    ("racine(9)", "3"),                    # sans s : la racine carrée, comme sqrt
    ("racine 9", "3"),
    ("racine(-4)", "2i"),
    ("racine(8) - sqrt(8)", "0"),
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
    ("racines(sin(x), x)", "doit être un polynôme en x"),
    ("racines(5, x)", "ne dépend pas de x"),
    ("racines(x^2)", "écrivez racines"),
    ("racines(9)", "racine(9), sans s"),
    ("racine(x^2 - 9, x)", "écrivez racines(p(x), x), avec un s"),
    ("racine()", "racine carrée d'un seul nombre"),
    ("hermite(1.5, x)", "nombre entier de 0 à 60"),
    ("hermite(-1, x)", "nombre entier de 0 à 60"),
])
def test_erreurs(code, message):
    doc = parse_document(f"affiche({code})")
    assert doc.errors and message in doc.errors[0][1], doc.errors


def test_notation():
    assert line_latex("f(x) = racine(x + 1)") == r"f(x) = \sqrt{x + 1}"
    for french, english in (("plancher", "floor"), ("plafond", "ceil")):
        assert line_latex(f"f(x) = {french}(x)") == line_latex(f"f(x) = {english}(x)")
    assert line_latex("h(x) = hermite(3, x)") == r"h(x) = H_{3}\left(x\right)"
