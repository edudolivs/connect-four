# Connect Four com busca adversarial — relatório

Projeto pessoal: um agente de Connect Four (Lig 4) construído em camadas, de um jogo de terminal até
uma busca alfa-beta com tabela de transposição e aprofundamento iterativo. Este relatório resume o
que cada técnica rende, medido por experimentos que estão no repositório e podem ser refeitos com um
comando.

Os números das três medições abaixo vêm dos arquivos em [`data/`](data/) (parâmetros, sementes e
resultados) e os gráficos de [`figures/`](figures/) são desenhados a partir deles. As comparações
com etapas anteriores citam as specs dessas etapas, e as poucas medições avulsas trazem o comando que
as reproduz. Máquina: Mac com Apple Silicon
(`macOS-27.2.1-arm64`), Python 3.13.7, um núcleo (o código é Python puro, sem paralelismo).

## O problema

Connect Four tem um tabuleiro de 7 colunas por 6 linhas. Cada jogador solta uma peça numa coluna, que
cai até a posição livre mais baixa; vence quem alinhar quatro peças na horizontal, vertical ou
diagonal. São no máximo 7 jogadas possíveis por vez e 42 lances por partida, mas o número de posições
alcançáveis passa de 4 trilhões. O jogo é resolvido (o primeiro jogador vence começando pela coluna
central), mas só com buscas muito mais pesadas que as deste projeto.

A ideia de um agente de busca adversarial é simples: olhar algumas jogadas à frente (cada jogada de
um dos lados é um *ply*, ou "nível"), supondo que o adversário sempre responde da melhor forma para
ele, e avaliar as posições na fronteira com uma **heurística**: uma nota que estima quem está melhor
sem jogar até o fim. Quanto mais fundo a busca, melhor o agente, e mais caro cada lance. Quase todo
o trabalho do projeto é fazer a mesma busca custar menos.

A heurística (`connect_four/evaluate.py`) conta janelas de 4 casas com 2 ou 3 peças de um jogador e
nenhuma do outro, dá um bônus para a coluna central e penaliza as ameaças do adversário. Vitória vale
±1000, acima de qualquer nota heurística.

## Os agentes

| agente | como escolhe o lance |
|---|---|
| `random` | uma coluna livre ao acaso |
| `greedy` | ganha se puder; senão bloqueia a vitória imediata do adversário; senão evita dar a ele uma vitória na casa de cima; senão ao acaso |
| `minimax` | busca completa até a profundidade *d*, heurística nas folhas |
| `alphabeta` | o mesmo resultado do minimax, com poda, ordenação, tabela de transposição e aprofundamento iterativo; profundidade fixa ou limite de tempo por lance |

## Custo da busca

O **minimax** examina todas as continuações até a profundidade escolhida: com ~7 lances por posição,
cada nível a mais multiplica o trabalho por quase 7. A **poda alfa-beta** chega ao mesmo valor sem
olhar ramos que não podem mudar a decisão: assim que uma resposta do adversário mostra que um lance
é pior que outro já analisado, o resto desse lance é ignorado. Ela poda mais quando os melhores
lances são examinados primeiro, então a **ordenação** tenta as colunas do centro antes (no Connect
Four elas costumam ser as melhores). A **tabela de transposição** guarda posições já avaliadas, que
aparecem de novo por outra ordem de lances. O **aprofundamento iterativo** busca na profundidade 1,
depois 2, 3..., reaproveitando a tabela: cada passada deixa os melhores lances anotados para ordenar
a seguinte, e com isso chegar à profundidade 8 passando por todas as anteriores sai mais barato que
uma única busca direta na profundidade 8.

Experimento `search_cost`: 20 posições de meio de jogo (8 a 14 lances jogados, semente 500), cada uma
conferida para não ter vitória forçada em até 8 níveis. Média de nós (posições examinadas) e tempo
por busca:

| profundidade | minimax | alfa-beta sem ordenação | alfa-beta com ordenação | aprofundamento + tabela (o agente) |
|---:|---:|---:|---:|---:|
| 4 | 2.607 nós · 41 ms | 679 · 9,8 ms | 386 · 5,1 ms | 325 · 4,4 ms |
| 5 | 17.344 · 276 ms | 2.939 · 42 ms | 1.506 · 20 ms | 933 · 12 ms |
| 6 | 113.852 · 1,8 s | 10.236 · 142 ms | 4.851 · 61 ms | 2.097 · 26 ms |
| 7 | — | 40.519 · 557 ms | 17.375 · 223 ms | 5.250 · 66 ms |
| 8 | — | — | 56.864 · 692 ms | 10.555 · 123 ms |

