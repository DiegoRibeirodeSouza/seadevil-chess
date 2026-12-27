"""Mármore, as peças torneadas e lavradas. python3 marmore.py PEÇAS -> malhas/marmore-*.npz (e marmore_i-* do que passa por leves.py)
Repertório clássico: base ática (toro, escócia, toro), fuste canelado com ênfase, contas, folhas de acanto simplificadas."""
import sys
from formas import *
from conjuntos import cruz, une, folha, BASE
TOP = {}
def canal(n, z0, z1, a=.085, p=.55):
    """Caneluras: n sulcos de fundo redondo que nascem e morrem em concha."""
    def m(r, z, t, s):
        e = suave(z0, z0 + 2.2, z) * (1 - suave(z1 - 2.2, z1, z));return 1 - a * e * (1 - np.abs(np.cos(n * t / 2)) ** 1.6) ** p
    return m
def contas(n, z, R, a=.95):
    """Fio de contas: n esferas numa volta."""
    M = None;f = np.linspace(pi, 0, 9)
    for i in range(n):
        b = torneia([(np.c_[a * sin(f), a * cos(f)], 0)], T=12, passo=.36);b.move((R * cos(2 * pi * i / n), R * sin(2 * pi * i / n), z));M = b if M is None else M + b
    return M
def pe(R, h=1.):
    """Base ática sobre plinto redondo. Devolve o traçado e onde o fuste começa (raio, altura)."""
    q = np.linspace(-pi / 2, 0, 8)
    c = [(np.array([[0, 0], [R - .7, 0]]), 0), (np.c_[R - .7 + .7 * cos(q), .7 + .7 * sin(q)], 0), (np.array([[R, .7], [R, 2.5]]), 0), (np.array([[R, 2.5], [R - 1.1, 2.7]]), 0),
         (anel(R - 2.1, 4.5, 1.8, n=18), 0), (np.array([[R - 2.1, 6.3], [R - 2.9, 6.45]]), 0), (arco(R - 2.9, 6.6, R - 4.5, 10., -1.5), 0), (anel(R - 4.9, 11.1, 1.05, n=14), 0), (np.array([[R - 4.9, 12.15], [R - 5.6, 12.4]]), 0)]
    return c, R - 5.6, 12.4
def fuste(r0, z0, r1, z1, b=.9):return (arco(r0, z0, r1, z1, -b, n=60), 0)
def colar(r0, z, r1):
    """Capitel: gola, equino e ábaco redondo."""
    return [(anel(r0 - .2, z + .7, .8, n=12), 0), (np.array([[r0 - .3, z + 1.5], [r0 - .3, z + 2.3]]), 0), (arco(r0 - .2, z + 2.3, r1, z + 5.0, .8), 0), (np.array([[r1 + .5, z + 5.2], [r1 + .5, z + 6.4]]), 0), (np.array([[r1 + .5, z + 6.4], [r1 - 1.4, z + 6.8]]), 0)]
def folhas(n, r, z0, z1, larg, abre=1.6, giro=0.):
    """Coroa de folhas de acanto encostadas ao corpo, com a ponta que se dobra para fora."""
    M = None;U, V = 13, 26
    for i in range(n):
        u = np.linspace(0, 1, V)[:, None];w = np.linspace(0, 2 * pi, U * 2, endpoint=False)[None]
        L = larg * (sin(pi * (.16 + .84 * u) ** .8) + .03) * (1 + .13 * np.cos(9 * pi * u));x = np.cos(w) * L;esp = .62 * (1 - .55 * u) * (.35 + .65 * np.sqrt(np.maximum(0, 1 - np.cos(w) ** 2)))
        nerv = .34 * np.exp(-(x / .35) ** 2) - .22 * np.abs(x) / larg
        rr = r + .25 + abre * u ** 3.2 + np.sign(np.sin(w)) * esp * (np.abs(np.sin(w)) > 1e-6) + np.where(np.sin(w) > 0, nerv, 0);z = z0 + (z1 - z0) * (u - .13 * u ** 7)
        th = x / np.maximum(r, 1) + 2 * pi * (i + giro) / n;P = np.stack([rr * np.cos(th), rr * np.sin(th), np.broadcast_to(z, th.shape)], 2)
        g = grade(P[:, ::-1], np.zeros(P.shape[:2]));M = g if M is None else M + g
    return M
