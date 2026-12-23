"""Elo pré-jogo (eloratings.net) das seleções nos jogos da Copa do Mundo da H3."""
import json
import pandas as pd

m = json.load(open("data/h3/elo/codigos_selecoes.json"))
ANFITRIAO = {"2010": {"ZA"}, "2014": {"BR"}, "2018": {"RU"}, "2022": {"QA"}, "2026": {"US", "MX", "CA"}}


def hist(code):
    rows = []
    for l in open(f"data/h3/elo/{code}.tsv", encoding="utf-8"):
        p = l.rstrip("\n").split("\t")
        rows.append(dict(data=f"{p[0]}-{p[1]}-{p[2]}", t1=p[3], t2=p[4], chg=int(p[9].replace("−", "-")),
                         r1=int(p[10]), r2=int(p[11])))
    return pd.DataFrame(rows)


d = pd.read_csv("data/h3/jogos_openfootball.csv")
wc = d[d.competicao == "Copa do Mundo"].copy()
out = []
for _, r in wc.iterrows():
    c1, c2 = m[r.time1], m[r.time2]
    h = hist(c1)
    x = h[(h.data == r.data) & (((h.t1 == c1) & (h.t2 == c2)) | ((h.t1 == c2) & (h.t2 == c1)))]
    if x.empty:
        out.append(dict(elo1=None, elo2=None)); continue
    x = x.iloc[0]
    pre_a, pre_b = x.r1 - x.chg, x.r2 + x.chg
    e1, e2 = (pre_a, pre_b) if x.t1 == c1 else (pre_b, pre_a)
    out.append(dict(elo1=e1, elo2=e2))
wc[["elo1", "elo2"]] = pd.DataFrame(out, index=wc.index)
PAIS_2026 = {"Mexico City": "MX", "Vancouver": "CA", "Toronto": "CA"}  # demais sedes de 2026 nos EUA


def em_casa(code, r):
    if code not in ANFITRIAO[str(r.temporada)]:
        return False
    return str(r.temporada) != "2026" or PAIS_2026.get(r.estadio, "US") == code


host = wc.apply(lambda r: int(em_casa(m[r.time1], r)) - int(em_casa(m[r.time2], r)), axis=1)
wc["mando"] = host  # +1 = time1 anfitrião, -1 = time2 anfitrião
wc["delta"] = wc.elo1 - wc.elo2 + 65 * wc.mando
wc["favorito"] = wc.apply(lambda r: r.time1 if r.delta > 0 else r.time2, axis=1)
wc["p_fav"] = 1 / (1 + 10 ** (-wc.delta.abs() / 400))
wc["sem_favorito"] = wc.delta.abs() < 25
est = pd.read_csv("data/h3/estadios_copa.csv")
wc = wc.merge(est, on="estadio", how="left")
assert wc.lat.notna().all(), wc[wc.lat.isna()].estadio.unique()
wc.to_csv("data/h3/elo_copa_do_mundo.csv", index=False)
print(wc[["temporada", "fase", "time1", "time2", "elo1", "elo2", "mando", "favorito", "p_fav", "sem_favorito"]].to_string())
print("faltando:", wc.elo1.isna().sum())
