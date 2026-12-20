"""Courbes paramétrées c(t) = [x, y] : lecture, propriétés, dessin, point mobile."""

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


def errors(text: str):
    doc = parse_document(text)
    lines = text.splitlines()
    return dict(doc.errors), {n: lines[n - 1][s:e] for n, s, e in doc.error_spans}


def test_courbe_parametree():
    doc = parse_document("c(t) = [cos(t), sin(t)]\ntrace(c)\n")
    assert doc.errors == []
    (curve,) = doc.curves
    assert curve.label == "c(t)" and curve.expression.is_parametric
    assert not curve.expression.is_animated
    xs, ys = curve.expression.evaluate_xy(np.array([0, math.pi / 2]))
    assert np.allclose(xs, [1, 0]) and np.allclose(ys, [0, 1])
    assert (curve.style.start, curve.style.end) == (0, 2 * math.pi)
    assert doc.animation_duration is None          # rien ne bouge sans point mobile


def test_proprietes():
    doc = parse_document(
        "g = 9.81\n"
        "b(t) = [5t, 10t - g/2 t^2]\n"
        "trace(b {début: 0, fin: 20/g, mobile: oui, couleur: rouge})\n"
        "c(t) = [cos(t), sin(t)]\n"
        "trace(c {ombres: oui, fin: π})\n"
    )
    assert doc.errors == []
    b, c = doc.curves
    assert b.style.mobile and not b.style.shadows and b.style.end == pytest.approx(20 / 9.81)
    assert c.style.shadows and c.style.mobile and c.style.end == pytest.approx(math.pi)
    assert doc.animation_duration == pytest.approx(math.pi)   # la plus longue boucle


def test_vecteur_vitesse():
    doc = parse_document("c(t) = [cos(t), sin(t)]\ntrace(c')\n")
    assert doc.errors == [] and doc.curves[0].label == "c'(t)"
    xs, ys = doc.curves[0].expression.evaluate_xy(np.array([0.0]))
    assert np.allclose([xs[0], ys[0]], [0, 1])


@pytest.mark.parametrize("text, line, message, mark", [
    ("s(t) = 3\n", 1, "elle rend un point [x, y]", "3"),
    ("m(t) = [1, 2; 3, 4]\n", 1, "pas une matrice 2×2", "[1, 2; 3, 4]"),
    ("p(t, x) = x t\n", 1, "(t) pour une courbe paramétrée", "t"),
    ("f(x) = x\ntrace(f {mobile: oui})\n", 2, "ne s'applique qu'aux courbes paramétrées", "mobile"),
    ("c(t) = [t, t]\ntrace(c {début: 3, fin: 1})\n", 2, "début (3) doit être avant fin (1)", "c"),
    ("c(t) = [t, t]\ntrace(c {fin: k})\n", 2, "fin : une valeur de t", "k"),
    ("c(t) = [t, t]\ntrace(c {mobile: peut-être})\n", 2, "mobile : oui ou non", "peut-être"),
    ("c(t) = [t, t]\ntrace(c {durée: 3})\n", 2, "réglez début et fin", "durée"),
    ("R(x) = [x, 0; 0, x]\ntrace(R)\n", 2, "ne se dessine pas", "R"),
])
def test_erreurs(text, line, message, mark):
    messages, marks = errors(text)
    assert message in messages[line], messages
    assert marks[line] == mark


def test_dessin_point_mobile_et_ombres(qapp, tmp_path):
    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    window = MainWindow(settings=settings, draft_path=tmp_path / "draft.graph")
    window._set_text("c(t) = [cos(t), sin(t)]\ntrace(c {ombres: oui})\n", None)
    plot = window.plot2d
    func, item = plot._curves[0]
    xs, ys = item.getData()
    assert np.allclose(xs ** 2 + ys ** 2, 1)                       # le cercle entier
    assert plot.getViewBox().state["aspectLocked"]                # repère orthonormé
    plot.set_time(math.pi / 2)
    _, point, (vertical, horizontal, feet), arrow = plot._mobiles[0]
    assert arrow is None   # pas de flèche sans « vitesse: oui »
    px, py = point.getData()
    assert np.allclose([px[0], py[0]], [0, 1], atol=1e-9)        # un quart de tour
    assert np.allclose(feet.getData()[1], [0, 1])                  # ombres : (x, 0) et (0, y)
    plot.set_time(2 * math.pi + math.pi)                           # la boucle recommence
    px, py = point.getData()
    assert np.allclose([px[0], py[0]], [-1, 0], atol=1e-9)
    assert window.animation.isVisible() or not window.isVisible()

    window.cell.editor.setPlainText("f(x) = x\ntrace(f)")   # la même cellule, redessinée
    window.redraw()
    assert not plot.getViewBox().state["aspectLocked"] and plot._mobiles == []
    window.deleteLater()


