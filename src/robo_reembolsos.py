"""
Robô de conclusão de reembolsos travados.

Cenário: o reembolso já foi pago ao cliente, mas no back-office as tentativas
continuam "Em processamento". O robô conclui as tentativas SOMENTE se a soma
dos valores bater com o valor esperado na planilha (tolerância de R$ 0,05).

Uso:
    python src/robo_reembolsos.py              # simulação
    python src/robo_reembolsos.py --executar
"""
import argparse
from decimal import Decimal

from playwright.sync_api import sync_playwright

from comum import RAIZ, URL, Controle, login, parse_valor

TOLERANCIA = Decimal("0.05")
FINAIS = {"CONCLUIDO", "NADA_A_CONCLUIR"}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--executar", action="store_true")
    parser.add_argument("--ver", action="store_true")
    args = parser.parse_args()

    controle = Controle(RAIZ / "data" / "reembolsos.csv")
    fila = controle.pendentes(FINAIS)
    print(f"{'EXECUÇÃO' if args.executar else 'SIMULAÇÃO'}: {len(fila)} pedidos pendentes")

    with sync_playwright() as p:
        navegador = p.chromium.launch(headless=not args.ver)
        page = navegador.new_page()
        page.on("dialog", lambda dialogo: dialogo.accept())     # aceita o "Concluir esta tentativa?"
        login(page)

        for i in fila:
            pedido = controle.df.at[i, "pedido_id"]
            try:
                esperado = parse_valor(controle.df.at[i, "valor_esperado"])
                page.goto(f"{URL}/pedido/{pedido}")
                linhas = page.locator("#tentativas tbody tr")
                abertas = [linhas.nth(k) for k in range(linhas.count())
                           if linhas.nth(k).locator(".status").inner_text() == "Em processamento"]
                if not abertas:
                    status = "NADA_A_CONCLUIR"
                else:
                    # Soma em Decimal e em valor absoluto: reembolsos aparecem negativos na tela
                    soma = sum((abs(parse_valor(l.locator(".valor").inner_text())) for l in abertas), Decimal("0"))
                    if abs(soma - esperado) > TOLERANCIA:
                        status = f"DIVERGENCIA (tela {soma} x planilha {esperado}): revisar manualmente"
                    elif not args.executar:
                        status = f"SIMULADO ({len(abertas)} tentativa(s), R$ {soma})"
                    else:
                        for _ in range(len(abertas)):
                            # Sempre clica no PRIMEIRO "Concluir": a página recarrega e a lista muda
                            page.locator("#tentativas button.concluir").first.click()
                            page.wait_for_load_state()
                        restantes = page.locator("#tentativas button.concluir").count()
                        status = "CONCLUIDO" if restantes == 0 else f"FALHA ({restantes} ainda abertas)"
            except Exception as erro:                 # um pedido com problema não derruba o lote
                status = f"ERRO: {erro}"
            if args.executar or status in FINAIS:
                controle.registrar(i, status)
            print(f"{pedido}  {status}")
        navegador.close()


if __name__ == "__main__":
    main()
