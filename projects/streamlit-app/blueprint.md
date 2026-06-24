# Blueprint: Dashboard com Streamlit na Oracle Cloud

Esta documentação serve como base para você iniciar novas conversas com a IA focadas exclusivamente na criação de novos painéis Streamlit (substitutos do Metabase), aproveitando a infraestrutura que já deixamos pronta na Oracle Cloud.

Quando você iniciar o novo chat, pode **copiar e colar** todo esse documento na primeira mensagem para dar contexto à IA do que você já tem configurado!

---

## 1. Nossa Infraestrutura e Servidor
- **Servidor:** Instância Oracle Cloud (IP `204.216.177.159`).
- **Sistema Operacional:** Oracle Linux (semelhante ao CentOS/RedHat).
- **Usuário SSH:** `opc` (com chave de acesso no Windows local).
- **Banco de Dados (Data Warehouse):** PostgreSQL rodando na porta local `5432` da mesma máquina Oracle.
- **Liberação de Portas Web:** Temos uma regra liberada no firewall da Oracle Cloud para o intervalo de portas **`3000` a `3100`**. O NGINX cuida das portas 80/443, mas para novos projetos Streamlit, podemos subir diretamente em portas desse range (ex: `3002`, `3003`).

## 2. Bibliotecas Essenciais (Stack Python)
As aplicações Streamlit estão rodando em ambiente Python 3.9+ com as seguintes dependências base:
```txt
streamlit
pandas
psycopg2-binary
SQLAlchemy
plotly (para gráficos)
```

## 3. Estrutura de Arquitetura Multipage (Recomendada)
Para os novos relatórios que substituirão o Metabase, peça para a IA montar uma estrutura "Multipage App". O formato de pastas no servidor deve ficar assim:

```text
/home/opc/novo_projeto_bi/
├── Home.py                  # Arquivo principal (Menu inicial)
├── .streamlit/
│   └── config.toml          # (Opcional) Temas e configurações visuais
└── pages/
    ├── 01_Relatorio_Vendas.py
    └── 02_Dashboard_Logistica.py
```

## 4. Código Base de Conexão (PostgreSQL)
Quando for pedir para a IA montar os DataFrames (tabelas) conectando no seu banco, forneça este bloco de conexão que já está validado e funcionando para a sua instância:

```python
import pandas as pd
import psycopg2
import streamlit as st

@st.cache_data(ttl=600) # Mantém no cache por 10 min para não sobrecarregar o BD
def load_data(query):
    try:
        conn = psycopg2.connect(
            dbname="supplydash",
            user="postgres",
            password="suprimentos2024",
            host="127.0.0.1",
            port="5432"
        )
        df = pd.read_sql(query, conn)
        conn.close()
        return df
    except Exception as e:
        st.error(f"Erro ao conectar no banco: {e}")
        return pd.DataFrame()
```

## 5. Como rodar a aplicação em produção
Para colocar o novo projeto no ar e deixar rodando 24 horas (mesmo fechando o terminal), peça para a IA usar o comando `nohup`, subindo o projeto em uma porta livre (ex: `3002`):

```bash
# Derrubar a versão antiga (se houver)
pkill -f 'streamlit run /home/opc/novo_projeto_bi/Home.py'

# Subir a nova versão em background na porta 3002
nohup /home/opc/.local/bin/streamlit run /home/opc/novo_projeto_bi/Home.py --server.port 3002 > /home/opc/streamlit_novo_projeto.log 2>&1 &
```

> [!TIP]
> **Dica de Prompts para o Novo Chat:**
> - *"Crie um gráfico de barras usando a biblioteca Plotly que mostre as vendas por CD."*
> - *"Adicione filtros na barra lateral (`st.sidebar`) por Fornecedor e Mês."*
> - *"Faça a tela de Home ter 3 cartões (Métricas) com o Resumo Geral usando o `st.metric`."*
