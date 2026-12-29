"""Nombres complexes : i, calculs exacts, affichage a + bi, plan complexe."""

import math

import numpy as np
import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from grapher.app import MainWindow
from grapher.document import parse_document


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def show(expression: str) -> str:
    doc = parse_document(f"affiche({expression})\n")
    assert doc.errors == [], doc.errors
    return doc.outputs[0][1]


def errors(text: str):
    doc = parse_document(text)
    lines = text.splitlines()
    return dict(doc.errors), {n: lines[n - 1][s:e] for n, s, e in doc.error_spans}


@pytest.mark.parametrize("expression, expected", [
    ("i^2", "-1"),
    ("(3 + 4i) * (1 - 2i)", "11 - 2i"),
    ("(3 + 4i) / (1 - 2i)", "-1 + 2i"),
    ("sqrt(-4)", "2i"),
    ("-i", "-i"),
    ("2 - i", "2 - i"),
    ("2i / 3", "2/3 i"),
    ("(1 + i)^8", "16"),
    ("exp(i π)", "-1"),
    ("exp(i π / 2)", "i"),
    ("exp(i π / 3)", "0.5 + sqrt(3)/2 i ≈ 0.5 + 0.866025i"),
    ("log(-1)", "pi i ≈ 3.14159i"),
    ("abs(3 + 4i)", "5"),
    ("re(3 + 4i)", "3"),
    ("im(3 + 4i)", "4"),
    ("conj(3 + 4i)", "3 - 4i"),
    ("arg(i)", "pi/2 ≈ 1.5708"),
    ("[1 + i; 2]", "[1 + i; 2]"),
])
def test_calculs(expression, expected):
    assert show(expression) == expected


def test_format():
    assert show("format(exp(i π/4) {décimales: 2})") == "0,71 + 0,71i"
    assert show("format(exp(i) + exp(-i) {décimales: 2})") == "1,08"   # réel, une fois calculé
    assert show("format(1234.5 - 2i {milliers: oui, décimales: 1})") == "1 234,5 - 2,0i"


def test_variables_et_fonctions():
    doc = parse_document("z = 3 + 4i\nw = i z\nf(x) = abs(z) x\naffiche(w, f(2))\n")
    assert doc.errors == [] and doc.outputs == [(4, "-4 + 3i 10")]
    assert doc.describe("z") == "z = 3 + 4i"


def test_i_est_reserve():
    msgs, _ = errors("i = 3\n")
    assert "constante prédéfinie" in msgs[1]


def test_courbes_reelles_inchangees():
    # sqrt(x) ne se dessine pas pour x < 0 (pas de partie imaginaire dessinée)
    doc = parse_document("f(x) = sqrt(x)\ntrace(f)\n")
    ys = doc.curves[0].expression.evaluate(np.array([-4.0, 4.0]))
    assert np.isnan(ys[0]) and ys[1] == 2


def test_courbe_complexe():
    doc = parse_document("u(t) = exp(i t)\ntrace(u {vitesse: oui, ombres: oui})\n")
    u = doc.curves[0]
    assert u.expression.is_parametric and u.expression.is_complex_curve
    xs, ys = u.expression.evaluate_xy(np.array([0.0, math.pi / 2]))
    assert np.allclose(xs, [1, 0]) and np.allclose(ys, [0, 1])
    vx, vy = u.expression.evaluate_velocity(np.array([0.0]))
    assert np.allclose([vx[0], vy[0]], [0, 1])          # i exp(i t) en t = 0
    assert doc.describe("u") == "u(t) = exp(i t)"
    # une fonction de t sans partie imaginaire reste refusée
    msgs, _ = errors("g(t) = t^2\n")
    assert "z(t) = exp(i t)" in msgs[1]


def test_trace_d_un_nombre_ou_d_un_vecteur():
    doc = parse_document("z = 3 + 4i\nv = [1; 2]\nr = 2\n"
                         "trace(z {couleur: rouge, légende: \"z\"}, v, r)\n")
    assert doc.errors == []
    z, v, r = doc.curves
    assert z.style.vector and z.label == "z = 3 + 4i"
    xs, ys = z.expression.evaluate_xy(np.array([0.0, 1.0]))
    assert np.allclose(xs, [0, 3]) and np.allclose(ys, [0, 4])
    xs, ys = v.expression.evaluate_xy(np.array([1.0]))
    assert (xs[0], ys[0]) == (1, 2)
    xs, ys = r.expression.evaluate_xy(np.array([1.0]))
    assert (xs[0], ys[0]) == (2, 0)


def test_trace_erreurs():
    msgs, spans = errors("z = 1 + i\ntrace(z {mobile: oui})\n")
    assert "ne s'applique pas à une flèche" in msgs[2] and spans[2] == "mobile"
    msgs, _ = errors("A = [1, 2; 3, 4]\ntrace(A)\n")
    assert "seuls un nombre (complexe) ou un vecteur" in msgs[2]
    msgs, _ = errors("z = 1 + i\ntrace(z')\n")
    assert "seuls un nombre" in msgs[2]
    msgs, _ = errors("affiche(tableau(1 + i, m))\n")
    assert "pas une matrice ni un complexe" in msgs[1]


def test_fleche_dessinee(qapp, tmp_path):
    window = MainWindow(settings=QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat),
                        draft_path=tmp_path / "d.graph")
    window._set_text("z = 3 + 4i\ntrace(z)\n", None)
    (func, item), = window.plot2d._curves
    xs, ys = item.getData()
    assert (xs[0], ys[0], xs[1], ys[1]) == (0, 0, 3, 4)   # de l'origine à la pointe
    assert len(xs) == 6                                    # le trait et les deux branches
    assert window.plot2d.getViewBox().state["aspectLocked"]
    window.close()
