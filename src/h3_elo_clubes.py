"""Elo pré-jogo (elofootball.com) dos clubes europeus nos jogos da H3.

Rating pré-jogo = rating depois do último jogo do clube ANTES da data da partida (gráfico da página do clube).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import time

import pandas as pd

CACHE = "data/h3/elofootball/cache"
os.makedirs(CACHE, exist_ok=True)
mapa = json.load(open("data/h3/elofootball/mapa_nomes.json"))
mapa["FC Internazionale Milano"] = {"elofootball": "Inter"}
mapa["Paris SG"] = {"elofootball": "Paris Saint-Germain"}
idx = json.load(open("data/h3/elofootball/indice_clubes.json"))


def temporada(d: pd.Timestamp):
    y = d.year if d.month >= 7 else d.year - 1
    return f"{y}-{y + 1}"


def pontos(clubid, season):
    f = f"{CACHE}/{clubid}_{season}.html"
    if not os.path.exists(f):
        h = subprocess.run(["curl", "-s", "--max-time", "40",
                            f"https://www.elofootball.com/club.php?clubid={clubid}&season={season}"],
                           capture_output=True, text=True).stdout
        open(f, "w").write(h)
        time.sleep(0.4)
    h = open(f).read()
    return [(pd.Timestamp(d.replace("/", "-")), int(r)) for d, r in re.findall(r"<title>(\d{4}/\d{2}/\d{2}) vs\. [^:<]+: (\d+)</title>", h)]


def elo_antes(nome, data):
    e = mapa[nome]["elofootball"]
    cid = idx[e]["id"]
    s = temporada(data)
    pts = [p for p in pontos(cid, s) if p[0] < data]
    if not pts:                                   # primeiro jogo da temporada: fim da anterior
        y = int(s[:4]) - 1
        pts = [p for p in pontos(cid, f"{y}-{y + 1}") if p[0] < data]
    return (pts[-1][1], str(pts[-1][0].date())) if pts else (None, None)


def main():
    of = pd.read_csv("data/h3/jogos_openfootball.csv")
    of = of[of.competicao != "Copa do Mundo"].copy()
    of["data_jogo"] = pd.to_datetime(of.data)
    fin = pd.read_csv("data/h3/h3a_finais.csv")
    fin = fin[~fin.competicao.isin(["Libertadores", "Sul-Americana", "Copa do Brasil", "Copa do Mundo"])].copy()
    fin["data_jogo"] = pd.to_datetime(fin.inicio_utc.str[:10])
    h3b = of[of.fase != "Final"].copy()
    h3b["neutro"] = (h3b.competicao == "Copa da Inglaterra") & (h3b.fase == "Semifinal")  # semis da FA Cup em Wembley
    h3b["mandante_se_nao_neutro"] = h3b.apply(lambda r: None if r.neutro else r.time1, axis=1)
    fin["neutro"] = fin.neutro.eq("sim")
    jogos = pd.concat([fin.assign(hipotese="H3a"), h3b.assign(hipotese="H3b")], ignore_index=True)
    rows = []
    for _, r in jogos.iterrows():
        e1, d1 = elo_antes(r.time1, r.data_jogo)
        e2, d2 = elo_antes(r.time2, r.data_jogo)
        mando = 0 if r.neutro else (1 if r.mandante_se_nao_neutro == r.time1 else -1 if r.mandante_se_nao_neutro == r.time2 else 0)
        rows.append(dict(elo1=e1, elo2=e2, elo1_data=d1, elo2_data=d2, mando=mando))
    jogos = pd.concat([jogos.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    jogos["delta"] = jogos.elo1 - jogos.elo2 + 65 * jogos.mando
    jogos["favorito"] = jogos.apply(lambda r: r.time1 if r.delta > 0 else r.time2, axis=1)
    jogos["p_fav"] = 1 / (1 + 10 ** (-jogos.delta.abs() / 400))
    jogos["sem_favorito"] = jogos.delta.abs() < 25
    jogos.drop(columns=["data_jogo"]).to_csv("data/h3/elo_clubes_europa.csv", index=False)
    print(jogos.groupby(["hipotese", "competicao"]).size().to_string())
    print("sem Elo:", jogos.elo1.isna().sum() + jogos.elo2.isna().sum(), "| sem favorito:", int(jogos.sem_favorito.sum()))


if __name__ == "__main__":
    main()
