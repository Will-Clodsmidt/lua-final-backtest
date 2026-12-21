# Regras v1: método do mapa de evento (Frawley, *Sports Astrology*, 2007)

Status: **RASCUNHO, aguardando aprovação do Will.** Depois de aprovado, vira a tag `regras-v1` no git. Nenhuma regra muda depois de olhar resultados.

As páginas citadas são do PDF. A fonte é o cap. 2, "The chart for the event", PDF p. 88–101.

## 1. Montagem do mapa

| Item | Definição | Pág. |
|---|---|---|
| Momento | Hora programada de início (UTC). Cada testemunho é avaliado em t0, t0+3 min e t0+6 min e **só conta se der o mesmo resultado nos três**; se não, vale 0 | decisão 21/12 |
| Local | Coordenadas do estádio (`data/estadios.csv`) | 88 |
| Casas | Placidus | 88 |
| Favorito | Maior probabilidade sem margem do fechamento (Pinnacle, depois Betfair) entre mandante e visitante | 88 |
| Sem favorito | Diferença favorito − azarão < 5 p.p. → s = 0 | 88 |
| Casas dos lados | Favorito = casas 1 e 10; azarão = casas 7 e 4; as outras casas são neutras | 88 |
| Significadores | Senhores (regência tradicional) de 1, 7, 10 e 4 | 88 |
| Conflito de regente | Prioridade para os senhores 1 e 7. Se o senhor 10 = senhor 1 ou 7 (ou o senhor 4 = senhor 1 ou 7), ficamos sem senhor 10 (ou sem senhor 4) | 104 |
| Lua como regente | Se a Lua é senhora da 1 ou da 7, ela fica como fluxo dos eventos e o **dispositor da Lua** assume o papel; se é senhora da 10 ou da 4, ficamos sem regente para essa casa | 96 |
| Parte da Fortuna | ASC + Lua − Sol, **sempre na fórmula diurna** | 93 |
| Antíscio | λ' = (180° − λ) mod 360° (espelho no eixo Câncer–Capricórnio) | apêndice 1 |
| Fora do escopo | Dignidade essencial e acidental, recepções, casas cadentes, aspectos entre os senhores 1 e 7, estrelas fixas, cazimi, retrogradação como debilidade, Netuno, outras partes árabes | 91, 94, 98–99 |

Sinal: valores **positivos favorecem o favorito** e negativos o azarão.

## 2. Tolerâncias

| Parâmetro | Valor | Pág. |
|---|---|---|
| "Sobre a cúspide" | longitude de 0° a 2,0° **antes** da cúspide | 90 |
| "Dentro da casa" | longitude de 0° a 2,0° **depois** da cúspide | 90 |
| Alcance da Lua | 5° (jogos de liga, sem prorrogação), sem passar do fim do signo | 94–95 |
| Aspectos de outros planetas à Fortuna | ≤ 5°, e o aspecto precisa se completar (sem estação retrógrada nem proibição antes) | 97 |
| Nodos | conjunção ≤ 2° | 98 |
| Combustão | ≤ 2° do Sol (cazimi não ajuda) | 98–99 |
| Planetas exteriores e Saturno maléfico | ≤ 1° | 99 |

## 3. Testemunhos pontuados

S = senhor; "inimiga" = casa do outro lado; "própria" = casa do mesmo lado.

### A. Posição nas cúspides angulares (corpo)

| ID | Condição | Pontos | Pág. |
|---|---|---|---|
| A1 | S do favorito (1 ou 10) **sobre** cúspide inimiga (7 ou 4) | +2 | 90 |
| A2 | S do favorito **dentro** de casa inimiga | −2 | 90 |
| A3 | S do azarão (7 ou 4) **sobre** cúspide inimiga (1 ou 10) | −2 | 90 |
| A4 | S do azarão **dentro** de casa inimiga | +2 | 90 |
| A5 | S sobre ou dentro da **própria** casa | ±1 a favor do seu lado | 90 |
| A6 | Retrógrado **sobre** cúspide inimiga: o peso de A1/A3 cai para ±1. Dentro: sem mudança | — | 91 |

### B. Posição por antíscio

| ID | Condição | Pontos | Pág. |
|---|---|---|---|
| B1 | Mesmas condições de A1–A5, usando o antíscio do senhor | metade do peso (±1, ou ±0,5 na própria casa) | 91 |
| B2 | **Antíscio da Fortuna** sobre ou dentro de cúspide 1 ou 10 | +2 | 93 |
| B3 | Antíscio da Fortuna sobre ou dentro de cúspide 7 ou 4 | −2 | 93 |

A posição do corpo da Fortuna nas casas **não conta** (p. 92–93).

### C. A Lua (um veredito só)