![Nós por busca em função da profundidade, escala logarítmica](figures/search_cost.svg)

Na escala logarítmica, uma reta é crescimento exponencial, e a inclinação é o fator por nível:

- **Minimax:** ×6,6–6,8 por nível. Na profundidade 6 já leva 1,8 s por lance.
- **Alfa-beta com ordenação:** ×3,2–3,9 por nível. 23× menos nós que o minimax na profundidade 6
  (61 ms em vez de 1,8 s), e a mesma resposta (há testes que conferem isso).
- **Ordenação pelo centro:** sozinha divide os nós do alfa-beta por 1,8–2,3×.
- **Aprofundamento + tabela:** ×2,0–2,9 por nível a partir da profundidade 4 (2,9 de 4 para 5; 2,0–2,5 daí em diante). Na profundidade 8,
  5,4× menos nós que o alfa-beta simples (123 ms em vez de 692 ms).

Os ganhos variam bastante de um conjunto de posições para outro. As etapas anteriores mediram 33×
(alfa-beta contra minimax, profundidade 6, etapa 4) e 11,8× (aprofundamento contra alfa-beta,
profundidade 8, etapa 6). O minimax e o agente custam parecido aqui e lá (minimax: 114 mil nós aqui,
106 mil na etapa 4; agente: 10,6 mil aqui, 8,7 mil na etapa 6); o que oscila é o alfa-beta simples,
e as duas diferenças apontam em sentidos opostos. Na profundidade 6 ele precisa aqui de mais nós que
na etapa 4 (4.851 contra 3.182), por isso a razão cai para 23×; na profundidade 8 precisa de menos
que na etapa 6 (57 mil contra 103 mil), por isso a razão cai para 5,4×. As próprias etapas 4 e 6
discordam entre si no alfa-beta simples por 2,5–3,5× (3.182 contra 7.920 nós na profundidade 6,
29.634 contra 102.894 na profundidade 8). As 20 posições deste relatório, conferidas sem resultado
forçado, são a medição mais confiável; a mensagem que se mantém em todas é a ordem de grandeza:
dezenas de vezes menos nós que o minimax, e várias vezes menos com aprofundamento e tabela.

## Força por profundidade

O custo cresce com a profundidade; e a força? Experimento `depth_ladder`: todos contra todos entre
`random`, `greedy` e alfa-beta com profundidade fixa de 1 a 7 (`ab1`…`ab7`). 40 partidas por par
(36 pares, 1.440 partidas), cada uma começando de 4 lances aleatórios, jogada uma vez com cada lado
começando (sementes 700 a 735, uma por par). Pontuação = (vitórias + empates/2) / partidas.

![Mapa de calor das pontuações de cada jogador contra cada adversário](figures/depth_ladder.svg)

Cada célula é a pontuação do jogador da linha contra o da coluna. A pontuação contra o campo é a
média da linha:

| jogador | pontuação contra o campo | tempo por lance | nós por lance |
|---|---:|---:|---:|
| random | 0,019 | < 0,01 ms | |
| greedy | 0,206 | 0,06 ms | |
| ab1 | 0,250 | 0,13 ms | 7 |
| ab2 | 0,489 | 0,41 ms | 28 |
| ab3 | 0,611 | 1,4 ms | 98 |
| ab4 | 0,666 | 3,2 ms | 245 |
| ab5 | 0,686 | 8,4 ms | 643 |
| ab6 | 0,759 | 17 ms | 1.396 |
| ab7 | 0,814 | 39 ms | 3.137 |

- Cada nível a mais melhora a pontuação contra o campo, sem exceção, e custa de 2 a 3,5× mais tempo
  por lance.
- `ab1` olha só o próprio lance: vê as vitórias imediatas, mas não a resposta do adversário. Empata
  com o `greedy` (0,475 contra 0,525). Com 2 níveis já vence o `greedy` por 0,90.
- Contra o vizinho de um nível abaixo, o mais fundo marca de 0,51 (`ab4`–`ab3`) a 0,70 (`ab2`–`ab1`).
  Com 40 partidas, cada uma dessas pontuações tem incerteza de cerca de ±0,08, então diferenças entre
  pares vizinhos isolados não dizem muito; a tendência do conjunto é clara.
