# Seadevil Chess: user guide

This is the short guide in English. The [full manual](MANUAL.md) is in Portuguese, the program's official language.

## Switching to English

The program opens in Portuguese. To change it, use the menu **Configurações → English version**, or **Preferências → Idioma · Language**. The board, the game and your settings stay as they were. **Settings → Português (Brasil)** goes back.

If your browser is not in Portuguese, the program offers English the first time it opens.

In English, moves are written with K, Q, R, B and N, openings use the names of the Lichess list, and the AI teacher answers in English. A few things stay in Portuguese: the names of the piece sets, which are proper names, and texts you wrote yourself.

## Install and update

```sh
sudo apt install ./seadevil-chess_0.51_all.deb
```

- The same command installs and updates. You may install a new version while the program is open: it offers **Update now** and the game goes on.
- Closing the window ends the program about 20 seconds later, unless there is a download, an examination or a live game in progress.
- Your games, studies, training, settings and engines live in `~/.local/share/gambito`. Removing the package does not touch them. The last three versions and the last seven days of use have automatic copies in `copias`.
- **File → Save full backup…** puts everything you own in a single file. **Restore full backup…** brings it back. The Lichess login is left out.
- **Help → Program diagnostics…** shows recorded failures. Nothing is sent: a button copies the text.

## Finding your way

- **Left**: Home, Analysis, Play, Training, Games, Studies, Statistics and Diary. Appearance and Preferences are at the bottom.
- **Right**: evaluation and suggestions, opening name, notation, graph, and four tools: **Analyse game**, **Train position**, **Computer plays** and **Teacher**.
- **Ctrl+K** finds any command, study, game or opening.
- **Help → Keyboard shortcuts** lists all the keys.
- **Home** shows one position and asks what you would play. Your move, what you played before, a master's move when there is one, and the engine's then appear side by side. Write a sentence about it and the position returns in 7, 30 and 90 days.
- **Your play**, at the top of Home, shows where you lose points: by phase, by opening, by colour and on the clock. It needs your games, downloaded in **Games**.

## Analysing a game

1. Drop a PGN file on the window, paste it with **Ctrl+V**, or use the import button.
2. Click **Analyse game**. Every move gets a grade: book, brilliant, best, excellent, good, inaccuracy (?!), mistake (?) or blunder (??). The marks use winning chances: a loss of 5, 10 or 15 points.
3. **Report** shows accuracy, the turning points and accuracy by phase. From there you can retry your mistakes.
4. **Review with questions** stops at up to eight decisive moments and asks what you would play, without saying whether there was a mistake.
5. **Deepen analysis** goes over the game again with more time.

Click or drag on the graph to walk through the game. **X** shows the threat. **H** shows what people at a chosen level, from 1100 to 1900, would play; it uses Maia, which you download from the engine list. **Space** walks along the engine's best line without changing the game.

**Ctrl+Z** undoes any change. Right-click a move in the notation to annotate, promote, copy or delete it. Draw arrows on the board with the right button; Shift, Ctrl and Alt change the colour.

## Playing

- **Against the computer**: choose any installed engine and, if it can imitate weaker play, a strength from 400 to 3200; or Maia, which plays like a person. Castle by moving the king two squares, or by clicking king and rook in either order. You can take back a move, ask for a hint, offer a draw or resign. Finished games go to your own database.
- **Play on Lichess**: log in on their website; the program never sees your password. Lichess only lets programs like this one look for opponents at 5 + 5, 8 + 0 or slower. **While you play a person, engines, databases, tables and the teacher are off in every tab.**
- **Invite a friend**: creates a link; your friend plays in the browser with no account. It needs an invite server to work over the internet. You can host your own: see [CONVITES.md](CONVITES.md), in Portuguese. **By correspondence**, each side has 1 to 14 days per move, always without an engine. **Side board** opens a second board to try moves; the game does not change.
- **Crazyhouse**: against the computer, a friend on the same device, or Lichess, with analysis by Fairy-Stockfish or CrazyAra. The program offers the engine the first time.
- **Premove**: make your move while the opponent thinks. A right-click or **Esc** cancels it.

## Training

- **My mistakes**: the engine finds up to four mistakes per game, and each one comes back on later days until you know it.
- **Repertoire**: built from the openings you already play, and checked by the engine.
- **Tactics**: a hundred thousand Lichess exercises, downloaded once (22 MB). **Race** puts them against the clock.
- **Coordinates** and **Basic endgames**: 12 themes, from the queen mate to Lucena and Philidor.
- **Train position**: play any position against the engine as many times as you like, then compare the attempts.

