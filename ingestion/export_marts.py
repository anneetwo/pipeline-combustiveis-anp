"""Exporta as tabelas finais (marts) para CSV em data/marts/.

Esses arquivos alimentam o dashboard (repositório dashboard-combustiveis).
"""
import logging

import duckdb

from config import DUCKDB_PATH, MARTS_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
MARTS = ["mart_preco_medio_mensal_uf", "mart_ranking_municipios", "mart_bandeiras"]


def main() -> None:
    MARTS_DIR.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(DUCKDB_PATH), read_only=True) as con:
        for mart in MARTS:
            destino = MARTS_DIR / f"{mart}.csv"
            con.execute(f"copy (select * from main_marts.{mart}) to '{destino}' (header, delimiter ',')")
            logging.info("Exportado %s", destino)


if __name__ == "__main__":
    main()
