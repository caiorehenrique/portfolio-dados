CREATE SCHEMA IF NOT EXISTS suprimentos_bi;

CREATE TABLE IF NOT EXISTS suprimentos_bi.case_fill_base_dados (
    record_hash text PRIMARY KEY,
    source_workbook text NOT NULL,
    source_sheet text NOT NULL,
    source_row_number integer NOT NULL,
    loaded_at timestamptz NOT NULL DEFAULT now(),

    entregas numeric,
    lancamento_app text,
    rota text,
    crossdocking text,
    grupo_matinal text,
    rede text,
    loja text,
    razao_social text,
    cidade text,
    estado text,
    regiao text,
    data_chegada date,
    hora_chegada time,
    data_ref date,
    hora_ref time,
    transportadora text,
    nr_pedido text,
    nr_pedido_sgc text,
    nr_notas_fiscais text,
    qtde_cx_pedidas numeric,
    qtde_cx_faturadas numeric,
    qtde_entregue numeric,
    qtde_falta_original numeric,
    qtde_falta numeric,
    qtde_avaria numeric,
    recebto_avaria numeric,
    qtde_fora_temp numeric,
    recebto_temp numeric,
    qtde_vencida numeric,
    entrega_no_prazo numeric,
    data_prevista date,
    hora_prevista time,
    temp_congelado_flag numeric,
    temp_resfriado_flag numeric,
    prod_dentro_validade numeric,
    prod_sem_avaria numeric,
    sem_falta_na_entrega numeric,
    calc_pedido_perfeito numeric,
    obs text,
    loja_1 text,
    numero text,
    loja_2 text,
    cod_entrega text,
    motorista text,
    observacoes text,
    semana text,
    temp_resfriado_c numeric,
    temp_congelado_c numeric,
    dia_hora_realizado timestamp,
    dia_hora_realizado_2 timestamp,
    dia_da_semana_ciclo text,
    conc text,
    dia_ciclo numeric,
    hrs_ciclo numeric,
    dia_da_semana_ciclo_data date,
    dia_hora_ciclo timestamp,
    min_combinada_menos_3h timestamp,
    max_combinada_mais_3h timestamp,
    on_time_ciclo numeric,
    apoio text,
    janela text,
    entrega_no_prazo_ciclo numeric,
    empresa_faturamento text,
    rede_1 text,
    bold_semana_pos_picking numeric,
    semana_entrega numeric,
    analise_pos_picking text,

    rede_norm text,
    empresa_faturamento_norm text,
    analise_pos_picking_norm text
);

CREATE INDEX IF NOT EXISTS idx_case_fill_base_data_ref
    ON suprimentos_bi.case_fill_base_dados (data_ref);

CREATE INDEX IF NOT EXISTS idx_case_fill_base_rede_norm
    ON suprimentos_bi.case_fill_base_dados (rede_norm);

CREATE INDEX IF NOT EXISTS idx_case_fill_base_analise_norm
    ON suprimentos_bi.case_fill_base_dados (analise_pos_picking_norm);

CREATE INDEX IF NOT EXISTS idx_case_fill_base_loja
    ON suprimentos_bi.case_fill_base_dados (loja);

CREATE TABLE IF NOT EXISTS suprimentos_bi.case_fill_faltas_itens (
    item_record_hash text PRIMARY KEY,
    parent_record_hash text NOT NULL REFERENCES suprimentos_bi.case_fill_base_dados(record_hash),
    source_workbook text NOT NULL,
    source_sheet text NOT NULL,
    source_row_number integer NOT NULL,
    loaded_at timestamptz NOT NULL DEFAULT now(),
    data_ref date,
    rede text,
    loja text,
    transportadora text,
    nr_pedido text,
    nr_pedido_sgc text,
    cod_item text,
    desc_item_kpi text,
    desc_item_sce text,
    quantidade_item_sce numeric,
    qtde_falta_linha_kpi numeric,
    observacao_item_sce text,
    tipo_ocorrencia_sce text,
    grupo_nome_sce text,
    ocorrencia_status_sce text,
    classificacao_setor text,
    classificacao_grupo text,
    classificacao_subgrupo text,
    categoria_termica text
);

CREATE INDEX IF NOT EXISTS idx_case_fill_faltas_itens_data_ref
    ON suprimentos_bi.case_fill_faltas_itens (data_ref);

CREATE INDEX IF NOT EXISTS idx_case_fill_faltas_itens_cod_item
    ON suprimentos_bi.case_fill_faltas_itens (cod_item);

CREATE INDEX IF NOT EXISTS idx_case_fill_faltas_itens_categoria_termica
    ON suprimentos_bi.case_fill_faltas_itens (categoria_termica);

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_base_oficial AS
SELECT *
FROM suprimentos_bi.case_fill_base_dados
WHERE data_ref IS NOT NULL
  AND empresa_faturamento IS NOT NULL;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_kpi_bbi2_daily AS
