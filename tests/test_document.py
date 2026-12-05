import numpy as np

from grapher.app import EXAMPLE
from grapher.document import comment_start, parse_document


def test_exemple_par_defaut_sans_erreur():
    doc = parse_document(EXAMPLE)
    assert doc.errors == []
    assert [f.label for f in doc.curves] == ["f(x)", "g(x)"]
    assert [f.label for f in doc.surfaces] == ["h(x, y)"]


def test_proprietes():
    doc = parse_document(
        "f(x) = sin(x)\n"
        "    Couleur: rouge\n"
        "    épaisseur: 3,5\n"
        "    style: Pointillés\n"
        "g(x, y) = x y\n"
        "    couleur: #00ff00\n"
    )
    assert doc.errors == []
    f, g = doc.functions
    assert (f.style.color, f.style.width, f.style.line) == ("#d62728", 3.5, "pointilles")
    assert g.style.color == "#00ff00"


def test_commentaires():
    doc = parse_document("# titre\nf(x) = sin(x)   # commentaire\n")
    assert doc.errors == []
    assert [f.label for f in doc.functions] == ["f(x)"]


def test_formules_sans_nom_refusees_avec_suggestion():
    doc = parse_document("sin(x) / x\ny = 2x + 1\nz = x * y\nsqrt(x^2 + y^2)\na = b = c\n")
    messages = dict(doc.errors)
    assert messages[1] == "donnez un nom à la fonction : f(x) = sin(x) / x"
    assert messages[2] == "donnez un nom à la fonction : f(x) = 2x + 1"
    assert messages[3] == "donnez un nom à la fonction : f(x, y) = x * y"
    assert messages[4] == "donnez un nom à la fonction : f(x, y) = sqrt(x^2 + y^2)"
    assert "ligne non reconnue" in messages[5]
    assert doc.functions == []


def test_trace_choisit_et_ordonne():
    doc = parse_document(
        "f(x) = sin(x)\n"
        "g(x) = cos(x)\n"
        "s(x, y) = f(x) * g(y)       # surface construite à partir de f et g\n"
        "    couleur: orange\n"
        "\n"
        "trace(g,f , s)\n"
    )
    assert doc.errors == []
    assert [f.name for f in doc.traced] == ["g", "f", "s"]
    assert [f.label for f in doc.curves] == ["g(x)", "f(x)"]   # ordre de trace
    assert [f.label for f in doc.surfaces] == ["s(x, y)"]


def test_exemple_de_l_utilisateur():
    doc = parse_document(
        "f(x) = sin(x)\ng(x) = cos(x)\n"
        "s(x, y) = f(x) * g(y)       # surface construite à partir de f et g\n"
        "    couleur: orange\n\ntrace(f,s)\n"
    )
    assert doc.errors == []
    assert [f.name for f in doc.curves] == ["f"]
    assert [f.name for f in doc.surfaces] == ["s"]


def test_trace_en_haut_et_sur_plusieurs_lignes():
    doc = parse_document("trace(h)\nf(x) = x\ng(x) = 2x\nh(x) = 3x\ntrace(f)\n")
    assert doc.errors == []
    assert [f.name for f in doc.curves] == ["h", "f"]


def test_trace_l_emporte_sur_visible():
    doc = parse_document("f(x) = x\n    visible: non\ng(x) = 2x\ntrace(f)\n")
    assert [f.name for f in doc.curves] == ["f"]


def test_erreurs_de_trace():
    doc = parse_document(
        "f(x) = x\n"
        "g(x) = sin(\n"                  # 2
        "trace(f, k, g, f, f(x))\n"      # 3 : k inconnue, g en erreur, f en double, f(x)
        "    couleur: rouge\n"           # 4 : propriété sous trace
        "trace()\n"                      # 5
        "trace(x) = x\n"                 # 6 : nom réservé
    )
    messages = [m for n, m in doc.errors if n == 3]
    assert any("« k » n'est pas définie" in m for m in messages)
    assert any("« g » est en erreur (ligne 2)" in m for m in messages)
    assert any("« f » est déjà cité" in m for m in messages)
    assert any("pas trace(f(x))" in m for m in messages)
    other = dict((n, m) for n, m in doc.errors if n != 3)
    assert "sous trace" in other[4]
    assert "au moins une fonction" in other[5]
    assert "réservé" in other[6]
    assert [n for n, _ in doc.errors] == sorted(n for n, _ in doc.errors)
    assert [f.name for f in doc.curves] == ["f"]   # les noms valides restent tracés


