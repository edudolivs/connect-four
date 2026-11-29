# Connect Four com busca adversarial

Um agente de Connect Four (Lig 4) em Python puro, construído em camadas: jogo no terminal, agentes
aleatório e guloso, minimax, poda alfa-beta com ordenação de jogadas, tabela de transposição e
aprofundamento iterativo com limite de tempo, e um agente MCTS para comparar.

O relatório com os experimentos e gráficos está em [`docs/report/README.md`](docs/report/README.md).

## Como jogar

Requer Python 3.10+ e nada além da biblioteca padrão.

```bash
python3 -m connect_four                                          # menu: jogar, assistir ou rodar um lote
python3 -m connect_four --red human --yellow alphabeta --time 1  # contra o alfa-beta, 1 s por lance
python3 -m connect_four --red alphabeta --yellow mcts --games 20 --time 0.1 --opening 4  # lote entre agentes
```

Agentes: `human`, `random`, `greedy`, `minimax`, `alphabeta`, `mcts`. As colunas são numeradas de 1 a 7.
`python3 -m connect_four --help` lista as opções (profundidade, tempo, número de partidas, semente,
aberturas aleatórias).

## Resultados principais

- A poda alfa-beta com ordenação visita 8× menos nós que o minimax na profundidade 4 e 33× menos na 6.
- Aprofundamento iterativo com tabela de transposição visita 12× menos nós que o alfa-beta simples na
  profundidade 8; com 1 s por lance chega, em média, à profundidade 9,2.
- Cada nível a mais de busca deixa o alfa-beta mais forte; contra o MCTS com o mesmo tempo ele tem uma
  vantagem pequena, não decisiva (0,558 ± 0,027).

Detalhes, gráficos e como refazer cada medição estão no [relatório](docs/report/README.md).

## Estrutura

| módulo | papel |
|---|---|
| `connect_four/board.py` | tabuleiro, regras, jogar/desfazer, vitória |
| `connect_four/evaluate.py` | heurística com pesos ajustáveis (`tune.py` para ajustá-los) |
| `connect_four/search.py` | minimax, alfa-beta, aprofundamento iterativo |
| `connect_four/mcts.py` | Monte Carlo Tree Search (UCT) |
| `connect_four/agents.py` | agentes com a interface `choose_move(board)` |
| `connect_four/arena.py` | partidas em lote e métricas por lance |
| `connect_four/experiments.py`, `charts.py` | dados e gráficos do relatório |

As decisões de cada etapa estão em [`docs/superpowers/specs/`](docs/superpowers/specs/).

## Testes

```bash
python3 -m unittest -v
```
