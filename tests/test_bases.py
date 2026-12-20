"""Bases de numération : en_base (une écriture) et depuis_base (un nombre)."""
import pytest

from grapher.document import parse_document


def shown(line: str) -> str:
    doc = parse_document(line)
    assert doc.errors == [], doc.errors
    return doc.outputs[0][1]


def error(line: str) -> str:
    doc = parse_document(line)
    assert doc.errors, doc.outputs
    return doc.errors[0][1]


@pytest.mark.parametrize("code, text", [
    ("en_base(255, 2)", "11111111"), ("en_base(255, 16)", "FF"), ("en_base(10, 3)", "101"),
    ("en_base(0, 2)", "0"), ("en_base(-5, 2)", "-101"), ("en_base(35, 36)", "Z"),
    ("en_base(0.5, 2)", "0,1"), ("en_base(0.75, 2)", "0,11"), ("en_base(1/3, 3)", "0,1"),
])
def test_ecritures_exactes(code, text):
    assert shown(f"affiche({code})") == text


@pytest.mark.parametrize("code, text", [
    ("en_base(0.1, 2)", "0,000110011001…"),       # 0.1 écrit est exact : 1/10
    ("en_base(1/3, 2)", "0,010101010101…"),
    ("en_base(1/7, 10)", "0,142857142857…"),       # le bloc qui se répète, deux fois
    ("en_base(pi, 2)", "11,0010010000111111…"),    # irrationnel : 16 chiffres puis …
])
def test_ecritures_sans_fin(code, text):
    assert shown(f"affiche({code})") == text


@pytest.mark.parametrize("code, value", [
    ('depuis_base("FF", 16)', "255"), ('depuis_base("ff", 16)', "255"),
    ('depuis_base("101", 3)', "10"), ('depuis_base("0,1", 2)', "0.5"),
    ('depuis_base("-1A.8", 16)', "-26.5"), ('depuis_base("11111111", 2) + 1', "256"),
    ("0xFF", "255"), ("0b101 + 0o17", "20"), ("0x + 1", "1"),
])
def test_valeurs(code, value):
    assert shown(f"affiche({code})") == value


def test_aller_retour_et_texte_autour():
    assert shown('affiche(en_base(depuis_base("FF", 16), 2))') == "11111111"
    assert shown('affiche("255 = ", en_base(255, 2), " en binaire")') == "255 = 11111111 en binaire"
    doc = parse_document('k = depuis_base("FF", 16)\nf(x) = depuis_base("10", 2) * x\naffiche(k, " ", f(3))')
    assert doc.errors == [] and doc.outputs[0][1] == "255 6"


@pytest.mark.parametrize("code, message", [
    ("en_base(255, 1)", "entier de 2 à 36"), ("en_base(255, 2.5)", "entier de 2 à 36"),
    ("en_base(255)", "en_base(valeur, base)"), ("en_base(i, 2)", "un nombre réel"),
    ("2 * en_base(3, 2)", "une écriture, pas un nombre"),
    ('depuis_base("102", 2)', "« 2 » n'est pas un chiffre de la base 2"),
    ("depuis_base(FF, 16)", "entre guillemets"), ('depuis_base("7", 37)', "depuis_base : la base"),
])
def test_erreurs(code, message):
    assert message in error(f"affiche({code})")


@pytest.mark.parametrize("line, expected", [
    ('a = depuis_base("1021", 2)', "2"),                 # le chiffre fautif
    ('a = depuis_base("1", 40)', "40"),                  # la base
    ("affiche(2 * en_base(3, 2))", "en_base"),
    ("affiche(en_base(3, 99))", "99"),
])
def test_erreur_soulignee(line, expected):
    doc = parse_document(line)
    assert len(doc.error_spans) == 1, doc.errors
    _, start, end = doc.error_spans[0]
    assert line[start:end].strip() == expected


def test_nom_base_reste_libre():
    assert parse_document("base(x) = sin(x)\ntrace(base)").errors == []