def test_animation_duree_globale():
    base = "c(t) = [cos(t), sin(t)]\nd(t) = [2cos(t), 2sin(t)]\n"
    trace = "trace(c {mobile: oui, fin: 3}, d {mobile: oui, fin: 5})\n"
    assert parse_document(base + trace).animation_duration == 5
    doc = parse_document(base + "n = 4\nanimation {durée: n * 10}\n" + trace)
    assert doc.errors == [] and doc.animation_duration == 40
    # sans rien d'animé, pas de barre de lecture
    assert parse_document("animation {durée: 60}\n").animation_duration is None
    # s'applique aussi aux courbes animées (x, t)
    doc = parse_document("p(x, t) = sin(x - t)\ntrace(p {durée: 4})\nanimation {durée: 2π}\n")
    assert doc.animation_duration == pytest.approx(2 * math.pi)


def test_animation_erreurs():
    _, spans = errors("animation {vitesse: 2}\n")
    assert list(spans.values()) == ["vitesse"]
    msgs, spans = errors("animation {durée: -1}\n")
    assert "entre 0 et" in msgs[1] and spans[1] == "-1"
    msgs, spans = errors("animation {durée: x}\n")
    assert spans[1] == "x"
    msgs, _ = errors("animation(durée: 3)\n")
    assert "animation {durée: 60}" in msgs[1]
    msgs, _ = errors("animation = 3\n")
    assert msgs


def test_lettre_variante_refusee():
    # ϖ (variante de π) était lu comme π : « b = ϖ + 1 » donnait 1 + π.
    msgs, spans = errors("ϖ = 2\n")
    assert "variante de « π »" in msgs[1] and spans[1] == "ϖ"
    msgs, spans = errors("b = ϖ + 1\n")
    assert "variante" in msgs[1] and spans[1] == "ϖ"
    msgs, spans = errors("a = 2\nc(t) = [cos(t + ϕ), a]\n")
    assert "variante de « φ »" in msgs[2] and spans[2] == "ϕ"
    assert parse_document("φ = 2\nb = φ + 1\naffiche(b)\n").outputs == [(3, "3")]


def test_vecteur_vitesse(qapp, tmp_path):
    doc = parse_document("b(t) = [5t, 10t - 4.9 t^2]\ntrace(b {vitesse: 0.5, fin: 2})\n"
                         "c(t) = [cos(t), sin(t)]\ntrace(c {vitesse: oui})\n")
    assert doc.errors == []
    b, c = doc.curves
    assert b.style.velocity == 0.5 and b.style.mobile and c.style.velocity == 1
    vx, vy = b.expression.evaluate_velocity(np.array([0.0, 1.0]))
    assert np.allclose(vx, [5, 5]) and np.allclose(vy, [10, 0.2])
    window = MainWindow(settings=QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat),
                        draft_path=tmp_path / "d.graph")
    window._set_text("c(t) = [2cos(t), 2sin(t)]\ntrace(c {vitesse: oui})\n", None)
    window.plot2d.set_time(math.pi / 2)
    (_, _, _, arrow), = window.plot2d._mobiles
    xs, ys = arrow.getData()
    # au sommet du cercle (0, 2), la vitesse est [-2, 0] : flèche de (0, 2) vers (-2, 2)
    assert np.allclose([xs[0], ys[0], xs[1], ys[1]], [0, 2, -2, 2], atol=1e-9)
    assert arrow.name() == "c'(t) : la vitesse"
    window.close()


def test_vitesse_erreurs():
    msgs, spans = errors("f(x) = x\ntrace(f {vitesse: oui})\n")
    assert "courbes paramétrées" in msgs[2] and spans[2] == "vitesse"
    msgs, spans = errors("c(t) = [t, t]\ntrace(c {vitesse: -1})\n")
    assert "échelle positive" in msgs[2] and spans[2] == "-1"
    msgs, spans = errors("c(t) = [t, t]\ntrace(c {vitesse: vite})\n")
    assert "oui, non, ou l'échelle" in msgs[2]
    assert parse_document("c(t) = [t, t]\ntrace(c {vitesse: non})\n").curves[0].style.velocity == 0
