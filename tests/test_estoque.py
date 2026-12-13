"""Use um arquivo SQLite temporário ou um schema exclusivo do PostgreSQL."""
import os
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

temp = TemporaryDirectory()
pg = os.getenv("TEST_POSTGRES_URL")
schema = "teste_" + uuid4().hex
if pg:
    admin = create_engine(pg)
    with admin.begin() as conn:
        conn.execute(text(f"CREATE SCHEMA {schema}"))
    os.environ["DATABASE_URL"] = pg + "?options=-csearch_path%3D" + schema
else:
    os.environ["DATABASE_URL"] = "sqlite:///" + temp.name + "/test.db"

from backend.main import app
from backend.database import engine

client = TestClient(app)


def teardown_module():
    engine.dispose()
    if pg:
        with admin.begin() as conn:
            conn.execute(text(f"DROP SCHEMA {schema} CASCADE"))
        admin.dispose()
    temp.cleanup()


def produto(qtd=5):
    resposta = client.post("/produtos/", json={
        "nome": "Cabo", "preco": 0.10, "quantidade_estoque": qtd
    })
    assert resposta.status_code == 201
    return resposta.json()["id"]


def saldo(i):
    return client.get(f"/produtos/{i}").json()["quantidade_estoque"]


def pedido(*linhas):
    return {"cliente": "Loja", "itens": [
        {"produto_id": p, "quantidade": q} for p, q in linhas
    ]}


def test_saude_e_painel():
    assert client.get("/").json()["database"] == "online"
    assert client.get("/painel/").status_code == 200


def test_pedido_duplicado_sem_saldo():
    p = produto()
    r = client.post("/pedidos/", json=pedido((p, 3), (p, 3)))
    assert r.status_code == 400
    assert saldo(p) == 5


def test_edicao_cancelamento_e_precos():
    p = produto()
    r = client.post("/pedidos/", json=pedido((p, 1), (p, 2)))
    assert r.status_code == 201
    assert len(r.json()["itens"]) == 1
    assert r.json()["valorTotalPedido"] == 0.30
    assert saldo(p) == 2
    url = f"/pedidos/{r.json()['id']}"
    assert client.delete(f"/produtos/{p}").status_code == 409
    assert client.put(url, json=pedido((p, 6))).status_code == 400
    assert saldo(p) == 2
    assert client.get(url).json()["itens"][0]["quantidade"] == 3
    assert client.put(url, json=pedido((p, 4))).status_code == 200
    assert saldo(p) == 1
    assert client.delete(url).status_code == 204
    assert client.delete(url).status_code == 404
    assert saldo(p) == 5
    assert client.delete(f"/produtos/{p}").status_code == 204


def test_falha_no_segundo_item_desfaz_o_primeiro():
    p, q = produto(), produto(0)
    r = client.post("/pedidos/", json=pedido((p, 1), (q, 2)))
    assert r.status_code == 400
    assert saldo(p) == 5
    assert client.post("/pedidos/", json=pedido((p, 1), (99999, 1))).status_code == 404
    assert saldo(p) == 5


def test_ultima_unidade():
    p = produto(1)
    def reservar(_):
        return client.post("/pedidos/", json=pedido((p, 1))).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(reservar, range(2))) == [201, 400]
    assert saldo(p) == 0


@pytest.mark.parametrize("dados", [{"nome": " "}, {"preco": 1.234}, {"quantidade_estoque": -1}, {"nome": None}])
def test_atualizacao_invalida(dados):
    p = produto()
    assert client.put(f"/produtos/{p}", json=dados).status_code == 422