SELECT
    data_ref,
    rede,
    empresa_faturamento,
    bold_semana_pos_picking,
    analise_pos_picking,
    SUM(COALESCE(qtde_cx_faturadas, 0)) AS qtde_cx_faturadas,
    SUM(COALESCE(qtde_falta, 0)) AS qtde_falta,
    ROUND(
        1 - (
            SUM(COALESCE(qtde_falta, 0)) /
            NULLIF(SUM(COALESCE(qtde_cx_faturadas, 0)), 0)
        ),
        6
    ) AS case_fill
FROM suprimentos_bi.v_case_fill_base_oficial
WHERE analise_pos_picking_norm = 'POS PICKING'
GROUP BY
    data_ref,
    rede,
    empresa_faturamento,
    bold_semana_pos_picking,
    analise_pos_picking;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_kpi_bbi2_matrix AS
SELECT
    data_ref,
    rede,
    SUM(COALESCE(qtde_cx_faturadas, 0)) AS qtde_cx_faturadas,
    SUM(COALESCE(qtde_falta, 0)) AS qtde_falta,
    ROUND(
        1 - (
            SUM(COALESCE(qtde_falta, 0)) /
            NULLIF(SUM(COALESCE(qtde_cx_faturadas, 0)), 0)
        ),
        6
    ) AS case_fill
FROM suprimentos_bi.v_case_fill_base_oficial
WHERE analise_pos_picking_norm = 'POS PICKING'
GROUP BY
    data_ref,
    rede;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_kpi_bbi2_faltas AS
SELECT
    data_ref,
    rede,
    loja,
    qtde_falta,
    observacoes,
    empresa_faturamento,
    bold_semana_pos_picking,
    analise_pos_picking
FROM suprimentos_bi.v_case_fill_base_oficial
WHERE COALESCE(qtde_falta, 0) > 0;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_dashboard_daily AS
SELECT
    data_ref,
    empresa_faturamento,
    rede,
    loja,
    qtde_cx_pedidas,
    qtde_cx_faturadas,
    qtde_entregue,
    qtde_falta,
    qtde_avaria,
    qtde_vencida,
    qtde_fora_temp,
    observacoes,
    analise_pos_picking,
    analise_pos_picking_norm
FROM suprimentos_bi.v_case_fill_base_oficial;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_dashboard_daily_summary AS
SELECT
    data_ref,
    empresa_faturamento,
    rede,
    analise_pos_picking,
    SUM(COALESCE(qtde_cx_faturadas, 0)) AS qtde_cx_faturadas,
    SUM(COALESCE(qtde_entregue, 0)) AS qtde_entregue,
    SUM(COALESCE(qtde_falta, 0)) AS qtde_falta,
    ROUND(
        1 - (
            SUM(COALESCE(qtde_falta, 0)) /
            NULLIF(SUM(COALESCE(qtde_cx_faturadas, 0)), 0)
        ),
        6
    ) AS case_fill
FROM suprimentos_bi.v_case_fill_base_oficial
WHERE analise_pos_picking_norm = 'POS PICKING'
GROUP BY
    data_ref,
    empresa_faturamento,
    rede,
    analise_pos_picking;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_dashboard_latest_day_summary AS
WITH latest_day AS (
    SELECT MAX(data_ref) AS data_ref
    FROM suprimentos_bi.v_case_fill_base_oficial
)
SELECT
    b.data_ref,
    b.empresa_faturamento,
    b.rede,
    SUM(COALESCE(b.qtde_cx_faturadas, 0)) AS qtde_cx_faturadas,
    SUM(COALESCE(b.qtde_entregue, 0)) AS qtde_entregue,
    SUM(COALESCE(b.qtde_falta, 0)) AS qtde_falta,
    ROUND(
        1 - (
            SUM(COALESCE(b.qtde_falta, 0)) /
            NULLIF(SUM(COALESCE(b.qtde_cx_faturadas, 0)), 0)
        ),
        6
    ) AS case_fill
FROM suprimentos_bi.v_case_fill_base_oficial b
JOIN latest_day d
    ON b.data_ref = d.data_ref
WHERE b.analise_pos_picking_norm = 'POS PICKING'
GROUP BY
    b.data_ref,
    b.empresa_faturamento,
    b.rede;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_dashboard_latest_day_faltas AS
