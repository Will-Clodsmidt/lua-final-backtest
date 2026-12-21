"""Ingestão dos CSVs da football-data.co.uk para o backtest da horária esportiva.

Uso:
    python src/ingest.py --raw <pasta com os CSVs> --out data/processed

Saída:
    jogos_treino.parquet      temporadas de treino (23/24, 24/25)
    jogos_prospectivo.parquet temporada 26/27 em andamento (confirmação prospectiva)
    holdout/jogos_holdout.parquet   temporada 25/26 — TRANCADA. Só o backtest com
                                    --holdout lê este arquivo. Este script não imprime
                                    nenhum resultado dele.

Regras de negócio (decididas em 21/12/2026):
    * hora da football-data = horário do Reino Unido -> convertida para UTC
    * régua de fechamento: Pinnacle (PSC*) -> Betfair Exchange (BFEC*) ; AvgC* como sensibilidade
    * margem retirada pelo método proporcional
    * favorito = maior prob. sem margem entre mandante e visitante
    * sem_favorito = diferença favorito - azarão < 0,05 (o céu fica com s = 0)
    * isolado = nenhum outro jogo da base começa até 15 min antes ou depois
"""
from __future__ import annotations

import argparse
import glob
import os
import re

import numpy as np
import pandas as pd

SPLIT = {"2324": "treino", "2425": "treino", "2526": "holdout", "2627": "prospectivo"}
LIGAS = {"E0": "Premier League", "SP1": "La Liga", "I1": "Serie A", "D1": "Bundesliga", "F1": "Ligue 1"}
JANELA_ISOLADO_MIN = 15
LIMIAR_SEM_FAVORITO = 0.05


def _sem_margem(h, d, a):
    inv = np.vstack([1 / h, 1 / d, 1 / a])
    return inv / inv.sum(axis=0)


def _odds(df: pd.DataFrame, prefixo: str):
    cols = [f"{prefixo}H", f"{prefixo}D", f"{prefixo}A"]
    if not all(c in df.columns for c in cols):
        return None
    o = df[cols].apply(pd.to_numeric, errors="coerce")
    o[(o <= 1.0)] = np.nan
    return o


def ler_temporada(caminho: str) -> pd.DataFrame:
    nome = os.path.basename(caminho)
    m = re.match(r"(\d{4})_(\w+)\.csv$", nome)
    temporada, div = m.group(1), m.group(2)
    df = pd.read_csv(caminho, encoding="utf-8-sig")
    df = df.dropna(subset=["HomeTeam", "AwayTeam"])
    df["temporada"] = temporada
    df["liga"] = LIGAS.get(div, div)
    df["div"] = div
    df["split"] = SPLIT.get(temporada, "outro")

    local = pd.to_datetime(df["Date"] + " " + df["Time"], format="%d/%m/%Y %H:%M", errors="coerce")
    df["inicio_utc"] = (
        local.dt.tz_localize("Europe/London", ambiguous="NaT", nonexistent="shift_forward").dt.tz_convert("UTC")
    )

    pin, bfe, avg = _odds(df, "PSC"), _odds(df, "BFEC"), _odds(df, "AvgC")
    fonte = pd.Series("nenhuma", index=df.index)
    oh, od, oa = (pd.Series(np.nan, index=df.index) for _ in range(3))
    for nome_f, o in (("betfair", bfe), ("pinnacle", pin)):  # pinnacle por último = prioridade
        if o is None:
            continue
        ok = o.notna().all(axis=1)
        oh[ok], od[ok], oa[ok] = o.iloc[:, 0][ok], o.iloc[:, 1][ok], o.iloc[:, 2][ok]
        fonte[ok] = nome_f
    df["fonte_fechamento"] = fonte
    p = _sem_margem(oh.values, od.values, oa.values)
    df["p_casa"], df["p_empate"], df["p_fora"] = p
    if avg is not None:
        pa = _sem_margem(avg.iloc[:, 0].values, avg.iloc[:, 1].values, avg.iloc[:, 2].values)
        df["p_casa_avg"], df["p_empate_avg"], df["p_fora_avg"] = pa

    df["favorito_casa"] = df["p_casa"] >= df["p_fora"]
    df["p_fav"] = np.where(df["favorito_casa"], df["p_casa"], df["p_fora"])
    df["p_azarao"] = np.where(df["favorito_casa"], df["p_fora"], df["p_casa"])
    df["sem_favorito"] = (df["p_fav"] - df["p_azarao"]) < LIMIAR_SEM_FAVORITO
    df["favorito"] = np.where(df["favorito_casa"], df["HomeTeam"], df["AwayTeam"])
    df["azarao"] = np.where(df["favorito_casa"], df["AwayTeam"], df["HomeTeam"])

    ftr = df["FTR"]
    df["resultado_fav"] = np.select(
        [ftr == "D", (ftr == "H") == df["favorito_casa"]], ["empate", "fav"], default="azarao"
    )
    df.loc[ftr.isna(), "resultado_fav"] = None

    keep = [
        "temporada", "split", "div", "liga", "Date", "Time", "inicio_utc", "HomeTeam", "AwayTeam",
        "FTHG", "FTAG", "FTR", "fonte_fechamento", "p_casa", "p_empate", "p_fora",
        "p_casa_avg", "p_empate_avg", "p_fora_avg", "favorito_casa", "favorito", "azarao",
        "p_fav", "p_azarao", "sem_favorito", "resultado_fav",
    ]
    return df[[c for c in keep if c in df.columns]]


