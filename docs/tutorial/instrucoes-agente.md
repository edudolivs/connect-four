# Instruções para o agente: tutorial aprofundado do código

Este documento é o briefing de um agente que vai escrever um **tutorial aprofundado** sobre o
funcionamento dos módulos deste repositório (branch `main`). O tutorial é a **versão longa da
apresentação** [`docs/presentation/roteiro.md`](../presentation/roteiro.md): segue a mesma ordem e o
mesmo fio condutor, slide a slide, mas explica cada passo com o código real, recorte por recorte. Siga
este documento de cima para baixo.

---

## 1. Missão

Escrever um tutorial em que o leitor entenda **como o agente de Connect Four funciona e por que foi
construído assim**, na ordem em que a apresentação conta a história:

> problema → tipo de jogo → formulação → minimax → corte + heurística → alfa-beta → ordenação →
> tabela de transposição + aprofundamento iterativo → exemplo de execução → resultados → vantagens e
> limitações → conclusão.

O fio condutor é o do roteiro: **cada técnica resolve um problema que a anterior deixou**. O minimax é
correto mas caro, então a profundidade é cortada e entra a heurística. A poda alfa-beta dá o mesmo
valor olhando menos nós, e a ordenação é o que faz a poda funcionar. A tabela e o aprofundamento
transformam essa economia em profundidade dentro de um limite de tempo, e profundidade vira força de
jogo. Isso tem limites, que a discussão final deixa claros. Toda parte do tutorial começa dizendo qual
problema herdou da parte anterior e termina dizendo qual problema deixa para a próxima.

Cada seção liga quatro coisas:

1. **o conceito** (busca adversarial, minimax, poda, heurística, medição);
2. **o slide** do roteiro que apresenta esse conceito, com o que ele simplifica;
3. **o código** que o implementa, em recortes citados com arquivo e linha;
4. **a evidência**: um teste que garante o comportamento ou um comando/número que o mostra.

### Público

Quem sabe Python e viu (ou está vendo) a aula de busca adversarial: jogos de soma zero, árvore de
jogo, minimax, poda alfa-beta e funções de avaliação. O leitor pode ter assistido à apresentação, mas
não presuma que já leu o código.

### Fora do escopo

- Não proponha mudanças no código; o tutorial descreve o que existe.
- Não reproduza trechos do PDF da aula; cite conceitos com as suas palavras. Pode citar as páginas
  ("material, p. N") como o roteiro faz.

---

## 2. Antes de escrever

Faça isto e anote o que encontrar. O tutorial depende dessas leituras.

```bash
git checkout main
python3 -m unittest -v          # todos devem passar; anote quantos testes são (154 quando este briefing foi escrito)
```

Leia, nesta ordem:

1. `docs/presentation/roteiro.md`: **a espinha do tutorial**. Para cada slide, anote o que ele mostra,
   o que a fala afirma e qual trecho de código ou número sustenta a afirmação. Cada afirmação precisa
   reaparecer no tutorial, explicada no código.
2. `CLAUDE.md`: arquitetura, convenções e roteiro do projeto. É a fonte de verdade das decisões.
3. `docs/report/README.md` e `docs/report/data/*.json`: os números medidos e como foram obtidos.
4. As specs em `docs/superpowers/specs/`, uma por etapa. Elas explicam decisões e o que foi tentado e
   removido (por exemplo, as ameaças em linhas ímpares/pares da etapa 5).
5. Todos os arquivos de `connect_four/` e `tests/`. São cerca de 1,7 mil linhas de código e 1,3 mil de
   testes: leia inteiro, não por amostragem.

Os números de linha citados neste briefing valem para o commit em que ele foi escrito. **Confira cada
um antes de usar**; se o código mudou, cite a linha atual.

---

## 3. Formato de saída

- Pasta `docs/tutorial/`, um arquivo Markdown por parte (seção 5), numerados para ordenar
  (`01-problema-e-politica.md`, `02-formulacao-e-tabuleiro.md`, ...). Um `README.md` traz o índice, a
  tabela parte ↔ slides ↔ módulos, o mapa de dependências e como ler o tutorial.
- Português do Brasil. Identificadores, nomes de arquivos e trechos de código ficam em inglês, como
  estão no repositório.
- Tamanho: cada parte entre 700 e 1.800 palavras, sem contar os blocos de código. O tutorial inteiro
  deve dar para ler em cerca de duas horas.
- Links relativos entre as partes, para os arquivos do repositório (`../../connect_four/search.py`) e
  para o roteiro (`../presentation/roteiro.md#8-alfa-beta-no-código-130`).
- No topo de cada parte, uma linha "**Slides:** 7–8 do roteiro" e uma linha "**Vem de / leva a:**"
  com o problema herdado e o problema deixado.

---

## 4. Como escrever cada seção

### 4.1 Molde de uma seção

Toda seção que explica um módulo ou algoritmo segue estes blocos, nesta ordem. Pule um bloco só se
ele não fizer sentido para aquele assunto, nunca por pressa.

