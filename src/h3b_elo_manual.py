"""Elo pré-jogo (elofootball) dos 56 jogos da H3b coletados à mão (data/h3/h3b_manual.csv)."""
import sys
import pandas as pd

sys.path.insert(0, "src")
import h3_elo_clubes as h  # noqa: E402

EXTRA = {"Deportivo Alavés": "CD Alavés", "FC Rouen": "FC Rouen 1899", "Olympique de Marseille": "Olympique Marseille",
         "Port Vale": "Port Vale FC", "RC Strasbourg": "Racing Strasbourg"}
SEM_ELO = {"Bergerac Périgord FC", "Canet Roussillon", "FC Versailles 78", "Le Puy Foot 43", "Rumilly-Vallières"}
for k, v in EXTRA.items():
    h.mapa[k] = {"elofootball": v}
for k in h.idx:
    h.mapa.setdefault(k, {"elofootball": k})

j = pd.read_csv("data/h3/h3b_manual.csv")
j["hipotese"] = "H3b"
rows = []
for _, r in j.iterrows():
    d = pd.Timestamp(r.data)
    e = [h.elo_antes(t, d) if t not in SEM_ELO else (None, None) for t in (r.time1, r.time2)]
    mando = 0 if r.neutro else (1 if r.mandante_se_nao_neutro == r.time1 else -1)
    rows.append(dict(elo1=e[0][0], elo2=e[1][0], elo1_data=e[0][1], elo2_data=e[1][1], mando=mando))
j = pd.concat([j, pd.DataFrame(rows)], axis=1)
j["delta"] = j.elo1 - j.elo2 + 65 * j.mando
j["favorito"] = j.apply(lambda r: None if pd.isna(r.delta) else (r.time1 if r.delta > 0 else r.time2), axis=1)
j["p_fav"] = 1 / (1 + 10 ** (-j.delta.abs() / 400))
j["sem_favorito"] = j.delta.abs() < 25
j["sem_elo"] = j.delta.isna()
j.to_csv("data/h3/elo_h3b_manual.csv", index=False)
print(j[["temporada", "competicao", "time1", "time2", "elo1", "elo2", "delta", "favorito", "vencedor"]].to_string())
print("sem Elo:", int(j.sem_elo.sum()), "| sem favorito:", int((j.sem_favorito & ~j.sem_elo).sum()))
