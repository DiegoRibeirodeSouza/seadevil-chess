<div align="center">

<img src="icones/icone-512.png" width="150" alt="Seadevil Chess icon: a white marble horse with a gold bridle">

# Seadevil Chess

**A complete chess study desk for Linux: analyse, train, play and collect, in one fast window.**

[Download](https://github.com/DiegoRibeirodeSouza/seadevil-chess/releases/latest) · [Leia em português](README.pt-BR.md) · [User guide](docs/MANUAL.en.md) · [Credits](docs/TERCEIROS.md)

</div>

![Analysing Kasparov x Topalov, 1999, with the Baroque pieces](docs/img/en/analise.webp)

Seadevil Chess is a personal chess program by **Diego Ribeiro de Souza**. It analyses with Stockfish on your own computer, finds the mistakes in your games, turns them into exercises, and lets you play on Lichess or against a friend through a link. There are no ads, no account and no telemetry, and analysis works offline.

> **In English and Portuguese.** The official language is Brazilian Portuguese, so the program opens in it. To switch, use the menu **Configurações → English version**. Menus, reports, opening names, notation and the AI teacher all follow.

## Three dimensions, one click away

![The same game on the 3D board](docs/img/en/tres-analise.webp)

Turn, tilt and zoom the board with the mouse or the navigation cube. The analysis, the arrows and the move grades follow along.

| | | |
|:-:|:-:|:-:|
| ![Baroque](docs/img/3d-barroco.webp) | ![Vivo](docs/img/3d-vivo.webp) | ![Steam](docs/img/3d-vapor.webp) |
| **Barroco** | **Vivo** | **Vapor** |
| ![Marble](docs/img/3d-marmore.webp) | ![Fibonacci](docs/img/3d-fibonacci.webp) | ![Bronze](docs/img/3d-bronze.webp) |
| **Mármore** | **Fibonacci** | **Bronze** |

### Or the classic look

| | |
|:-:|:-:|
| ![Cburnett pieces with engine arrows](docs/img/en/cburnett.webp) | ![Cburnett pieces in 3D](docs/img/en/cburnett-3d.webp) |

The familiar Cburnett pieces, flat and in a 3D version made for this program.

## 41 piece sets

![Six of the flat piece sets](docs/img/conjuntos.webp)

30 of them were made for this program, 12 can be used in 3D, and there are 12 board palettes, in light or dark.

## What it does

**Analyse**
- Stockfish or any UCI engine. The first arrows show up in about a tenth of a second and deepen while you look.
- A full game report: accuracy, brilliant moves, mistakes, phases of the game and where it turned.
- Guided review, which asks before it tells. Threat view. Variations, comments and PGN.
- Deeper re-analysis with several engines sharing the work.

![Game report](docs/img/en/relatorio.webp)

**Train**
- Your own mistakes, brought back at the right time by spaced repetition (FSRS).
- Opening repertoire, 100,000 tactics, a timed race, coordinates and basic endgames.

**Play**
- Against the computer, including Maia, which plays human-like moves.
- On Lichess, with chat, premoves and rematches. All engine help is locked while you play a person.
- With a friend, by link, in real time or by correspondence. The friend needs no account and installs nothing. You can host [your own invite server](docs/CONVITES.md).
- Crazyhouse, with Fairy-Stockfish and CrazyAra.

![Crazyhouse: captured pieces wait in the pockets and can be dropped](docs/img/en/crazyhouse.webp)

*Crazyhouse: captured pieces wait in the pockets, and the engine's best move here is a drop.*

**Collect**
- Databases with your Lichess and Chess.com games, broadcasts and your own PGN files.
- Opening explorer over your own databases, and Syzygy endgame tables.

**Go further**
- Engine duels and tournaments.
- An optional AI teacher that looks at your board, through Claude or Codex. It checks every claim with the engine.
- Daily backups, and one file that carries everything to another computer.

## Install

On Debian, Ubuntu and similar systems, download the `.deb` from the [latest release](https://github.com/DiegoRibeirodeSouza/seadevil-chess/releases/latest) and run:

```sh
sudo apt install ./seadevil-chess_0.46.1_all.deb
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

Games, training and settings live in `~/.local/share/gambito`. The program listens only on your own computer. It goes online when you ask for it: to download games or engines, look up a tablebase, play, or talk to the AI teacher.

## Contributing

Bug reports and ideas are welcome in [Issues](https://github.com/DiegoRibeirodeSouza/seadevil-chess/issues), in English or Portuguese. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

Copyright © 2026 Diego Ribeiro de Souza. Free software under the [GNU GPL, version 3 or later](LICENSE), with no warranty. Third-party pieces, fonts, icons and libraries keep their own licences, all listed in the [credits](docs/TERCEIROS.md). Developed with the help of Claude and Codex.

Not affiliated with Lichess, Chess.com or Stockfish.
