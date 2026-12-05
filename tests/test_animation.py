"""Courbes animées f(x, t) : langage, propriété durée, barre d'animation, vue 2D."""

import numpy as np
import pytest
from PySide6.QtWidgets import QApplication

from grapher.animation import AnimationBar, wrap_time
from grapher.document import DEFAULT_DURATION, parse_document
from grapher.plot2d import Plot2D

WAVE = (
    "A = 1\nλ = 2π\nf = 0.5\nφ = 0\n"
    "p(x, t) = A * sin(2π * (x / λ - f * t) + φ)\n"
    "base(x) = sin(x)\n"
    "trace(base, p {durée: 4})\n"
)


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def test_onde_progressive():
    doc = parse_document(WAVE)
    assert doc.errors == []
    p = next(f for f in doc.curves if f.name == "p")
    assert p.expression.is_animated and not p.expression.is_surface
    assert p.label == "p(x, t)"
    x = np.array([0.0, 1.0])
    for t in (0.0, 0.5, 3.0):
        np.testing.assert_allclose(p.expression.evaluate(x, t=t), np.sin(x - np.pi * t))
    assert doc.animation_duration == 4
    assert doc.describe("p") == "p(x, t) = sin(pi*(-t + x/pi))"
    assert doc.describe("f") == "f = 0.5"     # et non 0.500000000000000


def test_duree_par_defaut_et_la_plus_longue():
    doc = parse_document("a(x, t) = x t\nb(x, t) = x + t\ntrace(a, b {durée: 25})\n")
    assert doc.animation_duration == 25
    doc = parse_document("a(x, t) = x t\ntrace(a)\n")
    assert doc.animation_duration == DEFAULT_DURATION
    doc = parse_document("a(x) = x\ntrace(a)\n")
    assert doc.animation_duration is None          # rien à animer


def test_derivee_par_rapport_au_temps():
    doc = parse_document("p(x, t) = sin(x - 2t)\nv(x, t) = derive(p(x, t), t)\ntrace(v)\n")
    assert doc.errors == []
    v = doc.curves[0]
    np.testing.assert_allclose(v.expression.evaluate(np.array([0.0]), t=0.0), [-2.0])


def test_erreurs_avec_t():
    doc = parse_document(
        "t = 2\n"                          # 1 : t ne reçoit pas de valeur
        "a(x) = x\n"
        "trace(a {durée: 5})\n"            # 3 : durée sur une courbe fixe
        "p(x, t) = x t\n"
        "trace(p {durée: -1})\n"           # 5 : durée invalide
        "q(x) = p'(x)\n"                   # 6 : prime sur (x, t)
        "s(x, y, t) = x\n"                 # 7 : trois variables
        "c = t + 1\n"                      # 8 : variable qui dépend de t
    )
    messages = dict(doc.errors)
    assert "variable du temps" in messages[1]
    assert "courbes animées" in messages[3]
    assert "entre 0 et 3600" in messages[5]
    assert "derive(p(x, t), x)" in messages[6]
    assert "(x, t) pour une courbe animée" in messages[7]
    assert "c(x, t) = t + 1" in messages[8]


def test_wrap_time():
    assert wrap_time(12.5, 10) == pytest.approx(2.5)
    assert wrap_time(3, 10) == 3
    assert wrap_time(5, 0) == 0


def test_barre_d_animation(qapp):
    bar = AnimationBar()
    times = []
    bar.timeChanged.connect(times.append)

    bar.set_duration(None)
    assert bar.isHidden() and not bar.playing

    bar.set_duration(8)                    # une animation apparaît : elle démarre
    assert not bar.isHidden() and bar.playing and bar.time == 0

    bar.pause()
    bar.set_time(3)
    assert times[-1] == 3 and "3.00 / 8" in bar.label.text()
    assert bar.slider.value() == round(3 / 8 * 1000)

    bar.set_duration(8)                    # le texte change : instant et pause conservés
    assert bar.time == 3 and not bar.playing
    bar.set_duration(2)                    # durée plus courte : t ramené dans la boucle
    assert bar.time == pytest.approx(1)

    bar.slider.setValue(500)               # glisser le curseur : milieu de la boucle
    assert bar.time == pytest.approx(1)

    bar.set_duration(None)
    assert bar.isHidden() and not bar.playing
    bar.deleteLater()


def test_vue_2d_suit_le_temps(qapp):
    doc = parse_document(WAVE)
    plot = Plot2D()
    plot.set_functions(doc.curves)
    base_item = dict((f.name, item) for f, item in plot._curves)["base"]
    p_item = dict((f.name, item) for f, item in plot._curves)["p"]
    base_before = base_item.getData()[1].copy()

    plot.set_time(0.5)
    x, y = p_item.getData()
    np.testing.assert_allclose(y, np.sin(x - np.pi * 0.5), atol=1e-9)
    np.testing.assert_array_equal(base_item.getData()[1], base_before)   # courbe fixe intacte
    plot.deleteLater()
