# Roteiro da apresentação: busca adversarial no Connect Four

Roteiro para uma apresentação de **15 minutos** (13 slides) que percorre os conceitos de busca
adversarial (jogos, árvore de jogo, minimax, poda alfa-beta, funções de avaliação) e mostra como cada
um aparece na implementação deste repositório. Os slides ainda não existem; este documento diz o que
cada um mostra, o que falar e qual trecho de código ou número sustenta a fala.

**Base teórica:** slides "Introdução à Inteligência Artificial: Busca adversarial" (Prof. Lucídio
Cabral, DCC/CI/UFPB, 2025.2, adaptados do CS188 de Berkeley). As referências "material, p. N" apontam
para as páginas desse PDF.

**Números:** vêm de [`docs/report/README.md`](../report/README.md) e de `docs/report/data/*.json`
(Mac com Apple Silicon, Python 3.13, um núcleo). Os referentes a tempo dependem da máquina.

## Visão geral do tempo

| # | slide | tempo | acumulado |
|---:|---|---:|---:|
| 1 | Abertura: o problema | 0:30 | 0:30 |
| 2 | Que tipo de jogo é o Connect Four | 1:00 | 1:30 |
| 3 | Formulação do jogo → `Board` | 1:15 | 2:45 |
| 4 | Árvore de jogo e valor minimax | 0:45 | 3:30 |
| 5 | Minimax no código | 2:00 | 5:30 |
| 6 | Corte de profundidade e função de avaliação | 1:30 | 7:00 |
| 7 | Poda alfa-beta: a ideia | 0:45 | 7:45 |
| 8 | Alfa-beta no código | 2:00 | 9:45 |
| 9 | Ordem de varredura | 1:30 | 11:15 |
| 10 | Além do material: tabela de transposição e aprofundamento iterativo | 1:15 | 12:30 |
| 11 | Resultado 1: quanto a busca economiza | 1:00 | 13:30 |
| 12 | Resultado 2: profundidade é força | 1:00 | 14:30 |
| 13 | Conclusão | 0:30 | 15:00 |

Fio condutor: **cada técnica do material resolve um problema que a anterior deixou**. Minimax é
correto mas caro → corta-se a profundidade e entra a heurística → a poda alfa-beta dá o mesmo valor
olhando menos nós → a ordenação faz a poda funcionar → tabela e aprofundamento iterativo transformam
a economia em profundidade dentro de um limite de tempo → profundidade vira força de jogo.

---

## 1. Abertura: o problema (0:30)

**No slide:** título, o tabuleiro 6×7 e uma frase: "um agente que joga Connect Four olhando jogadas à
frente".

**Fala:**
- Projeto pessoal: um agente de Connect Four construído em camadas, do jogo no terminal até a busca
  alfa-beta com tabela de transposição e aprofundamento iterativo.
- Objetivo da apresentação: ligar cada conceito da aula a uma linha de código e a um número medido.

---

## 2. Que tipo de jogo é o Connect Four (1:00)

**Base:** material, p. 8–14 (busca adversarial, dimensões dos jogos, restrição de escopo).

**No slide:** as quatro dimensões do material, com o Connect Four classificado em cada uma:

| dimensão | Connect Four |
|---|---|
| determinístico ou estocástico | determinístico (sem dados ou cartas) |
| número de jogadores | dois, que se alternam (MAX = quem está buscando) |
| soma zero | sim: vitória de um é derrota do outro |
| informação | perfeita (o tabuleiro inteiro é visível) |

**Fala:**
- O jogo cai exatamente no escopo da aula, por isso o minimax se aplica sem adaptações.
- Diferença em relação à busca de um agente só (material, p. 6 e 9): não dá para fazer um plano
  fixo, porque o adversário escolhe metade das jogadas. O que se quer é uma **política**: para cada
  estado, uma jogada.
- No código essa política é a interface `Agent.choose_move(board) -> int`
  (`connect_four/agents.py`): todo agente, do aleatório ao alfa-beta, recebe um estado e devolve uma
  coluna.

---

## 3. Formulação do jogo → `Board` (1:15)

**Base:** material, p. 15–16 (formulação: estados, jogadores, ACTIONS, RESULT, IS_TERMINAL,
UTILITY; solução como política π: S → A).

**No slide:** tabela de correspondência entre a formulação e o código.

