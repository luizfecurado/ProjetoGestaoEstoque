-- Script de inicialização do banco de dados
-- Este script é executado automaticamente quando o container PostgreSQL é criado

-- Criar extensões necessárias
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Comentário sobre o banco
-- O nome do banco é definido por POSTGRES_DB.

-- Verificar se as tabelas já existem (serão criadas pelo SQLAlchemy)
-- Este script serve principalmente para configurações iniciais
