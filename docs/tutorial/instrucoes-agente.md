# Instruções para o agente: tutorial aprofundado do código

Este documento é o briefing de um agente que vai escrever um **tutorial aprofundado** sobre o
funcionamento dos módulos deste repositório (branch `remove-mcts`). Ele define o que o tutorial deve
ensinar, como dividir as seções, como explicar cada conceito junto com o código e como verificar o
resultado. Siga-o de cima para baixo.

---

## 1. Missão

Escrever um tutorial em que o leitor entenda, módulo a módulo, **como o agente de Connect Four
funciona e por que foi construído assim**: da representação do tabuleiro até a busca alfa-beta com
tabela de transposição e aprofundamento iterativo, passando pela heurística, pelas partidas em lote e
pelos experimentos do relatório.

Cada seção liga três coisas:

1. **o conceito** (busca adversarial, minimax, poda, heurística, medição);
2. **o código** que o implementa, citado com arquivo e linha;
3. **a evidência**: um teste que garante o comportamento ou um comando/número que o mostra.

### Público

Quem sabe Python e viu (ou está vendo) a aula de busca adversarial: jogos de soma zero, árvore de
jogo, minimax, poda alfa-beta e funções de avaliação. Não presuma que o leitor já leu o código.

### Fora do escopo

- Não proponha mudanças no código; o tutorial descreve o que existe.
- Não mencione MCTS nem Monte Carlo: esta branch removeu esse agente de propósito.
- Não reproduza trechos do PDF da aula; cite conceitos com as suas palavras.

---

## 2. Antes de escrever

Faça isto e anote o que encontrar; o tutorial depende dessas leituras.

```bash
git checkout remove-mcts
python3 -m unittest -v          # todos devem passar; anote quantos testes são
```

Leia, nesta ordem:

1. `CLAUDE.md`: arquitetura, convenções e roteiro do projeto. É a fonte de verdade das decisões.
2. `docs/report/README.md`: os números medidos e como foram obtidos.
3. `docs/presentation/roteiro.md`: a versão de 15 minutos; o tutorial é a versão longa da mesma
   história e deve concordar com ele.
4. As specs em `docs/superpowers/specs/`, uma por etapa. Elas explicam decisões e o que foi tentado e
   removido (por exemplo, as ameaças em linhas ímpares/pares da etapa 5).
5. Todos os arquivos de `connect_four/` e `tests/`. São cerca de 1,7 mil linhas de código e 1,3 mil de
   testes: leia inteiro, não por amostragem.

Os números de linha citados neste briefing valem para o commit em que ele foi escrito. **Confira
cada um antes de usar**; se o código mudou, cite a linha atual.

---

## 3. Formato de saída

- Pasta `docs/tutorial/`, um arquivo Markdown por parte (seção 5), numerados para ordenar:
  `01-tabuleiro.md`, `02-agentes-e-partida.md`, ... e um `README.md` com o índice, o mapa de
  dependências entre módulos e como ler o tutorial.
- Português do Brasil. Identificadores, nomes de arquivos e trechos de código ficam em inglês, como
  estão no repositório.
- Tamanho: cada parte entre 800 e 2.000 palavras. O tutorial inteiro deve dar para ler em cerca de
  uma hora e meia.
- Links relativos entre as partes e para os arquivos do repositório (`../../connect_four/search.py`).

---

## 4. Como escrever cada seção

### 4.1 Molde de uma seção

Toda seção que explica um módulo ou algoritmo segue estes blocos, nesta ordem. Pule um bloco só se
ele não fizer sentido para aquele assunto, nunca por pressa.

