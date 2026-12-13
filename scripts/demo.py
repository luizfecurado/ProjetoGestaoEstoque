"""Demonstração local com dados fictícios e banco SQLite independente."""
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path


def run():
    path = Path(__file__).resolve().parents[1] / "demo.db"
    if not path.exists():
        # Reserva um arquivo novo. Nunca roda a carga no banco configurado no .env.
        path.touch(exist_ok=False)
        novo = True
    else:
        novo = False
    os.environ["DATABASE_URL"] = "sqlite:///" + path.as_posix()
    import uvicorn
    from backend.main import app
    from backend.database import SessionLocal
    from backend.models import Produto, Pedido, ItemPedido

    if novo:
        catalogo = [
            ("Teclado mecânico", "USB-C · ABNT2", 349.90, 18),
            ("Mouse sem fio", "Bluetooth · grafite", 129.90, 6),
            ("Monitor 24 polegadas", "IPS · Full HD", 879, 12),
            ("Hub USB-C", "5 portas", 189.50, 3),
            ("Suporte para notebook", "Alumínio", 119, 27),
            ("Webcam HD", "1080p", 249.90, 0),
            ("Cabo HDMI", "2 metros", 39, 41),
            ("Headset USB", "Com microfone", 229.90, 22),
        ]
        with SessionLocal.begin() as db:
            produtos = [Produto(nome=n, descricao=d, preco=p, quantidade_estoque=q)
                        for n, d, p, q in catalogo]
            db.add_all(produtos)
            db.flush()
            for dia in range(30):
                for j in range(1 + dia % 3):
                    p = produtos[(dia + 2*j) % len(produtos)]
                    q = 1 + (dia+j) % 3
                    total = round(q * p.preco, 2)
                    db.add(Pedido(
                        cliente=["Estúdio Norte", "Loja Central", "Oficina Horizonte"][j],
                        dataPedido=datetime.now(timezone.utc) - timedelta(days=dia),
                        valorTotalPedido=total,
                        itens=[ItemPedido(produto_id=p.id, nome_produto=p.nome,
                                          preco_unitario=p.preco, quantidade=q,
                                          valor_total_item=total)]
                    ))
    porta = int(os.getenv("DEMO_PORT", "8000"))
    print(f"Painel em http://127.0.0.1:{porta}/painel/", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=porta)


if __name__ == "__main__":
    run()