WITH latest_day AS (
    SELECT MAX(data_ref) AS data_ref
    FROM suprimentos_bi.v_case_fill_base_oficial
),
ranked AS (
    SELECT
        b.data_ref,
        b.empresa_faturamento,
        b.rede,
        b.loja,
        b.qtde_falta,
        b.observacoes,
        ROW_NUMBER() OVER (
            PARTITION BY b.data_ref, b.empresa_faturamento, b.rede
            ORDER BY COALESCE(b.qtde_falta, 0) DESC, b.loja
        ) AS ranking_rede
    FROM suprimentos_bi.v_case_fill_base_oficial b
    JOIN latest_day d
        ON b.data_ref = d.data_ref
    WHERE b.analise_pos_picking_norm = 'POS PICKING'
      AND COALESCE(b.qtde_falta, 0) > 0
)
SELECT
    data_ref,
    empresa_faturamento,
    rede,
    loja,
    qtde_falta,
    observacoes,
    ranking_rede
FROM ranked;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_faltas_itens_daily AS
SELECT
    data_ref,
    rede,
    loja,
    transportadora,
    cod_item,
    COALESCE(desc_item_sce, desc_item_kpi) AS desc_item,
    quantidade_item_sce,
    qtde_falta_linha_kpi,
    categoria_termica,
    classificacao_setor,
    classificacao_grupo,
    classificacao_subgrupo,
    CASE
        WHEN COALESCE(quantidade_item_sce, 0) = 0 THEN 0
        ELSE 1
    END AS possui_quantidade_sce,
    CASE
        WHEN quantidade_item_sce IS NOT NULL
         AND quantidade_item_sce <> TRUNC(quantidade_item_sce)
        THEN 1
        ELSE 0
    END AS quantidade_sce_fracionada
FROM suprimentos_bi.case_fill_faltas_itens;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_faltas_itens_resumo AS
SELECT
    data_ref,
    rede,
    categoria_termica,
    cod_item,
    COALESCE(MAX(desc_item_sce), MAX(desc_item_kpi)) AS desc_item,
    COUNT(*) AS ocorrencias_item,
    COUNT(DISTINCT parent_record_hash) AS entregas_impactadas,
    SUM(COALESCE(quantidade_item_sce, 0)) AS quantidade_item_sce_total,
    SUM(
        CASE
            WHEN COALESCE(quantidade_item_sce, 0) > 0 THEN 1
            ELSE 0
        END
    ) AS linhas_com_quantidade_sce,
    SUM(
        CASE
            WHEN quantidade_item_sce IS NOT NULL
             AND quantidade_item_sce <> TRUNC(quantidade_item_sce)
            THEN 1
            ELSE 0
        END
    ) AS linhas_quantidade_sce_fracionada
FROM suprimentos_bi.case_fill_faltas_itens
GROUP BY
    data_ref,
    rede,
    categoria_termica,
    cod_item;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_faltas_itens_top AS
SELECT
    rede,
    categoria_termica,
    cod_item,
    COALESCE(MAX(desc_item_sce), MAX(desc_item_kpi)) AS desc_item,
    COUNT(*) AS ocorrencias_item,
    COUNT(DISTINCT parent_record_hash) AS entregas_impactadas,
    SUM(COALESCE(quantidade_item_sce, 0)) AS quantidade_item_sce_total,
    SUM(
        CASE
            WHEN COALESCE(quantidade_item_sce, 0) > 0 THEN 1
            ELSE 0
        END
    ) AS linhas_com_quantidade_sce,
    SUM(
        CASE
            WHEN quantidade_item_sce IS NOT NULL
             AND quantidade_item_sce <> TRUNC(quantidade_item_sce)
            THEN 1
            ELSE 0
        END
    ) AS linhas_quantidade_sce_fracionada
FROM suprimentos_bi.case_fill_faltas_itens
GROUP BY
    rede,
    categoria_termica,
    cod_item;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_faltas_itens_metricas AS
SELECT
    data_ref,
    rede,
    categoria_termica,
    COUNT(*) AS ocorrencias_item,
    COUNT(DISTINCT parent_record_hash) AS entregas_impactadas,
    SUM(COALESCE(quantidade_item_sce, 0)) AS quantidade_item_sce_total,
    SUM(
        CASE
            WHEN COALESCE(quantidade_item_sce, 0) > 0 THEN 1
            ELSE 0
        END
    ) AS linhas_com_quantidade_sce,
    SUM(
        CASE
            WHEN quantidade_item_sce IS NOT NULL
             AND quantidade_item_sce <> TRUNC(quantidade_item_sce)
            THEN 1
            ELSE 0
        END
    ) AS linhas_quantidade_sce_fracionada
FROM suprimentos_bi.case_fill_faltas_itens
GROUP BY
    data_ref,
    rede,
    categoria_termica;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_faltas_itens_rateio_kpi AS
