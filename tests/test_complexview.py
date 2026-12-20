"""Fonctions à valeurs complexes : ce que le graphique 2D en montre (propriété vue)."""
import numpy as np
import pytest

from grapher.complexview import expand, phase_colors, view_of
from grapher.document import parse_document


def curves(text: str):
    doc = parse_document(text)
    assert doc.errors == [], doc.errors
    return doc.curves


def parts(text: str):
    return [p for func in curves(text) for p in expand(func, "#1f77b4")]


def test_par_defaut_re_et_im():
    re_part, im_part = parts("psi(x) = exp(i x)\ntrace(psi)")
    assert (re_part.label, im_part.label) == ("Re psi(x)", "Im psi(x)")
    assert re_part.style.line == "plein" and im_part.style.line == "tirets"
    assert re_part.style.color == im_part.style.color == "#1f77b4"
    x = np.array([0.0, np.pi / 2])
    assert np.allclose(re_part.expression.evaluate(x), [1, 0], atol=1e-12)
    assert np.allclose(im_part.expression.evaluate(x), [0, 1], atol=1e-12)


def test_fonction_reelle_inchangee():
    (func,) = curves("f(x) = exp(i x) exp(-i x) + x\ntrace(f)")   # i, mais réelle
    assert view_of(func) is None and expand(func, "red") == [func]


@pytest.mark.parametrize("view, label, values", [
    ("module", "|psi(x)|", [2, 2]),
    ("densité", "|psi(x)|²", [4, 4]),
    ("densite", "|psi(x)|²", [4, 4]),
    ("argument", "arg psi(x)", [0, np.pi / 2]),
    ("re", "Re psi(x)", [2, 0]),
    ("im", "Im psi(x)", [0, 2]),
    ("phase", "|psi(x)|², couleur = phase", [4, 4]),
])
def test_vues(view, label, values):
    (part,) = parts(f"psi(x) = 2 exp(i x)\ntrace(psi {{vue: {view}}})")
    assert part.label == label
    assert np.allclose(part.expression.evaluate(np.array([0.0, np.pi / 2])), values)


def test_animee():
    (re_part, _) = parts("psi(x, t) = exp(i (x - t))\ntrace(psi)")
    assert re_part.expression.is_animated
    assert np.allclose(re_part.expression.evaluate(np.array([1.0]), t=1.0), [1])


@pytest.mark.parametrize("text, message", [
    ("psi(x) = exp(i x)\ntrace(psi {vue: couleurs})", "vue : re et im"),
    ("s(x, y) = x y\ntrace(s {vue: module})", "« vue » s'applique aux courbes"),
    ("z(t) = exp(i t)\ntrace(z {vue: module})", "« vue » s'applique aux courbes"),
])
def test_erreurs(text, message):
    doc = parse_document(text)
    assert doc.errors and message in doc.errors[0][1], doc.errors


def test_couleurs_de_phase():
    red, cyan, hole = phase_colors(np.array([1 + 0j, -1 + 0j, np.nan]))
    assert red[0] > 200 and red[1] < 100 and red[2] < 100     # angle 0 : rouge
    assert cyan[0] < 100 and cyan[1] > 200 and cyan[2] > 200  # angle π : cyan
    assert hole[3] == 0                                        # non défini : transparent


def test_graphique():
    """Le graphique 2D dessine Re et Im, et la vue phase ajoute ses bandes colorées."""
    from PySide6.QtWidgets import QApplication
    from grapher.plot2d import Plot2D
    QApplication.instance() or QApplication([])
    plot = Plot2D()
    plot.set_functions(curves("psi(x) = exp(i x)\nphi(x) = exp(-x^2) exp(2i x)\n"
                              "trace(psi, phi {vue: phase})"))
    labels = [f.label for f, _ in plot._curves]
    assert labels == ["Re psi(x)", "Im psi(x)", "|phi(x)|², couleur = phase"]
    assert len(plot._phases) == 1
    _, im_item = plot._curves[1]
    y = im_item.getData()[1]
    assert np.isfinite(y).mean() > 0.99      # avant : NaN partout (valeurs non réelles)
