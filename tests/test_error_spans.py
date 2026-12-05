"""Chaque erreur souligne la partie fautive de la ligne, pas seulement la ligne entière."""

import pytest

from grapher.document import parse_document


def underlined(text: str) -> dict[int, str]:
    """{numéro de ligne: texte souligné} pour chaque erreur localisée."""
    doc = parse_document(text)
    lines = text.splitlines()
    assert len(doc.error_spans) == len(doc.errors), doc.errors
    return {n: lines[n - 1][s:e] for n, s, e in doc.error_spans}


@pytest.mark.parametrize(("line", "expected"), [
    # paramètres et noms
    ("p(t, x) = x t", "t"),            # x doit venir en premier
    ("p(x, u) = x u", "u"),
    ("p(x, y, z) = x", "z"),
    ("sin(x) = x", "sin"),
    ("lambda = 3", "lambda"),
    ("x = 2", "x"),
    # caractères et parenthèses
    ("f(x) = 2 · x", "·"),
    ("f(x) = 2x − 1", "−"),
    ("f(x) = x²", "²"),
    ("f(x) = sin(x", "("),
    ("f(x) = x) + 1", ")"),
    ("f(x) = sin(2 * (x + 1)", "("),
    # noms inconnus
    ("f(x) = foo(x) + 1", "foo"),
    ("f(x) = 2 k + x", "k"),
    ("f(x) =   sin(x) + k", "k"),          # espaces avant la formule
    ("f(x) = sin'(x)", "sin'"),
    # formule non localisable : toute la formule est soulignée
    ("f(x) = 1 / 0", "1 / 0"),
    # formule sans nom
    ("  sin(x) / x", "sin(x) / x"),
])
def test_partie_soulignee(line, expected):
    assert underlined(line + "\n")[1] == expected


def test_erreurs_qui_dependent_des_autres_lignes():
    text = (
        "a = 2\n"
        "f(x) = a(x + 1)\n"        # 2 : variable écrite comme une fonction
        "g(x) = h(x)\n"            # 3 : h définie plus bas
        "h(x) = x\n"
        "k(x) = k(x) + 1\n"        # 5 : s'utilise elle-même
        "c = x + 1\n"              # 6 : variable qui dépend de x
        "s(x, y) = x y\n"
        "m(x) = s'(x)\n"           # 8 : prime sur deux variables
        "n(x) = h(x, x)\n"         # 9 : mauvais nombre d'arguments
    )
    marks = underlined(text)
    assert marks == {2: "a", 3: "h", 5: "k", 6: "x", 8: "s'", 9: "h"}


def _marks_on(text: str, number: int) -> list[str]:
    doc = parse_document(text)
    line = text.splitlines()[number - 1]
    return [line[s:e] for n, s, e in doc.error_spans if n == number]


def test_proprietes_dans_les_accolades():
    text = (
        "f(x) = x\n"
        "trace(f {couleur: chartreuse-fluo, taille: 2, palette: plasma, épaisseur 3})\n"
    )
    # valeur inconnue, clé inconnue, clé qui ne s'applique pas, deux-points manquant
    assert _marks_on(text, 2) == ["épaisseur 3", "chartreuse-fluo", "taille", "palette"]


def test_trace_et_ancienne_ecriture():
    text = (
        "f(x) = x\n"
        "    couleur: rouge\n"             # 2 : ancienne écriture -> toute la propriété
        "trace(f, zz, f)\n"                # 3 : zz inconnue, f citée deux fois
        "trace(f(x) {couleur: rouge})\n"   # 4 : pas un nom
        "trace(g {couleur: rouge)\n"       # 5 : accolade non fermée
    )
    assert _marks_on(text, 2) == ["couleur: rouge"]
    assert _marks_on(text, 3) == ["zz", "f"]
    assert _marks_on(text, 4) == ["f(x) {couleur: rouge}"]
    assert _marks_on(text, 5) == ["{"]
