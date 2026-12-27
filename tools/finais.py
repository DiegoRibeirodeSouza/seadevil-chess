#!/usr/bin/env python3
"""Gera vendor/finais.json: posições sorteadas e conferidas, uma a uma, na tabela de finais do Lichess.

python3 -B tools/finais.py         usa a internet, faz poucas consultas por segundo
Em cada posição o aluno joga primeiro. Ganhar exige posição ganha; defender exige empate.
Nas lições de precisão, pelo menos um lance natural estraga o resultado.
"""
import json, random, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

QUANTAS = 16
# id: peças do aluno, peças do adversário, meta, precisão, limites de casa por peça.
f = lambda s: ord(s) - 97
LICOES = [
    ('dama', 'KQ', 'k', 'win', False, {}),
    ('torre', 'KR', 'k', 'win', False, {}),
    ('bispos', 'KBB', 'k', 'win', False, {}),
    ('bispo-cavalo', 'KBN', 'k', 'win', False, {}),
    ('peao', 'KP', 'k', 'win', True, {'P': lambda c, r: 1 <= r <= 4 and 0 < c < 7}),
    ('peao-defesa', 'K', 'kp', 'draw', True, {'p': lambda c, r: 2 <= r <= 5}),
    ('peoes', 'KPP', 'kp', 'win', True, {'P': lambda c, r: 1 <= r <= 4, 'p': lambda c, r: 2 <= r <= 6}),
    ('dama-peao', 'KQ', 'kp', 'win', True, {'p': lambda c, r: r == 1}),
    ('dama-torre', 'KQ', 'kr', 'win', True, {}),
    ('torre-peao', 'KR', 'kp', 'win', True, {'p': lambda c, r: 1 <= r <= 4}),
    ('lucena', 'KRP', 'kr', 'win', True, {'P': lambda c, r: r == 6 and 0 < c < 7, 'K': lambda c, r: r == 7}),
    ('philidor', 'KR', 'krp', 'draw', True, {'p': lambda c, r: 2 <= r <= 4 and 0 < c < 7, 'K': lambda c, r: r <= 1}),
]


def sortear(brancas, pretas, limites):
    while True:
        casas = random.sample(range(64), len(brancas) + len(pretas))
        lugar = {}
        for p, s in zip(brancas + pretas, casas):
            c, r = s % 8, s // 8
            if p in 'Pp' and r in (0, 7) or not limites.get(p, lambda c, r: True)(c, r):break
            lugar[s] = p
        else:
            k, n = (next(s for s, p in lugar.items() if p == q) for q in 'Kk')
            if max(abs(k % 8 - n % 8), abs(k // 8 - n // 8)) < 2:continue
            bispos = [s for s, p in lugar.items() if p == 'B']
            if len(bispos) == 2 and (sum(divmod(bispos[0], 8)) - sum(divmod(bispos[1], 8))) % 2 == 0:continue
            linhas = []
            for r in range(7, -1, -1):
                t, vazio = '', 0
                for c in range(8):
                    if r * 8 + c in lugar:
                        t += (str(vazio) if vazio else '') + lugar[r * 8 + c]
                        vazio = 0
                    else:vazio += 1
                linhas.append(t + (str(vazio) if vazio else ''))
            return '/'.join(linhas) + ' w - - 0 1'


def consultar(fen):
    url = 'https://tablebase.lichess.org/standard?' + urllib.parse.urlencode({'fen': fen})
    for _ in range(5):
        time.sleep(.25)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Seadevil (estudo pessoal de xadrez)'}), timeout=20) as r:return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 400:return None
            time.sleep(20 if e.code == 429 else 2)
    raise SystemExit('O Lichess não respondeu.')


def gerar(ident, brancas, pretas, meta, precisao, limites):
    saida, perguntas = [], 0
    while len(saida) < QUANTAS and perguntas < 260:
        fen = sortear(brancas, pretas, limites)
        d = consultar(fen)
        perguntas += 1
        if not d or d['category'] != meta or not d['moves']:continue
        # A categoria do lance é a do adversário: "loss" ali mantém a vitória aqui.
        bons = sum(m['category'] == {'win': 'loss', 'draw': 'draw'}[meta] for m in d['moves'])
        if precisao and bons > len(d['moves']) * (.75 if meta == 'win' else .8):continue
        mate = d.get('dtm') and (abs(d['dtm']) + 1) // 2
        # Mate imediato ou captura de graça não ensinam o final.
        if meta == 'win' and mate and mate < 6 or not precisao and bons < len(d['moves']) * .4:continue
        if fen not in [x[0] for x in saida]:saida.append([fen, mate or 0])
    print(ident, len(saida), 'em', perguntas, 'consultas', flush=True)
    return sorted(saida, key=lambda x: x[1])


if __name__ == '__main__':
    random.seed(2026)
    destino = Path(__file__).resolve().parents[1] / 'vendor' / 'finais.json'
    feito = json.loads(destino.read_text()) if destino.exists() else {}
    for licao in LICOES:
        if len(sys.argv) > 1 and licao[0] not in sys.argv[1:] or len(sys.argv) == 1 and licao[0] in feito:continue
        feito[licao[0]] = gerar(*licao)
        destino.write_text(json.dumps(feito, separators=(',', ':')))