WITH itens_base AS (
    SELECT
        i.item_record_hash,
        i.parent_record_hash,
        i.data_ref,
        i.rede,
        i.loja,
        i.transportadora,
        i.nr_pedido,
        i.nr_pedido_sgc,
        i.cod_item,
        COALESCE(i.desc_item_sce, i.desc_item_kpi) AS desc_item,
        i.desc_item_kpi,
        i.desc_item_sce,
        i.quantidade_item_sce,
        i.qtde_falta_linha_kpi,
        i.categoria_termica,
        i.classificacao_setor,
        i.classificacao_grupo,
        i.classificacao_subgrupo,
        CASE
            WHEN UPPER(COALESCE(i.desc_item_sce, i.desc_item_kpi, '')) LIKE '%FILE MIGNON%' THEN true
            ELSE false
        END AS item_medido_por_peso,
        CASE
            WHEN i.quantidade_item_sce IS NULL THEN NULL::numeric
            WHEN UPPER(COALESCE(i.desc_item_sce, i.desc_item_kpi, '')) LIKE '%FILE MIGNON%' THEN ROUND(i.quantidade_item_sce, 2)
            WHEN i.quantidade_item_sce = TRUNC(i.quantidade_item_sce) THEN i.quantidade_item_sce
            WHEN i.quantidade_item_sce - TRUNC(i.quantidade_item_sce) <= 0.5 THEN TRUNC(i.quantidade_item_sce)
            ELSE CEIL(i.quantidade_item_sce)
        END AS quantidade_item_sce_normalizada,
        CASE
            WHEN COALESCE(
                CASE
                    WHEN i.quantidade_item_sce IS NULL THEN NULL::numeric
                    WHEN UPPER(COALESCE(i.desc_item_sce, i.desc_item_kpi, '')) LIKE '%FILE MIGNON%' THEN ROUND(i.quantidade_item_sce, 2)
                    WHEN i.quantidade_item_sce = TRUNC(i.quantidade_item_sce) THEN i.quantidade_item_sce
                    WHEN i.quantidade_item_sce - TRUNC(i.quantidade_item_sce) <= 0.5 THEN TRUNC(i.quantidade_item_sce)
                    ELSE CEIL(i.quantidade_item_sce)
                END,
                0
            ) <= 0 THEN 1::numeric
            ELSE
                CASE
                    WHEN i.quantidade_item_sce IS NULL THEN 1::numeric
                    WHEN UPPER(COALESCE(i.desc_item_sce, i.desc_item_kpi, '')) LIKE '%FILE MIGNON%' THEN ROUND(i.quantidade_item_sce, 2)
                    WHEN i.quantidade_item_sce = TRUNC(i.quantidade_item_sce) THEN i.quantidade_item_sce
                    WHEN i.quantidade_item_sce - TRUNC(i.quantidade_item_sce) <= 0.5 THEN TRUNC(i.quantidade_item_sce)
                    ELSE CEIL(i.quantidade_item_sce)
                END
        END
        END AS peso_item_analitico
    FROM suprimentos_bi.case_fill_faltas_itens i
),
itens_rateio AS (
    SELECT
        b.*,
        SUM(b.peso_item_analitico) OVER (PARTITION BY b.parent_record_hash) AS peso_total_entrega
    FROM itens_base b
)
SELECT
    item_record_hash,
    parent_record_hash,
    data_ref,
    rede,
    loja,
    transportadora,
    nr_pedido,
    nr_pedido_sgc,
    cod_item,
    desc_item,
    desc_item_kpi,
    desc_item_sce,
    quantidade_item_sce,
    qtde_falta_linha_kpi,
    categoria_termica,
    classificacao_setor,
    classificacao_grupo,
    classificacao_subgrupo,
    peso_item_analitico,
    peso_total_entrega,
    CASE
        WHEN COALESCE(peso_total_entrega, 0) = 0 THEN 0::numeric
        ELSE ROUND((qtde_falta_linha_kpi * peso_item_analitico) / peso_total_entrega, 4)
    END AS qtde_falta_rateada_kpi,
    CASE
        WHEN COALESCE(peso_total_entrega, 0) = 0 THEN 0::numeric
        WHEN item_medido_por_peso THEN ROUND((qtde_falta_linha_kpi * peso_item_analitico) / peso_total_entrega, 2)
        WHEN ROUND((qtde_falta_linha_kpi * peso_item_analitico) / peso_total_entrega, 4)
             - TRUNC(ROUND((qtde_falta_linha_kpi * peso_item_analitico) / peso_total_entrega, 4)) <= 0.5
            THEN TRUNC(ROUND((qtde_falta_linha_kpi * peso_item_analitico) / peso_total_entrega, 4))
        ELSE CEIL(ROUND((qtde_falta_linha_kpi * peso_item_analitico) / peso_total_entrega, 4))
    END AS qtde_falta_rateada_kpi_normalizada,
    item_medido_por_peso,
    quantidade_item_sce_normalizada
