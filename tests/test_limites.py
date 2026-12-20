"""Limites : limite(formule, x, a) et limite(formule, x, a, droite)."""
import pytest

from grapher.document import parse_document
from grapher.notation import line_latex


@pytest.mark.parametrize("code, text", [
    ("limite(sin(x)/x, x, 0)", "1"),
    ("limite((x^2 - 1)/(x - 1), x, 1)", "2"),          # le trou dans la courbe
    ("limite(exp(-x), x, infini)", "0"),
    ("limite((1 + 1/x)^x, x, infini)", "e ≈ 2.71828"),
    ("limite(1/x, x, 0, droite)", "+infini"),
    ("limite(1/x, x, 0, gauche)", "-infini"),
    ("limite(1/x^2, x, 0)", "+infini"),
    ("limite(x^100 / exp(x), x, infini)", "0"),        # l'exponentielle gagne
    ("limite(exp(x), x, -infini)", "0"),
    ("limite(si(x < 0, -1, 1), x, 0, droite)", "1"),
])
def test_valeurs(code, text):
    doc = parse_document(f"affiche({code})")
    assert doc.errors == [] and doc.outputs[0][1] == text, doc.errors


def test_dans_une_fonction_et_nom_droite_libre():
    doc = parse_document("f(x) = limite(sin(x t)/t, t, 0)\naffiche(f(3))\n"
                         "droite(t) = [3t, 0]\ntrace(droite {début: 0, fin: 1})")
    assert doc.errors == [] and doc.outputs[0][1] == "3"


@pytest.mark.parametrize("code, message", [
    ("limite(1/x, x, 0)", "-infini à gauche et de +infini à droite"),
    ("limite(abs(x)/x, x, 0)", "-1 à gauche et de 1 à droite"),
    ("limite(sin(x), x, infini)", "oscille entre -1 et 1"),
    ("limite(sin(1/x), x, 0)", "oscille"),
    ("limite(1/x, x, 0, haut)", "droite ou gauche"),
    ("limite(1/x, x, infini, droite)", "n'a de sens qu'en un nombre"),
    ("limite(1/x)", "écrivez limite(formule, x, a)"),
])
def test_erreurs(code, message):
    doc = parse_document(f"affiche({code})")
    assert doc.errors and message in doc.errors[0][1], doc.errors


@pytest.mark.parametrize("line, expected", [
    ("affiche(limite(sin(x)/x, x, 0))", r"\lim_{x \to 0} \frac{\sin(x)}{x}"),
    ("affiche(limite(1/x, x, 0, droite))", r"\lim_{x \to {0}^{+}} \frac{1}{x}"),
    ("affiche(limite(exp(x), x, -infini))", r"\lim_{x \to {-}\infty} e^{x}"),
])
def test_notation(line, expected):
    assert line_latex(line) == expected


def test_morceaux_seul_le_voisinage_compte():
    """SymPy seul se trompe ici : même limite des deux côtés d'un saut, valeur au point prise
    pour la limite."""
    doc = parse_document("f(x) = si(x == 0, 5, x^2)\naffiche(f(0), limite(f(x), x, 0))\n"
                         "tarif(x) = si(x <= 20, 1.29, 2.58)\n"
                         "affiche(limite(tarif(x), x, 20, gauche), limite(tarif(x), x, 20, droite))\n"
                         "affiche(limite(tarif(x), x, 20))")
    assert [text for _, text in doc.outputs] == ["5 0", "1.29 2.58"]
    assert "1.29 à gauche et de 2.58 à droite" in doc.errors[0][1]


@pytest.mark.parametrize("code, text", [
    ("limite(((2 + h)^2 - 2^2)/h, h, 0)", "4"),            # une pente : la dérivée de x² en 2
    ("limite((1 + 1/n)^n, n, infini)", "e ≈ 2.71828"),
])
def test_autre_variable(code, text):
    doc = parse_document(f"affiche({code})")
    assert doc.errors == [] and doc.outputs[0][1] == text, doc.errors