1. **Pergunta**: uma frase com o problema que o módulo resolve ("como representar o tabuleiro de
   forma que a busca possa fazer e desfazer jogadas milhões de vezes?").
2. **Conceito**: a ideia teórica, independente do código, em até três parágrafos. Ligue com a aula
   quando houver relação (formulação do jogo, valor minimax, α/β, função de avaliação).
3. **Onde está**: arquivos e intervalo de linhas (`connect_four/search.py:115–171`).
4. **Leitura guiada**: o trecho de código (no máximo ~25 linhas por bloco, cortando o que não importa
   com `...`), seguido da explicação parte por parte. Explique o *porquê* de cada decisão, não só o
   que a linha faz.
5. **Invariantes e armadilhas**: o que precisa ser sempre verdade (o tabuleiro volta ao estado
   original depois da busca, por exemplo) e os erros que seriam fáceis de cometer.
6. **Como verificar**: o teste que garante o comportamento (`tests/test_alphabeta.py:35`) e, quando
   couber, um comando para o leitor rodar, com a saída que você obteve ao rodá-lo.
7. **Para fixar**: de uma a três perguntas ou exercícios curtos, com resposta recolhida
   (`<details>`), que obriguem o leitor a olhar o código.

### 4.2 Regras de explicação

- **Do concreto para o geral.** Comece por uma posição pequena ou uma chamada concreta e só depois
  generalize. Exemplo: mostre `Board.key()` de uma posição com três peças antes de falar de chaves
  exatas em geral.
- **Cite código real, nunca pseudocódigo inventado.** Se simplificar um trecho, diga que simplificou
  e aponte o original.
- **Todo número tem origem.** Ou vem de `docs/report/data/*.json` / `docs/report/README.md` (diga
  qual), ou de um comando que você rodou (mostre o comando). Nada de estimativas sem aviso. Tempos
  dependem da máquina; diga isso quando citar um.
- **Ligue o conceito à decisão.** Para cada escolha de projeto, diga a alternativa e por que não foi
  usada, quando o repositório registrar isso (specs, `CLAUDE.md`). Não invente motivos que não
  estejam registrados; se não houver registro, descreva só o efeito.
- **Separe conceito de detalhe de implementação.** Use um bloco "Detalhe" (citação `>`) para coisas
  como `try/finally` em volta de `undo`, que importam mas desviam do fio principal.
- **Diagramas** em Mermaid quando ajudarem: o grafo de dependências entre módulos, a árvore de uma
  busca pequena com os cortes, o fluxo de `run_match`. No máximo um por parte.
- **Sem jargão sem definição.** Na primeira vez que aparecer *ply*, nó, janela, transposição,
  limite inferior/superior, defina em uma frase.

### 4.3 Como dividir em seções

- Uma parte por **camada** da arquitetura, na ordem em que as dependências são construídas (seção 5).
  Um leitor nunca deve encontrar um módulo usado antes de ter sido explicado.
- Dentro de uma parte, uma seção por **ideia**, não por arquivo: `search.py` rende quatro seções
  (minimax, alfa-beta, tabela de transposição, aprofundamento iterativo), enquanto `game.py` e
  `render.py` cabem em uma.
- Se uma seção passar de ~600 palavras, ela provavelmente tem duas ideias: divida.

---

## 5. Estrutura do tutorial e o que cada parte deve cobrir

Mapa de dependências entre os módulos (inclua uma versão em Mermaid no `README.md` do tutorial):

```
board ← render
board ← evaluate
board, evaluate ← search
board, evaluate, search ← agents
agents, board, render ← game
agents, board, game ← arena
agents, arena ← progress
agents, arena, board, game, progress, render ← menu, __main__
agents, arena, evaluate, progress ← tune
arena, board, progress, search ← experiments
(JSON de experiments) ← charts
```

### Parte 0 — `README.md`: visão geral

- O que o projeto é, a regra do jogo em um parágrafo e o tamanho do problema (fator de ramificação
  ≤ 7, no máximo 42 lances, mais de 4 trilhões de posições).
- A classificação do jogo na aula: determinístico, dois jogadores alternados, soma zero, informação
  perfeita, e por que isso permite o minimax.
- O mapa de dependências e a ordem de leitura.
- Como rodar: `python3 -m connect_four`, os testes e o relatório.
- O princípio de projeto que atravessa tudo: **simplicidade medida** (funcionalidade sem ganho medido
  é removida; ver `CLAUDE.md`, seção Conventions).

### Parte 1 — O tabuleiro (`connect_four/board.py`)

Pergunta: como representar o estado de forma correta, rápida para a busca e testável?

Cubra:

- A formulação do jogo da aula ligada aos métodos: estado → `Board`; ACTIONS → `legal_moves()`
  (`board.py:60`); RESULT → `play()`/`undo()` (`board.py:83`, `board.py:96`); teste terminal →
  `winner()`, `is_full()`, `is_terminal()` (`board.py:63–70`).
- As estruturas internas (`board.py:27–34`): `_grid` (linha 0 é a de baixo), `_heights` (próxima linha
  livre de cada coluna, o que torna `play` O(1)), `_history` (para `undo`), `_winner` (guardado em vez
  de recalculado) e `_bits` (um inteiro por jogador).
- **Fazer e desfazer em vez de copiar**: a busca muda um único tabuleiro e o restaura. Explique o custo
  que isso evita e o invariante que cria (toda busca deve deixar o tabuleiro como recebeu).
- `undo` zera `_winner` sem recalcular (`board.py:104–105`): por que isso é correto (uma partida
  vencida termina na hora, então a posição anterior não tinha vencedor).
- Detecção de vitória incremental: `_connects` (`board.py:110–121`) olha só as quatro direções a
  partir da peça recém-jogada, contando para os dois lados. Compare com varrer o tabuleiro inteiro.
- `is_winning_move` (`board.py:72–79`): testa uma jogada sem fazê-la.
- `CENTER_ORDER` (`board.py:14`) e `legal_moves()` devolvendo o centro primeiro: aqui nasce a
  ordenação de jogadas da Parte 5. Mostre a ordem resultante (3, 2, 4, 1, 5, 0, 6).
- `key()` (`board.py:41–47`): chave exata da posição, bits do vermelho e do amarelo deslocados. Por que
  é a mesma para qualquer ordem de lances que chegue à mesma posição e por que não precisa codificar
  de quem é a vez. Faça um exemplo à mão com duas ordens de lances diferentes.
- Nenhuma entrada/saída no `Board`: o que isso facilita nos testes.

Verificação: `tests/test_board.py` (vitória nas quatro direções em `:67–103`, empate em `:111`,
`undo` em `:44–60`, chave em `:126–136`).

### Parte 2 — Agentes de referência, partida e tela (`agents.py` até a linha ~100, `game.py`, `render.py`)

Pergunta: qual é a interface mínima de um jogador e como uma partida é conduzida?

Cubra:

- O protocolo `Agent` (`agents.py:19–23`): `name`, `is_human`, `choose_move(board) -> int`. Ligue com a
  noção de **política** da aula (estado → ação).
- `HumanAgent` (`agents.py:26–51`): colunas de 1 a 7 para pessoas, 0 a 6 por dentro; entrada e saída
  injetáveis (`input_fn`, `print_fn`) para testar sem terminal.
- `RandomAgent` e `GreedyAgent` (`agents.py:54–98`): o guloso olha uma jogada à frente (vence → bloqueia
  → evita dar ao adversário uma vitória na casa de cima → aleatório). Mostre que
  `_gives_opponent_a_win` já usa o padrão fazer/desfazer com `try/finally`. Esses agentes servem de
  linha de base para medir os de busca.
- `random.Random` passado de fora: por que todo agente aleatório recebe o seu gerador
  (reprodutibilidade por semente).
- `run_game` (`game.py:17–35`) sem nenhuma E/S, com o gancho `on_move` e a abertura (`opening`), e
  `play_game` (`game.py:38–75`) como camada de tela por cima. Mostre a separação lógica/E/S que se
  repete no projeto todo.
- `render.py`: cores ANSI, `NO_COLOR` e terminal (`use_color`), linha 0 desenhada embaixo. Curto.

Verificação: `tests/test_agents.py`, `tests/test_game.py`, `tests/test_render.py`. Comando sugerido:
`python3 -m connect_four --red greedy --yellow random --games 1000 --seed 42`.

### Parte 3 — A função de avaliação (`connect_four/evaluate.py`)

Pergunta: como dar uma nota a uma posição que ainda não terminou?

Cubra:

- O conceito da aula: corte de profundidade + função de avaliação no lugar da utilidade; função
  linear como soma ponderada de características; requisitos (rápida, coerente com a utilidade,
  correlacionada com a chance de vencer).
- `WINDOWS` (`evaluate.py:27–39`): todas as linhas de 4 casas, calculadas uma vez. Faça a conta com o
  leitor: 24 horizontais + 21 verticais + 12 + 12 diagonais = 69 (teste em `test_evaluate.py:16`).
- `evaluate` (`evaluate.py:42–58`) característica por característica: janela com 3 peças minhas e 1
  vazia, com 2 e 2, com 3 do adversário e 1 vazia (subtrai), peças na coluna central. Por que uma
  janela com peças dos dois lados não conta.
- A nota é do ponto de vista de `player` (positivo = bom para ele): ligue com o minimax, que sempre
  avalia pelo jogador que está buscando.
- `Weights` (`evaluate.py:13–20`) como dataclass imutável: pesos são parâmetros, não constantes
  soltas, para poderem ser ajustados (Parte 8).
- A escala: a heurística fica bem abaixo de `WIN_SCORE = 1000` (Parte 4), então nenhuma posição
  avaliada "parece" vitória.
- O que foi tentado e removido: ameaças em linhas ímpares/pares (spec
  `docs/superpowers/specs/2026-11-29-heuristic-design.md`; números no relatório, seção "O que foi
  tentado e removido"). Use como exemplo da regra de simplicidade medida.

Verificação: `tests/test_evaluate.py` (simetria vermelho/amarelo em `:33`, pesos como parâmetros em
`:38`).

### Parte 4 — Minimax (`connect_four/search.py:1–74`)

Pergunta: qual é a melhor jogada supondo que o adversário também joga da melhor forma?

Cubra:

- Valor minimax, níveis MAX e MIN, busca em profundidade; custo O(*b*^*d*) em tempo e O(*bd*) em
  memória.
- `SearchResult` (`search.py:31–36`): jogada, valor, nós visitados e profundidade. Explique por que
  contar nós é a métrica central de todo o projeto (independe da máquina, ao contrário do tempo).
- A função interna `search` (`search.py:49–71`), linha a linha:
  - ordem dos testes: vitória → empate → profundidade zero (heurística);
  - utilidade `WIN_SCORE + depth_left` (`search.py:52–55`): vitórias mais rápidas valem mais e
    derrotas mais lentas são preferidas; mostre com um exemplo de vitória em 1 contra vitória em 3
    (teste `test_search.py:24`);
  - uma única função para MAX e MIN: `maximizing = board.current_player == player` (`search.py:61`),
    comparado às duas funções do pseudocódigo da aula;
  - empate entre jogadas: fica a primeira na ordem de `legal_moves()` (comparação estrita);
  - `try/finally` em volta de `undo`.
- Profundidade 0 devolve a heurística (`test_search.py:60`); posição já terminada devolve `move=None`.
- `MinimaxAgent` (`agents.py:101–125`): guarda `last_result` para as métricas da Parte 6 e avalia com
  os próprios `Weights`.
- O custo medido: ×6,6–6,8 nós por nível; 113.852 nós e 1,8 s na profundidade 6 (`search_cost` no
  relatório). É o problema que a Parte 5 resolve.

Verificação: `tests/test_search.py:16–80` (vitória em 1, bloqueio, ameaça dupla, tabuleiro intacto,
contagem de nós).

### Parte 5 — Alfa-beta, ordenação, tabela de transposição e aprofundamento iterativo (`search.py:77–217`, `agents.py:128–157`)

A parte mais importante: divida em quatro seções.

**5.1 Poda alfa-beta** (`search.py:115–162`, sem a tabela)
- α e β como a aula define; a janela inicial (−∞, +∞) (`search.py:173`).
- As quatro linhas que diferem do minimax (`search.py:157–162`): atualizar α num nó de MAX, β num nó de
  MIN, `break` quando `alpha >= beta`.
- Por que o resultado é **o mesmo do minimax**: o que foi cortado não podia mudar o valor da raiz, e a
  comparação estrita (`search.py:154–156`) mantém a mesma jogada. Faça uma árvore pequena à mão,
  mostrando um corte.
- A validação do projeto: `tests/test_alphabeta.py:35` compara jogada e valor com o minimax em 40
  posições aleatórias, profundidades 1–4, e exige nós ≤ minimax. Explique por que "comparar contra o
  minimax" é a estratégia de teste de toda a busca (`CLAUDE.md`, Conventions).

**5.2 Ordem de varredura** (`search.py:106–113`, `board.py:14`)
- A poda depende da ordem; melhor caso O(*b*^(*d*/2)), ou seja, √*b* no lugar de *b*.
- Centro primeiro de graça via `legal_moves()`; `ordered=False` existe só para medir o ganho
  (esquerda para a direita).
- Os números: ordenação sozinha 1,8–2,3× menos nós; fator por nível do alfa-beta ordenado ×3,2–3,9
  contra ×6,6–6,8 do minimax e ≈2,6 do ideal (√7). Teste `test_alphabeta.py:91`.
- A jogada vinda da tabela (`first`) vai para a frente da lista: liga com 5.3.

**5.3 Tabela de transposição** (`search.py:129–144` e `163–170`)
- Transposição: a mesma posição alcançada por ordens de lances diferentes. A chave é `Board.key()`
  (Parte 1).
- O que se guarda: `(depth_left, score, flag, best_move)` (`search.py:19–20`) e o significado das
  flags `EXACT`, `LOWER`, `UPPER` (`search.py:16`): um valor que caiu fora da janela (α, β) é só um
  limite. Mostre como `window` (`search.py:144`) decide a flag no fim do nó.
- A escolha conservadora: o valor só é reaproveitado com a **mesma** profundidade restante, para o
  resultado continuar igual ao do minimax; a melhor jogada é usada de qualquer profundidade, só para
  ordenar. Consequência: com tabela, o valor é o mesmo, mas entre jogadas igualmente boas a escolhida
  pode mudar (`test_alphabeta.py:99–127`).
- A tabela guarda valores do ponto de vista de um jogador e de uma heurística: por isso serve a uma
  busca só (docstring em `search.py:98–99`).

**5.4 Aprofundamento iterativo e limite de tempo** (`search.py:177–217`)
- Busca nas profundidades 1, 2, 3... com uma tabela compartilhada; cada passada ordena a próxima.
- O resultado contraintuitivo: chegar à profundidade 8 passando por 1–7 custa 10.555 nós contra 56.864
  de uma busca direta (relatório, `search_cost`). Explique por que (a melhor jogada de cada posição já
  vem da passada anterior).
- O controle de tempo: `stop()` levanta `SearchTimeout` (`search.py:23–28`, `118–119`); a profundidade 1
  roda sem `stop` (`search.py:208`), então sempre existe uma jogada; uma passada interrompida é
  descartada.
- As paradas antecipadas (`search.py:201–203` e `215–216`): profundidade máxima, casas vazias acabaram,
  ou vitória/derrota forçada encontrada.
- `AlphaBetaAgent` (`agents.py:128–157`) é só uma chamada a `iterative_deepening`: tabela nova a cada
  jogada; com `time_limit`, a profundidade vira um teto opcional.
- Números com tempo (`depth_vs_time`): 80–86 mil nós/s, cerca de um nível a mais a cada vez que o tempo
  dobra, quase 11 níveis com 1 s.

Verificação: `tests/test_alphabeta.py` inteiro e `tests/test_search.py:83–140`. Comando sugerido,
rodado por você e com a saída no texto:
`python3 -m connect_four --red alphabeta --yellow minimax --games 10 --depth 4 --opening 4 --seed 1`.
Explique por que o placar não é necessariamente igual mesmo com o mesmo valor (desempate pela tabela,
parada antecipada em resultado forçado).

### Parte 6 — Partidas em lote e métricas (`arena.py`, `progress.py`)

Pergunta: como comparar dois agentes de forma justa e reproduzível?

Cubra:

- `run_match` (`arena.py:116–179`): lados alternados (A é vermelho nos jogos pares), uma semente sempre
  registrada, `options_a`/`options_b` por lado sobre as opções compartilhadas.
- Aberturas aleatórias (`random_opening`, `arena.py:101–113`): sem elas, dois agentes determinísticos
  repetem sempre as mesmas duas partidas. Cada abertura é jogada uma vez com cada lado começando. O
  gerador separado `opening_rng` (`arena.py:155`) não altera as jogadas dos agentes aleatórios.
- `_Measured` (`arena.py:54–73`): embrulha um agente para medir o tempo de cada `choose_move` e ler
  `last_result` (nós e profundidade). Padrão de projeto: as métricas não exigem nada dos agentes além
  de `last_result` opcional.
- `MoveMetrics` e `MatchResult` (`arena.py:21–98`): o que cada número de `format_result` significa
  (vitórias por cor, tempo médio e máximo, nós e profundidade médios).
- Pontuação = (vitórias + empates/2) / partidas e erro padrão (`experiments.py:119–125`): por que 40
  partidas por par dão cerca de ±0,08.
- `progress.py`: barra com ETA só quando a saída é um terminal (`_isatty`), redesenho limitado a 10 por
  segundo, alimentada por `on_game`. Curto.

Verificação: `tests/test_arena.py` (aberturas em `:29–49`, opções por lado em `:84–100`),
`tests/test_progress.py`.

### Parte 7 — Interface: menu e linha de comando (`menu.py`, `__main__.py`, `agents.py:160–189`)

Pergunta: como o usuário chega a cada agente?

Cubra:

- `make_agent` (`agents.py:160–189`) como fábrica única; `KINDS`, `BOT_KINDS`, `SEARCH_KINDS`
  (`agents.py:13–15`) e como um tipo novo seria registrado.
- O significado de `depth=None` (4 por padrão, ou sem teto num alfa-beta com tempo).
- `__main__.py`: sem argumentos abre o menu; com `--games` roda um lote; com `--red`/`--yellow` uma
  partida. As validações do `argparse` (`__main__.py:55–72`).
- `Menu` (`menu.py:25–106`): os números das opções seguem `KINDS` em todo lugar; a pergunta de abertura
  só aparece quando há um agente determinístico.
- Entrada/saída injetadas (`input_fn`, `print_fn`, `sleep_fn`) e como os testes as usam
  (`tests/test_menu.py`).

Seja breve aqui: é infraestrutura, não o foco.

### Parte 8 — Ajuste de pesos (`connect_four/tune.py`)

Pergunta: como escolher os pesos da heurística sem adivinhar?

Cubra:

- Busca por coordenadas (`tune.py:41–84`): um peso por vez, valores vizinhos (`candidates`,
  `tune.py:29–32`), cada candidato joga contra o campeão atual.
- O limiar de 0,55 (`tune.py:22–24`): com 200 partidas o erro padrão é ~0,035, então 0,55 fica a ~1,4
  erro padrão de 0,5. Por que um limiar em vez de "maior que 0,5".
- Semente nova por tentativa: candidatos avaliados em aberturas novas, não ajustados a um conjunto fixo.
- `match_fn` injetável: os testes usam um placar falso (`tests/test_tune.py:16`).
- Resultado: nenhum vizinho passou do limiar, os pesos iniciais ficaram (relatório).

### Parte 9 — Experimentos e gráficos (`experiments.py`, `charts.py`, `docs/report/`)

Pergunta: como cada número do relatório pode ser refeito com um comando?

Cubra:

- `mid_game_positions` (`experiments.py:32–44`): posições de meio de jogo sorteadas e **conferidas sem
  resultado forçado** até 8 níveis; por que isso importa para medir custo de busca.
- Os três experimentos, cada um com pergunta, parâmetros e saída:
  - `search_cost` (`experiments.py:47–88`): nós e tempo por variante e profundidade;
  - `depth_vs_time` (`experiments.py:91–116`): profundidade alcançada pelo alfa-beta por tempo;
  - `depth_ladder` (`experiments.py:128–161`): todos contra todos entre `random`, `greedy` e alfa-beta
    de 1 a 7 níveis.
- `save` (`experiments.py:171–182`): JSON com parâmetros, semente e máquina; versionado no repositório.
- `charts.py`: a única dependência externa (matplotlib), importada só dentro das funções; mensagem de
  instalação quando falta; `svg.hashsalt` fixo para que redesenhar não mude os arquivos à toa.
- Leia com o leitor uma figura de cada experimento em `docs/report/figures/`.

Verificação: `tests/test_experiments.py`. Não rode a suíte inteira só para o tutorial (leva ~9 min);
se quiser mostrar uma saída, use parâmetros pequenos chamando a função direto.

### Parte 10 — Os testes como documentação (`tests/`)

Feche o tutorial mostrando como os testes contam a mesma história:

- a cobertura exigida pelo projeto (vitória nas quatro direções, colunas cheias, empate);
- a estratégia "comparar contra o minimax" como rede de segurança de toda otimização;
- relógios falsos (`FakeClock` em `tests/test_progress.py:8`, `clock=` nos agentes e na busca) para
  testar limite de tempo sem depender da máquina;
- como rodar um arquivo ou um teste isolado (`python3 -m unittest tests.test_alphabeta -v`).

---

## 6. Exemplos do tom esperado

Bom (concreto, ligado ao código e com o porquê):

> Repare que `undo` não recalcula o vencedor: ele só escreve `self._winner = None`
> (`board.py:105`). Isso só é correto porque nenhuma jogada é aceita depois de uma vitória
> (`is_legal`, `board.py:58`): se a posição atual tem vencedor, foi a última jogada que venceu, e a
> posição anterior não tinha nenhum.

Ruim (genérico, sem código, sem porquê):

> O método undo desfaz a última jogada e atualiza o estado do tabuleiro de forma eficiente.

---

## 7. Checklist antes de entregar

- [ ] `python3 -m unittest -v` passa e o número de testes citado no tutorial confere.
- [ ] Toda referência `arquivo:linha` aponta para o trecho certo no código atual.
- [ ] Todo trecho de código citado existe no repositório (ou está marcado como simplificado).
- [ ] Todo número tem origem: JSON/relatório ou comando mostrado, e os de tempo avisam que dependem da
      máquina.
- [ ] Toda saída de comando mostrada foi obtida rodando o comando.
- [ ] Cada módulo de `connect_four/` aparece em alguma parte; nenhum é usado antes de ser explicado.
- [ ] Cada seção de algoritmo tem conceito, leitura guiada, invariantes, verificação e exercício.
- [ ] Os números e a narrativa concordam com `docs/report/README.md` e `docs/presentation/roteiro.md`.
- [ ] Nenhuma menção a MCTS ou Monte Carlo; nenhum trecho copiado do PDF da aula.
- [ ] `docs/tutorial/README.md` tem índice, mapa de dependências e ordem de leitura.
