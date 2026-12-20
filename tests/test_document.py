import numpy as np

from grapher.app import EXAMPLE
from grapher.document import comment_start, parse_document


def test_exemple_par_defaut_sans_erreur():
    doc = parse_document(EXAMPLE)
    assert doc.errors == []
    assert doc.traced is not None, "l'exemple de départ doit contenir un trace"
    assert [f.label for f in doc.curves] == ["f(x)", "g(x)"]
    assert [f.label for f in doc.surfaces] == ["h(x, y)"]


def test_proprietes_dans_trace():
    doc = parse_document(
        "f(x) = sin(x)\n"
        "g(x, y) = x y\n"
        "trace(f {Couleur: rouge, épaisseur: 3.5, style: Pointillés}, g {couleur: #00ff00})\n"
    )
    assert doc.errors == []
    f, g = doc.traced
    assert (f.style.color, f.style.width, f.style.line) == ("#d62728", 3.5, "pointilles")
    assert g.style.color == "#00ff00"


def test_proprietes_sur_plusieurs_traces_et_derivees():
    doc = parse_document(
        "f(x) = x^2\n"
        "trace(f {épaisseur: 3})\n"
        "trace(f' {style: tirets, couleur: gris})\n"
    )
    assert doc.errors == []
    f, fp = doc.curves
    assert f.style.width == 3 and f.style.line == "plein"
    assert fp.label == "f'(x)" and fp.style.line == "tirets" and fp.style.color == "#7f7f7f"
    # La définition elle-même ne porte aucun style.
    assert doc.functions[0].style.width == 2


def test_ancienne_ecriture_des_proprietes():
    doc = parse_document("a = 2\nf(x) = sin(x)\n    couleur: rouge\ntrace(f)\n    épaisseur: 2\n")
    messages = dict(doc.errors)
    assert messages[3] == "les propriétés se placent dans trace : trace(f {couleur: rouge})"
    assert messages[5] == "les propriétés se placent dans trace : trace(f {épaisseur: 2})"
    assert [f.name for f in doc.curves] == ["f"]


def test_erreurs_dans_les_accolades():
    doc = parse_document(
        "f(x) = x\ng(x) = 2x\nh(x) = 3x\n"
        "trace(f {épaisseur: 3,5})\n"          # 4 : virgule décimale
        "trace(g {épaisseur 2})\n"             # 5 : deux-points manquant
        "trace(h {couleur: rouge)\n"           # 6 : accolade non fermée
    )
    messages = dict(doc.errors)
    assert "décimales avec un point" in messages[4]
    assert "écrivez clé: valeur" in messages[5]
    assert "accolade « { » jamais fermée" in messages[6]
    # f et g restent tracées (seule la propriété fautive est ignorée) ; h non.
    assert [f.name for f in doc.curves] == ["f", "g"]
    assert doc.curves[0].style.width == 3


def test_commentaires():
    doc = parse_document("# titre\nf(x) = sin(x)   # commentaire\n")
    assert doc.errors == []
    assert [f.label for f in doc.functions] == ["f(x)"]


def test_formules_sans_nom_refusees_avec_suggestion():
    doc = parse_document("sin(x) / x\ny = 2x + 1\nz = x * y\nsqrt(x^2 + y^2)\na = b = c\n")
    messages = dict(doc.errors)
    assert messages[1] == "donnez un nom à la fonction : f(x) = sin(x) / x"
    assert messages[2] == "donnez un nom à la fonction : f(x) = 2x + 1"
    # « z = … » ressemble à une variable : on propose d'en faire une fonction z(x, y).
    assert messages[3] == "« z » dépend de x, y : pour une fonction, écrivez z(x, y) = x * y"
    assert messages[4] == "donnez un nom à la fonction : f(x, y) = sqrt(x^2 + y^2)"
    assert 5 in messages
    assert doc.functions == [] and doc.constants == {}


def test_variables():
    doc = parse_document(
        "lgt = 2\n"
        "f(x) = sin(x) + lgt\n"
        "a = 2 pi\n"
        "b = a^2 / lgt + f(0)\n"     # une variable peut utiliser variables et fonctions
        "g(x) = a x + b\n"
        "\n"
        "trace(f, g)\n"
    )
    assert doc.errors == []
    x = np.array([0.0, 1.0])
    np.testing.assert_allclose(_values(doc, "f(x)", x), np.sin(x) + 2)
    b = (2 * np.pi) ** 2 / 2 + 2
    np.testing.assert_allclose(_values(doc, "g(x)", x), 2 * np.pi * x + b)
    assert set(doc.constants) == {"lgt", "a", "b"}
    assert [f.name for f in doc.curves] == ["f", "g"]