1. **Pergunta**: uma frase com o problema que a seção resolve ("como representar o tabuleiro de forma
   que a busca possa fazer e desfazer jogadas milhões de vezes?").
2. **No slide**: em duas ou três frases, o que o slide correspondente mostra e afirma. Se o slide usa
   código reduzido, diga isso aqui; a leitura guiada mostra o original.
3. **Conceito**: a ideia teórica, independente do código, em até três parágrafos. Ligue com a aula
   (formulação do jogo, valor minimax, α/β, função de avaliação).
4. **Onde está**: arquivos e intervalo de linhas (`connect_four/search.py:115–171`).
5. **Leitura guiada**: os **recortes obrigatórios** da parte (seção 5), um por vez, cada um seguido da
   explicação parte por parte. Explique o *porquê* de cada decisão, não só o que a linha faz.
6. **Invariantes e armadilhas**: o que precisa ser sempre verdade (o tabuleiro volta ao estado
   original depois da busca, por exemplo) e os erros que seriam fáceis de cometer.
7. **Como verificar**: o teste que garante o comportamento, citado com linha e com as asserções que
   importam, e, quando couber, um comando para o leitor rodar, com a saída que você obteve.
8. **Para fixar**: de uma a três perguntas ou exercícios curtos, com resposta recolhida
   (`<details>`), que obriguem o leitor a abrir o código.

### 4.2 Como citar recortes de código

O tutorial é mais aprofundado que a apresentação principalmente porque **mostra e explica o código de
verdade**. Regras:

- **Cabeçalho em todo recorte.** A primeira linha do bloco é um comentário com arquivo e intervalo:

  ```python
  # connect_four/search.py:157–162
  if maximizing:
      alpha = max(alpha, best_score)
  else:
      beta = min(beta, best_score)
  if alpha >= beta:
      break
  ```

- **Recortes curtos.** No máximo ~25 linhas por bloco. Corte o que não importa com `...` e diga o que
  foi cortado ("validação dos argumentos omitida"). Uma função longa vira dois ou três recortes
  seguidos, cada um com a sua explicação.
- **Explique logo depois, por linha ou grupo de linhas.** Use referências do tipo "a linha 161" ou
  "as linhas 163–170", não "o código acima". Todo recorte é seguido de pelo menos um parágrafo que
  explica uma decisão.
- **Do slide ao código real.** Quando o roteiro mostra código reduzido (slides 5 e 8), mostre primeiro
  a versão do slide, marcada como simplificada, e depois o recorte original. Liste o que a
  simplificação escondeu (contador de nós, `try/finally`, `best_move`, `stop`, a tabela) e por que cada
  coisa está lá.
- **Recortes de teste também.** Ao citar um teste, mostre as asserções que importam (3 a 10 linhas),
  não só o nome. O leitor deve ver *o que* é garantido.
- **Compare recortes quando a diferença é a lição.** Minimax × alfa-beta, alfa-beta sem e com tabela:
  coloque os dois trechos em sequência e aponte as linhas que mudaram.
- **Recortes obrigatórios não são o teto.** A seção 5 lista o mínimo de cada parte. Cite outros trechos
  quando ajudarem, sempre com cabeçalho.

### 4.3 Regras de explicação

- **Do concreto para o geral.** Comece por uma posição pequena ou uma chamada concreta e só depois
  generalize. A seção 5 sugere um exemplo concreto por parte; use-o ou um equivalente que você tenha
  rodado.
- **Cite código real, nunca pseudocódigo inventado.** Se simplificar um trecho, diga que simplificou e
  aponte o original.
- **Todo número tem origem.** Ou vem de `docs/report/data/*.json` / `docs/report/README.md` /
  `docs/presentation/roteiro.md` (diga qual), ou de um comando que você rodou (mostre o comando). Nada
  de estimativas sem aviso. Tempos dependem da máquina; diga isso quando citar um.
- **Concorde com o roteiro.** Os números e as afirmações do tutorial são os do roteiro. Se você medir
  algo diferente (outra máquina, outra posição), diga as duas coisas e de onde vem cada uma.
- **Ligue o conceito à decisão.** Para cada escolha de projeto, diga a alternativa e por que não foi
  usada, quando o repositório registrar isso (specs, `CLAUDE.md`, as "perguntas prováveis" do
  roteiro). Não invente motivos que não estejam registrados; se não houver registro, descreva só o
  efeito.
- **Separe conceito de detalhe de implementação.** Use um bloco "Detalhe" (citação `>`) para coisas
  como `try/finally` em volta de `undo`, que importam mas desviam do fio principal.
- **Diagramas** em Mermaid quando ajudarem: o grafo de dependências entre módulos, a árvore de uma
  busca pequena com os cortes, o fluxo de `run_match`. No máximo um por parte.
- **Sem jargão sem definição.** Na primeira vez que aparecer *ply*, nó, janela, transposição, limite
  inferior/superior, defina em uma frase.
- **Colunas.** Internamente são 0–6; na tela e no roteiro (slide 11) aparecem como 1–7. Sempre que
  citar uma coluna, diga em qual numeração está.

### 4.4 Ordem das partes e dependências

- A ordem das partes é a do roteiro (seção 5), não a ordem das dependências entre módulos. Quando uma
  parte usar algo explicado depois (por exemplo, `run_game` chama `Board.play` na Parte 1, antes da
  Parte 2), trate como caixa-preta: uma frase dizendo o que faz e um link para a parte que explica.
  Nunca use sem essa frase.
- Dentro de uma parte, uma seção por **ideia**, não por arquivo. Se uma seção passar de ~600 palavras,
  ela provavelmente tem duas ideias: divida.

---

## 5. Estrutura do tutorial e o que cada parte deve cobrir

Correspondência entre as partes e o roteiro:

| parte | arquivo | slides | módulos principais |
|---:|---|---|---|
| 0 | `README.md` | visão geral | — |
| 1 | `01-problema-e-politica.md` | 1–2 | `agents.py` (protocolo, aleatório), `game.py` (`run_game`) |
| 2 | `02-formulacao-e-tabuleiro.md` | 3 | `board.py`, utilidade em `search.py`, `GreedyAgent` |
| 3 | `03-minimax.md` | 4–5 | `search.py:1–74`, `MinimaxAgent` |
| 4 | `04-corte-e-avaliacao.md` | 6 | `evaluate.py` |
| 5 | `05-alfa-beta.md` | 7–8 | `search.py:77–174` |
| 6 | `06-ordem-de-varredura.md` | 9 | `board.py:14`, `search.py:106–113` |
| 7 | `07-tabela-e-aprofundamento.md` | 10 | `search.py` (tabela, `iterative_deepening`), `AlphaBetaAgent` |
| 8 | `08-exemplo-de-execucao.md` | 11 | `render.py`, `play_game`, `make_agent`, `__main__.py`, `menu.py` |
| 9 | `09-como-medir.md` | base dos slides 12–13 | `arena.py`, `progress.py`, `experiments.py`, `charts.py` |
| 10 | `10-resultados.md` | 12–13 | `docs/report/` (JSON e figuras) |
| 11 | `11-vantagens-e-limitacoes.md` | 14 | `tune.py`, spec da heurística |
| 12 | `12-conclusao-e-testes.md` | 15 e "perguntas prováveis" | `tests/` |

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
- O fio condutor do roteiro (seção 1 deste briefing) como "mapa da história", com a escada de técnicas
  do slide 15.
- A tabela parte ↔ slides ↔ módulos acima e o mapa de dependências em Mermaid.
- Como ler: quem viu a apresentação pode ir direto às leituras guiadas; quem não viu lê na ordem.
- Como rodar: `python3 -m connect_four`, os testes e o relatório (comandos do `CLAUDE.md`).
- O princípio de projeto que atravessa tudo: **simplicidade medida** (funcionalidade sem ganho medido
  é removida; ver `CLAUDE.md`, seção Conventions).

### Parte 1 — O problema e a política (slides 1–2)

Pergunta: o que exatamente o agente precisa decidir, e qual é a forma mínima de um "jogador" no
código?

Cubra:

- O problema do slide 1: dado um tabuleiro, escolher uma de até 7 colunas, em tempo limitado, contra
  um adversário que tenta o contrário.
- A classificação do slide 2 (determinístico, dois jogadores alternados, soma zero, informação
  perfeita) e por que ela coloca o jogo exatamente no escopo do minimax.
- Plano × política: com um adversário escolhendo metade das jogadas, não existe plano fixo; existe uma
  política, estado → ação. No código, a política é `choose_move(board) -> int`.
- `run_game` como o "ambiente" que consulta as políticas alternadamente, sem nenhuma E/S. `Board`
  aparece aqui como caixa-preta (link para a Parte 2). O parâmetro `opening` só é mencionado (link para
  a Parte 9).
- `RandomAgent` como a política mais simples possível e a primeira linha de base dos resultados
  (slide 13: pontuação 0,02). Por que todo agente aleatório recebe o seu `random.Random`
  (reprodutibilidade por semente).
- `HumanAgent` como política que pergunta a uma pessoa: colunas 1–7 na tela, 0–6 por dentro; entrada e
  saída injetáveis.

Recortes obrigatórios:

- `connect_four/agents.py:19–23`: o protocolo `Agent`. Explique por que é um `Protocol` (tipagem
  estrutural: os agentes não herdam de nada) e por que `is_human` faz parte dele (a tela e o lote se
  comportam diferente com pessoas).
- `connect_four/game.py:17–35`: `run_game` inteiro. Aponte a linha 31 (a única chamada à política), a
  linha 29 (o teste terminal) e o gancho `on_move` (linhas 33–34) como o ponto em que a tela se
  conecta depois (Parte 8).
- `connect_four/agents.py:54–64`: `RandomAgent`.
- `connect_four/agents.py:41–51`: o laço de `HumanAgent.choose_move` (validação e conversão 1–7 → 0–6).

Exemplo concreto: duas chamadas a `RandomAgent(rng=random.Random(1)).choose_move(Board())` com a mesma
semente devolvem a mesma coluna (rode e mostre).

Verificação: `tests/test_agents.py:24–35` (só jogadas legais, mesma semente → mesmas jogadas),
`tests/test_game.py:14` (humano é perguntado de novo até digitar uma coluna válida),
`tests/test_arena.py:12–26` (`run_game` termina e joga a abertura antes dos agentes).

### Parte 2 — Formulação do jogo → `Board` (slide 3)

Pergunta: como representar o estado de forma correta, rápida para a busca e testável?

Cubra:

- A tabela de correspondência do slide 3, uma linha por vez, cada uma com o seu recorte: estado →
  `Board`; ACTIONS → `legal_moves()`; RESULT → `play()`/`undo()`; IS_TERMINAL → `winner()`,
  `is_full()`, `is_terminal()`; UTILITY → `±(WIN_SCORE + plies restantes)` / `0`; política → `choose_move`.
- As estruturas internas: `_grid` (linha 0 é a de baixo), `_heights` (próxima linha livre de cada
  coluna, o que torna `play` O(1)), `_history` (para `undo`), `_winner` (guardado em vez de
  recalculado) e `_bits` (um inteiro por jogador).
- **Fazer e desfazer em vez de copiar**: a busca muda um único tabuleiro e o restaura. É o que mantém o
  espaço da busca em O(*bm*), como o slide 3 afirma. Explique o custo que isso evita e o invariante que
  cria (toda busca deve deixar o tabuleiro como recebeu).
- `undo` zera `_winner` sem recalcular: por que isso é correto (nenhuma jogada é aceita depois de uma
  vitória, então a posição anterior não tinha vencedor).
- Detecção de vitória incremental: olha só as quatro direções a partir da peça recém-jogada, contando
  para os dois lados. Compare com varrer as 69 linhas de 4 do tabuleiro (número que volta na Parte 4).
- `is_winning_move`: testa uma jogada sem fazê-la.
- `key()`: chave exata da posição. Por que é a mesma para qualquer ordem de lances que chegue à mesma
  posição e por que não precisa codificar de quem é a vez. Ela só é usada na Parte 7; aqui, explique a
  construção e deixe o uso para lá.
- `CENTER_ORDER` e `legal_moves()` devolvendo o centro primeiro: só mencione que a ordem é
  `3, 2, 4, 1, 5, 0, 6` e que a Parte 6 explica por quê.
- A utilidade: por que ±1000 (precisa ficar acima de qualquer nota da heurística, Parte 4) e por que
  `+ depth_left` (vitória rápida vale mais; derrota lenta é preferida). Detalhe numérico na Parte 3.
- Nenhuma entrada/saída no `Board`: o que isso facilita nos testes.
- Primeiro uso da formulação: `GreedyAgent`, que olha um lance à frente (vence → bloqueia → evita dar ao
  adversário uma vitória na casa de cima → aleatório). É uma "busca de profundidade 1" escrita à mão e a
  segunda linha de base dos resultados (slide 13: 0,21). `_gives_opponent_a_win` já usa fazer/desfazer
  com `try/finally`.

Recortes obrigatórios:

- `connect_four/board.py:27–34`: `__init__`.
- `connect_four/board.py:57–70`: `is_legal`, `legal_moves`, `winner`, `is_full`, `is_terminal`. Aponte
  que `is_legal` (linha 58) também recusa jogadas depois de uma vitória.
- `connect_four/board.py:83–94`: `play`. Linha por linha: a linha 89 liga o bit, a 92 testa a vitória
  só a partir da peça nova.
- `connect_four/board.py:96–106`: `undo`, com o comentário das linhas 104–105.
- `connect_four/board.py:110–121`: `_connects` e `_DIRECTIONS` (`board.py:17`).
- `connect_four/board.py:41–47`: `key()`.
- `connect_four/search.py:13` e `connect_four/search.py:52–57`: `WIN_SCORE` e a utilidade.
- `connect_four/agents.py:76–98`: `GreedyAgent.choose_move` e `_gives_opponent_a_win`.

Exemplos concretos:

- `key()` à mão: com os lances 3, 2, 4 (0–6), o vermelho tem as casas (0,3) e (0,4), bits 3 e 4 =
  `0b11000` = 24; o amarelo tem (0,2), bit 2 deslocado 42 = bit 44. Chave = 24 + 2⁴⁴ =
  17592186044440. A ordem 4, 2, 3 chega à mesma chave. Rode e mostre as duas chamadas.
- `_connects` com a última peça no meio da linha (`tests/test_board.py:91`).

Verificação: `tests/test_board.py` (jogadas e `undo` em `:15–65`, vitória nas quatro direções em
`:67–109`, empate em `:111`, chave em `:126–136`), `tests/test_agents.py:37–87` (guloso: vence,
bloqueia nas três direções, evita presente, deixa o tabuleiro intacto).

### Parte 3 — Árvore de jogo e minimax (slides 4–5)

Pergunta: qual é a melhor jogada supondo que o adversário também joga da melhor forma?

Cubra:

- Slide 4: árvore de jogo, níveis MAX e MIN alternados, valor minimax. O tamanho do problema (b ≤ 7,
  m = 42, mais de 4 trilhões de posições) e por que a árvore completa não cabe nem em tempo nem em
  memória.
- Slide 5: a versão reduzida de `search` e o que ela esconde (seção 4.2, "do slide ao código real").
- A função interna `search`, em dois recortes:
  - os casos-base, na ordem vitória → empate → profundidade zero (heurística), e por que essa ordem;
  - o laço sobre `legal_moves()`, com `maximizing = board.current_player == player` substituindo o
    par `max-value`/`min-value` do material;
  - empate entre jogadas: fica a primeira na ordem de `legal_moves()` (comparação estrita). Diga que
    isso volta na Parte 5.
- `try/finally` em volta de `undo` (bloco "Detalhe"): o que aconteceria sem ele quando a Parte 7
  interromper a busca com uma exceção.
- `nonlocal nodes` e `SearchResult(move, score, nodes, depth)`: por que contar nós é a métrica central
  de todo o projeto (não depende da máquina, ao contrário do tempo).
- Posição terminal devolve `move=None`; profundidade 0 devolve a heurística.
- `MinimaxAgent`: guarda `last_result` para as métricas (Parte 9) e avalia com os próprios `Weights`
  (Parte 4) por meio de `_evaluate`.
- Custo: ×6,6–6,8 nós por nível; 2.607 nós na profundidade 4 e 113.852 nós e 1,8 s na profundidade 6
  (`search_cost`, roteiro slide 5 e relatório). É o problema que as Partes 4 a 7 resolvem.
- Otimalidade (material, p. 31): ótimo contra um oponente perfeito, mas só sem corte. Leva à Parte 4.

Recortes obrigatórios:

- `connect_four/search.py:31–36`: `SearchResult`.
- `connect_four/search.py:39–48`: assinatura e docstring de `minimax` (a docstring já diz as duas
  regras de desempate da utilidade e da ordem).
- `connect_four/search.py:49–59`: início de `search` e casos-base.
- `connect_four/search.py:61–71`: o laço MAX/MIN.
- `connect_four/agents.py:116–125`: `MinimaxAgent.choose_move`, `_search` e `_evaluate`.

Exemplo concreto: a posição `[0, 1, 0, 1, 0, 1]` (vermelho vence na coluna 0, numeração 0–6).
`minimax(b, 1, RED).score` = 1000 e `minimax(b, 3, RED).score` = 1002: na busca de profundidade 3 a
vitória acontece com 2 plies sobrando (`depth_left` = 3 − 1). Desenhe a árvore da profundidade 1 (7
filhos, um deles terminal) e mostre de onde vem cada número. Depois rode `minimax` numa posição de
meio de jogo nas profundidades 2, 4 e 6 e mostre os nós crescendo.

Verificação: `tests/test_search.py:16–71` (vitória em 1, vitória mais rápida vale mais em `:24`,
bloqueio, ameaça dupla, tabuleiro intacto, contagem de nós com a raiz, posição terminal, profundidade
0), `tests/test_agents.py:89–103`.

### Parte 4 — Corte de profundidade e função de avaliação (slide 6)

Pergunta: como dar uma nota a uma posição que ainda não terminou?

Cubra:

- O conceito: corte de profundidade + função de avaliação no lugar da utilidade; função linear como
  soma ponderada de características; requisitos de uma boa heurística (rápida, coerente com a
  utilidade, correlacionada com a chance de vencer), cada um checado no projeto como o slide 6 faz.
- Onde o corte acontece: a linha `if depth_left == 0` da Parte 3, agora vista como a ponte entre
  busca e heurística.
- `WINDOWS`: todas as linhas de 4 casas, calculadas uma vez. Faça a conta com o leitor:
  24 horizontais + 21 verticais + 12 + 12 diagonais = 69.
- `evaluate` característica por característica, com a tabela de pesos do slide 6: janela com 3 minhas e
  1 vazia (+5), com 2 e 2 (+2), com 3 do adversário e 1 vazia (−4), peça minha na coluna central (+3).
  Por que uma janela com peças dos dois lados não conta.
- A nota é do ponto de vista de `player` (positivo = bom para ele): ligue com o minimax, que sempre
  avalia pelo jogador que está buscando, nos nós de MAX e de MIN.
- `Weights` como dataclass imutável e como os pesos chegam à busca (`MinimaxAgent._evaluate`). O ajuste
  dos pesos (`tune.py`) é só mencionado aqui; a Parte 11 explica.
- A escala: a heurística fica bem abaixo de `WIN_SCORE = 1000`, então nenhuma posição avaliada "parece"
  vitória.
- O que foi tentado e removido: ameaças em linhas ímpares/pares (0,50 / 0,53 / 0,55 nas profundidades
  4 / 5 / 6, 12–27% mais nós; spec `docs/superpowers/specs/2026-11-29-heuristic-design.md`). Use como
  exemplo da regra de simplicidade medida.

Recortes obrigatórios:

- `connect_four/evaluate.py:13–20`: `Weights`.
- `connect_four/evaluate.py:27–39`: `_windows` e `WINDOWS`. Explique o teste da linha 34 (janela
  inteira dentro do tabuleiro) como o que produz exatamente 69.
- `connect_four/evaluate.py:42–58`: `evaluate`. A linha 45 (centro), as linhas 51–55 (minhas janelas
  sem peça do adversário) e 56–57 (ameaça do adversário).
- `connect_four/search.py:58–59`: o corte, de novo, agora com a heurística como protagonista.

Exemplo concreto: depois dos lances 3, 3, 2 (0–6), `evaluate(b, RED)` = 9 (3 pela peça central + 3
janelas horizontais da linha de baixo com 2 peças vermelhas e 2 vazias × 2) e `evaluate(b, YELLOW)` = 3.
Faça a conta à mão, janela por janela, e confirme rodando.

Verificação: `tests/test_evaluate.py` (69 janelas em `:16`, tabuleiro vazio neutro, centro vale mais
que borda, 3 vale mais que 2, simetria vermelho/amarelo em `:33`, pesos como parâmetros em `:38`).

### Parte 5 — Poda alfa-beta: ideia e código (slides 7–8)

Pergunta: dá para chegar ao **mesmo** valor do minimax olhando menos nós?

Cubra:

- Slide 7: α (o melhor que MAX já tem garantido no caminho) e β (o melhor, o menor, que MIN já tem
  garantido). A regra do corte em palavras e a promessa: mesmo resultado, menos nós.
- Uma árvore pequena feita à mão (dois níveis, três filhos por nó, valores inventados e marcados como
  ilustrativos), mostrando α e β em cada nó e um corte. Mermaid é bem-vindo aqui.
- Slide 8: a versão reduzida e depois o código real. As quatro linhas que diferem do minimax: atualizar
  α num nó de MAX, β num nó de MIN, `break` quando `alpha >= beta`; a janela inicial (−∞, +∞).
- Coloque lado a lado o laço do minimax (`search.py:61–71`) e o do alfa-beta (`search.py:146–162`) e
  aponte linha a linha o que mudou. Diga que `moves(first)` e o bloco da tabela (linhas 129–144 e
  163–170) ficam para as Partes 6 e 7: sem tabela, `first` é sempre `None`.
- Por que o resultado é o mesmo do minimax: o que foi cortado não podia mudar o valor da raiz, e a
  comparação estrita mantém a mesma jogada (sem tabela).
- A estratégia de teste de toda a busca: "comparar contra o minimax" (`CLAUDE.md`, Conventions).
  Mostre o gerador de posições aleatórias dos testes e o teste principal.
- A demonstração do slide 8 e por que o placar não é necessariamente igual mesmo com o mesmo valor
  (desempate pela tabela, parada antecipada em resultado forçado, ambos da Parte 7).

Recortes obrigatórios:

- `connect_four/search.py:86–101`: a docstring de `alphabeta`, que define α e β no próprio código.
- `connect_four/search.py:115–127`: cabeçalho de `search(depth_left, alpha, beta)` e casos-base (aponte
  que são os mesmos do minimax, mais o `stop` das linhas 118–119, explicado na Parte 7).
- `connect_four/search.py:146–162`: o laço com a poda.
- `connect_four/search.py:173`: a chamada inicial com (−∞, +∞).
- `tests/test_alphabeta.py:19–31`: `random_positions`.
- `tests/test_alphabeta.py:35–43`: mesma jogada e mesmo valor em 40 posições × profundidades 1–4, com
  nós ≤ minimax.

Comando, rodado por você e com a saída no texto:
`python3 -m connect_four --red alphabeta --yellow minimax --games 10 --depth 4 --opening 4 --seed 1`.
Compare com os números do roteiro (229 nós e 3 ms por jogada contra 1.314 nós e 21 ms) e explique as
diferenças de tempo, se houver, como dependência da máquina.

Verificação: `tests/test_alphabeta.py:34–96` (inclui buscar pelo jogador que não está na vez em `:45`,
tabuleiro intacto em `:67` e ao menos 5× menos nós que o minimax em `:85`).

### Parte 6 — Ordem de varredura (slide 9)

Pergunta: por que a mesma poda corta muito em uma ordem e quase nada em outra?

Cubra:

- A poda só corta depois que uma jogada boa já foi vista. Melhor caso O(*b*^(*d*/2)), ou seja, √*b* no
  lugar de *b* (≈ 2,6 para *b* = 7).
- Refaça a árvore da Parte 5 com os filhos em ordem invertida e mostre que o corte some.
- Por que o centro: as colunas centrais participam de mais janelas de 4 (ligue com as 69 janelas da
  Parte 4 e, se quiser, conte quantas passam por cada coluna).
- `CENTER_ORDER` e `legal_moves()`: a ordenação sai de graça para qualquer busca, inclusive para o
  minimax e o guloso.
- `moves(first)` em `alphabeta`: `ordered=False` existe só para medir o ganho (esquerda para a
  direita); a jogada vinda da tabela (`first`) vai para a frente, o que liga com a Parte 7.
- A tabela de fatores por nível do slide 9 (minimax 6,6–6,8; alfa-beta ordenado 3,2–3,9; ideal ≈ 2,6;
  aprofundamento + tabela 2,0–2,9) e a leitura dela: o agente final às vezes fica abaixo do "ideal"
  porque a tabela também evita repetir posições, algo que a conta do material não considera.
  Ordenação sozinha: 1,8–2,3× menos nós.

Recortes obrigatórios:

- `connect_four/board.py:14`: `CENTER_ORDER`, com a chave de ordenação `(abs(c - COLS // 2), c)`
  explicada (distância ao centro, desempate pela esquerda).
- `connect_four/board.py:60–61`: `legal_moves`.
- `connect_four/search.py:106–113`: `moves(first)`.
- `connect_four/experiments.py:55–60`: as quatro variantes medidas em `search_cost`, para mostrar que
  `ordered=False` só aparece na medição.
- `tests/test_alphabeta.py:91–95`: ordenar pelo centro visita menos nós.

Comando sugerido, com a saída no texto: rode `minimax`, `alphabeta(..., ordered=False)` e `alphabeta`
na mesma posição (por exemplo, depois dos lances 3, 2, 4) nas profundidades 4 e 6 e mostre os três
contadores de nós lado a lado, com o mesmo valor.

### Parte 7 — Tabela de transposição e aprofundamento iterativo (slide 10)

A parte mais densa: duas seções, cada uma no molde completo.

**7.1 Tabela de transposição**

- Transposição: a mesma posição alcançada por ordens de lances diferentes. A chave é `Board.key()`
  (Parte 2); retome o exemplo das ordens 3, 2, 4 e 4, 2, 3.
- O que se guarda: `(depth_left, score, flag, best_move)` e o significado de `EXACT`, `LOWER`, `UPPER`:
  um valor que caiu fora da janela (α, β) é só um limite.
- Mostre com números como `window` decide a flag no fim do nó: com a janela de entrada (10, 20), um
  `best_score` de 8 é `UPPER` (o valor real é no máximo 8), um de 25 é `LOWER` (no mínimo 25), um de 15
  é `EXACT`. Depois mostre a leitura: uma entrada `LOWER` sobe α, uma `UPPER` desce β, e a janela pode
  fechar sem expandir nenhum filho.
- A escolha conservadora: o valor só é reaproveitado com a **mesma** profundidade restante, para o
  resultado continuar igual ao do minimax; a melhor jogada é usada de qualquer profundidade, só para
  ordenar. A alternativa (reaproveitar valores de buscas mais fundas) e por que não foi usada estão nas
  "perguntas prováveis" do roteiro. Consequência: com tabela, o valor é o mesmo, mas entre jogadas
  igualmente boas a escolhida pode mudar.
- A tabela guarda valores do ponto de vista de um jogador e de uma heurística: por isso serve a uma
  busca só (docstring de `alphabeta`) e `AlphaBetaAgent` cria uma nova a cada jogada.

**7.2 Aprofundamento iterativo e limite de tempo**

- Busca nas profundidades 1, 2, 3... com uma tabela compartilhada; cada passada ordena a próxima.
- O resultado contraintuitivo do slide 10: chegar à profundidade 8 passando por 1–7 custa 10.555 nós
  contra 56.864 de uma busca direta (5,4× menos; `search_cost`). Explique por que (a melhor jogada de
  cada posição já vem da passada anterior, e a poda fica perto do ideal da Parte 6).
- O controle de tempo: `stop()` levanta `SearchTimeout`, que guarda os nós contados até ali. O
  `try/finally` da Parte 3 garante que o tabuleiro volta intacto. A profundidade 1 roda sem `stop`,
  então sempre existe uma jogada; uma passada interrompida é descartada.
- As paradas antecipadas: profundidade máxima, casas vazias acabaram, ou vitória/derrota forçada
  encontrada (ir mais fundo não muda o resultado).
- `AlphaBetaAgent` é só uma chamada a `iterative_deepening`: tabela nova a cada jogada; com
  `time_limit`, a profundidade vira um teto opcional. Mostre como o construtor trata `depth=None`.
- Relógio injetável (`clock=`): como os testes trocam o tempo real por um relógio que avança um tique
  por leitura, tornando o limite de tempo determinístico.

Recortes obrigatórios:

- `connect_four/search.py:15–20`: as flags e o tipo `Table`.
- `connect_four/search.py:129–144`: consulta à tabela.
- `connect_four/search.py:163–170`: gravação, com `window` (linha 144).
- `connect_four/search.py:23–28` e `118–119`: `SearchTimeout` e o teste de `stop` em cada nó.
- `connect_four/search.py:196–205`: preparação de `iterative_deepening` (prazo, limite de casas vazias,
  tabela).
- `connect_four/search.py:206–217`: o laço de profundidades. Aponte a linha 208 (`stop` só da
  profundidade 2 em diante), as linhas 210–212 (passada descartada) e a 215 (paradas antecipadas).
- `connect_four/agents.py:145–157`: o construtor e `_search` de `AlphaBetaAgent`.
- `tests/test_search.py:73–80`: `ticking_clock` e `MIDGAME`.
- `tests/test_alphabeta.py:99–104` e `111–121`: mesmo valor do minimax com tabela; a jogada escolhida
  vale o melhor valor mesmo quando difere da do minimax.

Verificação: `tests/test_alphabeta.py:98–190` (tabela, `stop` deixando o tabuleiro intacto em `:129`,
agente com e sem tempo) e `tests/test_search.py:83–135` (profundidade completa mantida, sempre há
jogada, parada em resultado forçado, nunca mais fundo que as casas vazias, nós de todas as passadas).
Números com tempo (`depth_vs_time`) ficam para a Parte 10.

### Parte 8 — Exemplo de execução (slide 11)

Pergunta: o que o agente "vê" num lance real, e como se chega a ele pelo terminal?

Cubra:

- Reproduza a posição do slide 11 com o código da seção "Material para montar os slides" do roteiro
  (lances `[2, 5, 6, 6, 6, 3, 3, 3, 4, 3, 3, 4, 1, 4, 6]`, amarelo na vez). Rode
  `alphabeta(b, d, YELLOW, table=t)` para d = 1…9 com a mesma tabela `t` e monte a tabela coluna/valor/nós
  por profundidade. Confira com a do roteiro e diga em qual numeração as colunas estão (o roteiro usa
  1–7; o código devolve 0–6).
- A leitura do slide 11: até a profundidade 8 a heurística oscila entre duas colunas com valores
  parecidos; na 9, a busca encontra a vitória forçada e para (linha 215 da Parte 7). Com profundidade
  4, o agente jogaria em outra coluna. É a afirmação do material de que quanto mais fundo, menos importa
  a imperfeição da heurística.
- O terminal: `render.py` (cores ANSI, `NO_COLOR` e terminal em `use_color`, linha 0 desenhada embaixo)
  e `play_game` como camada de tela sobre `run_game`, usando o gancho `on_move` da Parte 1. Mostre o
  tabuleiro da posição impresso por `render(b, color=False)`.
- Como o usuário chega a cada agente (curto, é infraestrutura): `make_agent` como fábrica única;
  `KINDS`, `BOT_KINDS`, `SEARCH_KINDS` e como um tipo novo seria registrado; o significado de
  `depth=None`; `__main__.py` (sem argumentos abre o menu, com `--games` roda um lote, com
  `--red`/`--yellow` uma partida) e as validações; `Menu` com números de opção que seguem `KINDS` e a
  pergunta de abertura só quando há um agente de busca.

Recortes obrigatórios:

- `connect_four/render.py:18–23` e `39–45`: `use_color` e `render`.
- `connect_four/game.py:62–68`: `after_move` e a chamada a `run_game` dentro de `play_game`.
- `connect_four/agents.py:176–189`: o corpo de `make_agent`, com a linha 187 (o teto só vale quando há
  tempo) explicada.
- `connect_four/__main__.py:60–72`: validações dos argumentos; e `74–91`: as três rotas.
- `connect_four/menu.py:86–96`: `_ask_kind` e o comentário da linha 87.

Comando sugerido: `python3 -m connect_four --red human --yellow alphabeta --time 1` (só descreva; não
cole uma partida inteira).

Verificação: `tests/test_render.py`, `tests/test_game.py:25–42`, `tests/test_menu.py` (entrada e saída
injetadas por `input_fn`, `print_fn` e `sleep_fn`), `tests/test_agents.py:105–117`.

### Parte 9 — Como medir: arena e experimentos (base dos slides 12–13)

Pergunta: como comparar agentes e buscas de forma justa e reproduzível?

Esta parte não tem slide próprio: explica a maquinaria que produz os números dos slides 12 e 13. Diga
isso no topo.

Cubra:

- `run_match`: lados alternados (A é vermelho nos jogos pares), semente sempre registrada,
  `options_a`/`options_b` por lado sobre as opções compartilhadas.
- Aberturas aleatórias: sem elas, dois agentes determinísticos repetem sempre as mesmas duas partidas.
  Cada abertura é jogada uma vez com cada lado começando. O gerador separado `opening_rng` não altera as
  jogadas dos agentes aleatórios.
- `_Measured`: embrulha um agente para medir o tempo de cada `choose_move` e ler `last_result` (nós e
  profundidade). As métricas não exigem nada dos agentes além de `last_result` opcional.
- `MoveMetrics`, `MatchResult` e `format_result`: o que cada número impresso significa.
- Pontuação = (vitórias + empates/2) / partidas e erro padrão: por que 40 partidas por par dão cerca de
  ±0,08.
- `mid_game_positions`: posições de meio de jogo sorteadas e **conferidas sem resultado forçado** até 8
  níveis. Por que isso importa para medir custo de busca (uma vitória forçada encerra a busca cedo e
  distorce a média).
- `save`: JSON com parâmetros, semente e máquina, versionado no repositório.
- `charts.py`: a única dependência externa (matplotlib), importada só dentro das funções; mensagem de
  instalação quando falta; `svg.hashsalt` fixo e data removida para que redesenhar não mude os arquivos
  à toa.
- `progress.py`: barra com ETA só quando a saída é um terminal, redesenho limitado a 10 por segundo,
  alimentada por `on_game`. Curto.

Recortes obrigatórios:

- `connect_four/arena.py:101–113`: `random_opening`.
- `connect_four/arena.py:150–159`: semente, os dois geradores e a mescla `{**shared, **options}`.
- `connect_four/arena.py:161–179`: o laço de partidas.
- `connect_four/arena.py:54–73`: `_Measured`.
- `connect_four/experiments.py:32–44`: `mid_game_positions`.
- `connect_four/experiments.py:119–125`: `score_and_error`.
- `connect_four/experiments.py:171–182`: `save`.
- `connect_four/charts.py:101–124`: `main`, com a importação tardia (linhas 106–110) e o `hashsalt`
  (linha 112).
- `connect_four/progress.py:61–71`: `update` com o limite de redesenho.

Exemplo concreto: rode `python3 -m connect_four --red greedy --yellow random --games 1000 --seed 42`
e explique cada linha da tabela impressa.

Verificação: `tests/test_arena.py` (aberturas em `:29–49`, opções por lado em `:84–100`),
`tests/test_experiments.py`, `tests/test_progress.py`. Não rode `python3 -m connect_four.experiments`
inteiro só para o tutorial (leva ~9 min); para mostrar uma saída, chame a função com parâmetros
pequenos.

### Parte 10 — Resultados: economia e força (slides 12–13)

Pergunta: quanto cada técnica economizou, e economia virou força de jogo?

Cubra, para cada experimento, a pergunta, os parâmetros (do bloco `params` do JSON), o recorte da
função que o produz e a leitura da figura:

- `search_cost` (slide 12): nós e tempo por variante e profundidade, 20 posições, semente 500. A tabela
  do slide 12 (profundidades 4, 6 e 8). Na escala log, cada reta é crescimento exponencial e a
  inclinação é o fator por nível da Parte 6. Na profundidade 6: de 1,8 s (minimax) para 26 ms (o
  agente), com o mesmo valor.
- `depth_vs_time` (slide 13): 80–86 mil nós/s, cerca de um nível a mais a cada vez que o tempo dobra,
  quase 11 níveis com 1 s.
- `depth_ladder` (slide 13): todos contra todos entre `random`, `greedy` e alfa-beta de 1 a 7 níveis,
  40 partidas por par, abertura de 4 lances. A pontuação contra o campo (0,02 → 0,81) e a leitura do
  mapa de calor. Use o erro padrão da Parte 9 para dizer quais diferenças entre vizinhos são claras e
  quais não são.
- A comparação do slide 13 com o exemplo do xadrez do material.

Recortes obrigatórios:

- `connect_four/experiments.py:61–81`: o laço de medição de `search_cost`.
- `connect_four/experiments.py:100–113`: o laço de `depth_vs_time`.
- `connect_four/experiments.py:130–146`: os jogadores e o laço de pares de `depth_ladder`.
- Um trecho de cada JSON em `docs/report/data/` (algumas linhas de `results`), para o leitor ver o
  formato.

Mostre as três figuras de `docs/report/figures/` com link relativo. Comandos de reprodução:
`python3 -m connect_four.experiments --only search_cost` (e os outros nomes), avisando quanto tempo
cada um leva na sua máquina.

### Parte 11 — Vantagens e limitações (slide 14)

Pergunta: o que essa abordagem garante, e onde ela para de funcionar?

Cubra a tabela do slide 14, ligando cada item a código ou a medição:

- Vantagens: mesmo valor do minimax com muito menos nós (testes das Partes 5 e 7); decide dentro do
  tempo, sempre com uma jogada pronta (linha 208 da Parte 7); mais profundidade vira mais força sem
  mudar a heurística (Parte 10).
- Heurística linear escrita à mão: as janelas são somadas de forma independente (`evaluate.py:46–57`),
  a hipótese que o material aponta nas funções lineares.
- O ajuste de pesos, explicado aqui em profundidade:
  - busca por coordenadas: um peso por vez, valores vizinhos (`candidates`), cada candidato joga contra
    o campeão atual;
  - o limiar de 0,55: com 200 partidas o erro padrão é ~0,035, então 0,55 fica a ~1,4 erro padrão de
    0,5; por que um limiar em vez de "maior que 0,5";
  - semente nova por tentativa: candidatos avaliados em aberturas novas, não ajustados a um conjunto
    fixo;
  - `match_fn` injetável: os testes usam um placar falso;
  - resultado: nenhum vizinho passou do limiar, os pesos iniciais ficaram. Junto com as ameaças
    ímpares/pares removidas (Parte 4), isso sugere que o limite está no formato da função, não nos
    números.
- Corte de profundidade sem garantia de jogo ótimo (o jogo é resolvido, o agente não). Aponte a linha
  do corte.
- O minimax supõe o melhor adversário (`maximizing`, linha 146): contra um adversário fraco, joga seguro
  e não arma armadilhas.
- A profundidade alcançada depende da máquina (Python puro); nós e pontuações não.
- O próximo passo do rodapé do slide: aprender a função de avaliação.

Recortes obrigatórios:

- `connect_four/tune.py:21–32`: `TUNABLE`, o comentário do limiar e `candidates`.
- `connect_four/tune.py:60–80`: o laço de rodadas, com a linha 65 (`replace`), a 67 (semente nova) e
  a 68 (`options_a`/`options_b`, ligando com a Parte 9).
- `tests/test_tune.py:10–25`: `fake_result` e `fake_match`.
- `connect_four/evaluate.py:46–57`, de novo, agora como evidência da linearidade.

Verificação: `tests/test_tune.py` (vizinhos, empate vale meio, adota quem passa do limiar, para
quando uma rodada não muda nada, semente nova por tentativa).

### Parte 12 — Conclusão e os testes como documentação (slide 15 e perguntas prováveis)

Pergunta: o que fica da história, e como o código garante que ela é verdadeira?

Cubra:

- A escada de técnicas do slide 15, cada degrau com o seu ganho e o link para a parte que o explica.
- Os testes contam a mesma história:
  - a cobertura exigida pelo projeto (vitória nas quatro direções, colunas cheias, empate);
  - "comparar contra o minimax" como rede de segurança de toda otimização (Partes 5 e 7);
  - relógios falsos (`ticking_clock` em `tests/test_search.py:73`, `FakeClock` em
    `tests/test_progress.py:8`, `clock=` nos agentes e na busca) para testar limite de tempo sem
    depender da máquina;
  - entrada e saída injetadas (`input_fn`, `print_fn`, `sleep_fn`, `match_fn`);
  - como rodar um arquivo ou um teste isolado (`python3 -m unittest tests.test_alphabeta -v`).
- As "perguntas prováveis" do roteiro viram os exercícios desta parte, cada um com resposta recolhida
  que aponta para a linha de código que a sustenta.

Recortes obrigatórios:

- `tests/test_search.py:43–48`: o teste de tabuleiro intacto (o invariante da Parte 2), com o
  `__eq__` de `Board` (`connect_four/board.py:123–126`) que ele usa.
- `tests/test_alphabeta.py:129–135`: `stop` no meio da árvore e o tabuleiro restaurado.
- `tests/test_progress.py:8–13`: `FakeClock`.

---

## 6. Exemplos do tom esperado

Bom (concreto, ligado ao código e com o porquê):

> Repare que `undo` não recalcula o vencedor: ele só escreve `self._winner = None`
> (`board.py:105`). Isso só é correto porque nenhuma jogada é aceita depois de uma vitória
> (`is_legal`, `board.py:58`): se a posição atual tem vencedor, foi a última jogada que venceu, e a
> posição anterior não tinha nenhum.

Bom (recorte com cabeçalho, ligado ao slide, explicação por linha):

> No slide 8, o laço aparece reduzido a cinco linhas. O original tem uma linha a mais que importa:
>
> ```python
> # connect_four/search.py:154–156
> # Strict comparison keeps the first best move, exactly like minimax.
> if best_score is None or (score > best_score if maximizing else score < best_score):
>     best_score, best_move = score, col
> ```
>
> A comparação é `>` e não `>=`. Com `>=`, o alfa-beta trocaria de jogada sempre que uma coluna
> posterior devolvesse o mesmo valor, enquanto o minimax fica com a **primeira**. Pior: depois de um
> corte, o valor devolvido por um filho pode ser só um limite superior, então "o mesmo valor" pode
> esconder uma jogada pior. O teste de `tests/test_alphabeta.py:35`, que exige a mesma jogada do
> minimax, pegaria o erro.

Ruim (genérico, sem código, sem porquê):

> O método undo desfaz a última jogada e atualiza o estado do tabuleiro de forma eficiente.

---

## 7. Checklist antes de entregar

- [ ] `python3 -m unittest -v` passa e o número de testes citado no tutorial confere.
- [ ] As partes seguem a ordem do roteiro, e cada slide de 1 a 15 é coberto pela parte indicada na
      tabela da seção 5.
- [ ] Cada parte abre com "Slides" e "Vem de / leva a", e o fio condutor fecha de uma parte para a
      próxima.
- [ ] Todos os recortes obrigatórios da seção 5 aparecem, com cabeçalho `arquivo:linhas`, e cada um é
      seguido de explicação.
- [ ] Onde o roteiro mostra código reduzido (slides 5 e 8), o tutorial mostra também o original e diz o
      que a redução escondeu.
- [ ] Toda referência `arquivo:linha` aponta para o trecho certo no código atual.
- [ ] Todo trecho de código citado existe no repositório (ou está marcado como simplificado).
- [ ] Todo número tem origem: JSON/relatório/roteiro ou comando mostrado, e os de tempo avisam que
      dependem da máquina.
- [ ] Toda saída de comando mostrada foi obtida rodando o comando.
- [ ] Cada módulo de `connect_four/` aparece em alguma parte; o que é usado antes de ser explicado tem
      a frase de caixa-preta e o link.
- [ ] Cada seção de algoritmo tem pergunta, slide, conceito, leitura guiada, invariantes, verificação e
      exercício.
- [ ] Os números e a narrativa concordam com `docs/report/README.md` e `docs/presentation/roteiro.md`.
- [ ] Colunas sempre com a numeração indicada (0–6 no código, 1–7 na tela).
- [ ] Nenhum trecho copiado do PDF da aula.
- [ ] `docs/tutorial/README.md` tem índice, tabela parte ↔ slides ↔ módulos, mapa de dependências e
      ordem de leitura.