def peao():
    R = BASE['P'];c, r, z = pe(R);f = np.linspace(pi - .62, 0, 60)
    return torneia(c + [fuste(r, z, 4.9, 25.5, 1.3)] + [(anel(4.9, 26.2, .8, n=12), 0), (arco(4.9, 27., 7.6, 28.6, .5), 0), (np.array([[8.1, 28.8], [8.1, 29.8]]), 0), (np.array([[8.1, 29.8], [5.0, 30.3]]), 0), (np.c_[8.5 * sin(f), 37.1 + 8.5 * cos(f)], 0)], m=canal(14, 13, 25.2), T=280, passo=.36)
def torre():
    R = BASE['R'];n = 8;c, r, z = pe(R);r = 10.4
    # Fiadas de pedra: junta horizontal a cada 3,3 mm e vertical desencontrada.
    H, N = 3.3, 14
    def m(rr, z, t, s):
        d = (z > 14.2) & (z < 40.8) & (rr > 6);k = np.floor((z - 14.2) / H);a = (z - 14.2) / H - k;b = N * t / (2 * pi) + .5 * (k % 2);b = b - np.floor(b)
        jh = np.exp(-((np.minimum(a, 1 - a) * H) / .26) ** 2);jv = np.exp(-((np.minimum(b, 1 - b) * 2 * pi * 9 / N) / .26) ** 2);tosco = .012 * np.sin(k * 7.3 + np.floor(N * t / (2 * pi) + .5 * (k % 2)) * 12.9)
        return 1 + d * (tosco - .045 * np.maximum(jh, jv))
    def w(rr, z, t, s):return (np.cos(n * t) > -.18) * np.minimum(0, 48.4 - z) * .97 * (rr > 8.9)
    def m2(rr, z, t, s):
        # Matacães: mísulas sob o parapeito.
        e = suave(40.9, 41.6, z) * (1 - suave(44.4, 45.0, z)) * (rr > 9);return m(rr, z, t, s) * (1 - .13 * e * (np.cos(20 * t) > .1))
    corpo = [q for q in c[:-1]] + [(np.array([[R - 4.9, 12.15], [10.6, 12.6]]), 0), (arco(10.6, 13, 9.0, 40.8, -.45, n=80), 0), (arco(9.0, 41, 12.2, 44.6, -.6), 0), (np.array([[12.7, 44.9], [12.7, 51.2]]), 0), (np.array([[12.7, 51.2], [12.2, 51.7]]), 0), (np.array([[12.2, 51.7], [9.7, 51.7]]), 0), (np.array([[9.5, 51.4], [9.4, 47.2]]), 0), (np.array([[9.3, 47.1], [0, 47.0]]), 0)]
    return torneia(corpo, m=m2, w=w, T=420, passo=.3)
def bispo():
    R = BASE['B'];c, r, z = pe(R);z0 = 48.4;G = gota(z0, 8.9, 21.4, 1.18, .52, 160)
    M = torneia(c + [fuste(r, z, 5.4, 40.6, 2.3)] + colar(5.6, 40.6, 8.6) + [(np.array([[7.2, 47.5], [G[0, 0], G[0, 1]]]), 0)], m=canal(16, 13, 40.3), T=288, passo=.38)
    # Mitra em oito gomos, com a fenda de verdade.
    from scipy.interpolate import interp1d
    gi = interp1d(G[:, 1], G[:, 0], bounds_error=False, fill_value=-.6)
    def F(x, y, z):
        q = np.hypot(x, y);t = np.arctan2(y, x);b = (gi(np.clip(z, G[0, 1] - .5, G[-1, 1] + .5)) * (1 + .035 * np.abs(np.cos(4 * t)) ** .7 * suave(z0 + 2, z0 + 6, z)) - q) * .9
        d = np.abs((z - 60.2) * cos(.72) - x * sin(.72));return np.minimum(b, np.where(x > 1.4, d - .85, np.hypot(np.maximum(1.4 - x, 0), d) - .85))
    P = rede(F, (-10.4, -10.4, z0 - .6), (10.4, 10.4, z0 + 22.6), .22);f = np.linspace(pi - .4, 0, 20)
    return M + contas(26, z0 + 1.35, 6.5, .72) + torneia([(np.c_[1.9 * sin(f), z0 + 22.3 + 1.9 * cos(f)], 0)], T=48), P
