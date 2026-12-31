"""place(A) marque des points, segment(A, B) les relie."""
import numpy as np
import pyqtgraph as pg
import pytest
from PySide6.QtWidgets import QApplication

from grapher.cahier import evaluate_shared
from grapher.document import parse_document
from grapher.editor import classify_line
from grapher.plot2d import AUTO_COLORS, Plot2D, point_label

POINTS = "z_K = 1 + i\nz_L = 1 - i\nz_M = -i sqrt(3)\nA = [-1; 2]\nf(x) = x^2\n"


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def _xy(func):
    xs, ys = func.expression.evaluate_xy(np.array([0.0, 1.0]))
    return [(round(float(x), 6), round(float(y), 6)) for x, y in zip(xs, ys)]


def test_points():
    doc = parse_document(POINTS + 'place(z_K {nom: "K"}, z_M, A, 2 - i, [2; f(2)] {nom: "P"})')
    assert doc.errors == []
    assert [_xy(f)[1] for f in doc.curves] == [(1, 1), (0, -1.732051), (-1, 2), (2, -1), (2, 4)]
    assert [f.style.name for f in doc.curves] == ["K", "z_M", "A", "", "P"]
    assert doc.animation_duration is None


def test_segment_et_ordre():
    """Les courbes d'abord (leurs couleurs ne changent pas), puis segments, puis points."""
    doc = parse_document(POINTS + "place(z_K)\nsegment(z_K, A {couleur: rouge, style: tirets})\n"
                                  "trace(f)")
    assert doc.errors == []
    curve, segment, point = doc.curves
    assert curve.name == "f" and segment.style.segment and point.style.point
    assert _xy(segment) == [(1, 1), (-1, 2)] and segment.style.line == "tirets"


@pytest.mark.parametrize("line, message", [
    ("place()", "au moins un point"),
    ("segment()", "deux extrémités"),
    ("segment(z_K)", "deux extrémités"),
    ("segment(z_K, z_L, z_M)", "deux extrémités"),
    ("place(inconnu)", "inconnu"),
    ("place(f)", "est une fonction"),
    ("place([1; 2; 3])", "n'est pas un point"),
    ("place([i; 2])", "n'est pas un point"),
    ("place(z_K {épaisseur: 3})", "ne s'applique pas à un point"),
    ("place(z_K {marque: carré})", "rond ou croix"),
    ("place(z_K {couleur: truc})", "couleur inconnue"),
    ("segment(z_K, z_L {nom: \"d\"})", "ne s'applique pas à un segment"),
    ("place(z_K {nom: \"K)", "jamais fermé"),
    ("place(z_K {nom: \"K\")", "jamais fermée"),
])
def test_erreurs(line, message):
    doc = parse_document(POINTS + line)
    (number, error), = doc.errors
    assert number == 6 and message in error
    assert all(a[0] == 6 for a in doc.error_spans)


def test_un_point_faux_ne_cache_pas_les_autres():
    doc = parse_document(POINTS + "place(z_K, inconnu, A)")
    assert len(doc.errors) == 1 and [f.name for f in doc.curves] == ["z_K", "A"]


def test_lettre_sans_valeur_et_nom_en_erreur():
    assert "sans valeur" in parse_document("lettres a\nplace(a + i)").errors[0][1]
    errors = parse_document("b = 2 +\nplace(b)").errors
    assert "« b » est en erreur (ligne 1)" in errors[1][1]


def test_place_et_segment_restent_des_noms_libres():
    doc = parse_document("place(x) = (x + 1)\nsegment = 3\nplace2 = segment + place(1)\ntrace(place)")
    assert doc.errors == [] and doc.constants["place2"] == 5


def test_cellule_du_dessus():
    """Les points d'une cellule ne se redessinent pas dans la suivante ; ses définitions restent."""
    doc, _ = evaluate_shared(["A = 1 + i\nplace(A)\nplace(x) = 2x"], "B = place(1) + A\nplace(B)")
    assert doc.errors == [] and [f.name for f in doc.curves] == ["B"]


def test_coloration():
    assert (0, 5, "keyword") in classify_line('place(A {nom: "K"})')
    assert (0, 5, "keyword") not in classify_line("place(x) = 2x")


def test_nom_affiche():
    assert point_label("z_K") == "z<sub>K</sub>"
    assert point_label("K") == "K" and point_label("a < b") == "a &lt; b"


def _labels(plot):
    return [i.toPlainText() if hasattr(i, "toPlainText") else i.textItem.toPlainText()
            for i in plot._areas if isinstance(i, pg.TextItem)]


def test_dessin(qapp):
    plot = Plot2D()
    plot.resize(600, 400)
    plot.set_functions(parse_document(
        POINTS + 'place(z_K {nom: "K"}, z_M, A {nom: ""})\nsegment(z_K, A)').curves)
    assert _labels(plot) == ["K", "zM"]
    assert plot.getViewBox().state["aspectLocked"]
    (left, right), (bottom, top) = plot.getViewBox().viewRange()
    assert left < -1 and right > 1 and bottom < -1.74 and top > 2
    plot.fit_curves()
    (left, right), (bottom, top) = plot.getViewBox().viewRange()
    assert left < -1 and right > 1 and bottom < -1.74 and top > 2
    plot.set_functions([])   # tout est retiré
    assert _labels(plot) == [] and plot._areas == []


def test_points_sur_une_courbe(qapp):
    """Un point posé sur une parabole ne change ni le repère, ni la vue, ni la couleur."""
    plot = Plot2D()
    plot.set_functions(parse_document(POINTS + "trace(f)\nplace([1; f(1)])").curves)
    assert not plot.getViewBox().state["aspectLocked"]
    assert plot._curves[0][1].opts["pen"].color().name() == AUTO_COLORS[0]
    before = plot.getViewBox().viewRange()[0]
    plot.fit_curves()
    assert plot.getViewBox().viewRange()[0] == pytest.approx(before)


def test_nom_a_l_oppose_des_segments(qapp):
    plot = Plot2D()
    plot.set_functions(parse_document(
        "A = 0\nB = 2 + 2i\nplace(A, B, 5)\nsegment(A, B)").curves)
    anchors = [tuple(i.anchor) for i in plot._areas if isinstance(i, pg.TextItem)]
    assert anchors == [(1, 0), (0, 1)]   # A en bas à gauche, B en haut à droite