def test_variable_constante_pour_les_derivees():
    doc = parse_document("k = 3\nf(x) = k x^2 + k\nd(x) = f'(x)\n")
    assert doc.errors == []
    np.testing.assert_allclose(_values(doc, "d(x)", [2.0]), [12.0])


def test_x_et_y_ne_recoivent_pas_de_valeur():
    doc = parse_document("x = 2\ny = 3\ny = 2y + 1\n")
    messages = dict(doc.errors)
    assert messages[1] == ("« x » est la variable des fonctions, elle ne peut pas recevoir "
                           "de valeur : choisissez un autre nom, ex. x0 = 2")
    assert "ex. y0 = 3" in messages[2]
    # « y = 2y + 1 » ressemble à une fonction sans nom : on propose de la nommer.
    assert messages[3] == "donnez un nom à la fonction : f(x, y) = 2y + 1"


def test_variable_ecrite_comme_une_fonction():
    doc = parse_document(
        "a = 2\nf(x) = a(x + 1)\ng(x) = a'(x)\nk(x) = a (x + 1)\nh(x) = a*(x + 1) + a x\n"
    )
    messages = dict(doc.errors)
    assert "« a » est une variable, pas une fonction" in messages[2]
    assert "« a » est une variable" in messages[3]
    assert "« a » est une variable" in messages[4]   # même avec une espace : on écrit a*(…)
    assert 5 not in messages
    np.testing.assert_allclose(_values(doc, "h(x)", [1.0]), [6.0])


def test_noms_reserves_expliques():
    doc = parse_document("pi = 3\nsin(x) = x\ntrace = 1\n")
    messages = dict(doc.errors)
    assert "constante prédéfinie" in messages[1]
    assert "fonction prédéfinie" in messages[2]
    assert "mot du langage" in messages[3]


def test_describe_variable():
    doc = parse_document("lgt = 2\na = 2 pi\nr = 1/3\nd = 2.5\n")
    assert doc.describe("lgt") == "lgt = 2"
    assert doc.describe("a") == "a = 2pi ≈ 6.28319"
    assert doc.describe("r") == "r = 1/3 ≈ 0.333333"
    assert doc.describe("d") == "d = 2.5"


def test_erreurs_de_variables():
    doc = parse_document(
        "a = b + 1\n"            # 1 : b définie plus bas
        "b = 2\n"
        "c = x + 1\n"            # 3 : dépend de x
        "d = log(0)\n"           # 4 : pas de valeur (infinie)
        "e2 = 1 / 0\n"           # 5 : pas de valeur réelle
        "b = 3\n"                # 6 : déjà définie
        "f(x) = x\n"
        "f = 2\n"                # 8 : déjà définie (fonction)
        "pi = 3\n"               # 9 : réservé
        "g = [1, 2, 3]\n"
        "trace(g {couleur: rouge})\n"   # 11 : 3 nombres : pas une flèche du plan
        "h = h + 1\n"            # 12 : s'utilise elle-même
        "k = sin(\n"             # 13
        "m(x) = k x\n"           # 14 : k en erreur
        "trace(g)\n"             # 15 : variable non dessinable
    )
    messages = dict(doc.errors)
    assert "définie plus bas (ligne 2)" in messages[1]
    assert "c(x) = x + 1" in messages[3]
    assert "impossible de calculer : log(0)" in messages[4]
    assert "impossible de calculer : 1 / 0" in messages[5]
    assert "déjà définie" in messages[6] and "déjà définie" in messages[8]
    assert "réservé" in messages[9]
    assert "est une variable" in messages[11]
    assert "elle-même" in messages[12]
    assert "en erreur (ligne 13)" in messages[14]
    assert "est une variable" in messages[15]
    assert doc.constants["b"] == 2          # la première définition reste valable


