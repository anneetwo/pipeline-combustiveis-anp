"""Carrega os CSVs brutos da ANP na camada RAW do banco.

- Lê todos os arquivos de data/raw/ como TEXTO (sem conversões): a camada raw
  guarda o dado exatamente como veio da fonte. Tipagem e limpeza ficam no dbt.
- Padroniza os nomes das colunas (a ANP já mudou acentos/maiúsculas entre anos).
- Adiciona colunas de rastreabilidade: arquivo de origem e momento da carga.

Uso:
    python ingestion/load_raw.py                         # DuckDB local (padrão)
    python ingestion/load_raw.py --destino bigquery \
        --projeto meu-projeto-gcp --dataset raw_anp      # BigQuery
"""
from __future__ import annotations

import argparse
import logging
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from config import COLUNAS, DUCKDB_PATH, RAW_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger(__name__)
TABELA = "precos_revenda"


def normalizar(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.strip().lower().split())


def ler_csv(caminho: Path) -> pd.DataFrame:
    # Arquivos antigos da ANP vêm em latin-1; os novos, em UTF-8.
    for encoding in ("utf-8", "latin-1"):
        try:
            df = pd.read_csv(caminho, sep=";", dtype=str, keep_default_na=False, encoding=encoding)
            break
        except UnicodeDecodeError:
            continue
    df.columns = [COLUNAS.get(normalizar(c), normalizar(c).replace(" ", "_")) for c in df.columns]
    faltando = set(COLUNAS.values()) - set(df.columns)
    if faltando:
        raise ValueError(f"{caminho.name}: colunas esperadas ausentes: {sorted(faltando)}")
    df = df[list(COLUNAS.values())]
    df["arquivo_origem"] = caminho.name
    return df


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--destino", choices=["duckdb", "bigquery"], default="duckdb")
    parser.add_argument("--projeto", help="projeto GCP (BigQuery)")
    parser.add_argument("--dataset", default="raw_anp", help="dataset de destino (BigQuery)")
    args = parser.parse_args()

    arquivos = sorted(RAW_DIR.glob("*.csv"))
    if not arquivos:
        raise SystemExit("Nenhum CSV em data/raw/. Rode antes: python ingestion/download_anp.py")

    df = pd.concat([ler_csv(a) for a in arquivos], ignore_index=True)
    df["carregado_em"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    log.info("%s linhas lidas de %s arquivo(s)", f"{len(df):,}".replace(",", "."), len(arquivos))

    if args.destino == "duckdb":
        import duckdb

        DUCKDB_PATH.parent.mkdir(parents=True, exist_ok=True)
        with duckdb.connect(str(DUCKDB_PATH)) as con:
            con.execute("create schema if not exists raw")
            con.register("df_raw", df)
            con.execute(f"create or replace table raw.{TABELA} as select * from df_raw")
        log.info("Tabela raw.%s criada em %s", TABELA, DUCKDB_PATH)
    else:
        from google.cloud import bigquery

        if not args.projeto:
            raise SystemExit("Informe --projeto para carregar no BigQuery.")
        cliente = bigquery.Client(project=args.projeto)
        cliente.create_dataset(args.dataset, exists_ok=True)
        tabela = f"{args.projeto}.{args.dataset}.{TABELA}"
        config = bigquery.LoadJobConfig(write_disposition="WRITE_TRUNCATE")
        cliente.load_table_from_dataframe(df, tabela, job_config=config).result()
        log.info("Tabela %s carregada no BigQuery", tabela)


if __name__ == "__main__":
    main()