def test_erreurs_avec_numero_de_ligne():
    doc = parse_document(
        "    couleur: rouge\n"   # 1 : pas de fonction au-dessus
        "f(x) = sin(\n"           # 2 : formule invalide
        "    couleur: rouge\n"    # 3 : ignorée (fonction en erreur)
        "g(t) = t\n"              # 4 : variable non acceptée
        "h(x) = x\n"
        "    couleur: chartreuse-fluo\n"  # 6
        "    palette: plasma\n"           # 7 : palette sur une courbe
        "    taille: 2\n"                 # 8
        "h(x) = 2x\n"                     # 9 : déjà définie
        "sin(x) = x\n"                    # 10 : nom réservé
    )
    assert [n for n, _ in doc.errors] == [1, 2, 4, 6, 7, 8, 9, 10]
    assert [f.label for f in doc.functions] == ["h(x)"]


def _values(doc, label, x):
    func = next(f for f in doc.functions if f.label == label)
    return func.expression.evaluate(np.asarray(x, dtype=float))


def test_composition_de_fonctions():
    doc = parse_document(
        "f(x) = sin(x)\n"
        "g(x) = cos(x)\n"
        "h(x) = f(x)+g(x)\n"
        "k(x) = 2 f(2x) - h(x)^2\n"
    )
    assert doc.errors == []
    x = np.array([0.0, 0.7])
    np.testing.assert_allclose(_values(doc, "h(x)", x), np.sin(x) + np.cos(x))
    np.testing.assert_allclose(_values(doc, "k(x)", x),
                               2 * np.sin(2 * x) - (np.sin(x) + np.cos(x)) ** 2)
    assert doc.names == {"f", "g", "h", "k"}


def test_composition_2d_vers_3d():
    doc = parse_document("f(x) = x^2\ns(x, y) = f(x) + f(y)\nd(x) = s(x, 2x)\n")
    assert doc.errors == []
    assert [f.label for f in doc.surfaces] == ["s(x, y)"]
    np.testing.assert_allclose(_values(doc, "d(x)", [1.0]), [5.0])


def test_erreurs_de_composition():
    doc = parse_document(
        "a(x) = b(x)\n"          # 1 : b définie plus bas
        "b(x) = x\n"
        "c(x) = c(x) + 1\n"      # 3 : récursion
        "d(x) = sin(\n"          # 4
        "e2(x) = d(x)\n"         # 5 : d est en erreur
        "f(x) = b(x, x)\n"       # 6 : mauvais nombre d'arguments
        "pi(x) = x\n"            # 7 : nom réservé
    )
    messages = dict(doc.errors)
    assert "définie plus bas (ligne 2)" in messages[1]
    assert "elle-même" in messages[3]
    assert "en erreur (ligne 4)" in messages[5]
    assert "b attend 1 argument" in messages[6]
    assert "réservé" in messages[7]
    assert sorted(messages) == [1, 3, 4, 5, 6, 7]


def test_fonction_masquee():
    doc = parse_document("f(x) = sin(x)\n    visible: non\ng(x) = 2 f(x)\n")
    assert doc.errors == []
    assert [f.label for f in doc.curves] == ["g(x)"]


def test_derivees_notation_prime():
    doc = parse_document(
        "f(x) = x^3 / 4 - 3x\n"
        "fp(x) = f'(x)\n"
        "fs(x) = f''(x)\n"
        "t(x) = f(1) + f'(1) (x - 1)\n"     # tangente en 1
    )
    assert doc.errors == []
    x = np.array([-1.0, 0.5, 2.0])
    np.testing.assert_allclose(_values(doc, "fp(x)", x), 3 * x**2 / 4 - 3)
    np.testing.assert_allclose(_values(doc, "fs(x)", x), 1.5 * x)
    np.testing.assert_allclose(_values(doc, "t(x)", x), -2.75 - 2.25 * (x - 1))


