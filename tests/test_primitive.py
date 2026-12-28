"""Primitives, intégrales et aire coloriée sous la courbe."""

import numpy as np
import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

import grapher.expression as expression
from grapher.app import MainWindow
from grapher.document import parse_document
from grapher.help import help_html


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def errors(text: str):
    doc = parse_document(text)
    lines = text.splitlines()
    return dict(doc.errors), {n: lines[n - 1][s:e] for n, s, e in doc.error_spans}


def describe(text: str, name: str) -> str:
    doc = parse_document(text)
    assert doc.errors == [], doc.errors
    return doc.describe(name)


def test_primitive_vaut_zero_en_zero():
    assert describe("F(x) = primitive(3x^2, x)\n", "F") == "F(x) = x^3"
    assert describe("F(x) = primitive(cos(x), x)\n", "F") == "F(x) = sin(x)"
    # -cos(x) vaut -1 en 0 : on garde celle qui vaut 0
    assert describe("F(x) = primitive(sin(x), x)\n", "F") == "F(x) = 1 - cos(x)"
    # ln(x) n'est pas définie en 0 : pas de décalage
    assert describe("F(x) = primitive(1/x, x)\n", "F") == "F(x) = log(x)"


def test_primitive_avec_point_de_depart():
    doc = parse_document("F(x) = primitive(cos(x), x, 0, 5)\naffiche(F(0))\n"
                         "G(x) = primitive(1/x, x, 1, 2)\naffiche(G(1))\n")
    assert doc.errors == [] and dict(doc.outputs) == {2: "5", 4: "2"}
    msgs, spans = errors("G(x) = primitive(1/x, x, 0, 2)\n")
    assert "pas définie en x = 0" in msgs[1] and spans[1] == "primitive"


def test_primitive_de_ses_fonctions_et_derivee_retrouvee():
    doc = parse_document("v(x) = 3x - x^2 / 4\nd(x) = primitive(v(x), x)\n"
                         "affiche(d(12) - d(0))\naffiche(d'(2) - v(2))\ntrace(d)\n")
    assert doc.errors == [] and dict(doc.outputs) == {3: "72", 4: "0"}
    ys = doc.curves[0].expression.evaluate(np.array([0.0, 12.0]))
    assert np.allclose(ys, [0, 72])


def test_primitive_impossible_avec_les_fonctions_usuelles():
    msgs, spans = errors("K(x) = primitive(exp(-x^2), x)\n")
    assert "pas de primitive qui s'écrive avec les fonctions usuelles" in msgs[1]
    assert "integrale(exp(-x^2), x, 0, 1)" in msgs[1] and spans[1] == "primitive"


def test_primitive_mauvaise_ecriture():
    msgs, spans = errors("K(x) = primitive(x^2)\n")
    assert "primitive(formule, x)" in msgs[1] and spans[1] == "primitive"
    msgs, _ = errors("K(x) = primitive(x^2, x, 0)\n")
    assert "primitive(formule, x)" in msgs[1]


@pytest.mark.parametrize("call, expected", [
    ("integrale(3x^2, x, 0, 2)", "8"),
    ("integrale(sin(x), x, 0, pi)", "2"),
    ("integrale(sin(x), x, 0, 2pi)", "0"),
    ("integrale(1/x, x, 1, e)", "1"),
    ("integrale(x, x, 2, 0)", "-2"),
    ("integrale(exp(-x^2), x, 0, 1)", "0.746824"),   # valeur approchée
])
def test_integrale(call, expected):
    doc = parse_document(f"affiche({call})\n")
    assert doc.errors == [] and doc.outputs == [(1, expected)]


def test_integrale_erreurs():
    msgs, spans = errors("affiche(integrale(1/x, x, 0, 1))\n")
    assert "infinie" in msgs[1] and spans[1] == "integrale"
    msgs, _ = errors("affiche(integrale(x^2, x, 0))\n")
    assert "integrale(formule, x, a, b)" in msgs[1]
    msgs, _ = errors("affiche(integrale(x^2, x, 0, x))\n")
    assert "n'est pas un nombre" in msgs[1]


