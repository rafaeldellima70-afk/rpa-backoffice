"""
Back-office de TESTE (fictício) para os robôs.

- login com código de verificação "por e-mail" (gravado em data/caixa_email.txt)
- página do pedido com: número exibido na tela, campo de penalidade e
  tabela de tentativas de reembolso com link "Concluir" (pede confirmação)

Uso:
    python portal_teste/app.py     # http://127.0.0.1:5001
"""
import json
import random
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, session, url_for

RAIZ = Path(__file__).resolve().parent.parent
BANCO = RAIZ / "data" / "portal.json"
CAIXA_EMAIL = RAIZ / "data" / "caixa_email.txt"
USUARIO, SENHA = "robo@exemplo.com", "senha-de-teste"      # credenciais FICTÍCIAS
PENALIDADES = ["Sem penalidade", "Atraso no envio", "Cancelamento pelo seller", "Produto indisponível"]

app = Flask(__name__)
app.secret_key = "apenas-para-teste-local"


def carregar() -> dict:
    return json.loads(BANCO.read_text(encoding="utf-8"))


def salvar(dados: dict) -> None:
    BANCO.write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding="utf-8")


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST" and request.form.get("email") == USUARIO and request.form.get("senha") == SENHA:
        session["codigo"] = f"{random.randint(0, 999999):06d}"
        CAIXA_EMAIL.write_text(session["codigo"])
        return redirect(url_for("verificar"))
    return render_template("login.html")


@app.route("/verificar", methods=["GET", "POST"])
def verificar():
    if request.method == "POST" and request.form.get("codigo") == session.get("codigo"):
        session["logado"] = True
        return redirect(url_for("inicio"))
    return render_template("verificar.html")


@app.route("/inicio")
def inicio():
    if not session.get("logado"):
        return redirect(url_for("login"))
    return "<h2>Back-office de teste</h2><p id='bem-vindo'>Logado</p>"


@app.route("/pedido/<pedido_id>", methods=["GET", "POST"])
def pedido(pedido_id):
    if not session.get("logado"):
        return redirect(url_for("login"))
    dados = carregar()
    if pedido_id not in dados:
        abort(404)
    if request.method == "POST" and request.form.get("penalidade") in PENALIDADES:
        dados[pedido_id]["penalidade"] = request.form["penalidade"]
        salvar(dados)
        return redirect(url_for("pedido", pedido_id=pedido_id))
    return render_template("pedido.html", pedido_id=pedido_id, p=dados[pedido_id], penalidades=PENALIDADES)


@app.route("/pedido/<pedido_id>/concluir/<tentativa_id>", methods=["POST"])
def concluir(pedido_id, tentativa_id):
    if not session.get("logado"):
        abort(401)
    dados = carregar()
    for t in dados[pedido_id]["tentativas"]:
        if t["id"] == tentativa_id:
            t["status"] = "Concluído"
    salvar(dados)
    return redirect(url_for("pedido", pedido_id=pedido_id))


if __name__ == "__main__":
    app.run(port=5001)
