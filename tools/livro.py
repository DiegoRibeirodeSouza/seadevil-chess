#!/usr/bin/env python3
"""Confere as aberturas dos torneios e grava vendor/livro.json. Uso: STOCKFISH=/caminho python3 tools/livro.py
Para o crazyhouse: FAIRY=/caminho/fairy-stockfish python3 tools/livro.py crazyhouse (a rede .nnue fica na mesma pasta)

As linhas são teoria comum, escolhidas aqui. Só entram as legais e equilibradas (até 0,80 para um lado; 2,50 no
crazyhouse, em que as brancas já começam bem melhor). Como cada abertura é jogada com as cores trocadas, a vantagem se compensa.
"""
import json, os, re, sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
import casa
from regras import INICIAL, Tabuleiro, lance_uci
from uci import Engine

LINHAS = '''e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6
e4 e5 Nf3 Nc6 Bb5 Nf6 O-O Nxe4
e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6
e4 e5 Nf3 Nc6 Bc4 Nf6 d3 Be7
e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Nf6
e4 e5 Nf3 Nf6 Nxe5 d6 Nf3 Nxe4
e4 e5 Nf3 Nc6 Nc3 Nf6 Bb5 Bb4
e4 e5 Nc3 Nf6 f4 d5
e4 e5 f4 exf4 Nf3 g5
e4 e5 Nf3 d6 d4 Nf6 Nc3 Nbd7
e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6
e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6
e4 c5 Nf3 Nc6 d4 cxd4 Nxd4 g6
e4 c5 Nf3 Nc6 d4 cxd4 Nxd4 Nf6 Nc3 e5
e4 c5 Nf3 e6 d4 cxd4 Nxd4 a6
e4 c5 Nf3 e6 d4 cxd4 Nxd4 Nc6 Nc3 Qc7
e4 c5 Nf3 Nc6 Bb5 g6
e4 c5 c3 Nf6 e5 Nd5
e4 c5 Nc3 Nc6 g3 g6
e4 e6 d4 d5 Nc3 Nf6 Bg5 Be7
e4 e6 d4 d5 Nc3 Bb4 e5 c5
e4 e6 d4 d5 Nd2 Nf6 e5 Nfd7
e4 e6 d4 d5 e5 c5 c3 Nc6
e4 c6 d4 d5 Nc3 dxe4 Nxe4 Bf5
e4 c6 d4 d5 e5 Bf5 Nf3 e6
e4 c6 d4 d5 exd5 cxd5 c4 Nf6
e4 d5 exd5 Qxd5 Nc3 Qa5 d4 Nf6
e4 d6 d4 Nf6 Nc3 g6 f4 Bg7
e4 g6 d4 Bg7 Nc3 d6 Be3 a6
e4 Nf6 e5 Nd5 d4 d6 Nf3 Bg4
d4 d5 c4 e6 Nc3 Nf6 Bg5 Be7
d4 d5 c4 e6 Nc3 Nf6 cxd5 exd5
d4 d5 c4 c6 Nf3 Nf6 Nc3 dxc4
d4 d5 c4 c6 Nf3 Nf6 Nc3 e6
d4 d5 c4 dxc4 Nf3 Nf6 e3 e6
d4 d5 Nf3 Nf6 Bf4 c5 e3 Nc6
d4 d5 c4 e6 Nf3 Nf6 g3 Be7
d4 Nf6 c4 e6 Nc3 Bb4 e3 O-O
d4 Nf6 c4 e6 Nc3 Bb4 Qc2 O-O
d4 Nf6 c4 e6 Nf3 b6 g3 Ba6
d4 Nf6 c4 g6 Nc3 Bg7 e4 d6
d4 Nf6 c4 g6 Nc3 d5 cxd5 Nxd5
d4 Nf6 c4 c5 d5 e6 Nc3 exd5
d4 Nf6 c4 c5 d5 b5 cxb5 a6
d4 f5 g3 Nf6 Bg2 e6
d4 f5 c4 Nf6 g3 g6
c4 e5 Nc3 Nf6 Nf3 Nc6
c4 c5 Nf3 Nf6 Nc3 Nc6
c4 e6 Nf3 d5 g3 Nf6
Nf3 d5 g3 Nf6 Bg2 c6
Nf3 Nf6 c4 g6 b4 Bg7'''.split('\n')

