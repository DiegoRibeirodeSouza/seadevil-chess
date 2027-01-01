<div align="center">

<img src="icones/icone-512.png" width="150" alt="Ícone do Seadevil Chess: um cavalo de mármore branco com cabresto dourado">

# Seadevil Chess

**O xadrez que você joga, estudado a fundo.**

Um estúdio pessoal de xadrez para Linux. Ele analisa as suas partidas, mostra onde você ganha e perde pontos,<br>treina o que falta e guarda a história. No seu computador, sem conta e sem anúncio.

[**Baixar**](https://github.com/DiegoRibeirodeSouza/seadevil-chess/releases/latest) · [Read in English](README.md) · [Manual](docs/MANUAL.md) · [Novidades](CHANGELOG.md) · [Créditos](docs/TERCEIROS.md)

</div>

![Análise de Kasparov x Topalov, 1999, com as peças Barroco](docs/img/analise.webp)

O Seadevil Chess é um programa de **Diego Ribeiro de Souza**. A maioria dos programas de xadrez responde qual era o melhor lance. Este também pergunta o que você faria, compara com o que você já fez e lembra disso daqui a um mês.

O português do Brasil é o idioma oficial. A versão em inglês vem no mesmo programa, em **Configurações → English version**.

## Comece por uma posição

![O Início: uma posição, e as respostas lado a lado](docs/img/inicio.webp)

O Início mostra uma posição, de preferência tirada das suas partidas. Não há relógio nem dica. Você joga, e só então aparecem lado a lado o seu lance, o que você jogou antes, o de um mestre, quando houver, e o do motor. Escreva uma frase sobre a ideia. A posição volta em 7, 30 e 90 dias.

## Conheça o seu xadrez

![Estatísticas: o resumo de um jogador](docs/img/estatisticas.webp)

Cinco abas leem todas as suas partidas: **Resumo**, **Raio-x**, **Lances**, **Aberturas** e **Hábitos**.

- Rating ao longo do tempo, qualidade em cada fase, vantagens desperdiçadas e posições ruins que você salvou.
- Um mapa das casas em que as suas peças param e das casas em que elas erram.
- Com que frequência você joga o lance do motor, qual é o seu estilo e em que horários rende mais.
- Tudo ao lado dos seus adversários, nas mesmas partidas. O que pode ser acaso não é chamado de conclusão.

| | |
|:-:|:-:|
| ![Raio-x: a vantagem e os pontos fortes e fracos](docs/img/raio-x.webp) | ![Lances: o mapa das peças no tabuleiro](docs/img/lances.webp) |
| **Raio-x**: o que você faz com a vantagem | **Lances**: por onde as suas peças andam |

## Quanto do xadrez você já jogou?

![O minitabuleiro mostra os lances de uma abertura](docs/img/abertura.webp)

Um álbum com mais de 120 famílias de aberturas mostra quais você conhece. Clique em um nome, e um tabuleiro pequeno passa os lances. Escolha uma variante, veja quantas vezes a jogou e abra a linha na análise. O raio-x de cada abertura diz em que lance a sua posição costuma desandar.

## Um professor que conhece as suas partidas

![Um plano de treino proposto pelo professor](docs/img/plano.webp)

Opcional, por inteligência artificial, com a sua conta do Claude ou do Codex.

- **Vê o tabuleiro** e confere com o motor as avaliações que apresenta.
- **Lê as suas estatísticas**, abre o gráfico de que está falando e propõe um plano de treino com o motivo de cada passo.
- **Apresenta uma partida inteira** em cenas, com setas, casas pintadas e perguntas.
- **Joga uma partida-aula** com você, comentando os lances.

As explicações são da IA e podem errar. As contas são do motor.

## O diário do enxadrista

![O diário, com uma anotação e a posição dela](docs/img/diario.webp)

Um caderno por dia, com tabuleiros dentro. O que você jogou e treinou entra sozinho, e as aulas do professor ficam guardadas. Você decide se ele pode ler. O que for particular, ele nunca lê.

## Analisar

- Stockfish ou qualquer motor UCI. As primeiras setas aparecem em cerca de um décimo de segundo e se aprofundam enquanto você olha.
- Relatório com precisão, lances brilhantes, erros e o ponto em que a partida mudou. A partida avaliada fica guardada.
- Revisão guiada, que pergunta antes de contar. Ameaças, variantes, comentários e PGN.
- Análise mais funda, com vários motores dividindo o trabalho.

![Relatório da partida](docs/img/relatorio.webp)

## Treinar

- Os seus próprios erros, que voltam na hora certa por repetição espaçada (FSRS).
- Repertório montado com as aberturas que você já joga e conferido pelo motor.
- 100 mil táticas, corrida contra o relógio, coordenadas e finais básicos, de mate de dama a Lucena e Philidor.

## Jogar

- **Contra o computador**: escolha o motor e a força, de 400 a 3200, ou o Maia, que joga lances parecidos com os de gente.
- **No Lichess**: com conversa, lance antecipado e revanche.
- **Com um amigo, por um link**, ao vivo ou por correspondência. O amigo não precisa de conta nem instala nada. Você pode montar o [seu servidor de convites](docs/CONVITES.md).
- **Crazyhouse**, com Fairy-Stockfish e CrazyAra.

> **Jogo limpo.** Enquanto você joga com outra pessoa, o motor, as bases, as tabelas e o professor ficam travados em todas as abas.

![Crazyhouse: as peças capturadas esperam na reserva e podem voltar](docs/img/crazyhouse.webp)

## Guardar

- As suas partidas do Lichess e do Chess.com, torneios transmitidos, partidas de grandes mestres, partidas entre motores e os seus arquivos PGN.
- Consulta de aberturas nas suas bases e tabelas de finais Syzygy.
- Duelos e torneios entre motores.
- Cópias de segurança diárias e um arquivo único que leva tudo para outro computador.

## Um tabuleiro bonito de olhar

![A mesma partida no tabuleiro 3D](docs/img/tres-analise.webp)

Gire, incline e aproxime com o mouse ou com o cubo de navegação. A análise, as setas e as notas acompanham.

| | | |
|:-:|:-:|:-:|
| ![Barroco](docs/img/3d-barroco.webp) | ![Vivo](docs/img/3d-vivo.webp) | ![Vapor](docs/img/3d-vapor.webp) |
| **Barroco** | **Vivo** | **Vapor** |
| ![Mármore](docs/img/3d-marmore.webp) | ![Fibonacci](docs/img/3d-fibonacci.webp) | ![Bronze](docs/img/3d-bronze.webp) |
| **Mármore** | **Fibonacci** | **Bronze** |

São 52 conjuntos de peças: 37 feitos para este programa e 17 também em 3D. Há 12 paletas de tabuleiro, no claro ou no escuro.

![Barroco, Egito, Porcelana, Fossa, Sertão e Vapor](docs/img/conjuntos.webp)

Para quem prefere desenhos limpos: Regente, Salão e Sahne, em cima, e três conjuntos nascidos dos livros de xadrez, AlphaDia, SkakNew e MPchess.

![Regente, Salão, Sahne, AlphaDia, SkakNew e MPchess](docs/img/conjuntos-novos.webp)

Prefere o clássico? As peças Cburnett estão aqui, no plano e numa versão 3D feita para este programa.

| | |
|:-:|:-:|
| ![Peças Cburnett com as setas do motor](docs/img/cburnett.webp) | ![Peças Cburnett em 3D](docs/img/cburnett-3d.webp) |

## Instalar

No Debian, no Ubuntu e em sistemas parecidos, baixe o `.deb` da [versão mais nova](https://github.com/DiegoRibeirodeSouza/seadevil-chess/releases/latest) e rode:

```sh
sudo apt install ./seadevil-chess_0.51_all.deb
```

Precisa do Python 3.11 ou mais novo e de um navegador atual. Com o Chrome ou o Chromium, ele abre em janela própria. O Stockfish é recomendado, e versões mais fortes podem ser baixadas por dentro do programa.

Ele é feito e testado no Debian 13. Outros sistemas podem funcionar, mas não foram testados.

### Rodar pelo código

```sh
git clone https://github.com/DiegoRibeirodeSouza/seadevil-chess
cd seadevil-chess
python3 build.py
python3 gambito.py --janela
```

Não há nada para compilar nem para instalar com pip ou npm: o programa é a biblioteca padrão do Python mais uma página HTML autônoma. Por dentro, ele ainda atende pelo primeiro nome, *Gambito*.

## Os seus dados ficam com você

Partidas, treino e ajustes ficam em `~/.local/share/gambito`. O programa só atende no seu próprio computador. Ele usa a internet quando você pede: para baixar partidas ou motores, consultar uma tabela de finais, jogar ou falar com o professor. O que o professor consulta, como a posição e as suas estatísticas, vai para a empresa da conta que você escolheu.

Nas fotos das telas pessoais desta página, o jogador é Mikhail Tal, com partidas do PGN Mentor.

## Participar

Avisos de erro e ideias são bem-vindos em [Issues](https://github.com/DiegoRibeirodeSouza/seadevil-chess/issues). Veja [CONTRIBUTING.md](CONTRIBUTING.md).

## Licença

Copyright © 2026 Diego Ribeiro de Souza. Software livre, sob a [GNU GPL, versão 3 ou posterior](LICENSE), sem garantia. Peças, letras, ícones e bibliotecas de outros autores conservam as próprias licenças, todas nos [créditos](docs/TERCEIROS.md). Desenvolvido com o auxílio do Claude e do Codex.

Sem ligação com o Lichess, o Chess.com ou o Stockfish.
