"""Fonctions vues comme des vecteurs : echantillon, derivee_seconde, diagonale, tracé."""
import numpy as np
import pytest
import sympy as sp

from grapher.document import parse_document
from grapher.expression import format_value


def outputs(source):
    doc = parse_document(source)
    assert doc.errors == [], doc.errors
    return [text for _, text in doc.outputs]


def test_echantillon_points_interieurs():
    assert outputs("affiche(echantillon(x^2, x, 0, 1, 4))") == ["[0.04; 0.16; 0.36; 0.64]"]


def test_derivee_seconde_pas_1():
    assert outputs("affiche(derivee_seconde(3, 0, 4))") == ["[-2, 1, 0; 1, -2, 1; 0, 1, -2]"]


def test_sinus_vecteur_propre():
    doc = parse_document("v = echantillon(sin(x), x, 0, pi, 40)\nD = derivee_seconde(40, 0, pi)\n"
                         "w = D v + v\naffiche(norme(w) / norme(v))")
    assert doc.errors == [] and float(doc.outputs[0][1].split()[0]) < 1e-3


def test_corde_valeurs_propres_carres():
    doc = parse_document("D = derivee_seconde(60, 0, pi)\nvp = valeurs_propres(-D)\n"
                         "affiche(vp[1], vp[2], vp[3])")
    assert doc.errors == []
    assert np.allclose([float(v) for v in doc.outputs[0][1].split()], [1, 4, 9], rtol=0.01)


def test_produit_scalaire_integrale():
    doc = parse_document("n = 200\nf = echantillon(sin(x), x, 0, 2pi, n)\n"
                         "g = echantillon(cos(x), x, 0, 2pi, n)\n"
                         "affiche(format(scalaire(f, g) 2pi/(n + 1) {décimales: 4}))\n"
                         "affiche(format(scalaire(f, f) 2pi/(n + 1) {décimales: 4}))")
    assert doc.errors == [] and [t for _, t in doc.outputs] == ["0,0000", "3,1416"]


def test_diagonale_multiplie():
    assert outputs("X = diagonale(echantillon(x, x, 0, 1, 4))\n"
                   "affiche(X echantillon(x^2, x, 0, 1, 4))") == ["[0.008; 0.064; 0.216; 0.512]"]


def test_trace_en_courbe():
    doc = parse_document("v = echantillon(sin(x), x, 0, pi, 9)\ntrace(v {intervalle: 0 à pi})")
    assert doc.errors == []
    (func,) = doc.displayed()
    assert func.label == "v (9 points)" and func.style.domain == (0.0, np.pi)
    xs = np.pi * np.arange(1, 10) / 10
    assert np.allclose(func.expression.evaluate(xs), np.sin(xs))


def test_fleches_inchangees_jusqu_a_3():
    doc = parse_document("u = [1; 2]\ntrace(u)")
    assert doc.errors == [] and doc.displayed()[0].style.vector


@pytest.mark.parametrize("source, message", [
    ("v = echantillon(sin(x), x, 0, pi, 9)\ntrace(v)", "intervalle"),
    ("affiche(echantillon(sin(x), x, 0, pi, 1))", "de 2 à 500"),
    ("affiche(echantillon(sin(x), x, pi, 0, 5))", "la première plus petite"),
    ("affiche(echantillon(1/x, x, -1, 1, 3))", "pas de valeur en x = 0"),
    ("affiche(echantillon(sin(x)))", "écrivez echantillon"),
    ("affiche(derivee_seconde(5))", "écrivez derivee_seconde"),
])
def test_erreurs(source, message):
    doc = parse_document(source)
    assert doc.errors and message in doc.errors[0][1], doc.errors


def test_grande_matrice_abregee():
    text = format_value(sp.ImmutableMatrix(20, 1, lambda i, j: i))
    assert text == "[0; 1; 2; …; 18; 19] (20 nombres)"


def test_style_batons():
    doc = parse_document("v = [1; 0; 0.5]\nw = [1; 0; 0.5; 0.2]\n"
                         "trace(w {intervalle: 0 à 5, style: bâtons})")
    assert doc.errors == [] and doc.displayed()[0].style.stems
    doc = parse_document("f(x) = x\ntrace(f {style: bâtons})")
    assert "pour un vecteur tracé" in doc.errors[0][1]


def test_etape_qr_et_simplifie():
    doc = parse_document("A = [2, 1; 1, 2]\nB = etape_qr(etape_qr(etape_qr(etape_qr(A))))\n"
                         "affiche(format(B[1, 1] {décimales: 2}), format(B[2, 2] {décimales: 2}))\n"
                         "affiche(simplifie(sin(x)^2 + cos(x)^2))")
    assert doc.errors == [] and doc.outputs == [(3, "3,00 1,00"), (4, "1")]
    assert parse_document("affiche(etape_qr([1, 2, 3]))").errors