def test_derive_et_derivees_partielles():
    doc = parse_document(
        "g(x) = derive(x^2 sin(x), x)\n"
        "s(x, y) = x^2 y^3\n"
        "sx(x, y) = derive(s(x, y), x)\n"
        "sxy(x, y) = derive(s(x, y), x, y)\n"
        "f(x) = x^4\n"
        "h(x) = derive(f(x), x, 2)\n"
    )
    assert doc.errors == []
    x = np.array([0.5, 2.0])
    np.testing.assert_allclose(_values(doc, "g(x)", x), 2 * x * np.sin(x) + x**2 * np.cos(x))
    np.testing.assert_allclose(_values(doc, "h(x)", x), 12 * x**2)
    sx = next(f for f in doc.functions if f.name == "sx")
    sxy = next(f for f in doc.functions if f.name == "sxy")
    np.testing.assert_allclose(sx.expression.evaluate(x, x), 2 * x * x**3)
    np.testing.assert_allclose(sxy.expression.evaluate(x, x), 6 * x * x**2)


def test_derivees_non_derivables_partout():
    doc = parse_document("a(x) = abs(x)\nda(x) = a'(x)\nfl(x) = floor(x)\ndfl(x) = fl'(x)\n")
    assert doc.errors == []
    np.testing.assert_allclose(_values(doc, "da(x)", [-2.0, 3.0]), [-1.0, 1.0])
    np.testing.assert_allclose(_values(doc, "dfl(x)", [-2.5, 3.5]), [0.0, 0.0])


def test_trace_de_derivees():
    doc = parse_document("f(x) = sin(x)\ntrace(f, f', f'')\n")
    assert doc.errors == []
    assert [f.label for f in doc.curves] == ["f(x)", "f'(x)", "f''(x)"]
    x = np.array([0.3])
    np.testing.assert_allclose(doc.curves[2].expression.evaluate(x), -np.sin(x))


def test_erreurs_de_derivees():
    doc = parse_document(
        "s(x, y) = x y\n"
        "a(x) = s'(x)\n"                 # 2 : deux variables
        "b(x) = sin'(x)\n"               # 3 : primitive
        "c(x) = derive(x^2)\n"           # 4 : variable manquante
        "d(x) = k'(x)\n"                 # 5 : k définie plus bas
        "k(x) = x\n"
        "derive(x) = x\n"                # 7 : nom réservé
        "trace(s', k''')\n"              # 8 : s' impossible, k''' accepté
    )
    messages = dict(doc.errors)
    assert "derive(s(x, y), x)" in messages[2]
    assert "derive(sin(x), x)" in messages[3]
    assert "indiquez la variable" in messages[4]
    assert "définie plus bas (ligne 6)" in messages[5]
    assert "réservé" in messages[7]
    assert "trace" in messages[8] and "deux variables" in messages[8]
    assert [f.label for f in doc.curves] == ["k'''(x)"]


def test_describe_affiche_la_formule():
    doc = parse_document("f(x) = x^3 / 4 - 3x\ns(x, y) = sin(x) cos(y)\n")
    assert doc.describe("f") == "f(x) = x^3/4 - 3x"
    assert doc.describe("f'") == "f'(x) = 3x^2/4 - 3"
    assert doc.describe("f''") == "f''(x) = 3x/2"
    assert doc.describe("s") == "s(x, y) = sin(x)*cos(y)"
    assert doc.describe("s'") is None          # pas de prime sur deux variables
    assert doc.describe("sin") is None and doc.describe("zz") is None


def test_diese_couleur_n_est_pas_un_commentaire():
    assert comment_start("    couleur: #ff0000") is None
    assert comment_start("f(x) = x  # note") == 10
    assert comment_start("  # note") == 2
