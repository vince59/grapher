"""« lettres a, b » : des lettres sans valeur, pour le calcul formel."""
import numpy as np
import pytest

from grapher.cahier import evaluate_shared
from grapher.document import parse_document
from grapher.editor import classify_line
from grapher.notation import line_latex


def _outputs(code: str) -> list[str]:
    doc = parse_document(code)
    assert doc.errors == [], doc.errors
    return [text for _, text in doc.outputs]


@pytest.mark.parametrize("formula, result", [
    ("developpe((a + b)^2)", "a^2 + 2a*b + b^2"),
    ("factorise(a^2 - b^2)", "(a - b)(a + b)"),
    ("simplifie((a^2 - b^2)/(a - b))", "a + b"),
    ("derive(a^3, a)", "3a^2"),
    ("primitive(a x^2, x)", "a*x^3/3"),
    ("primitive(exp(a x), x)", "exp(a*x)/a"),          # le cas général, pas « si a = 0 »
    ("integrale(x, x, 0, a)", "a^2/2"),
    ("limite(((x + a)^2 - x^2)/a, a, 0)", "2x"),
    ("det([a, b; b, a])", "a^2 - b^2"),
    ("somme(a^2, a, 1, 10)", "385"),                    # la lettre sert de compteur
    ("racine(a^2)", "abs(a)"),
    ("a", "a"),
])
def test_calcul_formel(formula, result):
    assert _outputs(f"lettres a, b\naffiche({formula})") == [result]


def test_fonctions_et_variables_a_lettres():
    code = ("lettres a, b, c\nf(x) = a x^2 + b x + c\nd = b^2 - 4a c\n"
            "affiche(f)\naffiche(f')\naffiche(f(2))\naffiche(d)")
    assert _outputs(code) == ["f(x) = a*x^2 + b*x + c", "f'(x) = 2a*x + b", "4a + 2b + c",
                              "-4a*c + b^2"]
    doc = parse_document(code)
    assert doc.describe("a") == "a : une lettre sans valeur"
    assert doc.describe("d") == "d = -4a*c + b^2"


def test_donner_une_valeur():
    """Au-dessus de « a = 3 » la lettre reste ; en dessous, tout prend la valeur."""
    code = ("lettres a\nf(x) = a x^2\nd = 2a\naffiche(f(2), d)\na = 3\naffiche(f(2), d, a)\n"
            "trace(f, f')")
    assert _outputs(code) == ["4a 2a", "12 6 3"]
    f, slope = parse_document(code).traced
    np.testing.assert_allclose(f.expression.evaluate(np.array([0.0, 2.0])), [0, 12])
    np.testing.assert_allclose(slope.expression.evaluate(np.array([1.0])), [6])


def test_valeur_d_une_courbe_parametree_et_polaire():
    doc = parse_document("lettres a\nc(t) = [a cos(t), sin(t)]\nr(θ) = a\na = 2\ntrace(c, r)")
    assert doc.errors == []
    for curve in doc.traced:
        x, _ = curve.expression.evaluate_xy(np.array([0.0]))
        np.testing.assert_allclose(x, [2])


@pytest.mark.parametrize("code, message", [
    ("lettres a\nf(x) = a x\ntrace(f)", "« f » contient a, une lettre sans valeur"),
    ("lettres a\ntrace(a)", "« a » est une lettre sans valeur"),
    ("lettres a\ny'(x) = a y(x)\ny(0) = 1", "donnez d'abord une valeur à a"),
    ("lettres a\naffiche(racines(x^2 - a, x))", "donnez-lui en une, ex. a = 2"),
    ("lettres a\naffiche(format(a {décimales: 2}))", "format s'applique à un nombre"),
    ("lettres a\nf(x) = 1/a\na = 0", "avec a = 0, « f » n'a plus de valeur"),
    ("a = 2\nlettres a", "« a » est déjà définie"),
    ("lettres x", "se calcule déjà sans valeur"),
    ("lettres e", "constante prédéfinie"),
    ("lettres 3a", "n'est pas un nom"),
    ("affiche(a + b)", "variable inconnue : a, b (pour un calcul avec des lettres sans valeur, "
                       "écrivez au-dessus : lettres a, b)"),
    ("affiche(lettres a)", "variable inconnue"),
])
def test_erreurs(code, message):
    assert any(message in error for _, error in parse_document(code).errors)


def test_une_faute_de_frappe_reste_signalee():
    doc = parse_document("vitesse = 3\naffiche(vitese)")
    assert doc.errors == [(2, "affiche : variable inconnue : vitese")]


def test_cahier():
    """Les lettres servent dans les cellules du dessous, et peuvent y redevenir libres."""
    doc, _ = evaluate_shared(["lettres a, b\n"], "affiche(developpe((a - b)^2))")
    assert doc.errors == [] and doc.outputs == [(1, "a^2 - 2a*b + b^2")]
    doc, _ = evaluate_shared(["a = 3\n"], "lettres a\naffiche(a + 1)")
    assert doc.errors == [] and doc.outputs == [(2, "a + 1")]


def test_format_par_defaut_n_empeche_pas_les_formules():
    assert _outputs("format {décimales: 2}\nlettres a\naffiche(developpe((a + 1)^2))") \
        == ["a^2 + 2a + 1"]


def test_affichage():
    doc = parse_document("lettres a, b\naffiche(developpe((a + b)^2))")
    assert doc.output_latex[2] == "{a}^{2} + 2a \\, b + {b}^{2}"     # pas de × entre a et b
    assert line_latex("lettres a, b") == r"\text{lettres} \; a, b"
    spans = classify_line("lettres a, b")
    assert (0, 7, "keyword") in spans and (8, 1, "uservar") in spans


def test_mot_inconnu_jamais_lu_lettre_par_lettre():
    """Même quand s et v sont des lettres : vitese n'est pas v × i × t × e × s × e."""
    doc = parse_document("lettres s, v\naffiche(vitese)")
    assert doc.errors == [(2, "affiche : variable inconnue : vitese")]
    assert _outputs("lettres a, b\naffiche(ab + ab)") == ["2a*b"]     # ab : a × b