FROM itens_rateio;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_indicador_clientes_cross_base AS
SELECT
    data_ref,
    EXTRACT(YEAR FROM data_ref)::int AS ano_ref,
    EXTRACT(MONTH FROM data_ref)::int AS mes_ref,
    DATE_TRUNC('month', data_ref)::date AS mes_inicio,
    (FLOOR((EXTRACT(DAY FROM data_ref)::numeric - 1) / 7) + 1)::int AS semana_mes,
    'SEMANA ' || ((FLOOR((EXTRACT(DAY FROM data_ref)::numeric - 1) / 7) + 1)::int)::text AS semana_label,
    CASE
        WHEN COALESCE(NULLIF(BTRIM(grupo_matinal), ''), rede) IN ('BURGER KING', 'POPEYES', 'STARBUCKS') THEN 'ZAMP'
        WHEN COALESCE(NULLIF(BTRIM(grupo_matinal), ''), rede) = 'BOLD HOSPITALITY' THEN 'Bold Hospitality'
        WHEN COALESCE(NULLIF(BTRIM(grupo_matinal), ''), rede) = 'REI DO MATE' THEN 'Rei do Mate'
        WHEN COALESCE(NULLIF(BTRIM(grupo_matinal), ''), rede) = 'FIREHOUSE SUBS' THEN 'Firehouse Subs'
        WHEN COALESCE(NULLIF(BTRIM(grupo_matinal), ''), rede) IN ('SPOLETO', 'KONI STORE', 'GURUME', 'ASA - ACAO SUSTENTAVEL DA AMAZONIA') THEN 'Grupo Trigo'
        ELSE COALESCE(NULLIF(BTRIM(grupo_matinal), ''), rede)
    END AS grupo_cliente,
    rede AS marca,
    empresa_faturamento,
    analise_pos_picking,
    analise_pos_picking_norm,
    entrega_no_prazo,
    qtde_cx_faturadas,
    qtde_entregue,
    sem_falta_na_entrega,
    temp_congelado_flag,
    temp_resfriado_flag,
    prod_sem_avaria,
    prod_dentro_validade,
    calc_pedido_perfeito
FROM suprimentos_bi.case_fill_base_dados
WHERE data_ref IS NOT NULL
  AND empresa_faturamento IS NOT NULL;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_indicador_clientes_cross_weekly AS
WITH base AS (
    SELECT
        data_ref,
        ano_ref,
        mes_ref,
        mes_inicio,
        semana_mes,
        semana_label,
        grupo_cliente,
        marca,
        entrega_no_prazo,
        qtde_cx_faturadas,
        qtde_entregue,
        sem_falta_na_entrega,
        temp_congelado_flag,
        temp_resfriado_flag,
        prod_sem_avaria,
        prod_dentro_validade,
        calc_pedido_perfeito
    FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_base
),
agrupado AS (
    SELECT
        ano_ref,
        mes_ref,
        mes_inicio,
        semana_mes,
        semana_label,
        CASE
            WHEN GROUPING(grupo_cliente) = 1 THEN 'TOTAL_GERAL'
            WHEN GROUPING(marca) = 1 THEN 'GRUPO'
            ELSE 'MARCA'
        END AS nivel_linha,
        COALESCE(grupo_cliente, 'Total Geral') AS grupo_cliente,
        CASE
            WHEN GROUPING(grupo_cliente) = 1 THEN 'Total Geral'
            WHEN GROUPING(marca) = 1 THEN NULL
            ELSE marca
        END AS marca,
        COUNT(*) AS entregas,
        ROUND(AVG(entrega_no_prazo), 6) AS on_time_roteirizado,
        ROUND(SUM(qtde_entregue) / NULLIF(SUM(qtde_cx_faturadas), 0), 6) AS case_fill,
        ROUND(AVG(sem_falta_na_entrega), 6) AS entrega_s_falta,
        ROUND(AVG(temp_congelado_flag), 6) AS temp_congelada,
        ROUND(AVG(temp_resfriado_flag), 6) AS temp_resfriado,
        ROUND(AVG(prod_sem_avaria), 6) AS avarias,
        ROUND(AVG(prod_dentro_validade), 6) AS validades,
        ROUND(AVG(sem_falta_na_entrega * prod_sem_avaria * prod_dentro_validade), 6) AS infull,
        ROUND(AVG(calc_pedido_perfeito), 6) AS otif
    FROM base
    GROUP BY GROUPING SETS (
        (ano_ref, mes_ref, mes_inicio, semana_mes, semana_label, grupo_cliente, marca),
        (ano_ref, mes_ref, mes_inicio, semana_mes, semana_label, grupo_cliente),
        (ano_ref, mes_ref, mes_inicio, semana_mes, semana_label)
    )
)
SELECT
    ano_ref,
    mes_ref,
    mes_inicio,
    semana_mes,
    semana_label,
    nivel_linha,
    grupo_cliente,
    marca,
    entregas,
    on_time_roteirizado,
    case_fill,
    entrega_s_falta,
    temp_congelada,
    temp_resfriado,
    avarias,
    validades,
    infull,
    otif,
    CASE nivel_linha
        WHEN 'GRUPO' THEN 1
        WHEN 'MARCA' THEN 2
        ELSE 3
    END AS ordem_linha
