"""Motor astrológico: mapa de evento e testemunhos do método de Frawley (regras v1/v1.1).

Convenção: pontos positivos favorecem o FAVORITO (casas 1 e 10); negativos, o AZARÃO (7 e 4).
O mapa é "congelado" no instante t: cúspides e Parte da Fortuna ficam fixas, e os planetas andam.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

import swisseph as swe

SOL, LUA, MERC, VEN, MARTE, JUP, SAT = swe.SUN, swe.MOON, swe.MERCURY, swe.VENUS, swe.MARS, swe.JUPITER, swe.SATURN
URANO, NETUNO, PLUTAO, NODO = swe.URANUS, swe.NEPTUNE, swe.PLUTO, swe.TRUE_NODE  # v1.1: nodo verdadeiro (confere com os mapas do livro)
TRADICIONAIS = [SOL, LUA, MERC, VEN, MARTE, JUP, SAT]
NOMES = {SOL: "Sol", LUA: "Lua", MERC: "Mercúrio", VEN: "Vênus", MARTE: "Marte", JUP: "Júpiter",
         SAT: "Saturno", URANO: "Urano", NETUNO: "Netuno", PLUTAO: "Plutão", NODO: "Nodo Norte"}
REGENTE = [MARTE, VEN, MERC, LUA, SOL, MERC, VEN, MARTE, JUP, SAT, SAT, JUP]  # Áries..Peixes
SIGNOS = ["Áries", "Touro", "Gêmeos", "Câncer", "Leão", "Virgem", "Libra", "Escorpião",
          "Sagitário", "Capricórnio", "Aquário", "Peixes"]
ASPECTOS = (0, 60, 90, 120, 180)

# Tolerâncias (regras v1 §2; v1.1 para exteriores)
CUSPIDE = 2.0
ALCANCE_LUA = 5.0
ORBE_FORTUNA = 5.0
NODOS = 2.0
COMBUSTAO = 2.0
EXTERIORES = 2.0   # v1.1: o exemplo do próprio livro (Plutão a 1°34' do ASC, p. 103) fica dentro do limite
SATURNO = 1.0


def norm(x):
    return x % 360.0


def dif(a, b):
    """a - b em (-180, 180]."""
    d = (a - b) % 360.0
    return d - 360.0 if d > 180.0 else d


def antiscio(lon):
    return norm(180.0 - lon)


def signo(lon):
    return int(norm(lon) // 30)


def fmt(lon):
    lon = norm(lon)
    g = lon % 30
    return f"{int(g):02d}°{int(round((g % 1) * 60)):02d}' {SIGNOS[signo(lon)]}"


def jd_de(dt: datetime) -> float:
    dt = dt.astimezone(timezone.utc)
    return swe.julday(dt.year, dt.month, dt.day, dt.hour + dt.minute / 60 + dt.second / 3600)


def pos(jd, corpo):
    r = swe.calc_ut(jd, corpo, swe.FLG_SPEED)[0]
    return r[0], r[3]


@dataclass
class Mapa:
    jd: float
    lat: float
    lon: float
    cusp: list = field(default_factory=list)     # cusp[1..12]
    p: dict = field(default_factory=dict)        # corpo -> (lon, vel)
    fortuna: float = 0.0
    sig: dict = field(default_factory=dict)      # 'L1','L7','L10','L4' -> corpo ou None
    alcance_lua: float = ALCANCE_LUA             # 6° em jogos com prorrogação possível (H3)

    @classmethod
    def calcular(cls, dt: datetime, lat: float, lon: float, alcance_lua: float = ALCANCE_LUA) -> "Mapa":
        jd = jd_de(dt)
        cusps, _ = swe.houses(jd, lat, lon, b"P")
        m = cls(jd, lat, lon, [None] + list(cusps), alcance_lua=alcance_lua)
        for c in TRADICIONAIS + [URANO, NETUNO, PLUTAO, NODO]:
            m.p[c] = pos(jd, c)
        m.fortuna = norm(m.cusp[1] + m.p[LUA][0] - m.p[SOL][0])  # sempre diurna (p. 93)
        m._significadores()
        return m

    def _significadores(self):
        reg = {k: REGENTE[signo(self.cusp[h])] for k, h in (("L1", 1), ("L7", 7), ("L10", 10), ("L4", 4))}
        disp_lua = REGENTE[signo(self.p[LUA][0])]
        for k in ("L1", "L7"):          # Lua como regente da 1/7 -> dispositor da Lua (p. 96)
            if reg[k] == LUA:
                reg[k] = disp_lua
        for k in ("L10", "L4"):         # Lua como regente da 10/4 -> sem regente
            if reg[k] == LUA:
                reg[k] = None
        for k in ("L10", "L4"):         # prioridade para L1 e L7 (p. 96, 104)
            if reg[k] is not None and reg[k] in (reg["L1"], reg["L7"]):
                reg[k] = None
        if reg["L10"] is not None and reg["L10"] == reg["L4"]:
            reg["L10"] = reg["L4"] = None
        self.sig = reg

    def dispositor_fortuna(self):
        d = REGENTE[signo(self.fortuna)]
        if d in (self.sig["L1"], self.sig["L7"], LUA):
            return None  # p. 98
        return d


LADO = {"L1": +1, "L10": +1, "L7": -1, "L4": -1}
CASA_LADO = {1: +1, 10: +1, 7: -1, 4: -1}


def _no_cuspide(lon, cusp):
    """'sobre' (até 2° antes), 'dentro' (até 2° depois) ou None."""
    d = dif(lon, cusp)
    if -CUSPIDE <= d < 0:
        return "sobre"
    if 0 <= d <= CUSPIDE:
        return "dentro"
    return None


# ---------------------------------------------------------------- A / B: posição
def testemunhos_posicao(m: Mapa):
    out = []
    for k, corpo in m.sig.items():
        if corpo is None:
            continue
        lado = LADO[k]
        lon, vel = m.p[corpo]
        for modo, ponto, fator in (("corpo", lon, 1.0), ("antiscio", antiscio(lon), 0.5)):
            for casa in (1, 10, 7, 4):
                r = _no_cuspide(ponto, m.cusp[casa])
                if r is None:
                    continue
                if CASA_LADO[casa] == lado:     # própria casa: fortalece o lado
                    pts = 1.0 * lado
                elif r == "sobre":              # domina a casa inimiga
                    pts = 2.0 * lado
                    if modo == "corpo" and vel < 0:
                        pts = 1.0 * lado        # A6
                else:                           # dentro da casa inimiga: preso a ela
                    pts = -2.0 * lado
                pts *= fator
                idt = ("A" if modo == "corpo" else "B1") + f"_{k}_{r}_c{casa}"
                out.append((idt, pts, f"{k} ({NOMES[corpo]}) {modo} {r} cúspide {casa}"))
    fa = antiscio(m.fortuna)
    for casa in (1, 10, 7, 4):
        r = _no_cuspide(fa, m.cusp[casa])
        if r:
            out.append((f"B2B3_c{casa}_{r}", 2.0 * CASA_LADO[casa], f"antíscio da Fortuna {r} cúspide {casa}"))
    return out


# ---------------------------------------------------------------- C: Lua
def _eventos_lua(m: Mapa):
    """Aspectos aplicativos da Lua dentro do alcance (linear, válido para ~10 h)."""
    mlon, mvel = m.p[LUA]
    resto_signo = 30.0 - (mlon % 30.0)
    alcance = min(m.alcance_lua, resto_signo)
    alvos = []
    for k, corpo in m.sig.items():
        if corpo is None:
            continue
        lon, vel = m.p[corpo]
        alvos.append((k, "corpo", lon, vel))
        alvos.append((k, "antiscio", antiscio(lon), -vel))
    alvos.append(("F", "corpo", m.fortuna, 0.0))
    alvos.append(("F", "antiscio", antiscio(m.fortuna), 0.0))
    ev = []
    for k, modo, lon, vel in alvos:
        rel = mvel - vel
        if rel <= 0:
            continue
        for asp in ASPECTOS:
            for alvo_ang in ({asp, -asp} if asp not in (0, 180) else {asp}):
                # Lua precisa avançar até que (mlon - lon) == alvo_ang (mod 360)
                falta = norm(alvo_ang - (mlon - lon))          # graus de separação relativa a fechar
                t = falta / rel                                 # dias
                percurso = mvel * t
                if 0 < percurso <= alcance:
                    ev.append((percurso, k, modo, asp))
    ev.sort()
    return ev, alcance


def veredito_lua(m: Mapa):
    ev, alcance = _eventos_lua(m)
    ultimo = None
    for percurso, k, modo, asp in ev:
        ultimo = (percurso, k, modo, asp)
        if k == "F":
            break                                   # aspecto à Fortuna é final
        if modo == "corpo" and asp == 0:
            break                                   # conjunção corpórea é final
    if ultimo is None:
        return []
    percurso, k, modo, asp = ultimo
    if k == "F":
        pts = 2.0 if asp in (0, 60, 120) else -2.0
        if modo == "antiscio" and asp not in (0, 180):
            pts /= 2
        desc = f"Lua → {asp}° {'Fortuna' if modo == 'corpo' else 'antíscio da Fortuna'} em {percurso:.2f}°"
    else:
        pts = 2.0 * LADO[k]
        if modo == "antiscio" and asp not in (0, 180):
            pts /= 2
        corpo = m.sig[k]
        desc = f"Lua → {asp}° {k} ({NOMES[corpo]}) {modo} em {percurso:.2f}°"
    return [(f"C3_{k}_{modo}_{asp}", pts, desc)]


def posicao_lua(m: Mapa):
    out = []
    mlon = m.p[LUA][0]
    for modo, ponto in (("corpo", mlon), ("antiscio", antiscio(mlon))):
        for casa in (1, 10, 7, 4):
            r = _no_cuspide(ponto, m.cusp[casa])
            if r:
                out.append((f"C12_{modo}_c{casa}", 1.0 * CASA_LADO[casa], f"Lua ({modo}) {r} cúspide {casa}"))
    return out


# ---------------------------------------------------------------- D: aspectos à Fortuna
def _perfaz(m: Mapa, corpo, alvo, angulo, max_dias=730):
    """O corpo perfaz `angulo` (0 ou 180) com o ponto fixo `alvo`, partindo de até 5°,
    sem estação retrógrada que o impeça e sem proibição antes?"""
    ponto = norm(alvo + angulo)
    g0 = dif(m.p[corpo][0], ponto)
    if abs(g0) > ORBE_FORTUNA:
        return False
    passo = 0.25 if corpo in (LUA, MERC, VEN, SOL) else 1.0
    # v1.1: só proíbe um planeta mais lento que o significador alcance antes (a Lua nunca proíbe)
    v0 = abs(m.p[corpo][1])
    outros = [c for c in TRADICIONAIS if c not in (corpo, LUA) and abs(m.p[c][1]) < v0]

    def estado(t):
        lon = pos(m.jd + t, corpo)[0]
        return lon, {(c, a): dif(lon, norm(pos(m.jd + t, c)[0] + a))
                     for c in outros for a in (0, 60, -60, 90, -90, 120, -120, 180)}

    _, prev_o = estado(0.0)
    prev = g0
    t = 0.0
    while t < max_dias:
        t += passo
        lon, cur_o = estado(t)
        cur = dif(lon, ponto)
        if prev * cur <= 0 and abs(cur) < 3:
            return True
        if abs(cur) > ORBE_FORTUNA:
            return False
        for k, g in cur_o.items():               # proibição: outro aspecto se completa antes
            if prev_o[k] * g <= 0 and abs(g) < 3:
                return False
        prev, prev_o = cur, cur_o
    return False


def testemunhos_fortuna(m: Mapa):
    out, desempate = [], []
    F, aF = m.fortuna, antiscio(m.fortuna)
    regras = {  # (sig, angulo, alvo) -> pontos
        ("L1", 0, "c"): 2, ("L1", 0, "a"): 2, ("L1", 180, "c"): -2, ("L1", 180, "a"): -2,
        ("L7", 0, "c"): -2, ("L7", 0, "a"): -2, ("L7", 180, "a"): 2, ("L7", 180, "c"): -2,
    }
    for (k, ang, al), pts in regras.items():
        corpo = m.sig[k]
        if corpo is None or corpo == LUA:
            continue
        alvo = F if al == "c" else aF
        if _perfaz(m, corpo, alvo, ang):
            out.append((f"D_{k}_{ang}_{al}", float(pts), f"{k} ({NOMES[corpo]}) {ang}° {'Fortuna' if al == 'c' else 'antíscio da Fortuna'}"))
    d = m.dispositor_fortuna()
    if d is not None and d != LUA:
        for ang, pts in ((0, 1.0), (180, -1.0)):
            if _perfaz(m, d, F, ang):
                out.append((f"D67_{ang}", pts, f"dispositor da Fortuna ({NOMES[d]}) {ang}° Fortuna"))
    for k in ("L10", "L4"):
        corpo = m.sig[k]
        if corpo is None or corpo == LUA or corpo == d:
            continue
        lado = LADO[k]
        for ang, al, sinal in ((0, "c", 1), (0, "a", 1), (180, "c", -1), (180, "a", -1)):
            if _perfaz(m, corpo, F if al == "c" else aF, ang):
                desempate.append((f"D8_{k}_{ang}_{al}", 1.0 * lado * sinal, f"{k} ({NOMES[corpo]}) {ang}° Fortuna (desempate)"))
    return out, desempate


# ---------------------------------------------------------------- E: diversos
def testemunhos_diversos(m: Mapa):
    out = []
    sun = m.p[SOL][0]
    pontos = [(k, m.p[c][0], c) for k, c in m.sig.items() if c is not None] + [("F", m.fortuna, None)]
    lado_de = lambda k: +1 if k in ("L1", "L10", "F") else -1
    nn = m.p[NODO][0]
    sn = norm(nn + 180)
    for k, lon, c in pontos:
        if abs(dif(lon, nn)) <= NODOS:
            out.append((f"E1_{k}", 2.0 * lado_de(k), f"{k} sobre o Nodo Norte"))
        if abs(dif(lon, sn)) <= NODOS:
            out.append((f"E2_{k}", -2.0 * lado_de(k), f"{k} sobre o Nodo Sul"))
        if c not in (SOL, LUA) and abs(dif(lon, sun)) <= COMBUSTAO and signo(lon) == signo(sun):
            out.append((f"E3_{k}", -2.0 * lado_de(k), f"{k} combusto"))
    pl, plv = m.p[PLUTAO]
    for casa in (1, 10, 2):
        if abs(dif(pl, m.cusp[casa])) <= EXTERIORES:
            out.append((f"E4_c{casa}", -2.0, f"Plutão sobre a cúspide {casa}"))
    d = m.dispositor_fortuna() or REGENTE[signo(m.fortuna)]
    for nome, alvo in (("Fortuna", m.fortuna), ("antíscio da Fortuna", antiscio(m.fortuna)), ("dispositor da Fortuna", m.p[d][0])):
        sep = abs(dif(pl, alvo))
        if sep <= EXTERIORES or abs(sep - 180) <= EXTERIORES:
            out.append((f"E6_{nome}", -2.0, f"Plutão em conj./oposição ao {nome}"))
    ur, urv = m.p[URANO]
    dmc = dif(m.cusp[10], ur)
    if abs(dmc) <= EXTERIORES and dmc * urv > 0:
        out.append(("E7", 1.0, "Urano aplicando ao MC"))
    sepu = abs(dif(ur, m.fortuna))
    if sepu <= EXTERIORES:
        out.append(("E8c", 1.0, "Urano em conjunção com a Fortuna"))
    if abs(sepu - 180) <= EXTERIORES:
        out.append(("E8o", -1.0, "Urano em oposição à Fortuna"))
    if SAT not in (m.sig["L1"], m.sig["L7"]):
        sa = m.p[SAT][0]
        for k, lon, c in pontos:
            if c != SAT and abs(dif(lon, sa)) <= SATURNO:
                out.append((f"E9_{k}", -1.0 * lado_de(k), f"Saturno sobre {k}"))
    return out


# ---------------------------------------------------------------- agregação
def testemunhos(m: Mapa):
    t = testemunhos_posicao(m) + posicao_lua(m) + veredito_lua(m) + testemunhos_diversos(m)
    f, desempate = testemunhos_fortuna(m)
    return t + f, desempate


def sinal_do_ceu(dt: datetime, lat: float, lon: float, janela=(0, 3, 6), detalhes=False, alcance_lua=ALCANCE_LUA):
    """s em [-2, 2] com a exigência de robustez: só conta o que se repete em t0, t0+3 e t0+6 min."""
    conjuntos, desempates, mapas = [], [], []
    for mins in janela:
        m = Mapa.calcular(dt + timedelta(minutes=mins), lat, lon, alcance_lua)
        t, d = testemunhos(m)
        conjuntos.append({(i, p): desc for i, p, desc in t})
        desempates.append({(i, p): desc for i, p, desc in d})
        mapas.append(m)
    robustos = set(conjuntos[0]).intersection(*conjuntos[1:])
    rob_d = set(desempates[0]).intersection(*desempates[1:])
    soma = sum(p for _, p in robustos)
    usados = [(i, p, conjuntos[0][(i, p)]) for i, p in sorted(robustos)]
    if soma == 0 and rob_d:
        soma = sum(p for _, p in rob_d)
        usados += [(i, p, desempates[0][(i, p)]) for i, p in sorted(rob_d)]
    s = max(-2.0, min(2.0, soma))
    if not detalhes:
        return s
    instaveis = [(i, p, c[(i, p)]) for c in conjuntos for (i, p) in c if (i, p) not in robustos]
    return s, soma, usados, sorted(set(instaveis)), mapas[0]


def descrever(m: Mapa):
    linhas = [f"ASC {fmt(m.cusp[1])} | MC {fmt(m.cusp[10])} | DESC {fmt(m.cusp[7])} | IC {fmt(m.cusp[4])}"]
    for c, (lon, vel) in m.p.items():
        linhas.append(f"  {NOMES[c]:<11} {fmt(lon)}{' R' if vel < 0 else ''}")
    linhas.append(f"  Fortuna     {fmt(m.fortuna)} (antíscio {fmt(antiscio(m.fortuna))})")
    linhas.append("  Significadores: " + ", ".join(f"{k}={NOMES[c] if c is not None else '—'}" for k, c in m.sig.items()))
    return "\n".join(linhas)
