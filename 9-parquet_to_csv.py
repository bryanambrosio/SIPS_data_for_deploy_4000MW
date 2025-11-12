# ================================================================
# Script: 10-parquet_to_csv.py
# Autor: Bryan Ambrósio
# Descrição:
#   Converte todos os arquivos .parquet de uma pasta em .csv.
#
# Entrada:  data_parquet_120Hz_soc/   (arquivos Parquet)
# Saída:    csv_exports/              (arquivos CSV)
# ================================================================

import os
import pandas as pd

# ------------------------ Configuração --------------------------
PASTA_IN  = "data_parquet_120Hz_soc"
PASTA_OUT = "csv_exports"
os.makedirs(PASTA_OUT, exist_ok=True)
# ---------------------------------------------------------------

def processar_arquivo(caminho_in: str, caminho_out: str) -> None:
    try:
        df = pd.read_parquet(caminho_in, engine="pyarrow")
        df.to_csv(caminho_out, index=False, encoding="utf-8")
        print(f"✅ {os.path.basename(caminho_in)} → {os.path.basename(caminho_out)}")
    except Exception as e:
        print(f"❌ Erro em {os.path.basename(caminho_in)}: {e}")

def main():
    arquivos = [f for f in os.listdir(PASTA_IN) if f.lower().endswith(".parquet")]
    if not arquivos:
        print(f"⚠️ Nenhum arquivo .parquet encontrado em {PASTA_IN}")
        return

    for nome in sorted(arquivos):
        src = os.path.join(PASTA_IN, nome)
        dst = os.path.join(PASTA_OUT, os.path.splitext(nome)[0] + ".csv")
        processar_arquivo(src, dst)

    print(f"\n🏁 Conversão concluída. Arquivos CSV salvos em: {PASTA_OUT}")

if __name__ == "__main__":
    main()
