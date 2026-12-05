"""Unités : convertir(…) et tableau(…)."""

from fractions import Fraction

import pytest

from grapher.document import parse_document
from grapher.editor import classify_line
from grapher.units import UNITS, conversion_table, decimal_text


def outputs(text: str) -> dict[int, str]:
    doc = parse_document(text)
    assert doc.errors == [], doc.errors
    return dict(doc.outputs)


def errors(text: str):
    doc = parse_document(text)
    lines = text.splitlines()
    return dict(doc.errors), {n: lines[n - 1][s:e] for n, s, e in doc.error_spans}


@pytest.mark.parametrize("call, expected", [
    ("convertir(3.5, km, m)", "3500"),
    ("convertir(250, mL, L)", "0.25"),
    ("convertir(2, hL, L)", "200"),
    ("convertir(25, cl, ml)", "250"),
    ("convertir(1, m3, L)", "1000"),
    ("convertir(1, mL, cm³)", "1"),
    ("convertir(1, m2, dm2)", "100"),
    ("convertir(3, ha, m²)", "30000"),
    ("convertir(1, a, m2)", "100"),
    ("convertir(1.2, t, kg)", "1200"),
    ("convertir(1, q, kg)", "100"),
    ("convertir(500, mg, g)", "0.5"),
])
def test_convertir(call, expected):
    assert outputs(f"affiche({call})\n")[1] == expected


def test_convertir_dans_un_calcul_et_variable_m():
    # « m » est une variable (une masse) ; dans convertir, c'est le mètre.
    out = outputs("m = 5\nd = convertir(2, km, m) + m\naffiche(d)\nf(x) = convertir(x, cm, m)\n"
                  "affiche(f(250))\n")
    assert out == {3: "2005", 5: "2.5"}
    # une unité définie plus bas ou en erreur ne gêne pas
    assert outputs("affiche(convertir(1, m, cm))\nm = 3\n") == {1: "100"}


def test_erreurs():
    msgs, spans = errors("affiche(convertir(3, km, L))\n")
    assert "longueur (km) en un volume ou une contenance (L)" in msgs[1]
    assert spans[1] == "km, L"
    msgs, spans = errors("a = convertir(3, kms, m)\n")
    assert "unité inconnue : « kms »" in msgs[1] and spans[1] == "kms"
    msgs, spans = errors("a = convertir(3, KM, m)\n")
    assert "vouliez-vous km" in msgs[1]
    msgs, spans = errors("a = convertir(3, km)\n")
    assert "convertir(valeur, unité de départ, unité d'arrivée)" in msgs[1]
    assert spans[1] == "convertir"
    msgs, _ = errors("a = tableau(3, km)\n")
    assert "s'utilise seul dans affiche" in msgs[1]
    msgs, _ = errors('affiche("x", tableau(3, km))\n')
    assert "s'utilise seul" in msgs[1]
    msgs, spans = errors("affiche(tableau(-3, km))\n")
    assert "positive" in msgs[1] and spans[1] == "-3"
    msgs, spans = errors("convertir = 3\n")
    assert "réservé" in msgs[1]


def test_tableau_longueur():
    header, digits, equalities = outputs("affiche(tableau(3.5, km))\n")[1].split("\n")
    assert header.split(" | ") == ["km", "hm", "dam", "m ", "dm", "cm", "mm"]
    assert [c.strip() for c in digits.split(" | ")] == ["3,", "5", "", "", "", "", ""]
    assert equalities == ("3,5 km = 35 hm = 350 dam = 3 500 m = 35 000 dm = 350 000 cm"
                          " = 3 500 000 mm")


def test_tableau_aire_volume_masse():
    lines = outputs("affiche(tableau(600, m2))\n")[1].split("\n")
    cells = [c.strip() for c in lines[1].split(" | ")]
    assert cells[2:4] == ["6", "00"]            # deux chiffres par colonne
    assert "6 dam² = 600 m²" in lines[2]
    lines = outputs("affiche(tableau(0.75, m3))\n")[1].split("\n")
    assert [c.strip() for c in lines[1].split(" | ")][3:5] == ["0,", "75"]
    assert lines[2].endswith("= 750 L")         # le pont volume -> contenance
    assert outputs("affiche(tableau(1.25, L))\n")[1].endswith("= 1,25 dm³")
    assert "3 200 g" in outputs("affiche(tableau(3.2, kg))\n")[1]


def test_tableau_debordements():
    # plus de chiffres que de colonnes : le surplus dans la première et la dernière case
    table = conversion_table(Fraction(123456789), UNITS["m"])
    assert table.split("\n")[1].split(" | ")[0].strip() == "123456"
    table = conversion_table(Fraction("0.0001234"), UNITS["m"])
    assert table.split("\n")[1].split(" | ")[-1].strip() == "01234"   # le 0 des mm, puis la suite


def test_ecriture_decimale():
    assert decimal_text(Fraction(3500000)) == "3 500 000"
    assert decimal_text(Fraction("0.00000000075")) == "0,00000000075"
    assert decimal_text(Fraction(1234, 10)) == "123,4"


def test_coloration():
    spans = classify_line("m = convertir(3, km, m)")
    kinds = {(start, length): kind for start, length, kind in spans}
    assert kinds[(4, 9)] == "function"
    assert kinds[(17, 2)] == "unit" and kinds[(21, 1)] == "unit"
