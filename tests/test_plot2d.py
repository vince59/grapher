import numpy as np
import pytest

from grapher.plot2d import format_coord, nearest_point, readable_heights

XS = np.linspace(-10, 10, 2001)


def test_aimant_choisit_la_courbe_la_plus_proche():
    curves = [(XS, np.sin(XS)), (XS, np.cos(XS))]
    # En x = 0 : sin vaut 0, cos vaut 1. Souris à y = 0.8 -> cos.
    index, x, y = nearest_point(curves, 0.0, 0.8, px=0.02, py=0.02)
    assert index == 1 and x == pytest.approx(0) and y == pytest.approx(1)
    index, *_ = nearest_point(curves, 0.0, 0.2, px=0.02, py=0.02)
    assert index == 0


def test_aimant_courbe_raide():
    # Pour une courbe très pentue, le point le plus proche à l'écran n'est
    # pas à la verticale de la souris : on mesure la distance en pixels.
    curves = [(XS, 100 * XS)]
    _, x, y = nearest_point(curves, 0.5, 0.0, px=0.02, py=0.02)
    assert abs(x) < 0.01 and abs(y) < 1


def test_aimant_ignore_les_trous():
    ys = np.where(XS > 0, np.log(np.where(XS > 0, XS, 1)), np.nan)
    _, x, _ = nearest_point([(XS, ys)], -5.0, 0.0, px=0.02, py=0.02)
    assert x > 0


def test_aimant_sans_courbe():
    assert nearest_point([], 0, 0, 1, 1) is None
    assert nearest_point([(XS, np.full_like(XS, np.nan))], 0, 0, 1, 1) is None


@pytest.mark.parametrize(
    ("value", "pixel", "expected"),
    [
        (1.2345678, 0.01, "1.23"),      # un pixel = 0,01 -> 2 décimales
        (1.2345678, 0.0105, "1.23"),
        (1.2345678, 0.5, "1.2"),
        (1234.5678, 3.0, "1235"),       # zoom arrière : entier
        (-0.0001, 0.01, "0"),           # pas de « -0.00 »
        (3.14159, 0.0, "3.142"),
    ],
)
def test_format_coord(value, pixel, expected):
    assert format_coord(value, pixel) == expected


def test_hauteurs_lisibles():
    def heights(y):
        return readable_heights(np.array(y, dtype=float), 20)

    # Les creux (-2,25) et la bosse (4) remplissent la vue, pas p(10) = 9504.
    bottom, top = heights(XS**4 - 5 * XS**2 + 4)
    assert -6 < bottom < -2.25 and 4 < top < 8
    even = np.linspace(-10, 10, 2000)   # le sommet tombe entre deux points égaux
    assert heights(even**4 - 5 * even**2 + 4)[1] < 8
    bottom, top = heights(np.exp(XS))   # pas écrasée sur l'axe
    assert bottom < 1 and 5 < top < 20
    # Rien à corriger : la courbe entière.
    assert heights(np.sin(XS)) == pytest.approx((-1, 1), abs=0.01)
    assert heights(XS**2)[1] > 90
    assert heights(1000 * XS)[1] > 9000
    assert heights(1000 * np.exp(-XS**2))[1] > 900   # une bosse étroite reste entière
    assert heights(np.full_like(XS, 3.0)) == (3, 3)
    assert heights(np.full_like(XS, np.nan)) is None