# Crazyhouse: começos comuns de peças ativas, antes ou logo depois das primeiras trocas.
CASA = '''e4 e5
e4 e6
e4 Nc6
e4 c5
e4 Nf6
d4 d5
d4 Nf6
d4 e6
Nf3 d5
Nf3 Nf6
Nc3 d5
Nc3 e5
c4 e5
e4 e5 Nf3 Nc6
e4 e5 Nc3 Nf6
e4 e6 d4 d5
e4 e5 Nf3 Nc6 Bc4 Nf6 d3 Bc5
e4 e5 Nf3 Nc6 Bc4 Bc5 O-O Nf6
e4 e5 Nf3 Nc6 Nc3 Nf6 Bc4 Bc5
e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Nf6
e4 e5 Nc3 Nf6 Nf3 Nc6 Bb5 Bb4
e4 e5 Bc4 Nf6 d3 Bc5 Nf3 Nc6
e4 e6 d4 d5 Nc3 Nf6 Bg5 Be7
e4 e6 d4 d5 Nc3 Bb4 Bd3 dxe4
e4 e6 Nc3 d5 d4 Nf6 e5 Nfd7
e4 e6 Nf3 d5 Nc3 Nf6 e5 Ne4
e4 e6 d4 d5 e5 Nc6 Nf3 Nge7
e4 Nc6 d4 d5 Nc3 dxe4 d5 Ne5
e4 Nc6 d4 e5 dxe5 Nxe5 Nf3 Nf6
e4 Nc6 Nf3 Nf6 Nc3 e5 Bc4 Bc5
e4 c6 d4 d5 Nc3 dxe4 Nxe4 Nf6
e4 d5 exd5 Qxd5 Nc3 Qa5 Nf3 Nf6
e4 d6 d4 Nf6 Nc3 g6 Nf3 Bg7
e4 g6 d4 Bg7 Nc3 d6 Be3 Nf6
e4 Nf6 e5 Nd5 d4 d6 Nf3 Nc6
e4 b6 d4 Bb7 Bd3 e6 Nf3 Nf6
e4 c5 Nf3 Nc6 Bc4 e6 Nc3 Nf6
d4 d5 Bf4 Nf6 e3 e6 Nf3 Bd6
d4 d5 Nf3 Nf6 Bf4 e6 e3 Bd6
d4 d5 Nc3 Nf6 Bf4 e6 e3 Bb4
d4 d5 c4 e6 Nc3 Nf6 Bg5 Be7
d4 Nf6 Nc3 d5 Bg5 e6 e4 Be7
d4 Nf6 Nf3 e6 Bg5 Be7 Nc3 d5
d4 Nf6 Bf4 d5 e3 e6 Nc3 Bb4
d4 e6 e4 d5 Nc3 Nf6 e5 Ne4
Nf3 d5 d4 Nf6 Bf4 Nc6 e3 Bg4
Nf3 Nf6 d4 d5 Nc3 Nc6 Bf4 Bf5
Nc3 d5 d4 Nf6 Bf4 e6 Nf3 Bb4'''.split('\n')

crazy = sys.argv[1:] == ['crazyhouse']
exe, motor, boas = os.environ['FAIRY' if crazy else 'STOCKFISH'], Engine(), []
regras, inicial, teto = (casa.TabuleiroCasa, casa.INICIAL, 250) if crazy else (Tabuleiro, INICIAL, 80)
ajustes = {'UCI_Variant': 'crazyhouse', 'EvalFile': next(Path(exe).parent.glob('crazyhouse*.nnue')).name} if crazy else None
for linha in CASA if crazy else LINHAS:
    t, lances = regras(), []
    for s in linha.split():
        l = t.ler_san(s)
        if not l or t.san(l) != s:sys.exit('Lance errado em: ' + linha + ' (' + s + ')')
        lances.append(lance_uci(l))
        t.jogar(l)
    nota = motor.search(exe, t.fen(), 700, 1, -1, inicial, lances, None, lambda: False, None, ajustes)['lines'][0]['score'] * (-1 if t.vez else 1)
    print('%+.2f %s' % (nota / 100, linha), '' if abs(nota) <= teto else 'FORA')
    if abs(nota) <= teto:boas.append(linha)
motor.close()
if not boas:sys.exit('Nenhuma abertura passou. Livro anterior mantido.')
(RAIZ / 'vendor' / ('livro-crazyhouse.json' if crazy else 'livro.json')).write_text(json.dumps(boas, indent=0) + '\n')
print(len(boas), 'aberturas')
