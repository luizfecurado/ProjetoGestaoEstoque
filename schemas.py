from pydantic import BaseModel, Field, model_validator
from typing import List, Optional
from datetime import datetime

# Schemas para Produto
class Dados(BaseModel):
    model_config = {"str_strip_whitespace": True, "allow_inf_nan": False}

    @model_validator(mode="after")
    def campos_obrigatorios(self):
        for campo in self.model_fields_set - {"descricao"}:
            if getattr(self, campo) is None:
                raise ValueError(f"{campo} não pode ser nulo")
        return self


class ProdutoBase(Dados):
    nome: str = Field(..., min_length=1, max_length=100, description="Nome do produto")
    descricao: Optional[str] = Field(None, description="Descrição do produto")
    preco: float = Field(..., gt=0, multiple_of=0.01, description="Preço unitário do produto")
    quantidade_estoque: int = Field(..., ge=0, description="Quantidade em estoque")

class ProdutoCreate(ProdutoBase):
    pass

class ProdutoUpdate(Dados):
    nome: Optional[str] = Field(None, min_length=1, max_length=100)
    descricao: Optional[str] = None
    preco: Optional[float] = Field(None, gt=0, multiple_of=0.01)
    quantidade_estoque: Optional[int] = Field(None, ge=0)

class Produto(ProdutoBase):
    id: int
    
    model_config = {"from_attributes": True}

# Schemas para Item do Pedido
class ItemPedidoBase(Dados):
    produto_id: int = Field(..., description="ID do produto")
    quantidade: int = Field(..., gt=0, description="Quantidade do item")

class ItemPedidoCreate(ItemPedidoBase):
    pass

class ItemPedido(ItemPedidoBase):
    id: int
    pedido_id: int
    nome_produto: str
    preco_unitario: float
    valor_total_item: float
    
    model_config = {"from_attributes": True}

# Schemas para Pedido
class PedidoBase(Dados):
    cliente: str = Field(..., min_length=1, max_length=100, description="Nome do cliente")
    itens: List[ItemPedidoCreate] = Field(..., min_length=1, description="Lista de itens do pedido")

class PedidoCreate(PedidoBase):
    pass

class PedidoUpdate(Dados):
    cliente: Optional[str] = Field(None, min_length=1, max_length=100)
    itens: Optional[List[ItemPedidoCreate]] = Field(None, min_length=1)

class Pedido(BaseModel):
    id: int
    cliente: str
    itens: List[ItemPedido]
    valorTotalPedido: float
    dataPedido: datetime
    
    model_config = {"from_attributes": True, "arbitrary_types_allowed": True}

# Schema para resposta de erro
class ErrorResponse(BaseModel):
    detail: str
