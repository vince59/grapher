"""Équations différentielles : y''(x) = -y(x), y(0) = 1, y'(0) = 0."""
import math
import time

import numpy as np
import pytest

from grapher.document import parse_document
from grapher.notation import line_latex

RESSORT = "y''(x) = -y(x)\ny(0) = 1\ny'(0) = 0\n"


def outputs(src: str) -> list[str]:
    doc = parse_document(src)
    assert doc.errors == [], doc.errors
    return [text for _, text in doc.outputs]


def test_ressort_redonne_le_cosinus():
    doc = parse_document(RESSORT + "trace(y, y', y'')")
    assert doc.errors == []
    x = np.linspace(-30, 30, 1201)
    y, dy, ddy = (f.expression.evaluate(x) for f in doc.displayed())
    assert np.max(np.abs(y - np.cos(x))) < 1e-6
    assert np.max(np.abs(dy + np.sin(x))) < 1e-6
    assert np.max(np.abs(ddy + np.cos(x))) < 1e-6


@pytest.mark.parametrize("src, expected", [
    ("T'(x) = -0.1 (T(x) - 20)\nT(0) = 90\naffiche(T(10) - (20 + 70 exp(-1)))", 0),   # café
    ("y' = y\ny(0) = 1\naffiche(y(1) - e)", 0),                    # écriture courte
    ("y'' = -y\ny(0) = 0\ny'(0) = 1\naffiche(y(2) - sin(2))", 0),
    ("y'(x) = y(x)\ny(1) = 1\naffiche(y(0) - exp(-1))", 0),        # vers la gauche du départ
    ("k = 0.3\np'(x) = k p(x)\np(0) = 2\naffiche(p(5) - 2 exp(1.5))", 0),   # avec une variable
])
def test_valeurs(src, expected):
    doc = parse_document(src)
    assert doc.errors == []
    text = doc.outputs[0][1]
    value = float(text.split("≈")[-1].replace(",", ".")) if "≈" in text else float(text)
    assert abs(value - expected) < 1e-6, text


def test_utilisable_dans_une_autre_fonction():
    doc = parse_document("y'(x) = y(x)\ny(0) = 1\ng(x) = 2 y(x) + y'(x)\ntrace(g)\naffiche(g(1))")
    assert doc.errors == []
    assert doc.describe("g") == "g(x) = 2 y(x) + y'(x)"
    assert doc.describe("y") == "y(x) = exp(x)"   # SymPy trouve la formule
    assert abs(doc.displayed()[0].expression.evaluate(np.array([0.0]))[0] - 3) < 1e-9


def test_animation_avec_t():
    """Schrödinger par tâtonnement : E varie avec t."""
    doc = parse_document("psi''(x) = (x^2 - t) psi(x)\npsi(0) = 1\npsi'(0) = 0\ntrace(psi)")
    assert doc.errors == []
    func = doc.displayed()[0]
    assert func.expression.is_animated
    x = np.linspace(-4, 4, 801)
    start = time.perf_counter()
    for t in np.linspace(0.5, 1.5, 10):
        func.expression.evaluate(x, t=t)
    assert time.perf_counter() - start < 1.5
    # E = 1 : l'état fondamental de l'oscillateur, exp(-x²/2), qui retombe à 0 des deux côtés.
    ground = func.expression.evaluate(x, t=1.0)
    assert np.max(np.abs(ground - np.exp(-x ** 2 / 2))) < 1e-5


def test_explosion_puis_nan():
    doc = parse_document("y'(x) = y(x)^2\ny(0) = 1\ntrace(y)")   # y = 1/(1 - x) : infini en 1
    values = doc.displayed()[0].expression.evaluate(np.array([0.5, 0.9, 2.0]))
    assert abs(values[0] - 2) < 1e-6 and abs(values[1] - 10) < 1e-4 and math.isnan(values[2])


@pytest.mark.parametrize("src, line, message", [
    ("y''(x) = -y(x)\ny(0) = 1", 1, "il manque la condition de départ : y'(0) = …"),
    ("y(0) = 1", 1, "ressemble à une condition de départ"),
    ("y'(x) = y''(x)\ny(0) = 1", 1, "seules les dérivées plus petites que y'"),
    ("y'(x) = y(2)\ny(0) = 1", 1, "y s'écrit y(x)"),
    ("y''(x) = -y(x)\ny(0) = 1\ny'(1) = 0", 3, "au même point"),
    ("y'(x) = y(x)\ny(0) = 1\ny(0) = 2", 3, "donnée deux fois"),
    ("y'(x) = y(x)\ny(0) = 1\ny'(0) = 2", 3, "une équation d'ordre 1 se donne avec y(x0)"),
    ("y'(x) = y(x)\ny(0) = a", 2, "un nombre"),
    ("y'(x) = z(x)\ny(0) = 1", 1, "fonction inconnue : z"),
])
def test_erreurs(src, line, message):
    doc = parse_document(src)
    assert any(n == line and message in text for n, text in doc.errors), doc.errors


@pytest.mark.parametrize("line, expected", [
    ("y''(x) = -y(x)", "y''(x) = {-}y(x)"),
    ("y'' = -y", "y'' = {-}y"),
    ("y'(0) = 0", "y'(0) = 0"),
])
def test_notation(line, expected):
    assert line_latex(line) == expected



def test_formule_exacte_quand_elle_existe():
    doc = parse_document("T'(x) = -0.1 (T(x) - 20)\nT(0) = 90\naffiche(T)\naffiche(T(x))\n"
                         "affiche(T')\nq'(x) = 0.3 q(x) (1 - q(x) / 1000)\nq(0) = 10\n"
                         "affiche(q)\ny''(x) = -y(x)\ny(0) = -2\ny'(0) = 0\naffiche(y')")
    assert doc.errors == []
    assert dict(doc.outputs) == {
        3: "T(x) = 20 + 70 exp(-x/10)", 4: "20 + 70 exp(-x/10)",
        5: "T'(x) = -0.1 (T(x) - 20)",                       # la règle elle-même
        8: "q(x) = 1000 exp(3x/10)/(exp(3x/10) + 99)",       # la logistique (Bernoulli)
        12: "y'(x) = 2 sin(x)"}


def test_sans_formule_le_dire():
    doc = parse_document("a''(x) = -sin(a(x))\na(0) = 0\na'(0) = 1.5\naffiche(a)\n"
                         "affiche(a(x))")
    assert doc.outputs == [(4, "a : calculée pas à pas, sans formule ; sa règle : "
                               "a''(x) = -sin(a(x))")]
    assert "n'a pas de formule à afficher" in dict(doc.errors)[5]
    assert doc.output_latex[4].endswith(r"\; a''(x) = {-}\sin(a(x))")
