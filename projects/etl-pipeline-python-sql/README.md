# Estudo de Caso: Pipeline de Dados Automatizado (ETL & SQL)

## 📌 O Problema
O negócio precisava acompanhar indicadores chave de desempenho (KPIs) logísticos, como o *Case Fill Rate*, tempo de trânsito e ocorrências (faltas e avarias). 
Originalmente, esses dados estavam descentralizados em múltiplas planilhas do Excel com dezenas de milhares de linhas, tornando a análise manual demorada, propensa a erros e difícil de escalar.

## 💡 A Solução
Desenvolvi um **Pipeline ETL (Extract, Transform, Load) automatizado** utilizando Python e SQL para extrair os dados brutos das planilhas, aplicar regras de negócio complexas, limpar inconsistências e carregar tudo em um banco de dados relacional.
Isso permitiu a criação de um modelo de dados escalável e o consumo em tempo real por ferramentas de Business Intelligence (como Metabase e Power BI).

## ⚙️ Arquitetura e Tecnologias
* **Python (Pandas, SQLAlchemy):** Usado para ler os dados (`.xlsx`, `.csv`), higienizar strings, tipar colunas, realizar hash de registros (para evitar duplicidade) e carregar via *upsert* no banco de dados.
* **SQL (PostgreSQL):** Modelagem de dados através de *Fact Tables* e *Dimension Tables*, criação de índices para performance e *Views Analíticas* prontas para consumo de dashboards.
* **Automação:** Scripts orquestrados para rodar diariamente e atualizar o repositório central.

## 📂 Navegação pelo Código
- [`src/etl_processor.py`](src/etl_processor.py): Script Python robusto responsável pela extração, normalização de texto, formatação de datas, merge de colunas complexas (como dados de faltas em JSON-like arrays) e inserção no Banco de Dados.
- [`sql/schema.sql`](sql/schema.sql): Arquivo contendo os comandos DDL para criação do *Data Warehouse*, incluindo tabelas, constraints de chaves estrangeiras, índices e a regra de negócio centralizada nas *Views* (`v_case_fill_base_oficial`, etc).

> *Nota: Alguns nomes de tabelas, caminhos de arquivo e identificadores foram alterados neste repositório por questões de confidencialidade.*
