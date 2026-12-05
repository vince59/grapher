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


def test_formules_anonymes_et_commentaires():
    doc = parse_document("# titre\nsin(x)   # commentaire\nz = x + y\n")
    assert doc.errors == []
    assert [f.label for f in doc.functions] == ["sin(x)", "z = x + y"]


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
        "f(x) + 1\n"
    )
    assert doc.errors == []
    x = np.array([0.0, 0.7])
    np.testing.assert_allclose(_values(doc, "h(x)", x), np.sin(x) + np.cos(x))
    np.testing.assert_allclose(_values(doc, "k(x)", x),
                               2 * np.sin(2 * x) - (np.sin(x) + np.cos(x)) ** 2)
    np.testing.assert_allclose(_values(doc, "f(x) + 1", x), np.sin(x) + 1)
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


def test_diese_couleur_n_est_pas_un_commentaire():
    assert comment_start("    couleur: #ff0000") is None
    assert comment_start("f(x) = x  # note") == 10
    assert comment_start("  # note") == 2