| formulação | no código (`connect_four/board.py`, `connect_four/search.py`) |
|---|---|
| estado *s* | `Board`: grade 6×7 + de quem é a vez (deduzido pelo número de peças) |
| ACTIONS(*s*) | `Board.legal_moves()` (`board.py:60`): colunas não cheias |
| RESULT(*s*, *a*) | `Board.play(col)` / `Board.undo()` (`board.py:83`, `board.py:96`) |
| IS_TERMINAL(*s*) | `Board.winner()` / `Board.is_full()` (`board.py:63`, `board.py:66`) |
| UTILITY(*s*, *p*) | `±(WIN_SCORE + plies restantes)` na vitória/derrota, `0` no empate (`search.py:13`, `search.py:52–57`) |
| política π | `Agent.choose_move(board)` |

**Fala:**
- RESULT não cria um tabuleiro novo: `play` muda o tabuleiro e `undo` desfaz. A busca anda pela
  árvore em profundidade fazendo e desfazendo jogadas, sem copiar estados. É o que mantém o espaço em
  O(*bm*), como o material diz para o DFS (p. 32).
- A utilidade usa ±1000 (e não ±1) porque precisa ficar acima de qualquer nota da heurística (slide 6).
  O bônus `+ depth_left` faz o agente preferir a vitória mais rápida e adiar a derrota.
- O `Board` não tem nenhuma entrada/saída: é lógica pura, o que deixa a busca e os testes simples.

---

## 4. Árvore de jogo e valor minimax (0:45)

**Base:** material, p. 17–24 (árvore de jogo, valor minimax V(*s*), estratégia ótima).

**No slide:** uma árvore pequena com níveis MAX e MIN alternados e o tamanho do problema:
- fator de ramificação *b* ≤ 7 colunas; partida de no máximo *m* = 42 lances;
- mais de 4 trilhões de posições alcançáveis.

**Fala:**
- Valor minimax: o melhor resultado que MAX garante supondo que MIN responde sempre da melhor forma
  para ele.
- Como no xadrez do material (p. 24 e 46), a árvore completa não cabe nem em tempo nem em memória.
  O jogo é resolvido, mas só com buscas muito mais pesadas que as deste projeto. Isso motiva tudo que
  vem depois.

---

## 5. Minimax no código (2:00)

**Base:** material, p. 25–32 (algoritmo, pseudocódigo `max-value`/`min-value`/`value`,
otimalidade, eficiência O(*b*^*m*)).

**No slide:** o trecho central de `minimax` (`connect_four/search.py:49–71`), reduzido:

```python
def search(depth_left):
    if board.winner() is not None: return ±(WIN_SCORE + depth_left)
    if board.is_full():            return 0
    if depth_left == 0:            return evaluate_fn(board, player)
    maximizing = board.current_player == player
    for col in board.legal_moves():
        board.play(col); score = search(depth_left - 1); board.undo()
        # MAX fica com o maior, MIN com o menor
```

**Fala (ligar cada linha ao pseudocódigo do material):**
- O material tem duas funções, `max-value` e `min-value`, e uma `value` que escolhe entre elas. Aqui é
  uma função só: a linha `maximizing = board.current_player == player` (`search.py:61`) decide se
  aquele nó é de MAX ou de MIN.
- Os três primeiros `if` são o teste terminal e o teste de corte: estado terminal devolve a
  utilidade; profundidade zero devolve a heurística (o "DFS com limite" do material, p. 50).
- Em empate entre jogadas, fica a primeira na ordem de `legal_moves()`. Esse detalhe importa no
  slide 8.
- `SearchResult(move, score, nodes, depth)`: além da jogada, a busca conta os **nós visitados**. É
  com esse contador que todas as comparações da apresentação são feitas.
- Custo: cada nível a mais multiplica os nós por ~6,6–6,8 (experimento `search_cost`). Na
  profundidade 6 são 113.852 nós e 1,8 s por jogada. É o O(*b*^*d*) do material ao vivo.
- Otimalidade (material, p. 31): o minimax é ótimo contra um oponente perfeito. Com corte de
  profundidade essa garantia acaba, assunto do próximo slide.

---

## 6. Corte de profundidade e função de avaliação (1:30)

