# lua-final-backtest

Backtest da horária esportiva (método do mapa de evento de John Frawley) contra o mercado de fechamento e o Dixon-Coles. Projeto de Will Clodsmidt e Diego.

## Pergunta pré-registrada

**H1 (principal):** o sinal do céu `s` melhora o log-loss da divisão favorito × azarão, com a probabilidade de empate congelada na base. Vale para todos os jogos.
**H2 (secundária):** a mesma hipótese, só nos jogos isolados (nenhum outro jogo da base começando até 15 min antes ou depois). Correção de Holm entre H1 e H2.

**Decisão:** w > 0 só se as três condições se cumprirem:
1. IC 95% (bootstrap) da melhora de log-loss no treino sem cruzar o zero;
2. holdout com o mesmo sinal;
3. resultado válido na Europa e no Brasil.

Se qualquer uma falhar, w = 0.

## Divisão dos dados

| Split | Temporadas | Uso |
|---|---|---|
| treino | 23/24, 24/25 (+21/22, 22/23 quando baixadas) | estimar w |
| holdout | 25/26 | **trancado**: arquivo separado em `data/processed/holdout/`, aberto uma única vez com `--holdout` |
| prospectivo | 26/27 + jogos ao vivo | confirmação |

## Régua

Fechamento sem margem (método proporcional): Pinnacle → Betfair Exchange, com a fonte marcada. A média `AvgC` entra como sensibilidade. O Dixon-Coles é a régua secundária e a única da Série B.

## Estrutura

```
src/ingest.py        CSVs da football-data -> parquet (hora UK -> UTC, régua, favorito, isolados)
data/estadios.csv    time -> estádio, lat/lon (revisar)
regras/regras_v1.md  regras pontuadas do livro (congelar com a tag regras-v1)
```

## Rodar

```
python src/ingest.py --raw "<pasta football_data>" --out data/processed
```
