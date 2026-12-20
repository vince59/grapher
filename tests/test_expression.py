import numpy as np
import pytest

from grapher.expression import ExpressionError, format_formula, parse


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


@pytest.mark.parametrize("text, value", [
    ("5!", 120), ("0!", 1), ("(3!)!", 720), ("2*3!", 12), ("3!^2", 36), ("5! / (2! 3!)", 10),
])
def test_factorielle(text, value):
    np.testing.assert_allclose(parse(text).evaluate(np.zeros(2)), [value, value])


def test_factorielle_d_une_variable():
    # x! = Γ(x + 1) : défini pour les réels, sauf aux entiers négatifs.
    y = parse("x!").evaluate(np.array([4.0, 0.5, -0.5, -1.0]))
    np.testing.assert_allclose(y[:3], [24.0, np.sqrt(np.pi) / 2, np.sqrt(np.pi)])
    assert np.isnan(y[3])


@pytest.mark.parametrize("text, span", [("3!!", (1, 3)), ("(x! !)", (2, 5))])
def test_double_point_d_exclamation_refuse(text, span):
    with pytest.raises(ExpressionError, match=r"\(3!\)!") as info:
        parse(text)
    assert info.value.span == span


def test_fonction_factorielle():
    np.testing.assert_allclose(parse("factorielle(5) + 3!").evaluate(np.zeros(1)), [126])
    assert format_formula(parse("x!").expr) == "factorielle(x)"
