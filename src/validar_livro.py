"""Confere o motor contra os mapas publicados no livro (cap. 2)."""
import sys, os
from datetime import datetime, timezone, timedelta
sys.path.insert(0, os.path.dirname(__file__))
from mapa import sinal_do_ceu, descrever

CASOS = [  # nome, hora local, utc offset, lat, lon, esperado (livro)
    ("Juventus x Dortmund (final UCL 1997)", datetime(1997,5,28,20,30), 2, 48.137, 11.575,
     "ASC 02°34' Sag, MC 24°59' Vir; Plutão a 1,5° do ASC (−); Júpiter L1 opõe Fortuna (−); Lua sextil antíscio Fortuna (+ fraco). Azarão vence."),
    ("Escócia x País de Gales 1997", datetime(1997,5,27,20,0), 1, 55.611, -4.496,
     "ASC 20°18' Esc, MC 14°39' Vir; Lua: último aspecto = conjunção com Júpiter L4. Nenhum testemunho p/ favorito. Azarão vence."),
    ("Marseille x Estrela Vermelha (final 1991)", datetime(1991,5,29,20,45), 2, 41.117, 16.872,
     "ASC 14°54' Sag, MC 05°21' Lib; 'nada acontece' em 5°; Lua opõe Fortuna só em 7° (prorrogação/pênaltis)."),
]
for nome, local, off, lat, lon, esp in CASOS:
    dt = (local - timedelta(hours=off)).replace(tzinfo=timezone.utc)
    s, soma, usados, inst, m = sinal_do_ceu(dt, lat, lon, detalhes=True)
    print("="*90); print(nome); print("Livro:", esp); print(descrever(m))
    print(f"  -> s = {s:+.1f} (soma {soma:+.1f})")
    for i,p,d in usados: print(f"     {p:+.1f}  {i:<22} {d}")
    for i,p,d in inst: print(f"     (instável, ignorado) {p:+.1f} {d}")