def dama():
    R = BASE['Q'];c, r, z = pe(R);n = 10
    M = torneia(c + [fuste(r, z, 5.9, 49.0, 3.0)] + colar(6.0, 49.0, 9.6) + [(arco(8.2, 55.9, 6.3, 58.6, -.7), 0), (catenaria(6.3, 58.6, 10.2, 69.0, 6.2), 0), (anel(9.9, 69.8, .8, n=12), 0), (np.array([[9.4, 70.6], [8.4, 70.4]]), 0), (arco(8.4, 70.4, 2.4, 73.6, 1.1), 0), (np.c_[3.3 * sin(np.linspace(pi - .7, 0, 30)), 76.0 + 3.3 * cos(np.linspace(pi - .7, 0, 30))], 0)], m=canal(20, 13, 48.7), T=320, passo=.4)
    return M + folhas(n, 9.2, 69.3, 80.2, 2.8, 3.4) + folhas(n, 9.3, 69.2, 75.6, 2.2, 2.2, .5) + contas(30, 57.1, 7.3, .7)
def rei():
    R = BASE['K'];c, r, z = pe(R);n = 8
    # Coroa fechada: oito arcos lavrados sobre a cúpula.
    def m(rr, z, t, s):return canal(20, 13, 51.7)(rr, z, t, s) * (1 + .11 * suave(68.5, 70, z) * (1 - suave(77, 80, z)) * np.maximum(0, np.cos(n * t)) ** 3)
    M = torneia(c + [fuste(r, z, 6.3, 52, 3.1)] + colar(6.3, 52, 10.2) + [(arco(8.8, 58.9, 7.0, 61.4, -.7), 0), (catenaria(7.0, 61.4, 10.6, 67.2, 6.9), 0), (anel(10.3, 68.0, .8, n=12), 0), (arco(9.8, 68.8, 2.3, 79.4, 3.7, n=50), 0), (anel(1.9, 80.1, .75, n=10), 0), (np.array([[1.7, 80.8], [0, 81.0]]), 0)], m=m, T=320, passo=.38)
    return M + folhas(n, 9.9, 67.6, 75.6, 2.7, 2.6, .5) + contas(32, 60.1, 7.9, .7) + cruz(80.4, 5.4, 11.2, 1.45, 2.8, 1.6)
def base_cavalo():
    R = BASE['N'];c, r, z = pe(R)
    return torneia(c + [(np.array([[12.0, 12.4], [11.6, 12.8]]), 0), (arco(11.6, 12.8, 10.4, 15.6, -.6), 0), (anel(10.6, 16.5, .9, n=12), 0), (np.array([[10.4, 17.4], [0, 17.6]]), 0)], T=192) + contas(40, 13.2, 12.0, .62)
def grava(k, M):
    if k.endswith('-N'):M.v = M.v * .97  # O focinho não pode invadir a casa vizinha.
    np.savez_compressed(f'malhas/{k}.npz', v=M.v.astype('f4'), f=M.f.astype('i4'), n=M.n.astype('f4'), ouro=np.zeros(len(M.v), 'f4'));print(k, len(M.v), len(M.f), np.round(np.r_[M.v.min(0), M.v.max(0)], 1), flush=True)
if __name__ == '__main__':
    for k in sys.argv[1]:
        if k == 'N':
            d = np.load('malhas/marmore_i-N.npz');b = base_cavalo();grava('marmore_l-N', b);grava('marmore-N', b + Malha(d['v'], d['f'], d['n'], d['ouro']))
        else:
            M = dict(P=peao, R=torre, B=bispo, Q=dama, K=rei)[k]()
            if type(M) is tuple:grava('marmore_l-' + k, M[0]);grava('marmore_i-' + k, M[1]);M = M[0] + M[1]
            grava('marmore-' + k, M)