FROM agrupado;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_indicador_clientes_cross_calibrado AS
WITH base AS (
    SELECT
        data_ref,
        EXTRACT(YEAR FROM data_ref)::int AS ano_ref,
        EXTRACT(MONTH FROM data_ref)::int AS mes_ref,
        (FLOOR((EXTRACT(DAY FROM data_ref)::numeric - 1) / 7) + 1)::int AS semana_mes,
        'SEMANA ' || ((FLOOR((EXTRACT(DAY FROM data_ref)::numeric - 1) / 7) + 1)::int)::text AS semana_label,
        CASE
            WHEN rede IN ('BURGER KING', 'POPEYES', 'STARBUCKS') THEN 'ZAMP'
            WHEN rede = 'BOLD HOSPITALITY' THEN 'Bold Hospitality'
            WHEN rede = 'REI DO MATE' THEN 'Rei do Mate'
            WHEN rede IN ('SPOLETO', 'KONI STORE', 'GURUME', 'ASA - ACAO SUSTENTAVEL DA AMAZONIA', 'TRENDFOODS') THEN 'Grupo Trigo'
            ELSE rede
        END AS grupo_cliente,
        rede AS marca,
        entrega_no_prazo,
        qtde_cx_faturadas,
        qtde_falta_original,
        sem_falta_na_entrega,
        temp_congelado_flag,
        temp_resfriado_flag,
        prod_sem_avaria,
        prod_dentro_validade
    FROM suprimentos_bi.case_fill_base_dados
    WHERE data_ref IS NOT NULL
),
agrupado AS (
    SELECT
        ano_ref,
        mes_ref,
        data_ref,
        semana_mes,
        semana_label,
        CASE
            WHEN GROUPING(grupo_cliente) = 1 THEN 'TOTAL_GERAL'
            WHEN GROUPING(marca) = 1 THEN 'GRUPO'
            ELSE 'MARCA'
        END AS nivel_linha,
        COALESCE(grupo_cliente, 'Total Geral') AS grupo_cliente,
        CASE
            WHEN GROUPING(grupo_cliente) = 1 THEN 'Total Geral'
            WHEN GROUPING(marca) = 1 THEN NULL
            ELSE marca
        END AS marca,
        COUNT(*) AS entregas,
        ROUND(AVG(entrega_no_prazo), 6) AS on_time_roteirizado,
        ROUND(1 - (SUM(COALESCE(qtde_falta_original, 0)) / NULLIF(SUM(COALESCE(qtde_cx_faturadas, 0)), 0)), 6) AS case_fill,
        ROUND(AVG(sem_falta_na_entrega), 6) AS entrega_s_falta,
        ROUND(AVG(temp_congelado_flag), 6) AS temp_congelada,
        ROUND(AVG(temp_resfriado_flag), 6) AS temp_resfriado,
        ROUND(AVG(prod_sem_avaria), 6) AS avarias,
        ROUND(AVG(prod_dentro_validade), 6) AS validades
    FROM base
    GROUP BY GROUPING SETS (
        (ano_ref, mes_ref, data_ref, semana_mes, semana_label, grupo_cliente, marca),
        (ano_ref, mes_ref, data_ref, semana_mes, semana_label, grupo_cliente),
        (ano_ref, mes_ref, data_ref, semana_mes, semana_label)
    )
)
SELECT
    ano_ref,
    mes_ref,
    data_ref,
    semana_mes,
    semana_label,
    nivel_linha,
    grupo_cliente,
    marca,
    entregas,
    on_time_roteirizado,
    case_fill,
    entrega_s_falta,
    temp_congelada,
    temp_resfriado,
    avarias,
    validades,
    ROUND(case_fill * temp_congelada * temp_resfriado * avarias * validades, 6) AS infull,
    ROUND(on_time_roteirizado * case_fill * temp_congelada * temp_resfriado * avarias * validades, 6) AS otif,
    CASE nivel_linha
        WHEN 'GRUPO' THEN 1
        WHEN 'MARCA' THEN 2
        ELSE 3
    END AS ordem_linha
FROM agrupado;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_indicador_clientes_cross_pivot_base AS
SELECT
    data_ref,
    semana_mes,
    semana_label,
    ordem_linha,
    grupo_cliente AS grupo,
    CASE
        WHEN nivel_linha IN ('GRUPO', 'TOTAL_GERAL') THEN NULL
        ELSE marca
    END AS marca,
    'ON TIME ROTEIRIZADO'::text AS indicador,
    on_time_roteirizado AS valor,
    1 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_calibrado

UNION ALL