**Base:** material, p. 44–62 (limitação de recursos, proposta de Shannon, função de avaliação,
funções lineares com características, requisitos de uma boa heurística).

**No slide:** a função `evaluate` (`connect_four/evaluate.py:42–58`) como soma ponderada, e os pesos:

| característica | peso (`Weights`, `evaluate.py:14–20`) |
|---|---:|
| janela de 4 casas com 3 peças minhas e 1 vazia | +5 |
| janela com 2 peças minhas e 2 vazias | +2 |
| janela com 3 peças do adversário e 1 vazia | −4 |
| cada peça minha na coluna central | +3 |

**Fala:**
- É exatamente a função linear do material (p. 57–58): características do estado, cada uma com uma
  contribuição separada, somadas com pesos. A "tripla aberta" do jogo da velha vira aqui a "janela de
  4 casas" do Connect Four.
- Uma janela é qualquer linha de 4 casas: 24 horizontais, 21 verticais e 24 diagonais, 69 no total,
  pré-calculadas uma vez (`evaluate.py:27–39`).
- Os pesos são parâmetros (`Weights`), não números soltos no código, para poderem ser ajustados por
  experimento (`connect_four/tune.py`, que joga candidatos contra os pesos atuais). Nenhum vizinho
  passou do limiar de 0,55, então os pesos iniciais ficaram.
- Requisitos do material (p. 62), checados no projeto:
  - ser rápida: só contagens nas 69 janelas;
  - ordenar estados como a utilidade ordenaria: janelas quase completas valem mais;
  - acompanhar as chances reais de vitória: o slide 12 mostra que mais profundidade com essa
    heurística ganha mais.
- O que foi tentado e **removido**: ameaças em linhas ímpares/pares (o "conceito avançado" do
  planejamento). Contra a heurística simples deu 0,50 / 0,53 / 0,55 nas profundidades 4 / 5 / 6
  (nada significativo) e 12–27% mais nós por jogada. Saiu por uma regra do projeto: o que não mostra
  ganho medido não fica.

---

## 7. Poda alfa-beta: a ideia (0:45)

**Base:** material, p. 34–37 e 41 (princípio da poda, definição de α e β, exemplo da AIMA).

**No slide:** a árvore de exemplo com um ramo cortado e as duas definições:
- **α**: o melhor valor que MAX já tem garantido no caminho até aqui;
- **β**: o melhor valor (o menor) que MIN já tem garantido.

**Fala:**
- Se, dentro de um nó de MIN, aparece uma resposta pior para MAX do que α, MAX nunca vai escolher
  esse nó: o resto dos filhos pode ser ignorado. O caso de MAX é simétrico.
- A promessa do material (p. 35): **o mesmo resultado do minimax**, examinando menos nós. O próximo
  slide mostra como o código cumpre (e testa) essa promessa.

---

## 8. Alfa-beta no código (2:00)

**Base:** material, p. 41–42 (algoritmo com α e β).

**No slide:** a diferença entre `alphabeta` e `minimax` (`connect_four/search.py:146–162`):

```python
def search(depth_left, alpha, beta):
    ...
    for col in moves(first):
        board.play(col); score = search(depth_left - 1, alpha, beta); board.undo()
        if score melhora best_score: best_score, best_move = score, col   # comparação estrita
        if maximizing: alpha = max(alpha, best_score)
        else:          beta  = min(beta, best_score)
        if alpha >= beta: break                                           # a poda
```

**Fala:**
- São só quatro linhas a mais que o minimax: atualizar α (nó de MAX) ou β (nó de MIN) e parar o laço
  quando `alpha >= beta`. A chamada inicial é com a janela (−∞, +∞) (`search.py:173`).
- A comparação estrita (`>` / `<`, nunca `>=`) mantém a primeira melhor jogada, como no minimax. Por
  isso, sem tabela, o alfa-beta devolve **a mesma jogada e o mesmo valor**.
- Isso não fica só na promessa: `tests/test_alphabeta.py:35` compara minimax e alfa-beta em 40
  posições aleatórias, profundidades 1 a 4, e exige jogada e valor iguais, com nós ≤ minimax. Outro
  teste (`test_alphabeta.py:85`) exige que o alfa-beta visite bem menos nós.
