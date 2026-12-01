"""Baixa os arquivos semestrais de preços de combustíveis da ANP.

Uso:
    python ingestion/download_anp.py --anos 2024 2025
    python ingestion/download_anp.py --amostra   # gera dados sintéticos para testes

Arquivos já baixados não são baixados de novo (ingestão idempotente).
"""
from __future__ import annotations

import argparse
import logging
import random
import shutil
import zipfile
from datetime import date, timedelta

import pandas as pd
import requests

from config import ANP_BASE_URL, RAW_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger(__name__)


def _baixar(url: str, temp) -> bool:
    """Baixa url para temp. Devolve False se o arquivo não existir (404)."""
    log.info("Baixando %s", url)
    resp = requests.get(url, timeout=300, stream=True)
    if resp.status_code == 404:
        return False
    resp.raise_for_status()
    with open(temp, "wb") as f:
        for bloco in resp.iter_content(chunk_size=1 << 20):
            f.write(bloco)
    return True


def baixar_semestre(ano: int, semestre: int, forcar: bool = False) -> bool:
    """Baixa o arquivo semestral da ANP.

    A ANP publicava ca-AAAA-SS.csv; a partir de 2025 os arquivos passaram a
    vir compactados (ca-AAAA-SS.zip). Tentamos o .csv e, se não existir, o .zip.
    """
    nome = f"ca-{ano}-{semestre:02d}.csv"
    destino = RAW_DIR / nome
    if destino.exists() and not forcar:
        log.info("%s já existe, pulando.", nome)
        return True

    temp = destino.with_suffix(".part")
    if _baixar(f"{ANP_BASE_URL}/{nome}", temp):
        temp.rename(destino)  # só aparece como .csv quando o download terminou
    elif _baixar(f"{ANP_BASE_URL}/{nome.replace('.csv', '.zip')}", temp):
        with zipfile.ZipFile(temp) as zf:
            csvs = [n for n in zf.namelist() if n.lower().endswith(".csv")]
            if not csvs:
                raise RuntimeError(f"O zip de {nome} não tem CSV dentro")
            with zf.open(csvs[0]) as origem, open(destino.with_suffix(".tmp"), "wb") as saida:
                shutil.copyfileobj(origem, saida)
        temp.unlink()
        destino.with_suffix(".tmp").rename(destino)
    else:
        log.warning("%s ainda não foi publicado pela ANP.", nome)
        return False

    log.info("Salvo em %s (%.1f MB)", destino, destino.stat().st_size / 1e6)
    return True


def gerar_amostra(n_revendas: int = 300, n_semanas: int = 52, semente: int = 42) -> None:
    """Gera um CSV sintético com o MESMO formato da ANP (separador ';', vírgula decimal).

    Serve para rodar o pipeline e os testes do dbt sem internet (CI).
    Os valores são inventados e não representam preços reais.
    """
    rng = random.Random(semente)
    ufs = {"SP": "SE", "RJ": "SE", "MG": "SE", "PR": "S", "RS": "S", "BA": "NE", "PE": "NE", "GO": "CO", "AM": "N", "DF": "CO"}
    produtos = {"GASOLINA": 5.9, "GASOLINA ADITIVADA": 6.1, "ETANOL": 3.9, "DIESEL S10": 6.0, "DIESEL": 5.9, "GNV": 4.6}
    bandeiras = ["BRANCA", "IPIRANGA", "VIBRA ENERGIA", "RAIZEN", "ALESAT"]

    revendas = []
    for i in range(n_revendas):
        uf = rng.choice(list(ufs))
        revendas.append({
            "uf": uf, "regiao": ufs[uf], "municipio": f"MUNICIPIO {uf} {rng.randint(1, 8)}",
            "nome": f"POSTO EXEMPLO {i:04d} LTDA", "cnpj": f"{rng.randint(10**13, 10**14 - 1):014d}",
            "bandeira": rng.choice(bandeiras), "fator": rng.uniform(0.93, 1.08),
        })

    inicio = date(2025, 1, 6)
    linhas = []
    for semana in range(n_semanas):
        tendencia = 1 + 0.0015 * semana
        for r in rng.sample(revendas, k=n_revendas // 3):
            dia = inicio + timedelta(weeks=semana, days=rng.randint(0, 4))
            for produto, base in produtos.items():
                if produto == "GNV" and rng.random() > 0.15:
                    continue
                venda = round(base * r["fator"] * tendencia * rng.uniform(0.98, 1.02), 2)
                linhas.append({
                    "Regiao - Sigla": r["regiao"], "Estado - Sigla": r["uf"], "Municipio": r["municipio"],
                    "Revenda": r["nome"], "CNPJ da Revenda": r["cnpj"], "Nome da Rua": "RUA EXEMPLO",
                    "Numero Rua": str(rng.randint(1, 3000)), "Complemento": "", "Bairro": "CENTRO",
                    "Cep": f"{rng.randint(10**7, 10**8 - 1)}", "Produto": produto,
                    "Data da Coleta": dia.strftime("%d/%m/%Y"),
                    "Valor de Venda": f"{venda:.2f}".replace(".", ","),
                    "Valor de Compra": "",
                    "Unidade de Medida": "R$ / m³" if produto == "GNV" else "R$ / litro",
                    "Bandeira": r["bandeira"],
                })
    destino = RAW_DIR / "amostra-sintetica.csv"
    pd.DataFrame(linhas).to_csv(destino, sep=";", index=False, encoding="utf-8")
    log.info("Amostra sintética com %s linhas salva em %s", len(linhas), destino)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--anos", nargs="+", type=int, default=[date.today().year - 1, date.today().year])
    parser.add_argument("--forcar", action="store_true", help="baixa de novo mesmo se o arquivo existir")
    parser.add_argument("--amostra", action="store_true", help="gera dados sintéticos em vez de baixar")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if args.amostra:
        gerar_amostra()
        return
    for ano in args.anos:
        for semestre in (1, 2):
            baixar_semestre(ano, semestre, forcar=args.forcar)


if __name__ == "__main__":
    main()
