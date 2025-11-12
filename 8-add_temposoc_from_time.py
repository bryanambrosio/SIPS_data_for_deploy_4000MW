#!/usr/bin/env python3
# ================================================================
# Script: 8-add_temposoc_from_time.py
# Autor: Bryan Ambrósio
# Descrição:
#   Lê .parquet de data_parquet_120Hz_units/ e cria UMA ÚNICA coluna
#   TempoSoc_ms (int64) = milissegundos desde 2000-01-01 00:00:00 UTC
#   (epoch SOC). Mantém a amostragem ~120 Hz e insere TempoSoc_ms
#   antes da coluna de tempo original.
#
# Observação:
#   Esta abordagem (SOC contínuo em ms) é prática porém não padronizada
#   em PMU. O padrão IEEE C37.118 usa SOC inteiro + FRACSEC.
#
# Entrada:  data_parquet_120Hz_units/
# Saída:    data_parquet_120Hz_soc/
# ================================================================

import os
import argparse
import numpy as np
import pandas as pd
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo

PASTA_IN  = "data_parquet_120Hz_units"
PASTA_OUT = "data_parquet_120Hz_soc"

SOC_EPOCH = datetime(2000, 1, 1, 0, 0, 0, tzinfo=timezone.utc)

def detectar_coluna_tempo(df: pd.DataFrame) -> str | None:
    prefer = ["Tempo - segundos", "tempo_segundos", "tempo", "Tempo"]
    lower_map = {c.lower(): c for c in df.columns}
    for p in prefer:
        if p.lower() in lower_map:
            return lower_map[p.lower()]
    for c in df.columns:
        if "tempo" in c.lower():
            return c
    return None

def processar_arquivo(
    caminho_in: str,
    caminho_out: str,
    anchor_local: datetime,
    enforce_120hz: bool,
    dt_target: float = 1/120.0,
    dt_tol: float = 1e-4,
) -> None:
    df = pd.read_parquet(caminho_in, engine="pyarrow")

    col_t = detectar_coluna_tempo(df)
    if col_t is None:
        print(f"Sem coluna de tempo → {os.path.basename(caminho_in)}. Pulando.")
        return

    t = pd.to_numeric(df[col_t], errors="coerce").to_numpy(dtype=float)
    if t.size == 0 or np.all(np.isnan(t)):
        print(f"Tempo inválido → {os.path.basename(caminho_in)}. Pulando.")
        return

    if enforce_120hz and t.size > 4:
        dt = np.diff(t)
        dt_mediana = float(np.median(dt))
        if abs(dt_mediana - dt_target) > dt_tol:
            print(f"Aviso: dt mediana={dt_mediana:.9f}s diferente de 1/120. Prosseguindo.")

    # Âncora local -> UTC
    anchor_utc = anchor_local.astimezone(timezone.utc)
    base_ms = int(round((anchor_utc - SOC_EPOCH).total_seconds() * 1000))

    # Converte t (s) em milissegundos inteiros e soma à âncora.
    # Usamos "meia-para-cima" para evitar arredondamento bancário.
    t_ms = np.floor(t * 1000.0 + 0.5).astype(np.int64)
    temposoc_ms = base_ms + t_ms  # int64

    # Inserir como primeira coluna e manter o tempo original logo após
    df_out = df.copy()
    df_out.insert(loc=0, column="TempoSoc_ms", value=temposoc_ms)

    cols = df_out.columns.tolist()
    cols.remove("TempoSoc_ms")
    cols.remove(col_t)
    new_cols = ["TempoSoc_ms", col_t] + cols
    df_out = df_out[new_cols]

    os.makedirs(PASTA_OUT, exist_ok=True)
    df_out.to_parquet(caminho_out, index=False)
    print(f"OK  {os.path.basename(caminho_in)} → {os.path.basename(caminho_out)}")

def main():
    parser = argparse.ArgumentParser(description="Cria TempoSoc_ms (ms desde 2000-01-01 UTC) em Parquets 120 Hz.")
    parser.add_argument("--date", type=str, default=None, help="YYYY-MM-DD (default: ontem no fuso).")
    parser.add_argument("--time", type=str, default="00:00:00", help="HH:MM:SS local (default: 00:00:00).")
    parser.add_argument("--tz",   type=str, default="America/Sao_Paulo", help="Timezone IANA (default: America/Sao_Paulo).")
    parser.add_argument("--no-check-120hz", action="store_true", help="Não verificar dt≈1/120 s.")
    args = parser.parse_args()

    tz = ZoneInfo(args.tz)
    now_local = datetime.now(tz)
    base_date = (now_local - timedelta(days=1)).date() if args.date is None else datetime.strptime(args.date, "%Y-%m-%d").date()
    h, m, s = map(int, args.time.split(":"))
    anchor_local = datetime(base_date.year, base_date.month, base_date.day, h, m, s, tzinfo=tz)

    if not os.path.isdir(PASTA_IN):
        raise FileNotFoundError(f"Pasta de entrada não encontrada: {PASTA_IN}")

    arquivos = [f for f in os.listdir(PASTA_IN) if f.lower().endswith(".parquet")]
    if not arquivos:
        print(f"Nenhum .parquet encontrado em {PASTA_IN}")
        return

    os.makedirs(PASTA_OUT, exist_ok=True)

    for nome in sorted(arquivos):
        src = os.path.join(PASTA_IN, nome)
        dst = os.path.join(PASTA_OUT, nome)
        try:
            processar_arquivo(src, dst, anchor_local=anchor_local, enforce_120hz=not args.no_check_120hz)
        except Exception as e:
            print(f"ERRO em {nome}: {e}")

    print(f"\nConcluído. Arquivos em: {PASTA_OUT}")
    print(f"Âncora local usada: {anchor_local.isoformat()}  (timezone={args.tz})")

if __name__ == "__main__":
    main()