- Demonstração rápida (opcional, ~4 s):
  `python3 -m connect_four --red alphabeta --yellow minimax --games 10 --depth 4 --opening 4 --seed 1`.
  Com a mesma profundidade, o alfa-beta fez 229 nós e 3 ms por jogada; o minimax, 1.314 nós e 21 ms.
  O placar não é idêntico porque, com a tabela do slide 10, empates entre jogadas igualmente boas
  podem ser desfeitos de outro jeito e uma vitória forçada encerra a busca mais cedo.

---

## 9. Ordem de varredura (1:30)

**Base:** material, p. 43 (a poda depende da ordem; melhor caso O(*b*^(*d*/2)), como trocar *b* por
√*b*).

**No slide:** a ordem das colunas `3, 2, 4, 1, 5, 0, 6` (`CENTER_ORDER`, `connect_four/board.py:14`)
e a tabela de fator por nível:

| busca | nós ×/nível (profundidades 4–8) |
|---|---:|
| minimax | 6,6–6,8 |
| alfa-beta com ordenação pelo centro | 3,2–3,9 |
| ideal teórico (√7) | ≈ 2,6 |
| aprofundamento iterativo + tabela (o agente) | 2,0–2,9 |

**Fala:**
- A poda só corta depois que uma jogada boa já foi vista. Quanto antes a melhor jogada aparece, mais
  se corta.
- No Connect Four as colunas do centro participam de mais linhas de 4 e costumam ser as melhores.
  Por isso `Board.legal_moves()` já devolve as colunas do centro para fora (`board.py:60`): a
  ordenação sai de graça para qualquer busca.
- Medido: sozinha, a ordenação divide os nós do alfa-beta por 1,8–2,3×. O parâmetro
  `ordered=False` existe só para medir isso (tenta da esquerda para a direita).
- Leitura da tabela: o alfa-beta com ordenação fica entre o minimax (*b* ≈ 7) e o ideal (√*b* ≈ 2,6).
  O agente final chega perto do "ideal" e às vezes fica abaixo dele, porque a tabela de transposição
  também evita repetir posições, algo que a conta do material não considera.

---

## 10. Além do material: tabela de transposição e aprofundamento iterativo (1:15)

**Base:** extensões das ideias do material: limite de tempo para decidir (p. 8) e importância da
profundidade (p. 54–56).

**No slide:** dois blocos.
- **Tabela de transposição** (`search.py:129–144` e `163–170`): a mesma posição aparece por ordens de
  lances diferentes. Guarda-se, pela chave exata `Board.key()` (`board.py:41`, um bit por casa para
  cada jogador), o valor, se ele é exato ou um limite (`EXACT`, `LOWER`, `UPPER`) e a melhor jogada.
- **Aprofundamento iterativo** (`iterative_deepening`, `search.py:177–217`): alfa-beta na
  profundidade 1, depois 2, 3... até o tempo acabar. Joga o melhor lance da última profundidade
  completa.

**Fala:**
- Por que o valor guardado só é reaproveitado na mesma profundidade restante: assim o resultado
  continua sendo exatamente o do minimax (testado em `test_alphabeta.py:99`). A melhor jogada
  guardada, de qualquer profundidade, é tentada primeiro: é ela que melhora a ordenação.
- O aprofundamento parece desperdício (refaz os níveis de cima), mas cada passada deixa na tabela a
  melhor jogada de cada posição, e a passada seguinte começa por ela. Resultado contraintuitivo:
  chegar à profundidade 8 passando por 1…7 custa 10.555 nós, contra 56.864 de uma busca direta na
  profundidade 8 (5,4× menos).
- Isso resolve a restrição de tempo do material: a profundidade 1 sempre termina, então sempre há uma
  jogada válida, e o agente usa todo o tempo que tiver (`--time S`).
- No código, o agente é só isso: `AlphaBetaAgent._search` chama `iterative_deepening`
  (`connect_four/agents.py:154`).

---

## 11. Resultado 1: quanto a busca economiza (1:00)

**No slide:** o gráfico `docs/report/figures/search_cost.svg` (nós por busca × profundidade, escala
log) e três linhas da tabela do experimento `search_cost` (20 posições de meio de jogo, semente 500):

| profundidade | minimax | alfa-beta com ordenação | aprofundamento + tabela |
|---:|---:|---:|---:|
| 4 | 2.607 nós · 41 ms | 386 · 5,1 ms | 325 · 4,4 ms |
| 6 | 113.852 · 1,8 s | 4.851 · 61 ms | 2.097 · 26 ms |
| 8 | — | 56.864 · 692 ms | 10.555 · 123 ms |

