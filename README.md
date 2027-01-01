<div align="center">

<img src="icones/icone-512.png" width="150" alt="Seadevil Chess icon: a white marble horse with a gold bridle">

# Seadevil Chess

**The chess you play, studied in depth.**

A personal chess studio for Linux. It analyses your games, shows where you win and lose points,<br>trains what is missing and keeps the history. On your own computer, with no account and no ads.

[**Download**](https://github.com/DiegoRibeirodeSouza/seadevil-chess/releases/latest) · [Leia em português](README.pt-BR.md) · [User guide](docs/MANUAL.en.md) · [What's new](CHANGELOG.md) · [Credits](docs/TERCEIROS.md)

</div>

![Analysing Kasparov x Topalov, 1999, with the Baroque pieces](docs/img/en/analise.webp)

Seadevil Chess is a program by **Diego Ribeiro de Souza**. Most chess programs tell you the best move. This one also asks what you would play, compares it with what you have played before, and brings it back a month later.

> **In English and Portuguese.** The official language is Brazilian Portuguese, so the program opens in it. To switch, use the menu **Configurações → English version**. Menus, reports, opening names, notation and the AI teacher all follow.

## Start with one position

![Home: one position, and the answers side by side](docs/img/en/inicio.webp)

Home shows one position, preferably from your own games. There is no clock and no hint. You move, and only then do the answers appear side by side: your move, what you played before, a master's move when there is one, and the engine's. Write a sentence about the idea. The position returns in 7, 30 and 90 days.

## Know your own chess

![Statistics: a player's summary](docs/img/en/estatisticas.webp)

Five tabs read all your games: **Summary**, **X-ray**, **Moves**, **Openings** and **Habits**.

- Rating over time, quality in each phase, advantages wasted and bad positions you saved.
- A map of the squares where your pieces land, and of those where they go wrong.
- How often you find the engine's move, what your style is, and when you play best.
- Always next to your opponents, in the same games. What may be chance is never called a conclusion.

| | |
|:-:|:-:|
| ![X-ray: advantage, strengths and weaknesses](docs/img/en/raio-x.webp) | ![Moves: the map of your pieces on the board](docs/img/en/lances.webp) |
| **X-ray**: what you do with an advantage | **Moves**: where your pieces go |

## How much of chess have you played?

![The small board shows the moves of an opening](docs/img/en/abertura.webp)

An album of more than 120 opening families shows which ones you know. Click a name and a small board plays its moves. Pick a variation, see how often you have played it, and open the line for analysis. The x-ray of each opening tells at which move your position tends to go wrong.

## A teacher who knows your games

![A training plan proposed by the teacher](docs/img/en/plano.webp)

Optional, AI-based, using your own Claude or Codex account.

- **Sees the board** and checks the evaluations it gives you with the engine.
- **Reads your statistics**, opens the chart it is talking about, and proposes a training plan with the reason for each step.
- **Presents a whole game** in scenes, with arrows, painted squares and questions.
- **Plays a lesson game** with you, commenting on the moves.

The explanations come from the AI and can be wrong. The numbers come from the engine.

## The chess player's diary

![The diary, with a note and its position](docs/img/en/diario.webp)

A notebook by day, with boards inside. What you played and trained goes in on its own, and the teacher's lessons are kept there. You decide whether it may read the diary. It never reads private notes.

## Analyse

- Stockfish or any UCI engine. The first arrows show up in about a tenth of a second and deepen while you look.
- A report with accuracy, brilliant moves, mistakes and the point where the game turned. Evaluated games are kept.
- Guided review, which asks before it tells. Threats, variations, comments and PGN.
- Deeper analysis, with several engines sharing the work.

![Game report](docs/img/en/relatorio.webp)

## Train

- Your own mistakes, brought back at the right time by spaced repetition (FSRS).
- A repertoire built from the openings you already play, checked by the engine.
- 100,000 tactics, a timed race, coordinates and basic endgames, from the queen mate to Lucena and Philidor.

## Play

- **Against the computer**: choose the engine and its strength, from 400 to 3200, or Maia, which plays human-like moves.
- **On Lichess**: with chat, premoves and rematches.
- **With a friend, through a link**, live or by correspondence. The friend needs no account and installs nothing. You can host [your own invite server](docs/CONVITES.md).
- **Crazyhouse**, with Fairy-Stockfish and CrazyAra.

> **Fair play.** While you play another person, the engine, the databases, the tables and the teacher are locked in every tab.

![Crazyhouse: captured pieces wait in the pockets and can be dropped](docs/img/en/crazyhouse.webp)

## Collect

- Your Lichess and Chess.com games, broadcasts, grandmaster games, engine games and your own PGN files.
- An opening explorer over your own databases, and Syzygy endgame tables.
- Engine duels and tournaments.
- Daily backups, and one file that carries everything to another computer.

## A board worth looking at

![The same game on the 3D board](docs/img/en/tres-analise.webp)

Turn, tilt and zoom with the mouse or the navigation cube. The analysis, the arrows and the grades follow along.

| | | |
|:-:|:-:|:-:|
| ![Baroque](docs/img/3d-barroco.webp) | ![Vivo](docs/img/3d-vivo.webp) | ![Steam](docs/img/3d-vapor.webp) |
| **Barroco** | **Vivo** | **Vapor** |
| ![Marble](docs/img/3d-marmore.webp) | ![Fibonacci](docs/img/3d-fibonacci.webp) | ![Bronze](docs/img/3d-bronze.webp) |
| **Mármore** | **Fibonacci** | **Bronze** |

There are 52 piece sets, 37 of them made for this program and 17 also in 3D, and 12 board colours, in light or dark.

![Barroco, Egito, Porcelana, Fossa, Sertão and Vapor](docs/img/conjuntos.webp)

For those who prefer clean drawings: Regente, Salão and Sahne, on top, and three sets born in chess books, AlphaDia, SkakNew and MPchess.

![Regente, Salão, Sahne, AlphaDia, SkakNew and MPchess](docs/img/conjuntos-novos.webp)

Prefer the classic look? The Cburnett pieces are here, flat and in a 3D version made for this program.

| | |
|:-:|:-:|
| ![Cburnett pieces with the engine's arrows](docs/img/en/cburnett.webp) | ![Cburnett pieces in 3D](docs/img/en/cburnett-3d.webp) |

## Install

On Debian, Ubuntu and similar systems, download the `.deb` from the [latest release](https://github.com/DiegoRibeirodeSouza/seadevil-chess/releases/latest) and run:

```sh
sudo apt install ./seadevil-chess_0.51_all.deb
```

It needs Python 3.11 or newer and a current browser. Chrome or Chromium gives it a window of its own. Stockfish is recommended, and stronger builds can be downloaded from inside the program.

It is developed and tested on Debian 13. Other systems may work but have not been tested.

### Run from source

```sh
git clone https://github.com/DiegoRibeirodeSouza/seadevil-chess
cd seadevil-chess
python3 build.py
python3 gambito.py --janela
```

There is nothing to compile and nothing to install with pip or npm: the program is Python's standard library plus one self-contained HTML page. Internally it still answers to its first name, *Gambito*.

## Your data stays with you

Games, training and settings live in `~/.local/share/gambito`. The program listens only on your own computer. It goes online when you ask for it: to download games or engines, look up a tablebase, play, or talk to the AI teacher. Whatever the teacher looks up, such as the position and your statistics, goes to the company behind the account you chose.

In the personal screens pictured on this page, the player is Mikhail Tal, with games from PGN Mentor.

## Contributing

Bug reports and ideas are welcome in [Issues](https://github.com/DiegoRibeirodeSouza/seadevil-chess/issues), in English or Portuguese. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

Copyright © 2026 Diego Ribeiro de Souza. Free software under the [GNU GPL, version 3 or later](LICENSE), with no warranty. Third-party pieces, fonts, icons and libraries keep their own licences, all listed in the [credits](docs/TERCEIROS.md). Developed with the help of Claude and Codex.

Not affiliated with Lichess, Chess.com or Stockfish.
