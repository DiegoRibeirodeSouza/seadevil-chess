"""Alonga a cruz do rei na malha entregue: python3 cruz.py ENTRADA.bin SAIDA.bin. Vista de cima, a original sumia contra a cabeça."""
import sys, numpy as np
b = bytearray(open(sys.argv[1], 'rb').read());n = np.frombuffer(b, '<u4', 1, 4)[0]
v = np.frombuffer(b, np.dtype([('p', '<i2', 3), ('m', 'u1', 2), ('n', '<u4')]), n, 52);p = v['p'] / 256
z = p[:, 2];h = z.max();base = float(sys.argv[3]) if len(sys.argv) > 3 else 72.7;c = z > base
assert abs(p[c][:, 1]).max() < 8, 'pegou a cabeça'
p[c, 2] = base + (z[c] - base) * (99 - base) / (h - base);p[c, 0] *= 1.12;p[c, 1] *= 1.12
v['p'] = np.round(p * 256).astype('<i2');open(sys.argv[2], 'wb').write(b);print(h, '->', p[:, 2].max())