**Fala:**
- Na escala log, cada reta é crescimento exponencial, e a inclinação é o fator por nível do slide 9.
- Na profundidade 6: de 1,8 s (minimax) para 26 ms (o agente), com o mesmo valor. A economia é de
  dezenas de vezes, e a mensagem que se repete em todas as medições é a ordem de grandeza (os fatores
  exatos variam com o conjunto de posições).
- Reprodutível: `python3 -m connect_four.experiments --only search_cost`.

---

## 12. Resultado 2: profundidade é força (1:00)

**Base:** material, p. 54–56 (quanto mais fundo, menos importa a imperfeição da heurística; exemplo
do xadrez com 10 mil nós/s chegando à profundidade 8).

**No slide:** o mapa de calor `docs/report/figures/depth_ladder.svg` e a pontuação contra o campo
(todos contra todos, 40 partidas por par, 4 lances de abertura aleatórios):

| jogador | random | greedy | ab1 | ab2 | ab3 | ab4 | ab5 | ab6 | ab7 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| pontuação | 0,02 | 0,21 | 0,25 | 0,49 | 0,61 | 0,67 | 0,69 | 0,76 | 0,81 |

**Fala:**
- Cada nível a mais melhora a pontuação, sem exceção, com a mesma heurística: é a afirmação do
  material medida.
- Com tempo em vez de profundidade fixa (experimento `depth_vs_time`): o agente examina de 80 a 86 mil
  nós por segundo e ganha cerca de um nível cada vez que o tempo dobra. Com 1 s por jogada chega, em
  média, a quase 11 níveis.
- Comparando com o exemplo do material: lá, 10 mil nós/s e poda alfa-beta levam o xadrez à
  profundidade 8. Aqui, com *b* ≤ 7 e a tabela, Python puro passa disso em 1 s.

---

## 13. Conclusão (0:30)

**No slide:** a escada de técnicas, cada uma com o seu ganho:

minimax (correto, ×6,7 por nível) → corte + heurística (decisão em tempo finito) → alfa-beta (mesmo
valor, muito menos nós) → ordenação pelo centro (1,8–2,3× menos nós) → tabela + aprofundamento
(5,4× na profundidade 8, sempre com uma jogada pronta) → profundidade vira força (0,25 → 0,81).

**Fala:**
- Todo o trabalho foi fazer a **mesma** busca custar menos, e cada ganho foi medido e testado contra
  o minimax.
- Para jogar contra o agente: `python3 -m connect_four --red human --yellow alphabeta --time 1`.

---

## Reserva: perguntas prováveis

- **Por que o alfa-beta dá o mesmo resultado do minimax?** Só corta ramos que não podem mudar o
  valor da raiz; a comparação estrita mantém a mesma jogada. Testado em `test_alphabeta.py:35`.
- **Por que a tabela não reaproveita valores de buscas mais fundas?** Economizaria mais nós, mas o
  valor deixaria de ser o do minimax naquela profundidade e não daria mais para validar a busca
  contra ele.
- **E se o adversário não jogar o melhor?** (material, p. 31) O minimax continua escolhendo a jogada
  mais segura; pode deixar de aproveitar um erro do adversário, mas nunca conta com um.
- **Por que Python puro, sem bitboards na busca?** Simplicidade. A chave de posição já usa bits
  (`Board.key()`), mas a grade 6×7 continua sendo a representação principal; os ganhos da busca vieram
  do algoritmo, não da linguagem.
- **O agente é perfeito?** Não. O jogo é resolvido (o primeiro jogador vence começando pela coluna
  central), mas isso exige buscas muito mais pesadas. A busca foi validada contra o minimax, não
  contra um solver exato.

## Material para montar os slides

- Figuras: `docs/report/figures/search_cost.svg`, `depth_ladder.svg`, `depth_vs_time.svg`
  (`.venv/bin/python -m connect_four.charts` redesenha).
- Números completos e o texto de cada experimento: `docs/report/README.md`.
- Árvores de exemplo do minimax e da poda: material, p. 27 e 37 (figuras da AIMA, 4ª ed., cap. 6).