def marcar_isolados(df: pd.DataFrame) -> pd.DataFrame:
    t = df["inicio_utc"].astype("int64") // 60_000_000_000  # minutos
    ordem = np.sort(t.values)
    esq = np.searchsorted(ordem, t.values - JANELA_ISOLADO_MIN, side="left")
    dir_ = np.searchsorted(ordem, t.values + JANELA_ISOLADO_MIN, side="right")
    df["n_simultaneos"] = dir_ - esq - 1
    df["isolado"] = df["n_simultaneos"] == 0
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", default="data/processed")
    a = ap.parse_args()

    arquivos = sorted(glob.glob(os.path.join(a.raw, "[0-9][0-9][0-9][0-9]_*.csv")))
    df = pd.concat([ler_temporada(f) for f in arquivos], ignore_index=True)
    df = df.dropna(subset=["inicio_utc"])
    df = marcar_isolados(df)  # simultaneidade calculada sobre a base inteira
    df["jogo_id"] = (
        df["div"] + "_" + df["inicio_utc"].dt.strftime("%Y%m%d%H%M") + "_"
        + df["HomeTeam"].str.replace(r"\W", "", regex=True)
    )

    os.makedirs(os.path.join(a.out, "holdout"), exist_ok=True)
    for split, nome in (("treino", "jogos_treino"), ("prospectivo", "jogos_prospectivo")):
        df[df["split"] == split].to_parquet(os.path.join(a.out, f"{nome}.parquet"), index=False)
    df[df["split"] == "holdout"].to_parquet(os.path.join(a.out, "holdout", "jogos_holdout.parquet"), index=False)

    # Resumo sem olhar resultados do holdout
    r = df.groupby(["split", "div"]).agg(
        jogos=("jogo_id", "size"),
        pinnacle=("fonte_fechamento", lambda s: (s == "pinnacle").sum()),
        betfair=("fonte_fechamento", lambda s: (s == "betfair").sum()),
        sem_odds=("fonte_fechamento", lambda s: (s == "nenhuma").sum()),
        sem_favorito=("sem_favorito", "sum"),
        isolados=("isolado", "sum"),
    )
    print(r.to_string())
    print("\nTotal:", len(df))


if __name__ == "__main__":
    main()