def test_trace_choisit_et_ordonne():
    doc = parse_document(
        "f(x) = sin(x)\n"
        "g(x) = cos(x)\n"
        "s(x, y) = f(x) * g(y)       # surface construite à partir de f et g\n"
        "\n"
        "trace(g,f , s {couleur: orange})\n"
    )
    assert doc.errors == []
    assert [f.name for f in doc.traced] == ["g", "f", "s"]
    assert [f.label for f in doc.curves] == ["g(x)", "f(x)"]   # ordre de trace
    assert [f.label for f in doc.surfaces] == ["s(x, y)"]


def test_exemple_de_l_utilisateur():
    doc = parse_document(
        "f(x) = sin(x)\ng(x) = cos(x)\n"
        "s(x, y) = f(x) * g(y)       # surface construite à partir de f et g\n"
        "\ntrace(f,s {couleur: orange})\n"
    )
    assert doc.errors == []
    assert [f.name for f in doc.curves] == ["f"]
    assert [f.name for f in doc.surfaces] == ["s"]


def test_trace_en_haut_et_sur_plusieurs_lignes():
    doc = parse_document("trace(h)\nf(x) = x\ng(x) = 2x\nh(x) = 3x\ntrace(f)\n")
    assert doc.errors == []
    assert [f.name for f in doc.curves] == ["h", "f"]


def test_erreurs_de_trace():
    doc = parse_document(
        "f(x) = x\n"
        "g(x) = sin(\n"                  # 2
        "trace(f, k, g, f, f(x))\n"      # 3 : k inconnue, g en erreur, f en double, f(x)
        "    couleur: rouge\n"           # 4 : ancienne écriture des propriétés
        "trace()\n"                      # 5
        "trace(x) = x\n"                 # 6 : nom réservé
    )
    messages = [m for n, m in doc.errors if n == 3]
    assert any("« k » n'est pas définie" in m for m in messages)
    assert any("« g » est en erreur (ligne 2)" in m for m in messages)
    assert any("« f » est déjà cité" in m for m in messages)
    assert any("pas trace(f(x))" in m for m in messages)
    other = dict((n, m) for n, m in doc.errors if n != 3)
    assert "se placent dans trace" in other[4]
    assert "au moins une fonction" in other[5]
    assert "réservé" in other[6]
    assert [n for n, _ in doc.errors] == sorted(n for n, _ in doc.errors)
    assert [f.name for f in doc.curves] == ["f"]   # les noms valides restent tracés


def test_erreurs_avec_numero_de_ligne():
    doc = parse_document(
        "f(x) = sin(\n"                   # 1 : formule invalide
        "g(t) = t\n"                      # 2 : variable non acceptée
        "h(x) = x\n"
        "h(x) = 2x\n"                     # 4 : déjà définie
        "sin(x) = x\n"                    # 5 : nom réservé
        "trace(h {couleur: chartreuse-fluo, palette: plasma, taille: 2})\n"   # 6 (×3)
    )
    assert [n for n, _ in doc.errors] == [1, 2, 4, 5, 6, 6, 6]
    assert [f.label for f in doc.functions] == ["h(x)"]
    assert [f.name for f in doc.curves] == ["h"]   # tracée malgré ses propriétés fautives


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
    doc = parse_document("f(x) = x^2\ns(x, y) = f(x) + f(y)\nd(x) = s(x, 2x)\ntrace(s, d)\n")
    assert doc.errors == []
    assert [f.label for f in doc.surfaces] == ["s(x, y)"]
    assert [f.label for f in doc.curves] == ["d(x)"]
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


def test_sans_trace_rien_n_est_dessine():
    doc = parse_document("f(x) = sin(x)\ns(x, y) = x y\n")
    assert doc.errors == []
    assert len(doc.functions) == 2      # les fonctions existent…
    assert doc.traced is None
    assert doc.curves == [] and doc.surfaces == []   # …mais rien n'est dessiné


def test_propriete_visible_retiree():
    doc = parse_document("f(x) = sin(x)\ntrace(f {visible: non})\n")
    assert "n'existe plus" in dict(doc.errors)[2]
    assert [f.name for f in doc.curves] == ["f"]


