# Gestão de estoque e pedidos

[![Testes em SQLite e PostgreSQL](https://github.com/luizfecurado/ProjetoGestaoEstoque/actions/workflows/testes.yml/badge.svg)](https://github.com/luizfecurado/ProjetoGestaoEstoque/actions/workflows/testes.yml)

Painel de vendas e reposição com uma API em **Python, FastAPI e SQLAlchemy**. O sistema reserva produtos ao registrar um pedido, recalcula a diferença na edição e devolve as unidades ao cancelar. O painel mostra o valor do estoque, a evolução dos pedidos e os itens que precisam de reposição.

![Prévia ilustrada do painel com dados fictícios](docs/assets/painel.svg)

## Experimente com dados fictícios

Use Python 3.11 ou 3.12. A demonstração cria um arquivo local `demo.db` com 8 produtos e 60 pedidos. Ele preserva as alterações entre execuções e independe do PostgreSQL e do arquivo `.env`.

```bash
git clone https://github.com/luizfecurado/ProjetoGestaoEstoque.git
cd ProjetoGestaoEstoque
python -m venv .venv
```

No PowerShell, execute `.\.venv\Scripts\Activate.ps1`. No Linux ou macOS, use `source .venv/bin/activate`.

```bash
python -m pip install -r backend/requirements.txt
python -m scripts.demo
```

Abra o [painel local](http://127.0.0.1:8000/painel/) ou a [documentação interativa da API](http://127.0.0.1:8000/docs).

1. Na visão geral, compare os pedidos dos últimos 7, 14 e 30 dias. O gráfico usa a data local do navegador.
2. Crie um pedido com duas linhas de um teclado cada. As 18 unidades iniciais passam para 16 e as linhas são consolidadas.
3. Em **Pedidos**, edite a quantidade para três. O saldo passa para 15. Cancele e confira a volta às 18 unidades.
4. Em **Produtos**, filtre os itens a repor e exporte o CSV. O arquivo inclui todas as páginas do filtro atual.

## Como o estoque permanece consistente

O saldo é atualizado na mesma transação dos itens e do pedido. Antes da baixa, a API soma as quantidades por produto. A atualização condicional só permite reservar o que está disponível. Se um item falhar, o banco desfaz todas as alterações do pedido.

| Operação | Resultado |
| --- | --- |
| Duas compras disputam a última unidade | Uma reserva é aceita. A outra recebe HTTP 400. |
| Um produto do pedido não existe | HTTP 404, sem baixa parcial dos demais itens. |
| Exclusão de produto presente em um pedido | HTTP 409, preservando a referência. |
| Edição apenas do cliente | Mantém itens e preços registrados. |
| Substituição dos itens | Recalcula o pedido com os preços atuais. |
| Cancelamento | Remove o pedido, recompõe o saldo e retira seu valor do gráfico. |

O valor do estoque é a soma de quantidade disponível × preço de venda atual. O gráfico soma os pedidos existentes pela data de criação. O alerta de reposição considera saldos inferiores a 10 unidades, incluindo produtos esgotados.

## PostgreSQL e Docker Compose

Para testar a pilha completa, configure `POSTGRES_USER`, `POSTGRES_PASSWORD` e `POSTGRES_DB` no seu `.env` local. Consulte [.env.example](.env.example). O Compose inicia uma base independente da demonstração.

```bash
docker compose up --build -d
docker compose ps
docker compose down
```

Acesse [Nginx](http://localhost/), [Swagger](http://localhost:8000/docs) ou [saúde da API](http://localhost:8000/). O volume do PostgreSQL persiste após o comando de parada.

## Testes de integração

```bash
python -m pip install -r backend/requirements-dev.txt
python -m pytest -q
```

A suíte usa SQLite temporário por padrão. O fluxo do GitHub Actions também executa os testes no PostgreSQL com um schema exclusivo. Para reproduzir essa etapa localmente, defina `TEST_POSTGRES_URL` com uma URL PostgreSQL sem parâmetros, em uma base de testes com permissão de criar schemas.

## Mapa do repositório

| Pasta | Conteúdo |
| --- | --- |
| [backend](backend/) | [Rotas FastAPI](backend/main.py), [regras de estoque](backend/crud.py), modelos, validação e dependências |
| [frontend](frontend/) | Painel em HTML, CSS e JavaScript |
| [infra](infra/) | Dockerfile da API, configuração do Nginx e inicialização do PostgreSQL |
| [scripts](scripts/) | [Demonstração](scripts/demo.py), migração, implantação e diagnósticos manuais |
| [tests](tests/) | [Testes de integração e concorrência](tests/test_estoque.py) |
| [docs](docs/) | [Exemplos da API](docs/DEMO.md), [modelagem](docs/MODELAGEM_DADOS.md), [diagrama](docs/DIAGRAMA_MODELAGEM.md) e imagens |
| [.github/workflows](.github/workflows/) | Testes automáticos no GitHub Actions |

Execute os comandos Python na raiz do repositório. Para subir apenas a API com o banco definido em `.env`, use `python -m uvicorn backend.main:app --reload`.

## Limites de uso

Este é um projeto para estudo e demonstração local. A API não exige autenticação. Use dados fictícios e mantenha o serviço em rede local. Para uso financeiro em produção, a persistência atual em ponto flutuante precisaria de uma migração para valores decimais de precisão fixa.

## Licença

MIT
