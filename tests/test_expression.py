import numpy as np
import pytest

from grapher.expression import ExpressionError, parse


def test_courbe_simple():
    f = parse("sin(x)")
    assert not f.is_surface
    x = np.array([0.0, np.pi / 2])
    np.testing.assert_allclose(f.evaluate(x), [0.0, 1.0], atol=1e-12)


@pytest.mark.parametrize("text", ["y = x^2", "y=x**2", "x x"])
def test_syntaxes_equivalentes(text):
    np.testing.assert_allclose(parse(text).evaluate(np.array([3.0])), [9.0])


def test_multiplication_implicite():
    np.testing.assert_allclose(parse("2x + 3 sin(0)").evaluate(np.array([4.0])), [8.0])


def test_constante_diffusee():
    assert parse("5").evaluate(np.zeros(4)).shape == (4,)


def test_points_non_definis_en_nan():
    y = parse("log(x)").evaluate(np.array([-1.0, 0.0, 1.0]))
    assert np.isnan(y[0]) and np.isnan(y[1]) and y[2] == 0.0
    assert np.isnan(parse("1/x").evaluate(np.array([0.0])))[0]
    assert np.isnan(parse("sqrt(x)").evaluate(np.array([-4.0])))[0]


def test_surface():
    f = parse("sin(x) * cos(y)")
    assert f.is_surface
    xx, yy = np.meshgrid([0.0, np.pi / 2], [0.0], indexing="ij")
    np.testing.assert_allclose(f.evaluate(xx, yy), [[0.0], [1.0]], atol=1e-12)


def test_surface_constante_avec_z():
    f = parse("z = 1")
    assert f.is_surface
    assert f.evaluate(np.zeros((3, 3)), np.zeros((3, 3))).shape == (3, 3)


def test_fonction_inconnue_nommee():
    with pytest.raises(ExpressionError, match="fonction inconnue : foo"):
        parse("2 foo(x)")
    np.testing.assert_allclose(parse("x(x+1)").evaluate(np.array([2.0])), [6.0])


def test_variables_declarees():
    assert parse("1", variables=("x", "y")).is_surface
    with pytest.raises(ExpressionError, match="variable inconnue : y"):
        parse("x + y", variables=("x",))


@pytest.mark.parametrize("text", ["", "sin(", "x + t", "w = x", "y =", "foo(x)"])
def test_erreurs(text):
    with pytest.raises(ExpressionError):
        parse(text)