SELECT
    data_ref,
    semana_mes,
    semana_label,
    ordem_linha,
    grupo_cliente AS grupo,
    CASE
        WHEN nivel_linha IN ('GRUPO', 'TOTAL_GERAL') THEN NULL
        ELSE marca
    END AS marca,
    'CASE FILL'::text AS indicador,
    case_fill AS valor,
    2 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_calibrado

UNION ALL

SELECT
    data_ref,
    semana_mes,
    semana_label,
    ordem_linha,
    grupo_cliente AS grupo,
    CASE
        WHEN nivel_linha IN ('GRUPO', 'TOTAL_GERAL') THEN NULL
        ELSE marca
    END AS marca,
    'ENTREGA S FALTA'::text AS indicador,
    entrega_s_falta AS valor,
    3 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_calibrado

UNION ALL

SELECT
    data_ref,
    semana_mes,
    semana_label,
    ordem_linha,
    grupo_cliente AS grupo,
    CASE
        WHEN nivel_linha IN ('GRUPO', 'TOTAL_GERAL') THEN NULL
        ELSE marca
    END AS marca,
    'TEMP. CONGELADA'::text AS indicador,
    temp_congelada AS valor,
    4 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_calibrado

UNION ALL

SELECT
    data_ref,
    semana_mes,
    semana_label,
    ordem_linha,
    grupo_cliente AS grupo,
    CASE
        WHEN nivel_linha IN ('GRUPO', 'TOTAL_GERAL') THEN NULL
        ELSE marca
    END AS marca,
    'TEMP. RESFRIADO'::text AS indicador,
    temp_resfriado AS valor,
    5 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_calibrado

UNION ALL

SELECT
    data_ref,
    semana_mes,
    semana_label,
    ordem_linha,
    grupo_cliente AS grupo,
    CASE
        WHEN nivel_linha IN ('GRUPO', 'TOTAL_GERAL') THEN NULL
        ELSE marca
    END AS marca,
    'AVARIAS'::text AS indicador,
    avarias AS valor,
    6 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_calibrado

UNION ALL

SELECT
    data_ref,
    semana_mes,
    semana_label,
    ordem_linha,
    grupo_cliente AS grupo,
    CASE
        WHEN nivel_linha IN ('GRUPO', 'TOTAL_GERAL') THEN NULL
        ELSE marca
    END AS marca,
    'VALIDADES'::text AS indicador,
    validades AS valor,
    7 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_calibrado

UNION ALL

SELECT
    data_ref,
    semana_mes,
    semana_label,
    ordem_linha,
    grupo_cliente AS grupo,
    CASE
        WHEN nivel_linha IN ('GRUPO', 'TOTAL_GERAL') THEN NULL
        ELSE marca
    END AS marca,
    'INFULL'::text AS indicador,
    infull AS valor,
    8 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_calibrado

UNION ALL

SELECT
    data_ref,
    semana_mes,
    semana_label,
    ordem_linha,
    grupo_cliente AS grupo,
    CASE
        WHEN nivel_linha IN ('GRUPO', 'TOTAL_GERAL') THEN NULL
        ELSE marca
    END AS marca,
    'OTIF'::text AS indicador,
    otif AS valor,
    9 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_calibrado;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_indicador_clientes_cross_semanal_calibrado AS
WITH base AS (
    SELECT
        EXTRACT(YEAR FROM data_ref)::int AS ano_ref,
        EXTRACT(MONTH FROM data_ref)::int AS mes_ref,
        semana_mes,
        semana_label,
        grupo_cliente,
        marca,
        entrega_no_prazo,
        qtde_cx_faturadas,
        qtde_falta_original,
        sem_falta_na_entrega,
        temp_congelado_flag,
        temp_resfriado_flag,
        prod_sem_avaria,
        prod_dentro_validade
    FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_base
),
agrupado AS (
    SELECT
        ano_ref,
        mes_ref,
        semana_mes,
        semana_label,
        CASE
            WHEN GROUPING(grupo_cliente) = 1 THEN 'TOTAL_GERAL'
            WHEN GROUPING(marca) = 1 THEN 'MARCA_GRUPO'
            ELSE 'MARCA'
        END AS nivel_linha,
        COALESCE(grupo_cliente, 'Total Geral') AS grupo_cliente,
        CASE
            WHEN GROUPING(grupo_cliente) = 1 THEN 'Total Geral'
            WHEN GROUPING(marca) = 1 THEN NULL
            ELSE marca
        END AS marca,
        COUNT(*) AS entregas,
        ROUND(AVG(entrega_no_prazo), 6) AS on_time_roteirizado,
        ROUND(1 - (SUM(COALESCE(qtde_falta_original, 0)) / NULLIF(SUM(COALESCE(qtde_cx_faturadas, 0)), 0)), 6) AS case_fill,
        ROUND(AVG(sem_falta_na_entrega), 6) AS entrega_s_falta,
        ROUND(AVG(temp_congelado_flag), 6) AS temp_congelada,
        ROUND(AVG(temp_resfriado_flag), 6) AS temp_resfriado,
        ROUND(AVG(prod_sem_avaria), 6) AS avarias,
        ROUND(AVG(prod_dentro_validade), 6) AS validades
    FROM base
    GROUP BY GROUPING SETS (
        (ano_ref, mes_ref, semana_mes, semana_label, grupo_cliente, marca),
        (ano_ref, mes_ref, semana_mes, semana_label, grupo_cliente),
        (ano_ref, mes_ref, semana_mes, semana_label)
    )
)
SELECT
    ano_ref,
    mes_ref,
    semana_mes,
    semana_label,
    nivel_linha,
    grupo_cliente,
    marca,
    entregas,
    on_time_roteirizado,
    case_fill,
    entrega_s_falta,
    temp_congelada,
    temp_resfriado,
    avarias,
    validades,
    ROUND(case_fill * temp_congelada * temp_resfriado * avarias * validades, 6) AS infull,
    ROUND(on_time_roteirizado * case_fill * temp_congelada * temp_resfriado * avarias * validades, 6) AS otif,
    CASE nivel_linha
        WHEN 'MARCA_GRUPO' THEN 1
        WHEN 'MARCA' THEN 2
        ELSE 3
    END AS ordem_linha
