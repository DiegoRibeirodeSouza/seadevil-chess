#!/usr/bin/env python3
"""Peões menores e no centro da casa. Uso: python3 tools/peoes.py [conjuntos em imagem]

Mede peão e bispo de arte/2d e regrava os peões: altura de 70% da do bispo e o mesmo centro que ele. Rodar de novo não muda nada.
Só reduz: um peão que já é menor é apenas centralizado. Os conjuntos em SVG são acertados na hora, por pawnFit, em src/sets.js."""
import sys
from pathlib import Path
from PIL import Image
D = Path(__file__).resolve().parents[1] / 'arte/2d';ALVO = .70
def caixa(im):return im.getchannel('A').point(lambda v:255 * (v > 90)).getbbox()
for c in sys.argv[1:] or sorted(p.name for p in D.iterdir()):
    for l in 'wb':
        p, b = Image.open(D / c / (l + 'P.webp')).convert('RGBA'), caixa(Image.open(D / c / (l + 'B.webp')).convert('RGBA'));n = p.size[0];q = caixa(p)
        e = min(1, ALVO * (b[3] - b[1]) / (q[3] - q[1]));dy = (b[1] + b[3]) / 2 - (q[1] + q[3]) / 2 * e;dx = n / 2 - (q[0] + q[2]) / 2 * e
        if e > .985:e = 1;dy = (b[1] + b[3]) / 2 - (q[1] + q[3]) / 2;dx = 0
        if e == 1 and abs(dy) < 1.5:continue
        m = round(n * e);o = Image.new('RGBA', (n, n));r = p if e == 1 else p.convert('RGBa').resize((m, m), Image.LANCZOS).convert('RGBA');o.paste(r, (round(dx), round(dy)))
        o.save(D / c / (l + 'P.webp'), quality=93, method=6);print(c, l, 'escala %.2f' % e, q, '->', caixa(o))