- **Examine games** takes any number of games, at three levels: Fast only measures accuracy, in a second or two per game; Normal also confirms mistakes and creates exercises; Deep spends about three times longer. You can stop and continue another day.
- **Full report**, in **Your play**, sums up a player over many games: accuracy against the same opponents, strengths and weaknesses by phase, piece, colour, opening and clock, with examples that open on the board. Only differences that are unlikely to be luck are listed.
- **Opening x-ray**: click an opening in the report to see the winning chances move by move, where they drop and which positions cost most. It can build lines up to move 14 from your own games.
- In repertoire training, the engine comments after your move, offers to replace costly moves, and lets you play on from the end of the line.

## Statistics

Five tabs over all your games, filtered by time control and period. They always compare you with your opponents in the same games, and call something a conclusion only when it is unlikely to be chance.

- **Summary**: what your results show, pies, rating over time, quality in each phase, month by month.
- **X-ray**: wasted advantages, resilience, punishing mistakes, whether one mistake leads to another, and positions with only one good move.
- **Moves**: grades, a map of where your pieces land or go wrong, how often you match the engine, time, style and how games end.
- **Openings**: results, variety, and how much of chess you have played. **Click any name in the album** to watch its moves on a small board, pick a variation, and open it on the analysis board. A few rare variations have no moves yet.
- **Habits**: time of day, weekday, games in a row, after a win or a loss, opponent strength.

## Diary

A notebook by day, with boards from your games. What you played and trained appears on its own, and the teacher's lessons are saved there. You decide whether the teacher may read it, and it never reads private notes. The diary stays on this computer.

## Databases, engines and tables

- **Games** downloads Lichess broadcasts by month and all the public games of any Lichess or Chess.com player, and imports PGN files of any size. **B** shows what has been played in the position on the board. With **Players · Lichess**, a second list picks the rating range, including your own level.
- **Grandmasters and openings**, in **Games**, downloads PGN Mentor games for just the player or the opening you choose. The opening on the board comes first. Games you already have in another database of human games are skipped, even if the names are spelled differently, and so are games shorter than three moves. Everything goes into one database, which you can delete at any time.
- **Engine games**, also in **Games**, downloads databases from the engine testing sites: CCRL 40/15, CCRL Blitz, CEGT Blitz, TCEC and Fishtest. Limit each one by number of games, date or disk space, update it, or discard it at any time. The explorer keeps them apart from human games. Openings are usually set by the organisers, so the first moves show the book, not the engine.
- **Analysis → Lichess cloud analysis** shows the evaluation Lichess already has for known positions, mostly openings, while your engine keeps working. It is off at first, because the position on the board is sent to Lichess, without your account.
- Click the engine's name to download others. Each file is checked against its published fingerprint. The same window has the Syzygy tables up to five pieces (984 MB), and accepts any UCI engine you already have.
- **Engine vs engine** plays matches; **Play → Engine tournament** runs round robins in the background. Thinking on the opponent's time (ponder) is optional and off at first: turning it on doubles the load on the computer.

## AI teacher

The **Teacher** button opens a chat beside the board. It sees the position, checks its claims with the engine, draws arrows and asks you questions. Ask it to present a whole game: the board plays the explanation scene by scene, with arrows, painted squares, lines and questions. You can pause, go back, ask, and save the explanations in the game. It uses the Claude Code or Codex account already on this computer, or an API key kept in the system keyring. Your questions, the position and whatever it looks up, such as your statistics, go to that company. The teacher receives only the chess tools: it cannot read your files or run commands.

The teacher can also:

- read your statistics and open the panel it is talking about, with a message;
- find where your openings go wrong, and check the better move with the engine;
- put a **training plan** on the Training page, with the reason for each item;
- play a **lesson game** with you, commenting as you go. It can let the engine choose its moves at an agreed strength. If you take long to answer, your move is sent as a new message and counts towards your plan.

It can also be used from Claude or Codex themselves:

```sh
claude mcp add --scope user gambito -- python3 -B "/usr/share/gambito/professor.py"
codex mcp add gambito -- python3 -B "/usr/share/gambito/professor.py"
```

## Appearance

Press **T** for boards and pieces: 52 sets, 17 of them also in 3D, and 12 board colours. **D** switches between flat and 3D. In 3D, drag outside the squares to turn the board, use the wheel to zoom, and click the cube for ready-made views. The gestures follow FreeCAD's CAD style.

## Translating

The page is translated when it is built. `idiomas/en.json` holds the interface and `idiomas/servidor.en.json` the messages that come from the program. After changing them, run `python3 build.py` and `python3 -B tests/test_idiomas.py`, which fails if any text was left in Portuguese. Corrections are welcome.
