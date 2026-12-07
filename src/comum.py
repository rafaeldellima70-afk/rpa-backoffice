"""
Código compartilhado pelos dois robôs: login, leitura de valores e planilha de controle.

Ter isso em um único módulo evita o problema clássico de copiar a mesma
função de login em vários scripts e depois corrigir um bug em só um deles.
"""
import os
import re
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pandas as pd
from playwright.sync_api import Page

RAIZ = Path(__file__).resolve().parent.parent
URL = os.getenv("BACKOFFICE_URL", "http://127.0.0.1:5001")
CAIXA_EMAIL = RAIZ / "data" / "caixa_email.txt"


def parse_valor(texto: str) -> Decimal:
    """
    Converte valores monetários escritos em formatos diferentes para Decimal:
      'R$ 1.222,02'  -> 1222.02   (brasileiro)
      '1,222.02'     -> 1222.02   (americano)
      '-222,02'      -> -222.02
      '222.02'       -> 222.02
    Regra: o ÚLTIMO separador (ponto ou vírgula) é o decimal; os outros são de milhar.
    """
    limpo = re.sub(r"[^\d,.\-]", "", texto)
    if not limpo or limpo == "-":
        raise ValueError(f"Valor vazio: {texto!r}")
    ultimo = max(limpo.rfind(","), limpo.rfind("."))
    if ultimo != -1 and len(limpo) - ultimo - 1 in (1, 2):      # 1 ou 2 casas depois: é decimal
        inteiro = re.sub(r"[,.]", "", limpo[:ultimo])
        limpo = f"{inteiro}.{limpo[ultimo + 1:]}"
    else:                                                        # sem decimal: tudo é milhar
        limpo = re.sub(r"[,.]", "", limpo)
    try:
        return Decimal(limpo)
    except InvalidOperation as erro:
        raise ValueError(f"Valor inválido: {texto!r}") from erro


def login(page: Page) -> None:
    CAIXA_EMAIL.unlink(missing_ok=True)
    page.goto(URL)
    page.fill("#email", os.environ["BACKOFFICE_USUARIO"])
    page.fill("#senha", os.environ["BACKOFFICE_SENHA"])
    page.click("#entrar")
    for _ in range(10):                       # espera o código chegar, com limite
        if CAIXA_EMAIL.exists():
            break
        time.sleep(1)
    else:
        raise TimeoutError("Código de verificação não chegou")
    page.fill("#codigo", CAIXA_EMAIL.read_text().strip())
    page.click("#confirmar")
    page.wait_for_selector("#bem-vindo")


class Controle:
    """Planilha de entrada que também guarda o resultado de cada linha (checkpoint)."""

    def __init__(self, caminho: Path):
        self.caminho = caminho
        self.df = pd.read_csv(caminho, dtype=str).fillna("")

    def pendentes(self, finais: set[str]) -> list[int]:
        # Idempotência: linhas já finalizadas não são reprocessadas numa nova execução
        return [i for i, s in self.df["status"].items() if s not in finais]

    def registrar(self, indice: int, status: str) -> None:
        self.df.at[indice, "status"] = status
        self.df.to_csv(self.caminho, index=False)     # grava a cada linha: se cair no meio, nada se perde
