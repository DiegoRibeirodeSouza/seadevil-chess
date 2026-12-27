"""Guarda as curvas geradoras das peças torneadas (r, z) para desenhar no FreeCAD."""
import json, numpy as np, formas, conjuntos
from concurrent.futures import ProcessPoolExecutor
orig = formas.reamostra
def um(ck):
    c, k = ck;L = []
    def grava(p, passo=.42):
        r = orig(p, passo);L.append(r[0]);return r
    formas.reamostra = grava
    conjuntos.rede = lambda *a, **b:formas.Malha(np.zeros((1, 3)), np.zeros((0, 3), int), np.zeros((1, 3)), np.zeros(1))
    conjuntos.PECAS[c][k]()
    q = max(L, key=len);m = np.r_[True, np.hypot(*np.diff(q, axis=0).T) > 1e-3]
    return c + '-' + k, np.round(q[m], 3).tolist()
if __name__ == '__main__':
    with ProcessPoolExecutor(3) as e:json.dump(dict(e.map(um, [(c, k) for c in conjuntos.PECAS for k in 'KQRBNP'])), open('modelos/perfis.json', 'w'))
