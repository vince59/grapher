"""Intégrales sur un intervalle infini : integrale(f, x, 0, infini)."""
import pytest

from grapher.document import parse_document
from grapher.notation import line_latex


@pytest.mark.parametrize("code, text", [
    ("integrale(exp(-x^2), x, -infini, infini)", "sqrt(pi) ≈ 1.77245"),
    ("integrale(exp(-x^2), x, -oo, oo)", "sqrt(pi) ≈ 1.77245"),
    ("integrale(1/x^2, x, 1, infini)", "1"),
    ("integrale(exp(-x), x, 0, infini)", "1"),
    ("integrale(exp(x), x, -infini, 0)", "1"),
    ("integrale(sin(x)/x, x, 0, infini)", "pi/2 ≈ 1.5708"),
    ("integrale(1/(1 + x^2), x, -infini, infini)", "pi ≈ 3.14159"),
    ("1/infini", "0"),
])
def test_valeurs(code, text):
    doc = parse_document(f"affiche({code})")
    assert doc.errors == [] and doc.outputs[0][1] == text, doc.errors


def test_valeur_approchee_sans_formule():
    doc = parse_document("affiche(integrale(exp(-x^4), x, -infini, infini))")
    assert doc.errors == [] and doc.outputs[0][1].startswith("1.8128")


@pytest.mark.parametrize("code, message", [
    ("integrale(1/x, x, 1, infini)", "l'aire est infinie entre 1 et l'infini"),
    ("integrale(x, x, 0, infini)", "ne descend pas assez vite vers 0"),
    ("integrale(sin(x), x, 0, infini)", "l'aire oscille sans se fixer"),
    ("infini", "n'a pas de valeur"),
])
def test_erreurs(code, message):
    doc = parse_document(f"affiche({code})")
    assert doc.errors and message in doc.errors[0][1], doc.errors


def test_aire_coloriee_jusqua_ce_que_la_courbe_disparaisse():
    doc = parse_document("c(x) = exp(-x^2)\nf(x) = 1/x^2\ntrace(c {aire: -infini à infini}, "
                         "f {aire: 1 à infini})")
    assert doc.errors == []
    cloche, inverse = doc.displayed()
    assert cloche.style.area == (-3.0, 3.0)
    assert cloche.style.area_label == "aire de -infini à infini = sqrt(pi) ≈ 1.77245"
    assert inverse.style.area[0] == 1.0 and 5 < inverse.style.area[1] <= 51


def test_notation():
    assert line_latex("affiche(integrale(1/x^2, x, 1, infini))") == \
        r"\int_{1}^{\infty} \frac{1}{{x}^{2}} \, dx"