def test_calcul_trop_long(monkeypatch):
    # Un calcul qui dépasse la limite de temps : message, et l'éditeur ne gèle pas.
    import threading
    release = threading.Event()
    monkeypatch.setattr(expression, "INTEGRATION_TIMEOUT", 0.05)
    monkeypatch.setattr(expression.sp, "integrate",
                        lambda *args: release.wait(5) or expression.sp.Integer(0))
    expression._integrations.clear()
    try:
        msgs, spans = errors("affiche(integrale(x^7, x, 0, 1))\n")
        assert "calcul trop long" in msgs[1] and spans[1] == "integrale"
    finally:
        release.set()
        expression._integrations.clear()


def test_propriete_aire():
    doc = parse_document("f(x) = 3x^2 - 2\ng(x) = exp(-x^2)\n"
                         "trace(f {aire: 0 à 2}, g {aire: -1 a 1}, f' {aire: -π à π})\n")
    assert doc.errors == []
    f, g, fp = doc.curves
    assert f.style.area == (0, 2) and f.style.area_label == "aire de 0 à 2 = 4"
    assert g.style.area_label == "aire de -1 à 1 ≈ 1.49365"
    assert fp.style.area_label == "aire de -π à π = 0"


def test_propriete_aire_erreurs():
    msgs, spans = errors("f(x) = x\ntrace(f {aire: 0})\n")
    assert "aire: 0 à 2" in msgs[2] and spans[2] == "0"
    msgs, spans = errors("f(x) = x\ntrace(f {aire: 1 à 1})\n")
    assert "deux bornes différentes" in msgs[2]
    msgs, spans = errors("f(x) = 1/x\ntrace(f {aire: 0 à 1})\n")
    assert "infinie" in msgs[2]
    msgs, spans = errors("c(t) = [t, t]\ntrace(c {aire: 0 à 1})\n")
    assert "y = f(x)" in msgs[2] and spans[2] == "aire"
    msgs, spans = errors("s(x, y) = x y\ntrace(s {aire: 0 à 1})\n")
    assert "y = f(x)" in msgs[2]


def test_aire_dessinee(qapp, tmp_path):
    window = MainWindow(settings=QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat),
                        draft_path=tmp_path / "d.graph")
    window._set_text("g(x) = sin(x)\ntrace(g {aire: -π/2 à π})\n", None)
    areas = window.plot2d._areas
    assert len(areas) == 2   # au-dessus de l'axe, et hachurée en dessous
    names = [item.name() for item in areas]
    assert names == ["aire de -π/2 à π = 1", "hachuré : compté en négatif"]
    window._set_text("g(x) = sin(x)\ntrace(g {aire: 0 à π})\n", None)
    assert len(window.plot2d._areas) == 1   # rien sous l'axe, les anciennes sont retirées
    window.close()


def test_aide():
    html = help_html()
    assert 'id="primitives"' in html and "à une constante près" in html


def test_vue_cadree_sur_l_aire(qapp, tmp_path):
    window = MainWindow(settings=QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat),
                        draft_path=tmp_path / "d.graph")
    window._set_text("v(x) = 3x - x^2 / 4\nd(x) = primitive(v(x), x)\n"
                     "trace(v {aire: 0 à 12}, d)\n", None)
    (xmin, xmax), (ymin, ymax) = window.plot2d.getViewBox().viewRange()
    assert xmin <= 0 and xmax >= 12 and ymin <= 0 and ymax >= 70   # d monte jusqu'à 72
    window.close()


def test_propriete_intervalle():
    doc = parse_document("f(x) = 1000 * 1.03^x\ng(x, t) = x + t\n"
                         "trace(f {intervalle: 0 à 30}, g {intervalle: π à -π})\n")
    assert doc.errors == []
    f, g = doc.curves
    assert f.style.domain == (0, 30)
    assert g.style.domain == pytest.approx((-np.pi, np.pi))   # bornes remises dans l'ordre


