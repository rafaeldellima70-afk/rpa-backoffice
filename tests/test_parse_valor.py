from decimal import Decimal

import pytest

from comum import parse_valor


@pytest.mark.parametrize("texto,esperado", [
    ("R$ 1.222,02", "1222.02"),     # brasileiro
    ("1,222.02", "1222.02"),        # americano
    ("-222,02", "-222.02"),
    ("222.02", "222.02"),
    ("1.234.567,8", "1234567.8"),
    ("R$ -1.500", "-1500"),         # ponto de milhar, sem decimal
    ("10", "10"),
])
def test_formatos(texto, esperado):
    assert parse_valor(texto) == Decimal(esperado)


@pytest.mark.parametrize("texto", ["", "R$", "-", "abc"])
def test_valores_invalidos_falham(texto):
    with pytest.raises(ValueError):
        parse_valor(texto)
