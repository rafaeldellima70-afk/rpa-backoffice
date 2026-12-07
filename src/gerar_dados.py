"""
Gera dados FICTÍCIOS:
- data/portal.json        : "banco" do portal de teste (pedidos, penalidades e tentativas de reembolso)
- data/penalidades.csv    : planilha de entrada do robô de penalidades
- data/reembolsos.csv     : planilha de entrada do robô de reembolsos
"""
import json
import random
from pathlib import Path

import pandas as pd

SEMENTE = 8
PASTA = Path(__file__).resolve().parent.parent / "data"
PENALIDADES = ["Sem penalidade", "Atraso no envio", "Cancelamento pelo seller", "Produto indisponível"]


def brl(valor: float) -> str:
    return f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")   # 1234.5 -> '1.234,50'


def main() -> None:
    rng = random.Random(SEMENTE)
    pedidos, entrada_pen, entrada_reemb = {}, [], []
    for i in range(1, 21):
        pid = f"{900100 + i}"
        tentativas = []
        valor_esperado = 0.0
        if i > 10:   # pedidos com reembolso travado
            partes = [round(rng.uniform(30, 1500), 2) for _ in range(rng.choice([1, 1, 2]))]
            valor_esperado = round(sum(partes), 2)
            tentativas = [{"id": f"R{i}{k}", "valor": brl(-p), "status": "Em processamento"} for k, p in enumerate(partes)]
            if i == 14:
                valor_esperado += 50          # divergência: não deve concluir
            if i == 16:
                tentativas = []               # nada a concluir
        pedidos[pid] = {"penalidade": rng.choice(PENALIDADES), "tentativas": tentativas}
        if i <= 10:
            entrada_pen.append({"pedido_id": pid, "penalidade_correta": rng.choice(PENALIDADES), "status": ""})
        else:
            entrada_reemb.append({"pedido_id": pid, "valor_esperado": f"{valor_esperado:.2f}", "status": ""})
    entrada_pen.append({"pedido_id": "999999", "penalidade_correta": "Sem penalidade", "status": ""})  # pedido inexistente

    PASTA.mkdir(exist_ok=True)
    (PASTA / "portal.json").write_text(json.dumps(pedidos, indent=2, ensure_ascii=False), encoding="utf-8")
    pd.DataFrame(entrada_pen).to_csv(PASTA / "penalidades.csv", index=False)
    pd.DataFrame(entrada_reemb).to_csv(PASTA / "reembolsos.csv", index=False)
    print(f"Portal com {len(pedidos)} pedidos; {len(entrada_pen)} penalidades e {len(entrada_reemb)} reembolsos para processar")


if __name__ == "__main__":
    main()
