"""Calcula o sinal do céu s para cada jogo de um split.

Uso:
    python src/calcular_sinais.py --split treino
    python src/calcular_sinais.py --split prospectivo
    python src/calcular_sinais.py --split holdout --holdout   (só no dia do veredito)
"""
from __future__ import annotations

import argparse
import os
import sys
from multiprocessing import Pool

import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from mapa import sinal_do_ceu  # noqa: E402

ARQ = {
    "treino": "data/processed/jogos_treino.parquet",
    "prospectivo": "data/processed/jogos_prospectivo.parquet",
    "holdout": "data/processed/holdout/jogos_holdout.parquet",
}


def _um(args):
    jogo_id, dt, lat, lon = args
    s, soma, usados, instaveis, _ = sinal_do_ceu(dt.to_pydatetime(), lat, lon, detalhes=True)
    return {
        "jogo_id": jogo_id, "s": s, "soma": soma,
        "testemunhos": ";".join(f"{i}:{p:+g}" for i, p, _ in usados),
        "n_instaveis": len(instaveis),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=ARQ, required=True)
    ap.add_argument("--holdout", action="store_true")
    ap.add_argument("--procs", type=int, default=os.cpu_count())
    ap.add_argument("--limite", type=int, default=0)
    a = ap.parse_args()
    if a.split == "holdout" and not a.holdout:
        sys.exit("Holdout trancado. Use --holdout só no dia do veredito.")

    jogos = pd.read_parquet(ARQ[a.split])
    est = pd.read_csv("data/estadios.csv")[["div", "time", "lat", "lon"]]
    jogos = jogos.merge(est, left_on=["div", "HomeTeam"], right_on=["div", "time"], how="left")
    if jogos["lat"].isna().any():
        sys.exit(f"Times sem estádio: {jogos.loc[jogos.lat.isna(), 'HomeTeam'].unique()}")
    if a.limite:
        jogos = jogos.head(a.limite)

    tarefas = list(zip(jogos.jogo_id, jogos.inicio_utc, jogos.lat, jogos.lon))
    with Pool(a.procs) as pool:
        res = pool.map(_um, tarefas, chunksize=20)
    out = pd.DataFrame(res)
    destino = f"data/processed/{'holdout/' if a.split == 'holdout' else ''}sinais_{a.split}.parquet"
    out.to_parquet(destino, index=False)
    print(f"{len(out)} jogos -> {destino}")
    print(out["s"].value_counts().sort_index().to_string())


if __name__ == "__main__":
    main()
