# RPA de Back-office: Penalidades e Reembolsos (Python + Playwright)

Dois robôs que fazem, num sistema web de back-office, correções que antes eram feitas pedido a pedido, à mão:

1. **`robo_penalidades.py`**: corrige a penalidade aplicada a pedidos de sellers de marketplace.
2. **`robo_reembolsos.py`**: conclui reembolsos travados como "Em processamento", **só se os valores baterem**.

> **Portal e dados 100% fictícios.** O repositório inclui um back-office de teste (`portal_teste/`) para os robôs rodarem. Nenhum sistema, regra ou dado de empresa real foi utilizado.

## Por que automatizar

Corrigir centenas de pedidos manualmente leva um dia inteiro e é sujeito a erro: pedido errado, valor errado, alteração duplicada. Um robô resolve a velocidade, mas **um robô mal feito erra mais rápido**. Por isso, o foco deste projeto está nas travas de segurança.

## Travas de segurança

| Trava | Por quê |
|---|---|
| **Simulação por padrão** (`--executar` para aplicar) | Ninguém altera produção sem querer |
| **Confere o número do pedido na tela** antes de alterar | Se a busca abrir o pedido errado, aborta |
| **Confere o resultado depois de salvar** | O sistema pode não confirmar o sucesso, então o robô verifica por conta própria |
| **Soma em `Decimal` com tolerância** de R$ 0,05 | Reembolso só é concluído se a soma na tela bater com a planilha; divergência vai para revisão manual |
| **Idempotência** | A planilha guarda o resultado de cada linha, e uma nova execução só processa o que falta |
| **Checkpoint a cada linha** | Se o robô cair no meio, nada se perde |
| **Erro isolado** | Um pedido com problema não derruba o lote |
| **Credenciais em variáveis de ambiente** | Nenhuma senha no código |
| **`--limite N`** | Permite testar com poucos pedidos antes do lote completo |

## Leitura robusta de valores

`parse_valor` entende `R$ 1.222,02` (brasileiro), `1,222.02` (americano), negativos e valores sem centavos. Regra: o último separador seguido de 1 ou 2 dígitos é o decimal. Está coberto por testes.

## Como rodar

```bash
pip install -r requirements.txt
playwright install chromium
python src/gerar_dados.py

# terminal 1
python portal_teste/app.py

# terminal 2
set BACKOFFICE_USUARIO=robo@exemplo.com       # Linux/Mac: export ...
set BACKOFFICE_SENHA=senha-de-teste
cd src
python robo_penalidades.py                    # simulação
python robo_penalidades.py --executar         # aplica
python robo_penalidades.py --executar         # de novo: 0 pendentes (idempotente)
python robo_reembolsos.py --executar

cd .. && pytest
```

## Tecnologias

Python · Playwright · pandas · Flask (portal de teste) · pytest
