from __future__ import annotations

import argparse
import csv
import hashlib
import math
import re
import subprocess
import tempfile
import unicodedata
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

DEFAULT_INFOS_WORKBOOK = Path(
    r"/data/input/kpi_dashboard_data.xlsx"
)


RAW_TO_DB = {
    "ENTREGAS": "entregas",
    "LANCAMENTO APP": "lancamento_app",
    "ROTA": "rota",
    "CROSSDOCKING": "crossdocking",
    "GRUPO": "grupo_matinal",
    "MARCA": "rede",
    "REDE": "rede",
    "LOJA": "loja",
    "RAZAO SOCIAL": "razao_social",
    "CIDADE": "cidade",
    "ESTADO": "estado",
    "REGIAO": "regiao",
    "DATA CHEGADA": "data_chegada",
    "HORA CHEGADA": "hora_chegada",
    "DATA": "data_ref",
    "HORA": "hora_ref",
    "TRANSPORTADORA": "transportadora",
    "NR. PEDIDO": "nr_pedido",
    "NR. PEDIDO (SGC)": "nr_pedido_sgc",
    "NR. NOTAS FISCAIS": "nr_notas_fiscais",
    "QTDE CX PEDIDAS": "qtde_cx_pedidas",
    "QTDE CX FATURADAS": "qtde_cx_faturadas",
    "QTDE ENTREGUE": "qtde_entregue",
    "QTDE FALTA": "qtde_falta",
    "QTDE AVARIA": "qtde_avaria",
    "RECEBTO AVARIA": "recebto_avaria",
    "QTDE FORA TEMP": "qtde_fora_temp",
    "RECEBTO TEMP": "recebto_temp",
    "QTDE VENCIDA": "qtde_vencida",
    "ENTREGA NO PRAZO": "entrega_no_prazo",
    "DATA PREVISTA": "data_prevista",
    "HORA PREVISTA": "hora_prevista",
    "TEMP. CONGELADO": "temp_congelado_flag",
    "TEMP.RESFRIADO": "temp_resfriado_flag",
    "PROD. DENTRO DA VALIDADE": "prod_dentro_validade",
    "PROD. SEM AVARIA": "prod_sem_avaria",
    "SEM FALTA NA ENTREGA": "sem_falta_na_entrega",
    "CALC. PEDIDO PERFEITO": "calc_pedido_perfeito",
    "OBS": "obs",
    "LOJA.1": "loja_1",
    "NUMERO": "numero",
    "LOJA.2": "loja_2",
    "COD. ENTREGA": "cod_entrega",
    "MOTORISTA": "motorista",
    "TEMP. RESFRIADO (°C)": "temp_resfriado_c",
    "TEMP. CONGELADO (°C)": "temp_congelado_c",
}

FINAL_COLUMN_ORDER = [
    "record_hash",
    "source_workbook",
    "source_sheet",
    "source_row_number",
    "entregas",
    "lancamento_app",
    "rota",
    "crossdocking",
    "grupo_matinal",
    "rede",
    "loja",
    "razao_social",
    "cidade",
    "estado",
    "regiao",
    "data_chegada",
    "hora_chegada",
    "data_ref",
    "hora_ref",
    "transportadora",
    "nr_pedido",
    "nr_pedido_sgc",
    "nr_notas_fiscais",
    "qtde_cx_pedidas",
    "qtde_cx_faturadas",
    "qtde_entregue",
    "qtde_falta_original",
    "qtde_falta",
    "qtde_avaria",
    "recebto_avaria",
    "qtde_fora_temp",
    "recebto_temp",
    "qtde_vencida",
    "entrega_no_prazo",
    "data_prevista",
    "hora_prevista",
    "temp_congelado_flag",
    "temp_resfriado_flag",
    "prod_dentro_validade",
    "prod_sem_avaria",
    "sem_falta_na_entrega",
    "calc_pedido_perfeito",
    "obs",
    "loja_1",
    "numero",
    "loja_2",
    "cod_entrega",
    "motorista",
    "observacoes",
    "semana",
    "temp_resfriado_c",
    "temp_congelado_c",
    "dia_hora_realizado",
    "dia_hora_realizado_2",
    "dia_da_semana_ciclo",
    "conc",
    "dia_ciclo",
    "hrs_ciclo",
    "dia_da_semana_ciclo_data",
    "dia_hora_ciclo",
    "min_combinada_menos_3h",
    "max_combinada_mais_3h",
    "on_time_ciclo",
    "apoio",
    "janela",
    "entrega_no_prazo_ciclo",
    "empresa_faturamento",
    "rede_1",
    "bold_semana_pos_picking",
    "semana_entrega",
    "analise_pos_picking",
    "rede_norm",
    "empresa_faturamento_norm",
    "analise_pos_picking_norm",
    "ignorar_kpi1_matinal",
]

ITEM_COLUMN_ORDER = [
    "item_record_hash",
    "parent_record_hash",
    "source_workbook",
    "source_sheet",
    "source_row_number",
    "data_ref",
    "rede",
    "loja",
    "transportadora",
    "nr_pedido",
    "nr_pedido_sgc",
    "cod_item",
    "desc_item_kpi",
    "desc_item_sce",
    "quantidade_item_sce",
    "qtde_falta_linha_kpi",
    "observacao_item_sce",
    "tipo_ocorrencia_sce",
    "grupo_nome_sce",
    "ocorrencia_status_sce",
    "classificacao_setor",
    "classificacao_grupo",
    "classificacao_subgrupo",
    "categoria_termica",
]

FALTA_PATTERN = re.compile(r"Faltas:\s*(.*?)(?:Observa|$)", re.IGNORECASE | re.DOTALL)
ITEM_CODE_PATTERN = re.compile(r"\b\d{5,6}\b")


def run(command: list[str]) -> None:
    subprocess.run(command, check=True)


def safe_text(value: object) -> str:
    if value is None or pd.isna(value):
        return ""
    return str(value)


def norm_text(value: object) -> str | None:
    if value is None or pd.isna(value):
        return None
    text = str(value).strip().upper()
    if not text or text == "NAN":
        return None
    return unicodedata.normalize("NFKD", text).encode("ASCII", "ignore").decode("ASCII")