FROM agrupado;

CREATE OR REPLACE VIEW suprimentos_bi.v_case_fill_indicador_clientes_cross_pivot_semanal_base AS
SELECT
    ano_ref,
    mes_ref,
    semana_mes,
    semana_label,
    ordem_linha,
    grupo_cliente AS grupo,
    CASE
        WHEN nivel_linha IN ('MARCA_GRUPO', 'TOTAL_GERAL') THEN NULL
        ELSE marca
    END AS marca,
    'ON TIME ROTEIRIZADO'::text AS indicador,
    on_time_roteirizado AS valor,
    1 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_semanal_calibrado

UNION ALL

SELECT ano_ref, mes_ref, semana_mes, semana_label, ordem_linha, grupo_cliente, CASE WHEN nivel_linha IN ('MARCA_GRUPO', 'TOTAL_GERAL') THEN NULL ELSE marca END, 'CASE FILL'::text, case_fill, 2 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_semanal_calibrado

UNION ALL

SELECT ano_ref, mes_ref, semana_mes, semana_label, ordem_linha, grupo_cliente, CASE WHEN nivel_linha IN ('MARCA_GRUPO', 'TOTAL_GERAL') THEN NULL ELSE marca END, 'ENTREGA S FALTA'::text, entrega_s_falta, 3 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_semanal_calibrado

UNION ALL

SELECT ano_ref, mes_ref, semana_mes, semana_label, ordem_linha, grupo_cliente, CASE WHEN nivel_linha IN ('MARCA_GRUPO', 'TOTAL_GERAL') THEN NULL ELSE marca END, 'TEMP. CONGELADA'::text, temp_congelada, 4 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_semanal_calibrado

UNION ALL

SELECT ano_ref, mes_ref, semana_mes, semana_label, ordem_linha, grupo_cliente, CASE WHEN nivel_linha IN ('MARCA_GRUPO', 'TOTAL_GERAL') THEN NULL ELSE marca END, 'TEMP. RESFRIADO'::text, temp_resfriado, 5 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_semanal_calibrado

UNION ALL

SELECT ano_ref, mes_ref, semana_mes, semana_label, ordem_linha, grupo_cliente, CASE WHEN nivel_linha IN ('MARCA_GRUPO', 'TOTAL_GERAL') THEN NULL ELSE marca END, 'AVARIAS'::text, avarias, 6 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_semanal_calibrado

UNION ALL

SELECT ano_ref, mes_ref, semana_mes, semana_label, ordem_linha, grupo_cliente, CASE WHEN nivel_linha IN ('MARCA_GRUPO', 'TOTAL_GERAL') THEN NULL ELSE marca END, 'VALIDADES'::text, validades, 7 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_semanal_calibrado

UNION ALL

SELECT ano_ref, mes_ref, semana_mes, semana_label, ordem_linha, grupo_cliente, CASE WHEN nivel_linha IN ('MARCA_GRUPO', 'TOTAL_GERAL') THEN NULL ELSE marca END, 'INFULL'::text, infull, 8 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_semanal_calibrado

UNION ALL

SELECT ano_ref, mes_ref, semana_mes, semana_label, ordem_linha, grupo_cliente, CASE WHEN nivel_linha IN ('MARCA_GRUPO', 'TOTAL_GERAL') THEN NULL ELSE marca END, 'OTIF'::text, otif, 9 AS indicador_ordem
FROM suprimentos_bi.v_case_fill_indicador_clientes_cross_semanal_calibrado;
