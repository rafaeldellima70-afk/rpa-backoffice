"""
Robô de correção de penalidades em pedidos de marketplace.

Para cada linha pendente da planilha: abre o pedido, CONFERE que o número na
tela é o pedido pedido, troca a penalidade e salva.

Segurança operacional:
  - padrão é SIMULAÇÃO: só altera de verdade com --executar
  - trava de segurança: se o número na tela não bater, aborta aquele pedido
  - idempotente: linhas com status final não são reprocessadas

Uso:
    python src/robo_penalidades.py              # simulação
    python src/robo_penalidades.py --executar
"""
import argparse

from playwright.sync_api import sync_playwright

from comum import RAIZ, URL, Controle, login

FINAIS = {"ALTERADO", "JA_CORRETO", "PEDIDO_NAO_ENCONTRADO"}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--executar", action="store_true", help="aplica as alterações (padrão: simulação)")
    parser.add_argument("--limite", type=int, default=None, help="processa no máximo N pedidos")
    parser.add_argument("--ver", action="store_true")
    args = parser.parse_args()

    controle = Controle(RAIZ / "data" / "penalidades.csv")
    fila = controle.pendentes(FINAIS)[: args.limite]
    print(f"{'EXECUÇÃO' if args.executar else 'SIMULAÇÃO'}: {len(fila)} pedidos pendentes")

    with sync_playwright() as p:
        navegador = p.chromium.launch(headless=not args.ver)
        page = navegador.new_page()
        login(page)
        for i in fila:
            pedido, correta = controle.df.at[i, "pedido_id"], controle.df.at[i, "penalidade_correta"]
            resposta = page.goto(f"{URL}/pedido/{pedido}")
            if resposta.status == 404:
                status = "PEDIDO_NAO_ENCONTRADO"
            elif page.inner_text("#numero-pedido").strip() != pedido:
                status = "ABORTADO_PEDIDO_DIFERENTE_NA_TELA"          # trava de segurança
            else:
                atual = page.eval_on_selector("#penalidade", "s => s.value")
                if atual == correta:
                    status = "JA_CORRETO"
                elif not args.executar:
                    status = f"SIMULADO ({atual} -> {correta})"
                else:
                    page.select_option("#penalidade", label=correta)
                    page.click("#salvar-penalidade")
                    page.wait_for_load_state()
                    # Confere o resultado depois de salvar, em vez de presumir que deu certo
                    confirmado = page.eval_on_selector("#penalidade", "s => s.value") == correta
                    status = "ALTERADO" if confirmado else "FALHA_NAO_SALVOU"
            if args.executar or status in FINAIS:
                controle.registrar(i, status)
            print(f"{pedido}  {status}")
        navegador.close()


if __name__ == "__main__":
    main()
