"""Peças em 3D: arquivos inteiros, normais boas e a cruz de cada rei no prumo e centrada. python3 -B tests/test_malhas.py"""
import re, unittest
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
CONJUNTOS = re.findall(r"'(\w+)'", re.search(r'const solid3=\[(.+?)\]', (ROOT / 'src/tres.js').read_text())[1])


def pecas(conjunto):
    b = (ROOT / 'arte/malhas' / (conjunto + '.bin')).read_bytes();n = np.frombuffer(b, '<u4', 12, 4);o = 52;foto = b[:4] == b'SDC2'
    for i, k in enumerate('KQRBNP'):
        t = np.dtype([('p', '<i2', 3), ('m', 'u1', 2), ('n', '<u4')] + [('t', '<u2', 2)] * foto);v = np.frombuffer(b, t, n[2 * i], o);o += t.itemsize * n[2 * i]
        f = np.frombuffer(b, '<u2', n[2 * i + 1], o);o += (n[2 * i + 1] + 1) // 2 * 4;yield k, v['p'] / 256, f.reshape(-1, 3)
    assert o == len(b), 'sobra ou falta no arquivo'


class Malhas(unittest.TestCase):
    def test_texturas(self):
        for c in CONJUNTOS:
            if (ROOT / 'arte/malhas' / (c + '.bin')).read_bytes()[:4] == b'SDC2':
                for p in (a + k for a in 'wb' for k in 'KQRBNP'):
                    with self.subTest(conjunto=c, peca=p):self.assertEqual((ROOT / f'arte/textura/{c}/{p}.webp').read_bytes()[8:12], b'WEBP')

    def test_pecas(self):
        for c in CONJUNTOS:
            for k, v, f in pecas(c):
                with self.subTest(conjunto=c, peca=k):
                    self.assertLess(f.max(), len(v));self.assertAlmostEqual(v[:, 2].min(), 0, delta=.3)
                    self.assertLess(abs(v[:, :2]).max(), 30);self.assertTrue(40 < v[:, 2].max() < 101)

    def test_cruz_do_rei_no_prumo(self):
        for c in CONJUNTOS:
            with self.subTest(conjunto=c):
                v = next(pecas(c))[1];z = v[:, 2].max()
                alto = v[v[:, 2] > z - 1.2];braco = v[(v[:, 2] > z - 11) & (abs(v[:, 0]) > 4.5) & (abs(v[:, 1]) < 17)];braco = braco[braco[:, 2] > braco[:, 2].max() - 3]
                for nome, q in (('topo', alto), ('braços', braco)):
                    for e in (0, 1):self.assertLess(abs(q[:, e].min() + q[:, e].max()) / 2, .35, nome + ' fora do eixo: a cruz está torta')


if __name__ == '__main__':unittest.main()
