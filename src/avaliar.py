"""Avaliação pré-registrada (regras v1.1): H1 (todos os jogos) e H2 (jogos isolados).

Uso:
    python src/avaliar.py --split treino
    python src/avaliar.py --split holdout --holdout --w <w do treino>   (só no dia do veredito)
"""
from __future__ import annotations

import argparse
import json
import sys

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar

ARQ = {
    "treino": ("data/processed/jogos_treino.parquet", "data/processed/sinais_treino.parquet"),
    "prospectivo": ("data/processed/jogos_prospectivo.parquet", "data/processed/sinais_prospectivo.parquet"),
    "holdout": ("data/processed/holdout/jogos_holdout.parquet", "data/processed/holdout/sinais_holdout.parquet"),
}
B = 10_000
RNG = np.random.default_rng(20261221)


def logit(p):
    return np.log(p / (1 - p))


def sig(x):
    return 1 / (1 + np.exp(-x))


def carregar(split):
    j, s = ARQ[split]
    d = pd.read_parquet(j).merge(pd.read_parquet(s), on="jogo_id")
    d = d[d["fonte_fechamento"] != "nenhuma"].copy()           # decisão 4 (§5)
    d.loc[d["sem_favorito"], "s"] = 0.0                         # sem favorito -> céu não decide
    d["q"] = d["p_fav"] / (d["p_fav"] + d["p_azarao"])
    return d


def ll_por_jogo(d, w):
    """Log-verossimilhança 1X2 por jogo com empate congelado; diferença só nos jogos decididos."""
    qn = sig(logit(d["q"].values) + w * d["s"].values)
    pf = (1 - d["p_empate"].values) * qn
    pa = (1 - d["p_empate"].values) * (1 - qn)
    r = d["resultado_fav"].values
    return np.where(r == "fav", np.log(pf), np.where(r == "azarao", np.log(pa), np.log(d["p_empate"].values)))


def estimar_w(d):
    res = minimize_scalar(lambda w: -ll_por_jogo(d, w).sum(), bounds=(-1.5, 1.5), method="bounded")
    return float(res.x)


def ganho_fora_da_amostra(d):
    """w estimado numa temporada, ganho de log-loss medido na outra (por jogo)."""
    ganhos, ws = [], {}
    for t in sorted(d["temporada"].unique()):
        tr, te = d[d["temporada"] != t], d[d["temporada"] == t]
        w = estimar_w(tr)
        ws[t] = w
        ganhos.append(pd.Series(ll_por_jogo(te, w) - ll_por_jogo(te, 0.0), index=te.index))
    return pd.concat(ganhos).reindex(d.index).values, ws


def bootstrap(g):
    n = len(g)
    idx = RNG.integers(0, n, size=(B, n))
    medias = g[idx].mean(axis=1)
    return float(np.percentile(medias, 2.5)), float(np.percentile(medias, 97.5)), float((medias <= 0).mean())


def brier(d, w):
    qn = sig(logit(d["q"].values) + w * d["s"].values)
    pf, pa, pe = (1 - d["p_empate"]) * qn, (1 - d["p_empate"]) * (1 - qn), d["p_empate"]
    r = d["resultado_fav"]
    return float((((r == "fav") - pf) ** 2 + ((r == "empate") - pe) ** 2 + ((r == "azarao") - pa) ** 2).mean())


def holm(pvals):
    ordem = sorted(pvals, key=pvals.get)
    m, ajust, maxp = len(ordem), {}, 0.0
    for i, k in enumerate(ordem):
        maxp = max(maxp, min(1.0, (m - i) * pvals[k]))
        ajust[k] = maxp
    return ajust


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=ARQ, default="treino")
    ap.add_argument("--holdout", action="store_true")
    ap.add_argument("--w", type=float, help="w fixo (holdout/prospectivo)")
    a = ap.parse_args()
    if a.split == "holdout" and not a.holdout:
        sys.exit("Holdout trancado. Use --holdout só no dia do veredito.")

    d = carregar(a.split)
    rel = {"split": a.split, "n_jogos": int(len(d)), "hipoteses": {}}
    pvals = {}
    for nome, sub in (("H1_todos", d), ("H2_isolados", d[d["isolado"]])):
        r = {"n": int(len(sub)), "dist_s": sub["s"].value_counts().sort_index().to_dict()}
        if a.w is None:
            g, ws = ganho_fora_da_amostra(sub)
            r["w_por_temporada_de_teste"] = ws
            r["w_treino_completo"] = estimar_w(sub)
        else:
            g = ll_por_jogo(sub, a.w) - ll_por_jogo(sub, 0.0)
            r["w_usado"] = a.w
        lo, hi, p = bootstrap(g)
        r.update({"ganho_ll_medio": float(g.mean()), "ic95": [lo, hi], "p_unilateral": p})
        w_b = r.get("w_treino_completo", a.w)
        r["brier_base"], r["brier_combinada"] = brier(sub, 0.0), brier(sub, w_b)
        pvals[nome] = p
        rel["hipoteses"][nome] = r
    for k, v in holm(pvals).items():
        rel["hipoteses"][k]["p_holm"] = v
    print(json.dumps(rel, indent=2, ensure_ascii=False, default=str))
    with open(f"resultados/avaliacao_{a.split}.json", "w", encoding="utf-8") as f:
        json.dump(rel, f, indent=2, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main()