def test_propriete_intervalle_erreurs():
    msgs, spans = errors("f(x) = x\ntrace(f {intervalle: 0})\n")
    assert "intervalle: 0 à 30" in msgs[2] and spans[2] == "0"
    msgs, spans = errors("f(x) = x\ntrace(f {intervalle: 2 à 2})\n")
    assert "deux bornes différentes" in msgs[2]
    msgs, spans = errors("f(x) = x\ntrace(f {intervalle: 0 à z})\n")
    assert "bornes en nombres" in msgs[2]
    msgs, spans = errors("c(t) = [t, t]\ntrace(c {intervalle: 0 à 1})\n")
    assert "début et fin" in msgs[2] and spans[2] == "intervalle"
    msgs, spans = errors("s(x, y) = x y\ntrace(s {intervalle: 0 à 1})\n")
    assert "y = f(x)" in msgs[2]


def test_intervalle_dessine_et_cadre(qapp, tmp_path):
    window = MainWindow(settings=QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat),
                        draft_path=tmp_path / "d.graph")
    window._set_text("capital = 10000\nvaleur(x) = capital * 1.03^x\n"
                     "trace(valeur {intervalle: 0 à 30})\n", None)
    (xmin, xmax), (ymin, ymax) = window.plot2d.getViewBox().viewRange()
    assert xmin <= 0 and xmax >= 30 and ymin <= 0 and ymax >= 24000   # 10000 × 1,03^30 ≈ 24273
    x, y = window.plot2d._curves[0][1].getData()
    assert x.min() == pytest.approx(0) and x.max() == pytest.approx(30)
    window.plot2d.setXRange(40, 50, padding=0)   # vue hors de l'intervalle : rien
    x, _ = window.plot2d._curves[0][1].getData()
    assert x is None or len(x) == 0
    window.close()


def test_recentrer(qapp, tmp_path):
    window = MainWindow(settings=QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat),
                        draft_path=tmp_path / "d.graph")
    # Sans bornes : même largeur, hauteur ajustée à la courbe.
    window._set_text("f(x) = 1000 * 1.03^x\ntrace(f)\n", None)
    view = window.plot2d.getViewBox()
    view.setRange(xRange=(-10, 10), yRange=(-5, 5), padding=0)
    window.fit_view()
    (xmin, xmax), (ymin, ymax) = view.viewRange()
    assert xmin == pytest.approx(-10, abs=1.5) and xmax == pytest.approx(10, abs=1.5)
    assert 700 < ymin < 760 and 1330 < ymax < 1400   # 1000 × 1,03^±10 : 744 à 1344
    # Recentrer deux fois ne change plus rien, et le relief d'un polynôme reste lisible.
    window._set_text("p(x) = x^4 - 5x^2 + 4\ntrace(p)\n", None)
    view = window.plot2d.getViewBox()
    view.setRange(xRange=(-10, 10), yRange=(-5, 5), padding=0)
    window.fit_view()
    once = view.viewRange()
    window.fit_view()
    assert np.allclose(view.viewRange(), once) and np.allclose(once[0], (-10, 10))
    assert -8 < once[1][0] < -2.25 and 4 < once[1][1] < 10
    # Avec un intervalle : la vue revient dessus, même après un déplacement.
    window._set_text("f(x) = 1000 * 1.03^x\ntrace(f {intervalle: 0 à 30})\n", None)
    view = window.plot2d.getViewBox()
    view.setRange(xRange=(100, 200), yRange=(-5, 5), padding=0)
    window.plot2d.fit_button.click()
    (xmin, xmax), (ymin, ymax) = view.viewRange()
    assert -2 < xmin <= 0 and 30 <= xmax < 32 and 900 < ymin <= 1000 and ymax >= 2427
    # Courbe paramétrée : entière, repère orthonormé gardé.
    window._set_text("c(t) = [3 cos(t), 3 sin(t)]\ntrace(c)\n", None)
    view = window.plot2d.getViewBox()
    view.setRange(xRange=(50, 60), yRange=(50, 60), padding=0)
    window.fit_view()
    (xmin, xmax), (ymin, ymax) = view.viewRange()
    assert xmin <= -3 and xmax >= 3 and ymin <= -3 and ymax >= 3 and xmax < 20
    window.close()
