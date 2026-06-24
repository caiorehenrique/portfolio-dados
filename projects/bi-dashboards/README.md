# Estudo de Caso: Modelagem Avançada e Dashboards Corporativos (Power BI)

## 📌 O Problema
Acompanhar o Faturamento diário e a eficiência das Rotas logísticas era um desafio devido ao volume de dados e à falta de integração entre os sistemas ERP e roteirizadores. A diretoria precisava de uma visão gerencial clara para tomada de decisão rápida, identificando gargalos nas entregas e flutuações no faturamento.

## 💡 A Solução
Desenvolvi modelos de dados analíticos utilizando a abordagem **Star Schema**, conectando tabelas Fato (vendas, entregas realizadas) a tabelas Dimensão (calendário, clientes, produtos, veículos).
Com o Power BI, criei visuais interativos que permitem drill-down desde a visão macro (nacional) até o detalhe por motorista ou filial.

## ⚙️ Modelagem e DAX
* **Data Modeling:** Estruturação em Star Schema garantindo alta performance de atualização e renderização dos visuais, minimizando relacionamentos muitos-para-muitos.
* **Inteligência de Tempo (Time Intelligence):** Uso intensivo de DAX para comparações de faturamento MoM (Month over Month), YoY (Year over Year), e cálculo de metas *Year to Date (YTD)*.
* **Métricas Logísticas:** Fórmulas customizadas para calcular OTIF (On Time In Full) e taxa de ocupação dos veículos.

## 📂 Arquivos no Repositório
- [`dashboards/Faturamento.pbix`](dashboards/Faturamento.pbix): Dashboard focado em análise financeira. *(O arquivo não contém os dados originais da empresa)*.
- [`dashboards/Rotas.pbix`](dashboards/Rotas.pbix): Dashboard de eficiência logística e acompanhamento de entregas. *(O arquivo não contém os dados originais da empresa)*.
- [`dummy_data_scripts/generate_dummy_data.py`](dummy_data_scripts/generate_dummy_data.py): Script em Python que criei para gerar bases de dados com a mesma estrutura do meu modelo original. Isso permite rodar os relatórios localmente com dados fictícios para fins de demonstração.

> *Como usar o dummy data:* Execute o script Python para gerar os arquivos `.csv`. No Power BI, altere as configurações da Fonte de Dados para apontar para estes arquivos recém-gerados e clique em Atualizar.
