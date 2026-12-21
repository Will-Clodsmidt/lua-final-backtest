"""Auditoria do backtest (treino apenas; holdout não é lido). Diagnóstico exploratório, sem poder de decisão."""
from __future__ import annotations

import glob
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from avaliar import carregar, estimar_w, ll_por_jogo, logit, sig  # noqa: E402
from mapa import sinal_do_ceu  # noqa: E402

TZ = {"E0": "Europe/London", "SP1": "Europe/Madrid", "I1": "Europe/Rome", "D1": "Europe/Berlin", "F1": "Europe/Paris"}
out = {}

# 1. Fuso horário: distribuição da hora LOCAL de início por liga
d = carregar("treino")
d["hora_local"] = [t.tz_convert(TZ[v]).strftime("%H:%M") for t, v in zip(d.inicio_utc, d["div"])]
out["1_horas_locais_mais_comuns"] = {v: g.hora_local.value_counts().head(6).to_dict() for v, g in d.groupby("div")}

# 2. Jogos perdidos na ingestão
raw = sum(len(pd.read_csv(f).dropna(subset=["HomeTeam"])) for s in ("2324", "2425") for f in glob.glob(f"{os.environ['RAW']}/{s}_*.csv"))
out["2_linhas_csv_vs_treino"] = {"csv": raw, "treino": int(len(d))}

# 3. Calibração da base (mercado)
d["dec"] = pd.qcut(d.p_fav, 5, labels=False)
cal = d.groupby("dec").agg(p_fav_medio=("p_fav", "mean"), fav_venceu=("resultado_fav", lambda r: (r == "fav").mean()),
                           p_emp=("p_empate", "mean"), empate=("resultado_fav", lambda r: (r == "empate").mean()), n=("s", "size"))
out["3_calibracao_base"] = cal.round(3).to_dict(orient="index")

# 4. Poder estatístico: erro-padrão de w e menor efeito detectável
dec = d[d.resultado_fav != "empate"]
q = sig(logit(dec.q.values))
info = np.sum(dec.s.values ** 2 * q * (1 - q))
se = 1 / np.sqrt(info)
mde = 2.8 * se  # 80% de poder, alfa 5% bilateral
q0 = dec.q.mean()
out["4_poder"] = {
    "jogos_decididos": int(len(dec)), "ep_w": round(float(se), 4), "w_minimo_detectavel": round(float(mde), 3),
    "efeito_em_s+2": f"q {q0:.3f} -> {sig(logit(q0) + 2 * mde):.3f}",
    "acerto_extra_por_jogo_com_s!=0_pp": round(float((sig(logit(q0) + 2 * mde) - q0) * 100), 1),
}

# 5. Resíduo do favorito por faixa de s (vitória real - esperada)
d["esp_fav"] = (1 - d.p_empate) * d.q
d["fav_real"] = (d.resultado_fav == "fav").astype(float)
r = d.groupby("s").agg(n=("s", "size"), esperado=("esp_fav", "mean"), real=("fav_real", "mean"))
r["residuo_pp"] = (r.real - r.esperado) * 100
out["5_residuo_por_s"] = r.round(3).to_dict(orient="index")

# 6. Resíduo por família de testemunho (exploratório)
fam = d.assign(t=d.testemunhos.str.split(";")).explode("t")
fam = fam[fam.t.fillna("") != ""]
fam["fam"] = fam.t.str.extract(r"^([A-Z]+\d*)")[0]
fam["pts"] = fam.t.str.split(":").str[1].astype(float)
fam["dir"] = np.sign(fam.pts)
fam["residuo_na_direcao"] = (fam.fav_real - fam.esp_fav) * fam.dir
out["6_por_familia"] = fam.groupby("fam").agg(n=("t", "size"), residuo_pp=("residuo_na_direcao", lambda x: round(x.mean() * 100, 2))).to_dict(orient="index")

# 7. Por liga e por temporada
out["7_w_por_liga"] = {v: round(estimar_w(g), 3) for v, g in d.groupby("div")}
out["7_w_por_temporada"] = {t: round(estimar_w(g), 3) for t, g in d.groupby("temporada")}

# 8. Sensibilidade: sem a janela de robustez (só t0)
est = pd.read_csv("data/estadios.csv")[["div", "time", "lat", "lon"]]
dd = d.merge(est, left_on=["div", "HomeTeam"], right_on=["div", "time"])


def s0(a):
    return sinal_do_ceu(a[0].to_pydatetime(), a[1], a[2], janela=(0,))


with Pool(os.cpu_count()) as p:
    dd["s_t0"] = p.map(s0, list(zip(dd.inicio_utc, dd.lat, dd.lon)), chunksize=50)
dd.loc[dd.sem_favorito, "s_t0"] = 0
tmp = dd.assign(s=dd.s_t0)
out["8_sem_janela"] = {"concordancia_s": round(float((dd.s == dd.s_t0).mean()), 3),
                       "w_t0": round(estimar_w(tmp), 3),
                       "ganho_ll_in_sample": float((ll_por_jogo(tmp, estimar_w(tmp)) - ll_por_jogo(tmp, 0)).mean())}

# 9. Simultaneidade: quantos "isolados" caem em horário cheio de outras ligas (sáb/dom à tarde)
iso = d[d.isolado]
dia = iso.inicio_utc.dt.dayofweek
out["9_isolados_por_dia"] = dia.map({0: "seg", 1: "ter", 2: "qua", 3: "qui", 4: "sex", 5: "sab", 6: "dom"}).value_counts().to_dict()

# 10. Acerto bruto do método (o que o Frawley mediria): s>0 -> favorito; s<0 -> azarão
dec2 = d[(d.s != 0) & (d.resultado_fav != "empate")]
prev = np.where(dec2.s > 0, "fav", "azarao")
out["10_acerto_bruto"] = {"jogos_com_veredito_e_sem_empate": int(len(dec2)),
                          "acerto_metodo": round(float((prev == dec2.resultado_fav).mean()), 3),
                          "acerto_sempre_favorito": round(float((dec2.resultado_fav == "fav").mean()), 3)}

print(json.dumps(out, indent=1, ensure_ascii=False, default=str))
with open("resultados/auditoria_treino.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1, ensure_ascii=False, default=str)
