from sqlalchemy.orm import Session
from collections import Counter
from decimal import Decimal
from sqlalchemy.orm import selectinload
from typing import List, Optional
from backend import models
from backend import schemas
from fastapi import HTTPException

# Operações CRUD para Produtos
class ProdutoCRUD:
    @staticmethod
    def criar_produto(db: Session, produto: schemas.ProdutoCreate) -> models.Produto:
        db_produto = models.Produto(**produto.model_dump())
        db.add(db_produto)
        db.commit()
        db.refresh(db_produto)
        return db_produto
    
    @staticmethod
    def obter_produto(db: Session, produto_id: int) -> Optional[models.Produto]:
        return db.query(models.Produto).filter(models.Produto.id == produto_id).first()
    
    @staticmethod
    def listar_produtos(db: Session, skip: int = 0, limit: int = 100) -> List[models.Produto]:
        return db.query(models.Produto).order_by(models.Produto.id).offset(skip).limit(limit).all()
    
    @staticmethod
    def atualizar_produto(db: Session, produto_id: int, produto_update: schemas.ProdutoUpdate) -> Optional[models.Produto]:
        db_produto = db.query(models.Produto).filter_by(id=produto_id).with_for_update().first()
        if not db_produto:
            return None
        
        update_data = produto_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_produto, field, value)
        
        db.commit()
        db.refresh(db_produto)
        return db_produto
    
    @staticmethod
    def excluir_produto(db: Session, produto_id: int) -> bool:
        db_produto = db.query(models.Produto).filter_by(id=produto_id).with_for_update().first()
        if not db_produto:
            return False
        
        if db_produto.itens_pedido:
            raise HTTPException(409, "Este produto faz parte de um pedido e não pode ser excluído.")
        db.delete(db_produto)
        db.commit()
        return True
    
    @staticmethod
    def atualizar_estoque(db: Session, produto_id: int, quantidade: int) -> bool:
        """Atualiza a quantidade em estoque de um produto"""
        db_produto = db.query(models.Produto).filter_by(id=produto_id).with_for_update().first()
        if not db_produto:
            return False
        
        nova_quantidade = db_produto.quantidade_estoque + quantidade
        if nova_quantidade < 0:
            raise HTTPException(status_code=400, detail="Quantidade em estoque insuficiente")
        
        db_produto.quantidade_estoque = nova_quantidade
        db.commit()
        return True

# Operações CRUD para Pedidos

def _substituir_itens(db, pedido, itens):
    """Reserva apenas a diferença entre o saldo anterior e o novo pedido."""
    anteriores, novos = Counter(), Counter()
    for item in pedido.itens:
        anteriores[item.produto_id] += item.quantidade
    for item in itens:
        novos[item.produto_id] += item.quantidade

    # Uma ordem fixa para adquirir os bloqueios evita ciclos entre pedidos.
    produtos = {}
    for codigo in sorted(set(anteriores) | set(novos)):
        delta = novos[codigo] - anteriores[codigo]
        saldo = models.Produto.quantidade_estoque
        alterados = (db.query(models.Produto)
                     .filter(models.Produto.id == codigo, saldo >= delta)
                     .update({saldo: saldo - delta}, synchronize_session=False))
        produto = db.get(models.Produto, codigo, populate_existing=True)
        if produto is None:
            raise HTTPException(404, f"Produto {codigo} não encontrado")
        if not alterados:
            raise HTTPException(400, f"Estoque insuficiente para {produto.nome}.")
        produtos[codigo] = produto

    pedido.itens.clear()
    total = Decimal("0.00")
    for codigo, quantidade in novos.items():
        produto = produtos[codigo]
        subtotal = Decimal(str(produto.preco)) * quantidade
        total += subtotal
        pedido.itens.append(models.ItemPedido(
            produto_id=codigo, nome_produto=produto.nome, quantidade=quantidade,
            preco_unitario=produto.preco, valor_total_item=float(subtotal)
        ))
    pedido.valorTotalPedido = float(total)


class PedidoCRUD:
    @staticmethod
    def criar_pedido(db: Session, pedido: schemas.PedidoCreate):
        with db.begin():
            novo = models.Pedido(cliente=pedido.cliente)
            db.add(novo)
            _substituir_itens(db, novo, pedido.itens)
        return novo

    @staticmethod
    def obter_pedido(db: Session, pedido_id: int):
        return db.get(models.Pedido, pedido_id)

    @staticmethod
    def listar_pedidos(db: Session, skip: int = 0, limit: int = 100):
        return (db.query(models.Pedido).options(selectinload(models.Pedido.itens))
                .order_by(models.Pedido.id.desc()).offset(skip).limit(limit).all())

    @staticmethod
    def atualizar_pedido(db: Session, pedido_id: int, pedido_update: schemas.PedidoUpdate):
        with db.begin():
            pedido = db.get(models.Pedido, pedido_id, with_for_update=True)
            if pedido is None:
                return None
            if pedido_update.itens is not None:
                _substituir_itens(db, pedido, pedido_update.itens)
            if pedido_update.cliente is not None:
                pedido.cliente = pedido_update.cliente
        return pedido

    @staticmethod
    def excluir_pedido(db: Session, pedido_id: int):
        with db.begin():
            pedido = db.get(models.Pedido, pedido_id, with_for_update=True)
            if pedido is None:
                return False
            _substituir_itens(db, pedido, [])
            db.delete(pedido)
        return True