def parse_date(value: object) -> str | None:
    if value is None or pd.isna(value):
        return None
    parsed = pd.to_datetime(value, dayfirst=True, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.strftime("%Y-%m-%d")


def parse_time(value: object) -> str | None:
    if value is None or pd.isna(value) or str(value).strip() == "":
        return None
    parsed = pd.to_datetime(value, format="mixed", errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.strftime("%H:%M:%S")


def parse_timestamp(value: object) -> str | None:
    if value is None or pd.isna(value) or str(value).strip() == "":
        return None
    parsed = pd.to_datetime(value, format="mixed", errors="coerce")
    if pd.isna(parsed):
        parsed = pd.to_datetime(value, dayfirst=True, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.strftime("%Y-%m-%d %H:%M:%S")


def parse_numeric(value: object) -> float | None:
    if value is None or pd.isna(value):
        return None
    if isinstance(value, pd.Timedelta):
        return value.total_seconds() / 3600
    if isinstance(value, str):
        cleaned = value.strip().replace(".", "").replace(",", ".")
        if cleaned == "":
            return None
        if "day" in cleaned.lower() or ":" in cleaned:
            parsed_delta = pd.to_timedelta(cleaned, errors="coerce")
            if not pd.isna(parsed_delta):
                return parsed_delta.total_seconds() / 3600
        value = cleaned
    try:
        return float(value)
    except Exception:
        return None


def number_or_zero(value: object) -> float:
    parsed = parse_numeric(value)
    if parsed is None:
        return 0.0
    return parsed


def split_key_tokens(value: object) -> tuple[str, ...]:
    text = safe_text(value).strip()
    if not text:
        return ()
    return tuple(sorted(part.strip() for part in text.split(",") if part.strip()))


def parse_codes_from_observacoes(text: object) -> list[str]:
    value = safe_text(text).strip()
    if not value:
        return []
    match = FALTA_PATTERN.search(value)
    segment = match.group(1) if match else value
    codes_part = segment.split(":", 1)[0]
    return ITEM_CODE_PATTERN.findall(codes_part)


def parse_item_descriptions_from_observacoes(text: object) -> dict[str, str]:
    value = safe_text(text).strip()
    if not value:
        return {}
    match = FALTA_PATTERN.search(value)
    segment = match.group(1) if match else value
    if ":" not in segment:
        return {}
    codes_part, descriptions_part = segment.split(":", 1)
    codes = ITEM_CODE_PATTERN.findall(codes_part)
    descriptions = [part.strip() for part in descriptions_part.split(";") if part.strip()]
    if not codes or not descriptions:
        return {}
    return {
        code: descriptions[idx]
        for idx, code in enumerate(codes)
        if idx < len(descriptions)
    }


def normalize_categoria_termica(setor: object) -> str:
    setor_norm = norm_text(setor)
    if setor_norm in {"CONGELADO", "RESFRIADO", "HORTIFRUTI", "MR", "MR RES", "MR PR12"}:
        return "Frio"
    if setor_norm in {"SECO", "PACKING SECO", "DOCES", "QUIMICO", "SECO GALPAO 2", "SECO GALPAO 3"}:
        return "Seco"
    return "Nao Classificado"


def load_infos_clientes(workbook_path: Path) -> dict[str, dict[str, object]]:
    try:
        workbook_for_lookup = workbook_path
        sheet_names = pd.ExcelFile(workbook_for_lookup).sheet_names
    except PermissionError:
        workbook_for_lookup = workbook_path
        with open(workbook_for_lookup, "rb") as f:
            sheet_names = pd.ExcelFile(f.read()).sheet_names
    except Exception:
        workbook_for_lookup = DEFAULT_INFOS_WORKBOOK
        if not workbook_for_lookup.exists():
            return {}
        try:
            sheet_names = pd.ExcelFile(workbook_for_lookup).sheet_names
        except PermissionError:
            with open(workbook_for_lookup, "rb") as f:
                sheet_names = pd.ExcelFile(f.read()).sheet_names
        except Exception:
            return {}
    if "INFOS CLIENTES" not in sheet_names:
        if workbook_for_lookup != DEFAULT_INFOS_WORKBOOK and DEFAULT_INFOS_WORKBOOK.exists():
            workbook_for_lookup = DEFAULT_INFOS_WORKBOOK
            try:
                sheet_names = pd.ExcelFile(workbook_for_lookup).sheet_names
            except Exception:
                return {}
        if "INFOS CLIENTES" not in sheet_names:
            return {}
            
    try:
        infos = pd.read_excel(workbook_for_lookup, sheet_name="INFOS CLIENTES")
    except PermissionError:
        print(f"File {workbook_for_lookup.name} is locked. Reading a copy in memory...")
        with open(workbook_for_lookup, "rb") as f:
            infos = pd.read_excel(f.read(), sheet_name="INFOS CLIENTES")
            
    infos = infos.rename(
        columns={
            "Fantasia": "fantasia",
            "Base": "base_lookup",
            "Rede": "rede_lookup",
            "Bold - Semana Pós Picking": "bold_semana_lookup",
        }
    )
    infos["fantasia_norm"] = infos["fantasia"].map(norm_text)
    infos = infos[infos["fantasia_norm"].notna()].copy()
    infos = infos.drop_duplicates(subset=["fantasia_norm"], keep="first")
    lookup: dict[str, dict[str, object]] = {}
    for _, row in infos.iterrows():
        lookup[row["fantasia_norm"]] = {
            "empresa_faturamento": row.get("base_lookup"),
            "rede_1": row.get("rede_lookup"),
            "bold_semana_pos_picking": parse_numeric(row.get("bold_semana_lookup")),
        }
    return lookup


def load_workbook_base_dados(
    workbook_path: Path,
    infos_lookup: dict[str, dict[str, object]],
) -> pd.DataFrame:
    if not workbook_path.exists():
        return pd.DataFrame(columns=FINAL_COLUMN_ORDER)

    try:
        base = pd.read_excel(workbook_path, sheet_name="BASE DE DADOS")
        duplicate_names = list(pd.read_excel(workbook_path, sheet_name="BASE DE DADOS", nrows=0).columns)
        expected_headers = {"DATA", "QTDE FALTA", "QTDE CX FATURADAS", "LOJA"}
        if not expected_headers.intersection({safe_text(col).strip() for col in duplicate_names}):
            base = pd.read_excel(workbook_path, sheet_name="BASE DE DADOS", header=3)
            duplicate_names = list(pd.read_excel(workbook_path, sheet_name="BASE DE DADOS", header=3, nrows=0).columns)
    except PermissionError:
        print(f"File {workbook_path.name} is locked. Reading a copy in memory...")
        with open(workbook_path, "rb") as f:
            file_bytes = f.read()
        base = pd.read_excel(file_bytes, sheet_name="BASE DE DADOS")
        duplicate_names = list(pd.read_excel(file_bytes, sheet_name="BASE DE DADOS", nrows=0).columns)
        expected_headers = {"DATA", "QTDE FALTA", "QTDE CX FATURADAS", "LOJA"}
        if not expected_headers.intersection({safe_text(col).strip() for col in duplicate_names}):
            base = pd.read_excel(file_bytes, sheet_name="BASE DE DADOS", header=3)
            duplicate_names = list(pd.read_excel(file_bytes, sheet_name="BASE DE DADOS", header=3, nrows=0).columns)

    if base.empty:
        return pd.DataFrame(columns=FINAL_COLUMN_ORDER)

    rename_map = {
        "ENTREGAS": "entregas",
        "LANCAMENTO APP": "lancamento_app",
        "ROTA": "rota",
        "CROSSDOCKING": "crossdocking",
        "GRUPO": "grupo_matinal",
        "MARCA": "rede",
        "REDE": "rede",
        "LOJA": "loja",
        "RAZAO SOCIAL": "razao_social",
        "CIDADE": "cidade",
        "ESTADO": "estado",
        "REGIAO": "regiao",
        "DATA CHEGADA": "data_chegada",
        "HORA CHEGADA": "hora_chegada",
        "DATA": "data_ref",
        "HORA": "hora_ref",
        "TRANSPORTADORA": "transportadora",
        "NR. PEDIDO": "nr_pedido",
        "NR. PEDIDO (SGC)": "nr_pedido_sgc",
        "NR. NOTAS FISCAIS": "nr_notas_fiscais",
        "QTDE CX PEDIDAS": "qtde_cx_pedidas",
        "QTDE CX FATURADAS": "qtde_cx_faturadas",
        "QTDE ENTREGUE": "qtde_entregue",
        "QTDE FALTA": "qtde_falta",
        "QTDE AVARIA": "qtde_avaria",
        "RECEBTO AVARIA": "recebto_avaria",
        "QTDE FORA TEMP": "qtde_fora_temp",
        "RECEBTO TEMP": "recebto_temp",
        "QTDE VENCIDA": "qtde_vencida",
        "ENTREGA NO PRAZO": "entrega_no_prazo",
        "DATA PREVISTA": "data_prevista",
        "HORA PREVISTA": "hora_prevista",
        "TEMP. CONGELADO": "temp_congelado_flag",
        "TEMP.RESFRIADO": "temp_resfriado_flag",
        "PROD. DENTRO DA VALIDADE": "prod_dentro_validade",
        "PROD. SEM AVARIA": "prod_sem_avaria",
        "SEM FALTA NA ENTREGA": "sem_falta_na_entrega",
        "CALC. PEDIDO PERFEITO": "calc_pedido_perfeito",
        "OBS": "obs",
        "NUMERO": "numero",
        "COD. ENTREGA": "cod_entrega",
        "MOTORISTA": "motorista",
        "OBSERVAÇÕES": "observacoes",
        "SEMANA": "semana",
        "TEMP. RESFRIADO (Â°C)": "temp_resfriado_c",
        "TEMP. CONGELADO (Â°C)": "temp_congelado_c",
        "Dia da semana ciclo": "dia_da_semana_ciclo",
        "Conc": "conc",
        "Dia Ciclo": "dia_ciclo",
        "Hrs ciclo": "hrs_ciclo",
        "Dia da Semana Ciclo (data)": "dia_da_semana_ciclo_data",
        "Dia / Hora Ciclo": "dia_hora_ciclo",
        "Min (Combinada -3h)": "min_combinada_menos_3h",
        "Max (Combinada +3h)": "max_combinada_mais_3h",
        "On Time Ciclo": "on_time_ciclo",
        "Apoio": "apoio",
        "Janela": "janela",
        "Entrega no prazo ciclo": "entrega_no_prazo_ciclo",
        "Empresa Faturamento": "empresa_faturamento",
        "BOLD - Semana pós Picking": "bold_semana_pos_picking",
        "Semana Entrega": "semana_entrega",
        "Analise Pós Picking": "analise_pos_picking",
    }
    base = base.rename(columns=rename_map).copy()

    # Duplicate column names in Excel need positional recovery.
    if len(duplicate_names) >= 65:
        base["loja_1"] = base.iloc[:, 37]
        base["loja_2"] = base.iloc[:, 39]
        base["dia_hora_realizado"] = base.iloc[:, 46]
        base["dia_hora_realizado_2"] = base.iloc[:, 47]
        base["rede_1"] = base.iloc[:, 61]
    else:
        base["loja_1"] = None
        base["loja_2"] = None
        base["dia_hora_realizado"] = None
        base["dia_hora_realizado_2"] = None
        base["rede_1"] = None

    for col in FINAL_COLUMN_ORDER:
        if col not in base.columns:
            base[col] = None

    numeric_cols = [
        "entregas",
        "qtde_cx_pedidas",
        "qtde_cx_faturadas",
        "qtde_entregue",
        "qtde_falta",
        "qtde_avaria",
        "recebto_avaria",
        "qtde_fora_temp",
        "recebto_temp",
        "qtde_vencida",
        "entrega_no_prazo",
        "temp_congelado_flag",
        "temp_resfriado_flag",
        "prod_dentro_validade",
        "prod_sem_avaria",
        "sem_falta_na_entrega",
        "calc_pedido_perfeito",
        "temp_resfriado_c",
        "temp_congelado_c",
        "semana",
        "on_time_ciclo",
        "bold_semana_pos_picking",
        "semana_entrega",
    ]
    for col in numeric_cols:
        base[col] = base[col].map(parse_numeric)

    for col in [
        "data_chegada",
        "data_ref",
        "data_prevista",
        "dia_da_semana_ciclo_data",
    ]:
        base[col] = base[col].map(parse_date)

    for col in ["hora_chegada", "hora_ref", "hora_prevista"]:
        base[col] = base[col].map(parse_time)

    for col in [
        "dia_hora_realizado",
        "dia_hora_realizado_2",
        "dia_hora_ciclo",
        "min_combinada_menos_3h",
        "max_combinada_mais_3h",
    ]:
        base[col] = base[col].map(parse_timestamp)

    base["qtde_falta_original"] = base["qtde_falta"]
    base["qtde_falta"] = base.apply(
        lambda row: max(
            0.0,
            number_or_zero(row.get("qtde_cx_faturadas"))
            - number_or_zero(row.get("qtde_entregue"))
            - number_or_zero(row.get("qtde_avaria"))
            - number_or_zero(row.get("qtde_vencida"))
        ),
        axis=1,
    )

    base["loja_norm"] = base["loja"].map(norm_text)
    base["lookup_data"] = base["loja_norm"].map(infos_lookup)
    base["empresa_faturamento"] = base.apply(
        lambda row: row.get("empresa_faturamento")
        if safe_text(row.get("empresa_faturamento")).strip() != ""
        else row.get("lookup_data", {}).get("empresa_faturamento") if isinstance(row.get("lookup_data"), dict) else None,
        axis=1,
    )
    base["rede_1"] = base.apply(
        lambda row: row.get("rede_1")
        if safe_text(row.get("rede_1")).strip() != ""
        else row.get("lookup_data", {}).get("rede_1") if isinstance(row.get("lookup_data"), dict) else None,
        axis=1,
    )
    base["bold_semana_pos_picking"] = base.apply(
        lambda row: row.get("bold_semana_pos_picking")
        if row.get("bold_semana_pos_picking") is not None and not pd.isna(row.get("bold_semana_pos_picking"))
        else row.get("lookup_data", {}).get("bold_semana_pos_picking") if isinstance(row.get("lookup_data"), dict) else None,
        axis=1,
    )
    base["rede_norm"] = base["rede"].map(norm_text)
    base["empresa_faturamento_norm"] = base["empresa_faturamento"].map(norm_text)
    base["analise_pos_picking_norm"] = base["analise_pos_picking"].map(norm_text)
    for col in ["dia_ciclo", "hrs_ciclo", "on_time_ciclo", "bold_semana_pos_picking", "semana_entrega"]:
        if col in base.columns:
            base[col] = base[col].astype(object).map(parse_numeric)
    base["source_workbook"] = str(workbook_path)
    base["source_sheet"] = "BASE DE DADOS"
    base["source_row_number"] = range(2, len(base) + 2)

    def make_hash(row: pd.Series) -> str:
        parts = [
            safe_text(row.get("source_workbook")),
            safe_text(row.get("source_row_number")),
            safe_text(row.get("data_ref")),
            safe_text(row.get("loja")),
            safe_text(row.get("nr_pedido")),
            safe_text(row.get("qtde_cx_faturadas")),
            safe_text(row.get("qtde_falta")),
        ]
        return hashlib.md5("|".join(parts).encode("utf-8")).hexdigest()

    base["record_hash"] = base.apply(make_hash, axis=1)
    base = base[base["data_ref"].notna()].copy()
    base = base[base["data_ref"] >= "2026-04-01"].copy()
    base["ignorar_kpi1_matinal"] = False
    base = base[FINAL_COLUMN_ORDER].copy()
    return base


def reconcile_with_workbook_base(base_df: pd.DataFrame, workbook_df: pd.DataFrame) -> pd.DataFrame:
    if workbook_df.empty:
        return base_df
    raw_lookup = (
        base_df.sort_values(["data_ref", "loja", "nr_pedido", "qtde_cx_faturadas", "source_row_number"])
        .drop_duplicates(subset=["data_ref", "loja", "nr_pedido", "qtde_cx_faturadas"], keep="last")
        .set_index(["data_ref", "loja", "nr_pedido", "qtde_cx_faturadas"], drop=False)
    )
    workbook_df = workbook_df.copy()
    for idx, row in workbook_df.iterrows():
        key = (
            row.get("data_ref"),
            row.get("loja"),
            row.get("nr_pedido"),
            row.get("qtde_cx_faturadas"),
        )
        if key not in raw_lookup.index:
            continue
        raw_row = raw_lookup.loc[key]
        if isinstance(raw_row, pd.DataFrame):
            raw_row = raw_row.iloc[-1]
        raw_observacoes = raw_row.get("observacoes")
        current_observacoes = row.get("observacoes")
        if (
            safe_text(current_observacoes).strip() == ""
            or not parse_codes_from_observacoes(current_observacoes)
        ) and parse_codes_from_observacoes(raw_observacoes):
            workbook_df.at[idx, "observacoes"] = raw_observacoes
        for col in ["transportadora", "nr_pedido_sgc", "cod_entrega", "motorista", "data_chegada", "hora_chegada"]:
            val = row.get(col)
            if pd.isna(val) or safe_text(val).strip() == "":
                workbook_df.at[idx, col] = raw_row.get(col)
    workbook_dates = set(workbook_df["data_ref"].dropna().astype(str).tolist())
    reconciled = base_df[~base_df["data_ref"].astype(str).isin(workbook_dates)].copy()
    reconciled = pd.concat([reconciled, workbook_df], ignore_index=True)
    reconciled = reconciled.drop_duplicates(
        subset=[
            "data_ref",
            "loja",
            "nr_pedido",
            "qtde_cx_faturadas",
            "qtde_falta",
            "obs",
        ],
        keep="first",
    ).copy()
    reconciled['ignorar_kpi1_matinal'] = False
    reconciled = reconciled[FINAL_COLUMN_ORDER].copy()
    return reconciled


def load_pdm_lookup(pdm_path: Path) -> dict[str, dict[str, object]]:
    if not pdm_path.exists():
        return {}
    pdm = pd.read_csv(pdm_path, sep=";", encoding="cp1252", dtype=str, on_bad_lines="skip")
    rename_map = {
        "Codigo": "cod_item",
        "Descricao": "desc_item_pdm",
        "Setor": "setor",
        "Grupo": "grupo_pdm",
        "Sub-Grupo": "subgrupo_pdm",
        "Status": "status_pdm",
    }
    pdm = pdm.rename(columns=rename_map)
    for col in rename_map.values():
        if col not in pdm.columns:
            pdm[col] = None
    pdm["cod_item"] = pdm["cod_item"].map(lambda x: safe_text(x).strip())
    pdm = pdm[pdm["cod_item"].ne("")].copy()
    pdm = pdm.drop_duplicates(subset=["cod_item"], keep="first")
    lookup: dict[str, dict[str, object]] = {}
    for _, row in pdm.iterrows():
        lookup[row["cod_item"]] = {
            "desc_item_pdm": row.get("desc_item_pdm"),
            "setor": row.get("setor"),
            "grupo_pdm": row.get("grupo_pdm"),
            "subgrupo_pdm": row.get("subgrupo_pdm"),
            "status_pdm": row.get("status_pdm"),
            "categoria_termica": normalize_categoria_termica(row.get("setor")),
        }
    return lookup


def load_ocorrencias_sce(folder: Path) -> pd.DataFrame:
    files = sorted(folder.glob("*ocorrencias_sce*.csv"))
    frames: list[pd.DataFrame] = []
    for path in files:
        if path.stat().st_size < 1000:
            continue
        frame = pd.read_csv(path, sep=";", encoding="cp1252", dtype=str, on_bad_lines="skip")
        if frame.empty:
            continue
        frame["__source_file"] = path.name
        frames.append(frame)
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    df = df.rename(
        columns={
            "Transportadora": "transportadora",
            "Pedidos": "nr_pedido",
            "Pedidos (SGC)": "nr_pedido_sgc",
            "Dt. Entrega": "data_ref",
            "Tipo Ocorrencia": "tipo_ocorrencia_sce",
            "Loja": "loja",
            "Cod Produto": "cod_item",
            "Descricao": "desc_item_sce",
            "Quantidade": "quantidade_item_sce",
            "Observacao": "observacao_item_sce",
            "Grupo Nome": "grupo_nome_sce",
            "Ocorrencia E-supri Status": "ocorrencia_status_sce",
        }
    )
    if "observacao_item_sce" not in df.columns:
        return pd.DataFrame()
    df["observacao_item_sce"] = df["observacao_item_sce"].map(safe_text)
    df = df[df["observacao_item_sce"].str.startswith("04.", na=False)].copy()
    df["data_ref"] = df["data_ref"].map(parse_date)
    df["cod_item"] = df["cod_item"].map(lambda x: safe_text(x).strip())
    df["loja"] = df["loja"].map(safe_text)
    df["transportadora"] = df["transportadora"].map(safe_text)
    df["nr_pedido"] = df["nr_pedido"].map(safe_text)
    df["nr_pedido_sgc"] = df["nr_pedido_sgc"].map(safe_text)
    df["desc_item_sce"] = df["desc_item_sce"].map(safe_text)
    df["quantidade_item_sce"] = df["quantidade_item_sce"].map(parse_numeric)
    df["grupo_nome_sce"] = df["grupo_nome_sce"].map(safe_text)
    df["ocorrencia_status_sce"] = df["ocorrencia_status_sce"].map(safe_text)
    return df[
        [
            "transportadora",
            "nr_pedido",
            "nr_pedido_sgc",
            "data_ref",
            "loja",
            "cod_item",
            "desc_item_sce",
            "quantidade_item_sce",
            "observacao_item_sce",
            "tipo_ocorrencia_sce",
            "grupo_nome_sce",
            "ocorrencia_status_sce",
        ]
    ].copy()


def read_kpi2_files(folder: Path) -> pd.DataFrame:
    records: list[dict[str, object]] = []
    for path in sorted(folder.glob("*kpi2.csv")):
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle, delimiter=";", quotechar='"')
            for line_no, row in enumerate(reader, start=2):
                if not row:
                    continue
                if all((value is None or str(value).strip() == "") for value in row.values()):
                    continue
                row["__source_file"] = path.name
                row["__source_path"] = str(path)
                row["__source_row_number"] = line_no
                records.append(row)
    return pd.DataFrame.from_records(records)


def compute_semana_entrega(data_ref: str | None) -> int | None:
    if data_ref is None or pd.isna(data_ref):
        return None
    data_ref = str(data_ref)
    if not data_ref:
        return None
    ref = datetime.strptime(data_ref, "%Y-%m-%d").date()
    week_zero = date(ref.year, 3, 1)
    if ref < week_zero:
        return None
    return ((ref - week_zero).days // 7) + 1


def transform_raw_to_base(raw_df: pd.DataFrame, infos_lookup: dict[str, dict[str, object]]) -> pd.DataFrame:
    df = raw_df.rename(columns=RAW_TO_DB).copy()

    for col in RAW_TO_DB.values():
        if col not in df.columns:
            df[col] = None

    df["rede"] = df.apply(
        lambda row: row.get("grupo_matinal") 
        if pd.isna(row.get("rede")) or safe_text(row.get("rede")).strip() == "" 
        else row.get("rede"), 
        axis=1
    )

    numeric_cols = [
        "entregas",
        "qtde_cx_pedidas",
        "qtde_cx_faturadas",
        "qtde_entregue",
        "qtde_falta",
        "qtde_avaria",
        "recebto_avaria",
        "qtde_fora_temp",
        "recebto_temp",
        "qtde_vencida",
        "entrega_no_prazo",
        "temp_congelado_flag",
        "temp_resfriado_flag",
        "prod_dentro_validade",
        "prod_sem_avaria",
        "sem_falta_na_entrega",
        "calc_pedido_perfeito",
        "temp_resfriado_c",
        "temp_congelado_c",
    ]
    for col in numeric_cols:
        df[col] = df[col].map(parse_numeric)

    # The workbook's shortage field follows the remaining undelivered quantity after
    # accounting for avaria and vencida, rather than the raw CSV
    # shortage column alone.
    df["qtde_falta_original"] = df["qtde_falta"]
    df["qtde_falta"] = df.apply(
        lambda row: max(
            0.0,
            number_or_zero(row.get("qtde_cx_faturadas"))
            - number_or_zero(row.get("qtde_entregue"))
            - number_or_zero(row.get("qtde_avaria"))
            - number_or_zero(row.get("qtde_vencida"))
        ),
        axis=1,
    )

    df["data_chegada"] = df["data_chegada"].map(parse_date)
    df["data_ref"] = df["data_ref"].map(parse_date)
    df["data_prevista"] = df["data_prevista"].map(parse_date)
    df["hora_chegada"] = df["hora_chegada"].map(parse_time)
    df["hora_ref"] = df["hora_ref"].map(parse_time)
    df["hora_prevista"] = df["hora_prevista"].map(parse_time)

    # In the workbook, OBS mirrors the store name and the raw free-text note is kept in OBSERVAÇÕES.
    df["observacoes"] = df["obs"]
    df["obs"] = df["loja"]
    df["semana"] = None
    df["dia_hora_realizado"] = None
    df["dia_hora_realizado_2"] = None
    df["dia_da_semana_ciclo"] = None
    df["conc"] = None
    df["dia_ciclo"] = None
    df["hrs_ciclo"] = None
    df["dia_da_semana_ciclo_data"] = None
    df["dia_hora_ciclo"] = None
    df["min_combinada_menos_3h"] = None
    df["max_combinada_mais_3h"] = None
    df["on_time_ciclo"] = None
    df["apoio"] = None
    df["janela"] = None
    df["entrega_no_prazo_ciclo"] = None

    df["loja_norm"] = df["loja"].map(norm_text)
    df["lookup_data"] = df["loja_norm"].map(infos_lookup)
    df["empresa_faturamento"] = df["lookup_data"].map(lambda x: x.get("empresa_faturamento") if isinstance(x, dict) else None)
    df["rede_1"] = df["lookup_data"].map(lambda x: x.get("rede_1") if isinstance(x, dict) else None)
    df["bold_semana_pos_picking"] = df["lookup_data"].map(
        lambda x: x.get("bold_semana_pos_picking") if isinstance(x, dict) else None
    )
    df["semana_entrega"] = df["data_ref"].map(compute_semana_entrega)
    df["analise_pos_picking"] = df.apply(
        lambda row: (
            "PÓS PICKING"
            if row["semana_entrega"] is not None
            and row["bold_semana_pos_picking"] is not None
            and row["semana_entrega"] >= row["bold_semana_pos_picking"]
            else "FORA PÓS PICKING"
            if row["semana_entrega"] is not None and row["bold_semana_pos_picking"] is not None
            else None
        ),
        axis=1,
    )

    df["rede_norm"] = df["rede"].map(norm_text)
    df["empresa_faturamento_norm"] = df["empresa_faturamento"].map(norm_text)
    df["analise_pos_picking_norm"] = df["analise_pos_picking"].map(norm_text)

    df["source_workbook"] = df["__source_path"]
    df["source_sheet"] = "kpi2.csv"
    df["source_row_number"] = df["__source_row_number"]

    def make_hash(row: pd.Series) -> str:
        parts = [
            safe_text(row.get("source_workbook")),
            safe_text(row.get("source_row_number")),
            safe_text(row.get("data_ref")),
            safe_text(row.get("loja")),
            safe_text(row.get("nr_pedido")),
            safe_text(row.get("qtde_cx_faturadas")),
            safe_text(row.get("qtde_falta")),
        ]
        return hashlib.md5("|".join(parts).encode("utf-8")).hexdigest()

    df["record_hash"] = df.apply(make_hash, axis=1)
    df = df[df["data_ref"].notna()].copy()
    df = df[df["data_ref"] >= "2026-04-01"].copy()
    df = df.drop_duplicates(
        subset=[
            "data_ref",
            "loja",
            "nr_pedido",
            "qtde_cx_faturadas",
            "qtde_falta",
            "obs",
        ],
        keep="first",
    ).copy()
    df['ignorar_kpi1_matinal'] = False
    df = df[FINAL_COLUMN_ORDER].copy()
    return df


def build_item_shortages(
    base_df: pd.DataFrame,
    ocorrencias_df: pd.DataFrame,
    pdm_lookup: dict[str, dict[str, object]],
) -> pd.DataFrame:
    if base_df.empty:
        return pd.DataFrame(columns=ITEM_COLUMN_ORDER)

    occ_map: dict[tuple[str, str, tuple[str, ...], tuple[str, ...], str], list[dict[str, object]]] = defaultdict(list)
    if not ocorrencias_df.empty:
        for _, row in ocorrencias_df.iterrows():
            occ_key = (
                safe_text(row.get("data_ref")),
                safe_text(row.get("loja")),
                split_key_tokens(row.get("nr_pedido")),
                split_key_tokens(row.get("nr_pedido_sgc")),
                safe_text(row.get("cod_item")),
            )
            occ_map[occ_key].append(row.to_dict())

    item_rows: list[dict[str, object]] = []
    for _, row in base_df.iterrows():
        descriptions = parse_item_descriptions_from_observacoes(row.get("observacoes"))
        codes = parse_codes_from_observacoes(row.get("observacoes"))
        if not codes:
            continue
        base_data = safe_text(row.get("data_ref"))
        base_loja = safe_text(row.get("loja"))
        base_pedido = split_key_tokens(row.get("nr_pedido"))
        base_pedido_sgc = split_key_tokens(row.get("nr_pedido_sgc"))
        for item_idx, code in enumerate(codes, start=1):
            sce_rows = occ_map.get((base_data, base_loja, base_pedido, base_pedido_sgc, code), [])
            quantidade_item_sce = sum(number_or_zero(match.get("quantidade_item_sce")) for match in sce_rows)
            first_match = sce_rows[0] if sce_rows else {}
            pdm_data = pdm_lookup.get(code, {})
            item_hash_input = [
                safe_text(row.get("record_hash")),
                code,
                str(item_idx),
            ]
            item_rows.append(
                {
                    "item_record_hash": hashlib.md5("|".join(item_hash_input).encode("utf-8")).hexdigest(),
                    "parent_record_hash": row.get("record_hash"),
                    "source_workbook": row.get("source_workbook"),
                    "source_sheet": row.get("source_sheet"),
                    "source_row_number": row.get("source_row_number"),
                    "data_ref": row.get("data_ref"),
                    "rede": row.get("rede"),
                    "loja": row.get("loja"),
                    "transportadora": row.get("transportadora"),
                    "nr_pedido": row.get("nr_pedido"),
                    "nr_pedido_sgc": row.get("nr_pedido_sgc"),
                    "cod_item": code,
                    "desc_item_kpi": descriptions.get(code),
                    "desc_item_sce": first_match.get("desc_item_sce") or pdm_data.get("desc_item_pdm"),
                    "quantidade_item_sce": quantidade_item_sce if not math.isclose(quantidade_item_sce, 0.0) else None,
                    "qtde_falta_linha_kpi": row.get("qtde_falta"),
                    "observacao_item_sce": first_match.get("observacao_item_sce"),
                    "tipo_ocorrencia_sce": first_match.get("tipo_ocorrencia_sce"),
                    "grupo_nome_sce": first_match.get("grupo_nome_sce"),
                    "ocorrencia_status_sce": first_match.get("ocorrencia_status_sce"),
                    "classificacao_setor": pdm_data.get("setor"),
                    "classificacao_grupo": pdm_data.get("grupo_pdm"),
                    "classificacao_subgrupo": pdm_data.get("subgrupo_pdm"),
                    "categoria_termica": pdm_data.get("categoria_termica", "Nao Classificado"),
                }
            )

    items_df = pd.DataFrame.from_records(item_rows)
    if items_df.empty:
        return pd.DataFrame(columns=ITEM_COLUMN_ORDER)
    for col in ITEM_COLUMN_ORDER:
        if col not in items_df.columns:
            items_df[col] = None
    items_df = items_df.drop_duplicates(subset=["parent_record_hash", "cod_item"], keep="first").copy()
    return items_df[ITEM_COLUMN_ORDER].copy()


def compare_raw_headers(folder: Path) -> None:
    print("Header check against kpi2 exports")
    print("-" * 60)
    for path in sorted(folder.glob("*kpi2.csv")):
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            headers = [h for h in next(csv.reader(handle, delimiter=";", quotechar='"')) if h]
        print(f"{path.name}: {len(headers)} columns")
    print()


def print_kpi_check(df: pd.DataFrame) -> None:
    sub = df[
        df["data_ref"].between("2026-06-01", "2026-06-04")
        & df["rede_norm"].isin(["BOLD HOSPITALITY", "POPEYES", "STARBUCKS"])
        & df["analise_pos_picking_norm"].eq("POS PICKING")
    ].copy()
    grouped = (
        sub.groupby(["data_ref", "rede"], dropna=False)
        .agg(
            qtde_cx_faturadas=("qtde_cx_faturadas", "sum"),
            qtde_falta=("qtde_falta", "sum"),
        )
        .reset_index()
    )
    grouped["case_fill"] = 1 - (grouped["qtde_falta"] / grouped["qtde_cx_faturadas"])
    print("KPI BBI (2) reproducibility check")
    print("-" * 60)
    print(grouped.to_string(index=False))
    print()


def export_csv(df: pd.DataFrame, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8")


def upload_and_load(
    base_csv_path: Path,
    items_csv_path: Path,
    ssh_key: Path,
    ssh_user: str,
    ssh_host: str,
    database: str,
) -> None:
    remote_base_csv = "/tmp/case_fill_base_dados.csv"
    remote_items_csv = "/tmp/case_fill_faltas_itens.csv"
    remote_sql = "/tmp/load_case_fill_base_dados.sql"

    run(["scp", "-i", str(ssh_key), str(base_csv_path), f"{ssh_user}@{ssh_host}:{remote_base_csv}"])
    run(["scp", "-i", str(ssh_key), str(items_csv_path), f"{ssh_user}@{ssh_host}:{remote_items_csv}"])

    copy_sql = "\n".join(
        [
            "TRUNCATE TABLE suprimentos_bi.case_fill_faltas_itens, suprimentos_bi.case_fill_base_dados;",
            "\\copy suprimentos_bi.case_fill_base_dados "
            f"({', '.join(FINAL_COLUMN_ORDER)}) "
            f"FROM '{remote_base_csv}' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');",
            "\\copy suprimentos_bi.case_fill_faltas_itens "
            f"({', '.join(ITEM_COLUMN_ORDER)}) "
            f"FROM '{remote_items_csv}' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');",
        ]
    )
    with tempfile.NamedTemporaryFile("w", suffix=".sql", delete=False, encoding="utf-8") as handle:
        handle.write(copy_sql)
        local_sql = Path(handle.name)
    try:
        run(["scp", "-i", str(ssh_key), str(local_sql), f"{ssh_user}@{ssh_host}:{remote_sql}"])
    finally:
        local_sql.unlink(missing_ok=True)

    run(
        [
            "ssh",
            "-i",
            str(ssh_key),
            f"{ssh_user}@{ssh_host}",
            f"sudo -u postgres psql -d {database} -v ON_ERROR_STOP=1 -f {remote_sql}",
        ]
    )



def apply_cycle_logic(df: pd.DataFrame, folder: Path) -> pd.DataFrame:
    print("Applying cycle logic and KPI exclusions...")
    # Find latest cycle file
    cycle_files = list(folder.glob("*ciclo_pedido.xlsx"))
    if not cycle_files:
        print("WARNING: No ciclo_pedido.xlsx found!")
        df["ignorar_kpi1_matinal"] = False
        return df
    cycle_file = max(cycle_files, key=lambda p: p.stat().st_mtime)
    print(f"Using cycle file: {cycle_file.name}")
    
    # Day 1 check
    now = datetime.now()
    if now.day == 1:
        mtime = datetime.fromtimestamp(cycle_file.stat().st_mtime)
        if mtime.year != now.year or mtime.month != now.month:
            print("================================================================")
            print("CRITICAL WARNING: It's the 1st of the month but cycle file is not updated!")
            print("================================================================")
            
    try:
        ciclo_df = pd.read_excel(cycle_file)
    except PermissionError:
        print(f"File {cycle_file.name} is locked. Reading a copy in memory...")
        with open(cycle_file, "rb") as f:
            ciclo_df = pd.read_excel(f.read())

    if "Tipo de Ciclo" in ciclo_df.columns:
        ciclo_df = ciclo_df[ciclo_df["Tipo de Ciclo"].astype(str).str.upper() != "CICLO CAMPANHA"].copy()
    
    # Map weekdays (pandas weekday: 0=Monday, 6=Sunday)
    weekday_map = {
        0: "Segunda-Feira",
        1: "Terca-Feira",
        2: "Quarta-Feira",
        3: "Quinta-Feira",
        4: "Sexta-Feira",
        5: "Sabado",
        6: "Domingo"
    }
    
    # Create an optimized lookup dict
    # Key: (Fantasia_norm, Dia Entrega norm), Value: (Hora Inicio, Zamp boolean)
    cycle_lookup = {}
    for _, row in ciclo_df.iterrows():
        fantasia = norm_text(row.get("Fantasia"))
        dia_entrega = norm_text(row.get("Dia Entrega"))
        hora_inicio = parse_time(row.get("Hora Entrega Inicio"))
        if not fantasia or not dia_entrega or not hora_inicio:
            continue
        cycle_lookup[(fantasia, dia_entrega)] = hora_inicio
        
    def process_row(row):
        rede = safe_text(row.get("rede")).upper()
        loja = safe_text(row.get("loja")).upper()
        rota = safe_text(row.get("rota")).upper()
        
        # Ignorar logic
        ignorar = False
        if rede in ["BK CORP", "BK CORP2", "SB FRANQUE"] or loja in ["BK CORP", "BK CORP2", "SB FRANQUE"]:
            ignorar = True
        elif any(char in rota for char in ["Q", "R", "E", "C", "X", "H"]):
            ignorar = True
            
        row["ignorar_kpi1_matinal"] = ignorar
        
        # Cycle logic
        is_zamp = (rede in ["BURGER KING", "POPEYES", "STARBUCKS", "ZAMP"])
        tolerance_h = 4 if is_zamp else 3
        
        data_ref_str = row.get("data_ref")
        if pd.isna(data_ref_str) or not data_ref_str:
            return row
            
        try:
            dt_ref = pd.to_datetime(data_ref_str)
            dia_semana_str = norm_text(weekday_map[dt_ref.weekday()])
        except:
            return row
            
        fantasia = norm_text(loja)
        hora_inicio = cycle_lookup.get((fantasia, dia_semana_str))
        
        # Combinar data e hora de chegada para dia_hora_realizado se estiver vazio
        chegada_data = row.get("data_chegada")
        chegada_hora = row.get("hora_chegada")
        chegada_dt = None
        if not pd.isna(chegada_data) and chegada_data and not pd.isna(chegada_hora) and chegada_hora:
            try:
                chegada_dt = pd.to_datetime(f"{chegada_data} {chegada_hora}")
                if pd.isna(row.get("dia_hora_realizado")) or not row.get("dia_hora_realizado"):
                    row["dia_hora_realizado"] = chegada_dt.strftime("%Y-%m-%d %H:%M:%S")
            except:
                pass
        
        if hora_inicio:
            try:
                # Combine dt_ref and hora_inicio
                base_dt = pd.to_datetime(f"{data_ref_str} {hora_inicio}")
                min_comb = base_dt - timedelta(hours=tolerance_h)
                max_comb = base_dt + timedelta(hours=tolerance_h)
                
                row["min_combinada_menos_3h"] = min_comb.strftime("%Y-%m-%d %H:%M:%S")
                row["max_combinada_mais_3h"] = max_comb.strftime("%Y-%m-%d %H:%M:%S")
                
                if chegada_dt is None:
                    row["on_time_ciclo"] = 0
                    row["entrega_no_prazo"] = 0
                else:
                    if min_comb <= chegada_dt <= max_comb:
                        row["on_time_ciclo"] = 1
                        row["entrega_no_prazo"] = 1
                    else:
                        row["on_time_ciclo"] = 0
                        row["entrega_no_prazo"] = 0
            except:
                pass
                
        return row
        
    return df.apply(process_row, axis=1)

def main() -> int:

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--workbook",
        default=r"X:\JDI\PLANEJAMENTO\Relatorio KPI\KPI Novo Formato\Platlog 2026\Dash case fill.xlsx",
    )
    parser.add_argument("--folder", default=r"X:\JDI\SUPRIMENTOS\BI")
    parser.add_argument("--pdm", default=r"C:\Users\chenrique\Downloads\20260610_133653_pdm.csv")
    parser.add_argument(
        "--ssh-key",
        default=r"C:\Users\chenrique\OneDrive - Platlog\Documentos\Suprimentos\Chaves ssh oracle\ssh-key-2026-06-01.key",
    )
    parser.add_argument("--ssh-user", default="opc")
    parser.add_argument("--ssh-host", default="204.216.177.159")
    parser.add_argument("--database", default="supplydash")
    parser.add_argument("--csv-out", default="")
    parser.add_argument("--skip-upload", action="store_true")
    args = parser.parse_args()

    workbook_path = Path(args.workbook)
    folder = Path(args.folder)
    pdm_path = Path(args.pdm)
    ssh_key = Path(args.ssh_key)

    compare_raw_headers(folder)
    infos_lookup = load_infos_clientes(workbook_path)
    workbook_base_df = load_workbook_base_dados(workbook_path, infos_lookup)
    pdm_lookup = load_pdm_lookup(pdm_path)
    ocorrencias_df = load_ocorrencias_sce(folder)
    raw_df = read_kpi2_files(folder)
    final_df = transform_raw_to_base(raw_df, infos_lookup)
    final_df = reconcile_with_workbook_base(final_df, workbook_base_df)
    final_df = apply_cycle_logic(final_df, folder)
    items_df = build_item_shortages(final_df, ocorrencias_df, pdm_lookup)
    print_kpi_check(final_df)

    csv_out = Path(args.csv_out) if args.csv_out else Path(tempfile.gettempdir()) / "case_fill_base_dados.csv"
    items_csv_out = csv_out.with_name("case_fill_faltas_itens.csv")
    export_csv(final_df, csv_out)
    export_csv(items_df, items_csv_out)
    print(f"CSV exported to: {csv_out}")
    print(f"Items CSV exported to: {items_csv_out}")
    print(f"Shortage items generated: {len(items_df)}")

    if not args.skip_upload:
        upload_and_load(csv_out, items_csv_out, ssh_key, args.ssh_user, args.ssh_host, args.database)
        print("Remote load finished.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
