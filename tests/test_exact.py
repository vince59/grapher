"""Garde-fou du calcul exact : les nombres gigantesques deviennent des valeurs approchées."""
import time

import pytest

from grapher.document import parse_document


def shown(code: str) -> str:
    doc = parse_document(code)
    assert doc.errors == [], doc.errors
    return doc.outputs[0][1]


@pytest.mark.parametrize("n, start", [
    ("10000", "2.718145926"), ("10^6", "2.718280469"), ("10^9", "2.718281827"),
])
def test_grande_puissance_d_une_fraction(n, start):
    # (1 + 1/10^9)^(10^9) en fraction exacte aurait des milliards de chiffres.
    t = time.perf_counter()
    assert shown(f"banque(x) = (1 + 1/x)^x\naffiche(banque({n}))").startswith(start)
    assert time.perf_counter() - t < 2


@pytest.mark.parametrize("code, text", [
    ("2^10", "1024"), ("100!", str(__import__("math").factorial(100))), ("(3!)!", "720"),
    ("1/3", "1/3 ≈ 0.333333"), ("2^(-3)", "0.125"),
])
def test_petits_calculs_restent_exacts(code, text):
    assert shown(f"affiche({code})") == text


@pytest.mark.parametrize("code, text", [
    ("10^400", "1.0e+400"), ("2^1000", "1.07150860718627e+301"),
    ("1000!", "4.02387260077094e+2567"), ("(2/3)^5000", "3.49707318895817e-881"),
    ("e^1000", "exp(1000) ≈ 1.97007e+434"),
])
def test_tres_grands_et_tres_petits_nombres(code, text):
    assert shown(f"affiche({code})") == text
