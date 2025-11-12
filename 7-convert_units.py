# ================================================================
# Script: 7-convert_units.py
# Autor: Bryan Ambrósio
# Descrição:
#   Lê .parquet de data_parquet_120Hz/ e cria colunas convertidas:
#     - Freqpu_*      → FreqHz_*        (× 60)         [Hz]
#     - dFreqpus_*    → dFreqHzs_*      (× 60)         [Hz/s]
#     - PR_*          → PRMW_*          (× 100)        [MW]
#     - PI_*          → PIMW_*          (× 100)        [MW]
#   Salva em data_parquet_120Hz_units/ com o mesmo nome do arquivo.
# ================================================================

import os
import re
import pandas as pd
import numpy as np

PASTA_IN  = "data_parquet_120Hz"
PASTA_OUT = "data_parquet_120Hz_units"

os.makedirs(PASTA_OUT, exist_ok=True)

# Padrões (case-sensitive conforme exemplos do dataset)
RE_FREQPU   = re.compile(r"^Freqpu_")
RE_DFREQPUS = re.compile(r"^dFreqpus_")
RE_PR       = re.compile(r"^PR_")
RE_PI       = re.compile(r"^PI_")

def is_numeric_series(s: pd.Series) -> bool:
    return pd.api.types.is_numeric_dtype(s)

def converter_arquivo(caminho_in: str, caminho_out: str) -> None:
    df = pd.read_parquet(caminho_in, engine="pyarrow")

    # Evita cópias desnecessárias; vamos criar colunas novas direto no df
    cols = df.columns.tolist()

    # 1) Freqpu_* → FreqHz_*
    for col in cols:
        if RE_FREQPU.match(col) and is_numeric_series(df[col]):
            new_col = col.replace("Freqpu_", "FreqHz_", 1)
            df[new_col] = df[col] * 60.0

    # 2) dFreqpus_* → dFreqHzs_* (Hz/s)
    for col in cols:
        if RE_DFREQPUS.match(col) and is_numeric_series(df[col]):
            new_col = col.replace("dFreqpus_", "dFreqHzs_", 1)
            df[new_col] = df[col] * 60.0

    # 3) PR_* → PRMW_* (MW) e PI_* → PIMW_* (MW)
    for col in cols:
        if RE_PR.match(col) and is_numeric_series(df[col]):
            df["PRMW_" + col[3:]] = df[col] * 100.0
        if RE_PI.match(col) and is_numeric_series(df[col]):
            df["PIMW_" + col[3:]] = df[col] * 100.0

    df.to_parquet(caminho_out, index=False)
    print(f"OK  {os.path.basename(caminho_in)} → {os.path.basename(caminho_out)}")

def main():
    if not os.path.isdir(PASTA_IN):
        raise FileNotFoundError(f"Pasta de entrada não encontrada: {PASTA_IN}")

    arquivos = [f for f in os.listdir(PASTA_IN) if f.lower().endswith(".parquet")]
    if not arquivos:
        print(f"Nenhum .parquet encontrado em {PASTA_IN}")
        return

    for nome in sorted(arquivos):
        src = os.path.join(PASTA_IN, nome)
        dst = os.path.join(PASTA_OUT, nome)
        try:
            converter_arquivo(src, dst)
        except Exception as e:
            print(f"ERRO em {nome}: {e}")

    print(f"\nConcluído. Arquivos convertidos em: {PASTA_OUT}")

if __name__ == "__main__":
    main()