- `random` ganhou 1 de 40 partidas contra `ab7`. Não é um erro da busca: com a abertura sorteada
  (colunas 3, 6, 2, 6, contando de 1), o `random`, de vermelho, tinha duas peças lado a lado na linha
  de baixo e completou três com casas livres nas duas pontas; o `ab7` não teve como bloquear as duas.
  Quatro lances aleatórios às vezes já decidem a partida, e por isso cada abertura é jogada uma vez
  com cada lado.

## Profundidade por tempo

Contra uma pessoa, faz mais sentido dar ao agente um tempo por lance do que uma profundidade fixa: o
aprofundamento iterativo vai descendo até o tempo acabar e joga o melhor lance da última profundidade
completa. Experimento `depth_vs_time`: as mesmas condições do `search_cost` (outras 20 posições de
meio de jogo, semente 600), com orçamentos de 0,05 a 1 s por lance.

![Profundidade alcançada pelo alfa-beta em função do tempo por lance](figures/depth_vs_time.svg)

| tempo por lance | profundidade alcançada | nós |
|---:|---:|---:|
| 0,05 s | 6,40 | 4.015 |
| 0,1 s | 7,20 | 8.170 |
| 0,2 s | 8,15 | 16.738 |
| 0,5 s | 9,60 | 41.789 |
| 1 s | 10,85 | 86.421 |

O alfa-beta examina de 80 a 86 mil nós por segundo e ganha cerca de um nível de profundidade cada
vez que o tempo dobra, o que bate com o fator de ~2–2,5 por nível do aprofundamento (da profundidade 5 em diante) no
`search_cost`. Com 1 s por lance ele enxerga quase 11 lances à frente. Um cuidado: as posições foram conferidas sem resultado forçado só até 8
níveis; com 0,5–1 s a busca às vezes encontra uma vitória ou derrota forçada mais funda e para antes,
o que puxa a média de profundidade um pouco para baixo.

## O que foi tentado e removido

Na etapa 5 a heurística ganhou **ameaças por paridade de linha**: casas vazias que completariam
quatro, separadas em linhas ímpares e pares. Em finais apertados isso importa (o primeiro jogador
tende a ficar com as ameaças em linhas ímpares, o segundo com as pares). Ela foi implementada,
ajustada e medida contra a heurística simples, com alfa-beta e aberturas aleatórias (semente 2000):

| profundidade | partidas | pontuação com ameaças | nós por lance (ameaças / simples) |
|---:|---:|---:|---:|
| 4 | 400 | 0,504 ± 0,025 | 278 / 247 |
| 5 | 400 | 0,526 ± 0,025 | 1.057 / 891 |
| 6 | 200 | 0,550 ± 0,035 | 2.944 / 2.321 |

Nenhum ganho significativo e 12–27% mais nós por lance; foi removida. O projeto trata simplicidade
como requisito: o que não mostra ganho claro medido sai do código, e a ideia fica documentada em
[`docs/superpowers/specs/2026-11-29-heuristic-design.md`](../superpowers/specs/2026-11-29-heuristic-design.md).
Ficaram dessa etapa as aberturas aleatórias (sem elas, dois agentes determinísticos repetem sempre as
mesmas duas partidas) e o script de ajuste de pesos `connect_four/tune.py` (nenhum peso vizinho passou
do limiar de 0,55 contra os iniciais).

## Limitações

- Os experimentos com tempo dependem da máquina: em outra máquina o alfa-beta chega a outras
  profundidades. Os de profundidade fixa (`search_cost` em nós, `depth_ladder`) se repetem exatamente
  a partir das sementes.
- 40 partidas por par na escada de profundidade dão incerteza de cerca de ±0,08 por confronto.
- A busca foi validada contra o minimax (mesmos valores em posições aleatórias), não contra um
  solver exato como o de Pascal Pons.

## Como reproduzir

```bash
python3 -m connect_four.experiments                  # refaz docs/report/data (~9 min; --only NOME para um só)
python3 -m venv .venv && .venv/bin/pip install -r requirements-report.txt   # matplotlib, uma vez
.venv/bin/python -m connect_four.charts              # redesenha docs/report/figures a partir do JSON
```

Os experimentos usam só a biblioteca padrão; o matplotlib só é necessário para os gráficos. Para
jogar contra o agente:
`python3 -m connect_four --red human --yellow alphabeta --time 1`.