| ID | Condição | Pontos | Pág. |
|---|---|---|---|
| C1 | Lua aplicando a cúspide ou logo dentro da 1 ou 10 (corpo ou antíscio) | +1 | 92 |
| C2 | Lua aplicando a cúspide ou logo dentro da 7 ou 4 | −1 | 92 |
| C3 | **Veredito da Lua**: percorre os aspectos aplicativos dentro do alcance, em ordem. Para na **conjunção corpórea** com um senhor ou em **qualquer aspecto à Fortuna** (corpo ou antíscio). O último aspecto alcançado decide | ver abaixo | 95–97 |

Pontos do veredito (C3):
- Último aspecto a S1 ou S10 em corpo: **+2**. A S7 ou S4: **−2**. A natureza do aspecto não importa.
- Por antíscio, em conjunção ou oposição: ±2. Outros aspectos por antíscio: ±1.
- Conjunção por antíscio dentro de 5° **não** encerra o percurso (p. 96).
- Aspecto à Fortuna ou ao seu antíscio: conjunção, trígono ou sextil **+2**; quadratura ou oposição **−2**. O sextil por antíscio vale +1 (exemplo da p. 104).
- Lua sem aspecto no alcance: 0.

### D. Senhores 1 e 7 e a Fortuna (aplicativos, ≤ 5°, completando de fato)

| ID | Condição | Pontos | Pág. |
|---|---|---|---|
| D1 | S1 em conjunção com a Fortuna ou com o antíscio dela | +2 | 97 |
| D2 | S1 em oposição à Fortuna ou ao antíscio dela | −2 | 97, 104 |
| D3 | S7 em conjunção com a Fortuna ou com o antíscio dela | −2 | 97 |
| D4 | S7 em oposição ao **antíscio** da Fortuna | +2 | 97 |
| D5 | S7 em oposição **corpórea** à Fortuna (a "anomalia" do autor) | −2 | 97 |
| D6 | Dispositor da Fortuna em conjunção com ela | +1 | 98 |
| D7 | Dispositor da Fortuna em oposição a ela | −1 | 98 |
| D8 | S10 ou S4 em aspecto à Fortuna, mesma lógica de D1–D5: **só desempata**, valendo ±1 quando a soma dos outros testemunhos dá 0 | ±1 | 98 |

Papel duplo do dispositor da Fortuna: se ele também é S10 ou S4, vale como dispositor. Se é S1, S7 ou a Lua, não vale como dispositor (p. 98).

### E. Pontos diversos

| ID | Condição | Pontos | Pág. |
|---|---|---|---|
| E1 | Nodo Norte em conjunção (≤ 2°) com um significador do lado X: favorece X. A Fortuna conta como do favorito | ±2 | 98 |
| E2 | Nodo Sul em conjunção com um significador do lado X: prejudica X | ±2 | 98 |
| E3 | Significador do lado X combusto (≤ 2° do Sol). A Fortuna combusta prejudica o favorito; a Lua combusta não conta | ±2 contra X | 98–99 |
| E4 | Plutão sobre cúspide 1, 10 ou 2 (≤ 1°) | −2 | 99, 103 |
| E5 | Plutão sobre cúspide 7 ou 4 | 0 (o autor diz que Plutão quase não age contra o azarão) | 99 |
| E6 | Plutão em conjunção ou oposição à Fortuna, ao antíscio dela ou ao dispositor dela | −2 | 99 |
| E7 | Urano aplicando imediatamente ao MC (≤ 1°) | +1 | 99 |
| E8 | Urano em conjunção com a Fortuna | +1; em oposição: −1 | 99 |
| E9 | Saturno (se não for S1 nem S7) em conjunção (≤ 1°) com um significador do lado X ou com a Fortuna (lado do favorito) | ±1 contra X | 99 |

## 4. Agregação

1. Soma de todos os testemunhos de A a E, menos D8.
2. Se a soma for 0, aplica-se D8 como desempate.
3. s = soma cortada em [−2, +2]. Sem favorito → s = 0.
4. Linha combinada: logit(p_fav') = logit(p_fav) + w·s, com p_empate fixo. O resto vai para o azarão.
5. w é um único parâmetro, estimado por máxima verossimilhança só no treino.

## 5. Pontos para o Will decidir antes de congelar

1. **Peso de C1/C2 (posição da Lua):** o livro não diz se é forte. Proponho ±1 para não contar a Lua duas vezes junto com C3.
2. **Pesos de D1–D5 = ±2:** o livro chama de "poderoso" só o exemplo da p. 104. Mantém ±2?
3. **E9 (Saturno maléfico):** o livro diz só "aflige o que toca". Operacionalizei como conjunção de até 1°.
4. **Jogos sem odds de fechamento** (111 no holdout, nenhum no treino): ficam fora do teste principal ou usam a média `AvgC`?
5. **Placar e empate** (p. 100–101: "testemunhos equilibrados → empate", "mapa vazio → 0×0") ficam para a fase 2 com o Prancheta xG, com hipótese própria.
