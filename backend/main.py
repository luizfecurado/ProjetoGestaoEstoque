from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI, Depends, HTTPException, status, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
from backend import models
from backend import schemas
from backend import crud
from backend.database import engine, get_db, create_tables, test_database_connection
from backend.config import settings

# Criar tabelas no banco de dados
create_tables()

# Configuração da aplicação FastAPI
app = FastAPI(
    title=settings.APP_NAME,
    description="API CRUD completa para gestão de produtos, estoque e pedidos",
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configuração de CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Endpoints para Produtos
@app.post("/produtos/", response_model=schemas.Produto, status_code=status.HTTP_201_CREATED, 
          summary="Criar Produto", description="Cria um novo produto no sistema")
def criar_produto(produto: schemas.ProdutoCreate, db: Session = Depends(get_db)):
    """
    Cria um novo produto com as seguintes informações:
    
    - **nome**: Nome do produto (obrigatório)
    - **descricao**: Descrição do produto (opcional)
    - **preco**: Preço unitário (deve ser maior que zero)
    - **quantidade_estoque**: Quantidade inicial em estoque (deve ser zero ou maior)
    """
    return crud.ProdutoCRUD.criar_produto(db=db, produto=produto)

@app.get("/produtos/", response_model=List[schemas.Produto], 
         summary="Listar Produtos", description="Retorna lista de todos os produtos")
def listar_produtos(skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db)):
    """
    Lista todos os produtos com paginação:
    
    - **skip**: Número de registros para pular (padrão: 0)
    - **limit**: Número máximo de registros a retornar (padrão: 100)
    """
    produtos = crud.ProdutoCRUD.listar_produtos(db=db, skip=skip, limit=limit)
    return produtos

@app.get("/produtos/{produto_id}", response_model=schemas.Produto,
         summary="Obter Produto", description="Retorna um produto específico por ID")
def obter_produto(produto_id: int, db: Session = Depends(get_db)):
    """
    Obtém um produto específico pelo ID:
    
    - **produto_id**: ID único do produto
    """
    produto = crud.ProdutoCRUD.obter_produto(db=db, produto_id=produto_id)
    if produto is None:
        raise HTTPException(status_code=404, detail="Produto não encontrado")
    return produto

@app.put("/produtos/{produto_id}", response_model=schemas.Produto,
         summary="Atualizar Produto", description="Atualiza um produto existente")
def atualizar_produto(produto_id: int, produto: schemas.ProdutoUpdate, db: Session = Depends(get_db)):
    """
    Atualiza um produto existente:
    
    - **produto_id**: ID do produto a ser atualizado
    - **produto**: Dados para atualização (todos os campos são opcionais)
    """
    produto_atualizado = crud.ProdutoCRUD.atualizar_produto(db=db, produto_id=produto_id, produto_update=produto)
    if produto_atualizado is None:
        raise HTTPException(status_code=404, detail="Produto não encontrado")
    return produto_atualizado

@app.delete("/produtos/{produto_id}", status_code=status.HTTP_204_NO_CONTENT,
            summary="Excluir Produto", description="Remove um produto do sistema")
def excluir_produto(produto_id: int, db: Session = Depends(get_db)):
    """
    Remove um produto do sistema:
    
    - **produto_id**: ID do produto a ser removido
    """
    sucesso = crud.ProdutoCRUD.excluir_produto(db=db, produto_id=produto_id)
    if not sucesso:
        raise HTTPException(status_code=404, detail="Produto não encontrado")

# Endpoints para Pedidos
@app.post("/pedidos/", response_model=schemas.Pedido, status_code=status.HTTP_201_CREATED,
          summary="Criar Pedido", description="Cria um novo pedido e atualiza o estoque")
def criar_pedido(pedido: schemas.PedidoCreate, db: Session = Depends(get_db)):
    """
    Cria um novo pedido com as seguintes informações:
    
    - **cliente**: Nome do cliente (obrigatório)
    - **itens**: Lista de itens do pedido (deve ter pelo menos um item)
        - **produto_id**: ID do produto
        - **quantidade**: Quantidade do item (deve ser maior que zero)
    
    O sistema automaticamente:
    - Valida se os produtos existem
    - Verifica se há estoque suficiente
    - Calcula os valores totais
    - Atualiza o estoque dos produtos
    """
    return crud.PedidoCRUD.criar_pedido(db=db, pedido=pedido)

@app.get("/pedidos/", response_model=List[schemas.Pedido],
         summary="Listar Pedidos", description="Retorna lista de todos os pedidos")
def listar_pedidos(skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db)):
    """
    Lista todos os pedidos com paginação:
    
    - **skip**: Número de registros para pular (padrão: 0)
    - **limit**: Número máximo de registros a retornar (padrão: 100)
    """
    pedidos = crud.PedidoCRUD.listar_pedidos(db=db, skip=skip, limit=limit)
    return pedidos

@app.get("/pedidos/{pedido_id}", response_model=schemas.Pedido,
         summary="Obter Pedido", description="Retorna um pedido específico por ID")
def obter_pedido(pedido_id: int, db: Session = Depends(get_db)):
    """
    Obtém um pedido específico pelo ID:
    
    - **pedido_id**: ID único do pedido
    """
    pedido = crud.PedidoCRUD.obter_pedido(db=db, pedido_id=pedido_id)
    if pedido is None:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    return pedido

@app.put("/pedidos/{pedido_id}", response_model=schemas.Pedido,
         summary="Atualizar Pedido", description="Atualiza um pedido existente")
def atualizar_pedido(pedido_id: int, pedido: schemas.PedidoUpdate, db: Session = Depends(get_db)):
    """
    Atualiza um pedido existente:
    
    - **pedido_id**: ID do pedido a ser atualizado
    - **pedido**: Dados para atualização
    
    O sistema automaticamente:
    - Restaura o estoque dos itens antigos
    - Valida os novos itens
    - Atualiza o estoque dos novos itens
    - Recalcula o valor total
    """
    pedido_atualizado = crud.PedidoCRUD.atualizar_pedido(db=db, pedido_id=pedido_id, pedido_update=pedido)
    if pedido_atualizado is None:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    return pedido_atualizado

@app.delete("/pedidos/{pedido_id}", status_code=status.HTTP_204_NO_CONTENT,
            summary="Excluir Pedido", description="Remove um pedido e restaura o estoque")
def excluir_pedido(pedido_id: int, db: Session = Depends(get_db)):
    """
    Remove um pedido do sistema:
    
    - **pedido_id**: ID do pedido a ser removido
    
    O sistema automaticamente restaura o estoque dos produtos do pedido.
    """
    sucesso = crud.PedidoCRUD.excluir_pedido(db=db, pedido_id=pedido_id)
    if not sucesso:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")

# Endpoint de saúde da API
@app.get("/", summary="Status da API", description="Verifica se a API está funcionando")
def status_api():
    """
    Endpoint de verificação de status da API.
    Retorna uma mensagem confirmando que a API está funcionando.
    """
    db_status = "online" if test_database_connection() else "offline"
    
    return {
        "message": f"{settings.APP_NAME} funcionando!",
        "status": "online",
        "database": db_status,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "redoc": "/redoc"
    }

# Mesma interface no Uvicorn local e no Nginx do Docker.
app.mount("/painel", StaticFiles(directory=Path(__file__).resolve().parents[1] / "frontend", html=True), name="painel")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app, 
        host=settings.HOST, 
        port=settings.PORT,
        reload=settings.DEBUG
    )