def test_derivees_notation_prime():
    doc = parse_document(
        "f(x) = x^3 / 4 - 3x\n"
        "fp(x) = f'(x)\n"
        "fs(x) = f''(x)\n"
        "tg(x) = f(1) + f'(1) (x - 1)\n"    # tangente en 1
    )
    assert doc.errors == []
    x = np.array([-1.0, 0.5, 2.0])
    np.testing.assert_allclose(_values(doc, "fp(x)", x), 3 * x**2 / 4 - 3)
    np.testing.assert_allclose(_values(doc, "fs(x)", x), 1.5 * x)
    np.testing.assert_allclose(_values(doc, "tg(x)", x), -2.75 - 2.25 * (x - 1))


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
    assert doc.describe("s") == "s(x, y) = sin(x) cos(y)"
    assert doc.describe("s'") is None          # pas de prime sur deux variables
    assert doc.describe("sin") is None and doc.describe("zz") is None


def test_diese_couleur_n_est_pas_un_commentaire():
    assert comment_start("    couleur: #ff0000") is None
    assert comment_start("f(x) = x  # note") == 10
    assert comment_start("  # note") == 2


def test_nom_seul_de_fonction_dans_derive_et_cie():
    """derive(f, x) valait 0 (la fonction-objet ne contient pas x) : c'est derive(f(x), x)."""
    doc = parse_document("f(x) = sqrt(x)\naffiche(derive(f, x))\naffiche(integrale(f, x, 0, 1))\n"
                         "affiche(limite(f, x, 4))\np(x) = x^2 - 2\naffiche(racines(p, x))\n"
                         "s(x, y) = x^2 y\naffiche(derive(s, y))")
    assert doc.errors == []
    assert [t for _, t in doc.outputs] == ["1/(2 sqrt(x))", "2/3 ≈ 0.666667", "2",
                                           "[-sqrt(2); sqrt(2)] ≈ [-1.41421; 1.41421]", "x^2"]


def test_coordonnees_polaires_et_spheriques():
    doc = parse_document("r(θ) = 1 + cos(θ)\nrose(theta) = 2 cos(3theta)\n"
                         "Y(θ, φ) = harmonique(1, 0, θ, φ)\n"
                         "affiche(r(pi/2), rose(0), r)\ntrace(r, r', rose, Y)")
    assert doc.errors == []
    assert doc.outputs[0][1].startswith("1 2 r(θ) = cos(θ) + 1")
    coords = [f.expression.coords for f in doc.displayed()]
    assert coords == ["polaire", "polaire", "polaire", "spherique"]
    assert parse_document("r(θ) = [1, 2]").errors
    assert "θ et φ" in parse_document("Y(θ, φ) = θ\ntrace(Y')").errors[0][1]


def test_harmonique_et_laguerre():
    doc = parse_document("affiche(laguerre(2, x), laguerre(1, 1, x))\n"
                         "p(θ, φ) = harmonique(1, 1, θ, φ)\naffiche(p)\n"
                         "affiche(integrale(integrale(p(x, y)^2 sin(x), x, 0, pi), y, 0, 2pi))")
    assert doc.errors == []
    assert doc.outputs[0][1] == "x^2/2 - 2x + 1 2 - x"
    assert "abs" not in doc.outputs[1][1] and doc.outputs[2][1] == "1"
    assert parse_document("affiche(harmonique(1, 2, 0, 0))").errors
    assert parse_document("affiche(laguerre(-1, x))").errors


def test_nuage_r_theta_phi():
    import numpy as np
    from grapher.plot3d import Plot3D
    doc = parse_document("psi(r, θ, φ) = r exp(-r/2) harmonique(1, 0, θ, φ)\n"
                         "affiche(psi)\ntrace(psi {coupe: oui})")
    assert doc.errors == [] and doc.outputs[0][1].startswith("psi(r, θ, φ) = ")
    func = doc.displayed()[0]
    assert func.expression.coords == "nuage" and func.style.cut
    assert func.expression.is_surface and not func.expression.is_animated
    points, values, reach = Plot3D._cloud_points(func, count=5000)
    assert points.shape == (5000, 3) and 8 < reach < 15
    # 2p_z : ψ du signe de z (cos θ), et rien dans le plan z = 0.
    assert np.all(np.sign(values.real) == np.sign(points[:, 2]))
    assert "r, θ et φ" in parse_document("p(r, θ, φ) = x r").errors[0][1]
    assert "nuages" in parse_document("f(x) = x\ntrace(f {coupe: oui})").errors[0][1]
