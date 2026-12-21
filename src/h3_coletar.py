"""H3: monta a lista de jogos únicos (finais e mata-mata das quartas em diante) a partir do openfootball.

Saída: data/h3/jogos_openfootball.csv. Uma linha por jogo, com hora local, fuso e quem venceu o confronto.
Fases em ida e volta (o mesmo par de times duas vezes na fase) são descartadas automaticamente.
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime

import pandas as pd

RAW = sys.argv[1] if len(sys.argv) > 1 else "data/h3/raw"
OUT = sys.argv[2] if len(sys.argv) > 2 else "data/h3/jogos_openfootball.csv"

COMP = {  # arquivo -> (competição, fuso das horas no arquivo, fases que entram)
    "cl": ("Champions League", "Europe/Berlin", {"Final"}),
    "el": ("Europa League", "Europe/Berlin", {"Final"}),
    "conf": ("Conference League", "Europe/Berlin", {"Final"}),
    "de": ("Copa da Alemanha", "Europe/Berlin", {"Final", "Semifinal", "Quartas"}),
    "en": ("Copa da Inglaterra", "Europe/London", {"Final", "Semifinal", "Quartas"}),
    "es": ("Copa da Espanha", "Europe/Madrid", {"Final", "Semifinal", "Quartas"}),
    "it": ("Copa da Itália", "Europe/Rome", {"Final", "Semifinal", "Quartas"}),
}
MESES = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
RE_DATA = re.compile(r"^\s*(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Z][a-z]{2})\s+(\d{1,2})(?:\s+(\d{4}))?\s*$")
RE_HORA = re.compile(r"^\s*(\d{1,2}:\d{2})\s+(.*)$")
RE_PLACAR = re.compile(r"(?P<p1>\d+)-(?P<p2>\d+)(?P<pen>\s+pen\.)?(?:\s+(?P<a1>\d+)-(?P<a2>\d+))?(?P<aet>\s+a\.e\.t\.)?(?:\s+\([^)]*\))?")


def fase(nome: str):
    n = nome.split(",")[-1].strip().lower()
    if n == "final":
        return "Final"
    if n.startswith("semi"):
        return "Semifinal"
    if n.startswith("quarter"):
        return "Quartas"
    if n == "round of 16":
        return "Oitavas"
    return None


def ler_txt(caminho, chave, temporada):
    comp, tz, fases = COMP[chave]
    y1 = int(temporada[:4])
    jogos, f, data, hora = [], None, None, None
    for linha in open(caminho, encoding="utf-8"):
        linha = linha.rstrip("\n")
        if linha.startswith("▪"):
            f, hora = fase(linha[1:]), None
            continue
        m = RE_DATA.match(linha)
        if m:
            mes, dia = MESES[m.group(1)], int(m.group(2))
            ano = int(m.group(3)) if m.group(3) else (y1 if mes >= 7 else y1 + 1)
            data, hora = datetime(ano, mes, dia).date(), None
            continue
        if f not in fases or data is None or not linha.strip() or linha.lstrip().startswith("#"):
            continue
        corpo = linha.strip()
        mh = RE_HORA.match(corpo)
        if mh:
            hora, corpo = mh.group(1), mh.group(2)
        mp = RE_PLACAR.search(corpo)
        if not mp:
            continue
        if " v " in corpo[: mp.start()]:
            t1, t2 = [x.strip() for x in corpo[: mp.start()].split(" v ", 1)]
        else:
            t1, t2 = corpo[: mp.start()].strip(), corpo[mp.end():].strip()
        p1, p2 = int(mp.group("p1")), int(mp.group("p2"))
        pen = bool(mp.group("pen")) or "pen" in corpo[mp.end():]
        if not mp.group("pen") and pen:  # formato "1-1 a.e.t., 4-3 pen."
            mpen = re.search(r"(\d+)-(\d+)\s+pen", corpo)
            p1, p2 = int(mpen.group(1)), int(mpen.group(2))
        vencedor = t1 if p1 > p2 else t2 if p2 > p1 else None
        jogos.append(dict(competicao=comp, temporada=temporada, fase=f, data=str(data), hora_local=hora, fuso=tz,
                          time1=re.sub(r"\s+\([A-Z]{3}\)$", "", t1), time2=re.sub(r"\s+\([A-Z]{3}\)$", "", t2),
                          placar=mp.group(0), vencedor=re.sub(r"\s+\([A-Z]{3}\)$", "", vencedor) if vencedor else None,
                          fonte=os.path.basename(caminho)))
    return jogos


def ler_copa(caminho, ano):
    d = json.load(open(caminho, encoding="utf-8"))
    jogos = []
    nomes = {"final": "Final", "semi": "Semifinal", "quarter": "Quartas", "round of 16": "Oitavas"}
    for m in d["matches"]:
        r = m["round"].lower()
        f = next((v for k, v in nomes.items() if r.startswith(k)), None)
        if f is None:
            continue
        hora, off = m["time"].split()[0], (m["time"].split() + [None])[1]
        if off is None:
            off = {2010: "UTC+2", 2022: "UTC+3"}[ano]
        sc = m["score"]
        dec = sc if isinstance(sc, list) else (sc.get("p") or sc.get("et") or sc.get("ft"))
        venc = m["team1"] if dec[0] > dec[1] else m["team2"] if dec[1] > dec[0] else None
        jogos.append(dict(competicao="Copa do Mundo", temporada=str(ano), fase=f, data=m["date"], hora_local=hora,
                          fuso=off, time1=m["team1"], time2=m["team2"], placar=json.dumps(sc), vencedor=venc,
                          estadio=m.get("ground"), fonte=os.path.basename(caminho)))
    return jogos


def main():
    jogos = []
    for nome in sorted(os.listdir(RAW)):
        m = re.match(r"(\d{4}-\d{2})_(\w+)\.txt$", nome)
        if m and m.group(2) in COMP:
            jogos += ler_txt(os.path.join(RAW, nome), m.group(2), m.group(1))
        m = re.match(r"wc(\d{4})\.json$", nome)
        if m:
            jogos += ler_copa(os.path.join(RAW, nome), int(m.group(1)))
    df = pd.DataFrame(jogos)
    # fases em ida e volta: o mesmo par aparece mais de uma vez na fase -> fora
    df["par"] = df.apply(lambda r: "|".join(sorted([r.time1, r.time2])), axis=1)
    rep = df.groupby(["competicao", "temporada", "fase", "par"]).transform("size")
    df = df[rep.iloc[:, 0] == 1] if isinstance(rep, pd.DataFrame) else df[rep == 1]
    df["hipotese"] = df["fase"].map(lambda f: "H3a" if f == "Final" else "H3b")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    df.drop(columns="par").to_csv(OUT, index=False)
    print(df.groupby(["competicao", "fase"]).size().unstack(fill_value=0).to_string())
    print("sem hora:", df.hora_local.isna().sum(), "| sem vencedor:", df.vencedor.isna().sum(), "| total:", len(df))


if __name__ == "__main__":
    main()
