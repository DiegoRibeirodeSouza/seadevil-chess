"""Cburnett em 3D. python3 cburnett3d.py [peças] -> malhas/

As silhuetas são lidas do desenho original (vendor/cburnett.json do Gambito), de Colin M.L. Burnett, GPL 2 ou posterior: esta obra derivada segue a mesma licença.
As linhas curvas do desenho são anéis vistos em perspectiva, então rei, dama, bispo, torre e peão são torneados. O cavalo é a silhueta inflada (membrana).
O traço preto do desenho vira um cordão em relevo (canal 'ouro'): preto nas brancas, claro nas pretas.
"""
import sys, os, json, re
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from formas import *
from proporcoes import torneia, rede, setores, parte, grava
D = json.load(open(os.path.expanduser('~/Documentos/Gambito/vendor/cburnett.json')))
CX = 22.5


def traco(d, n=26):
    """Caminho SVG -> lista de pontos (só os comandos que este desenho usa: m c s l h v z)."""
    t = re.findall(r'[a-zA-Z]|-?(?:\d+\.?\d*|\.\d+)', d);i = 0;p = np.zeros(2);ini = p;pts = [];cmd = '';ant = None
    def num(k):
        nonlocal i
        v = [float(x) for x in t[i:i + k]];i += k;return np.array(v)
    while i < len(t):
        if t[i].isalpha():cmd = t[i];i += 1
        rel = cmd.islower();c = cmd.lower();o = p if rel else 0 * p
        if c == 'z':p = ini;ant = None;continue
        if c == 'm':p = o + num(2);ini = p;pts.append(p);cmd = 'l' if rel else 'L';ant = None;continue
        if c in 'lhv':
            q = p.copy()
            if c == 'l':q = o + num(2)
            else:
                e = 'hv'.index(c);q[e] = (p[e] if rel else 0) + num(1)[0]
            pts += list(p + (q - p) * np.linspace(0, 1, n)[1:, None]);p = q;ant = None;continue
        a = o + num(2) if c == 'c' else (2 * p - ant if ant is not None else p);b = o + num(2);q = o + num(2);s = np.linspace(0, 1, n)[1:, None]
        pts += list((1 - s) ** 3 * p + 3 * (1 - s) ** 2 * s * a + 3 * (1 - s) * s * s * b + s ** 3 * q);p = q;ant = b
    return np.array(pts)


def caminhos(k):return re.findall(r' d="([^"]+)"', D['w' + k])


def mapa(U, nos):
    """Do desenho para milímetros. A largura vai em escala única; a altura, por trechos: o desenho é atarracado, a peça de mesa não."""
    f = PchipInterpolator([-y for y, z in nos], [z for y, z in nos])
    return lambda y:f(-np.asarray(y, float)) if np.ndim(y) else float(f(-y))


def cordao(r, z, a=.85):return torneia([(anel(r - .45 * a, z, a, n=14), 1)])
def bola(p, r, ouro=0):
    f = np.linspace(pi, 0, 26);return torneia([(np.c_[r * sin(f), p[2] + r * cos(f)], ouro)], T=26).move((p[0], p[1], 0))
def reta(*p):return np.array(p, float)
def parede(r, z0, z1):
    """Cilindro em faixas: a sombra de contato é guardada nos vértices, e sem anéis no meio a das molduras se espalharia pela parede toda."""
    k = [z0, z0 + 1.2, z0 + 3, z0 + 6, (z0 + z1) / 2, z1 - 6, z1 - 3, z1 - 1.2, z1];return [(np.array([[r, a], [r, b]]), 0) for a, b in zip(k[:-1], k[1:])]
def faixas(p, q, n=5):
    k = np.linspace(p, q, n + 1);return [(k[i:i + 2], 0) for i in range(n)]
def fundo(r):return reta((0, 0), (r, 0))


def peao():
    U = 1.38;h = mapa(U, [(39.5, 0), (26, 21.5), (15.4, 38), (8.4, 48)]);c = traco(caminhos('p')[0]);m = c[(c[:, 0] >= CX - 1e-6)]
    d = m[np.argsort(m[:, 1], kind='stable')]                       # metade direita, de cima para baixo
    r, z = (d[:, 0] - CX) * U, h(d[:, 1])
    q = lambda a, b:np.c_[r, z][(d[:, 1] >= a) & (d[:, 1] <= b)][::-1]
    R = 11.5 * U;corpo = q(26.03, 39.4)
    M = torneia([(fundo(R), 0), (np.vstack([[R, 0], corpo]), 0), (q(15.38, 26.03), 0), (np.vstack([q(9, 15.38), [0, h(9)]]), 0)])
    return M + cordao(R, 1.2) + cordao(4.12 * U, h(26.03), .85) + cordao(3.22 * U, h(15.38), .75)


def torre():
    U = 1.36;h = mapa(U, [(39, 0), (36, 5.5), (32, 12), (29.5, 17), (17, 42), (14, 47), (9, 56)]);z = {y:h(y) for y in (39, 36, 32, 29.5, 17, 14, 9)}
    a, b, c, d = [x * U for x in (13.5, 10.5, 8.5, 11.5)];g = 8.2 * U
    M = torneia([(reta((0, 0), (a, 0)), 0), *faixas((a, 0), (a, z[36])), *faixas((a, z[36]), (b, z[36])), *faixas((b, z[36]), (b, z[32])), *faixas((b, z[32]), (c, z[29.5])),
                 *parede(c, z[29.5], z[17]), (reta((c, z[17]), (d, z[14])), 0), (reta((d, z[14]), (d, z[14] + 1.6)), 0), (reta((d, z[14] + 1.6), (0, z[14] + 1.6)), 0)])
    # Seis ameias iguais aos vãos: de frente aparecem as três do desenho.
    M = M + setores([(g, z[14]), (d, z[14]), (d, z[9]), (g, z[9])], rad(15), 6)
    return M + cordao(a, 1.2) + cordao(a, z[36] - .5) + cordao(b, z[32]) + cordao(c, z[29.5], .8) + cordao(c, z[17], .8) + cordao(d, z[14])


rad = np.radians
def bispo():
    U = 1.34;h = mapa(U, [(39.5, 0), (36, 6.5), (32, 14), (28, 22), (12.5, 55), (5.5, 68)])
    c = traco(caminhos('b')[1]);m = c[c[:, 0] >= CX - 1e-6];d = m[np.argsort(-m[:, 1], kind='stable')]
    mit = np.c_[(d[:, 0] - CX) * U, h(d[:, 1])][d[:, 1] <= 26.02];r26 = mit[0, 0];r30 = 7.75 * U;R = 13.6 * U
    # A fita ondulada do pé: um disco em lente que sobe e desce, com as pontas voltadas para fora, sobre um pé liso.
    onda = lambda r, z, t, s:1.25 * cos(4 * t) * suave(9 * U, R, r)
    p0 = 9.6 * U
    M = torneia([(fundo(p0), 0), (reta((p0, 0), (p0, 4)), 0)]) + cordao(p0, 1.2)
    M = M + torneia([(reta((p0 - 1, 3.4), (R - 1, 3.2)), 0), (anel(R - 1, 4.5, 1.3), 1), (arco(R - 1, 5.8, 6.6 * U, h(33.4), -2.2), 0)], w=onda)
    M = M + torneia([(arco(6.6 * U, h(33.4), r30, h(30), .5), 0), (arco(r30, h(30), r26, h(26), -.5), 0), (np.vstack([mit, [0, h(12.5)]]), 0)])
    M = M + cordao(r30, h(30)) + cordao(r26 + .25, h(26)) + bola((0, 0, h(8)), 2.75 * U) + cordao(1.5 * U, h(10.9), .7)
    # Cruz da mitra, na frente e atrás: haste de y 15,5 a 20,5 e travessa em y 18, com a espessura do traço.
    rr = PchipInterpolator(*np.unique(mit[:, ::-1], axis=0).T) if len(np.unique(mit[:, 1])) == len(mit) else None
    zs, i = np.unique(np.round(mit[:, 1], 4), return_index=True);zr = PchipInterpolator(zs, mit[i, 0]);zc = h(18.4);e = 1.05
    def F(x, y, z):
        L1 = np.minimum(e - abs(x), 6.4 - abs(z - zc));L2 = np.minimum(4.6 - abs(x), e - abs(z - zc))
        cr = np.maximum(L1, L2);ca = .55 - abs(np.hypot(x, y) - zr(np.clip(z, zs[0], zs[-1])) - .05);k = .3
        return np.minimum(cr, ca) - k * exp(-abs(cr - ca) / k) * .5
    lar = zr(np.linspace(zs[0], zs[-1], 200)).max() + 1.5
    return M + rede(F, (-5.6, -lar, zc - 7.6), (5.6, lar, zc + 7.6), .27, lambda x, y, z:np.ones_like(x))


def dama():
    U = 1.28;h = mapa(U, [(39.5, 0), (36, 7), (30, 19), (26, 28), (12, 60), (5.5, 74)]);n = 10;pl = 2 * pi / n
    P = lambda r, y:(r * U, h(y));b0 = 11.9
    M = torneia([(fundo(b0 * U), 0), (arco(b0 * U, 0, *P(12, 36), .7), 0), (arco(*P(12, 36), *P(10.6, 33.5), -.5), 0), (arco(*P(10.6, 33.5), *P(11.2, 30), -.4), 0), (arco(*P(11.2, 30), *P(13.4, 26), -.9), 0),
                 (reta(P(13.4, 26), P(11.9, 26)), 0), (arco(*P(11.9, 26), 0, h(21.5), 3.), 0)])
    M = M + cordao(b0 * U, 1.2) + cordao(10.6 * U + .2, h(33.5)) + cordao(11.2 * U + .1, h(30)) + cordao(13.4 * U, h(26) + .2, 1.)
    zb, zv, zt = h(26) - .8, h(24.3), h(11.6);R0, R1 = 13.1 * U, 16.6 * U
    Rz = lambda z:R0 + (R1 - R0) * np.clip((z - zb) / (zt - zb), 0, 1.2) ** 1.5
    def F(x, y, z):
        # Dez pontas: de frente, as de trás somem atrás das cinco do desenho.
        q = np.hypot(x, y);a = (np.arctan2(y, x) + pi / 2 + pl / 2) % pl - pl / 2;t = np.clip((z - zv) / (zt - zv), -1, 1.2)
        s = abs(a) * q;W = np.where(t < 0, 40., (1 - np.clip(t, 0, 1)) * (R0 * pl / 2 * 1.02) + .62)
        lado = (W - s) * .93;esp = 1.45 - .6 * np.clip(t, 0, 1) - abs(q - Rz(z));ver = np.minimum(z - zb, zt + 1 - z);k = .5
        g = np.minimum(lado, esp);g = g - k * exp(-abs(lado - esp) / k) * .5;return np.minimum(g, ver)
    M = M + rede(F, (-R1 - 2.5, -R1 - 2.5, zb - 1), (R1 + 2.5, R1 + 2.5, zt + 2), .45)
    for i in range(n):
        a = -pi / 2 + pl * i;M = M + bola((R1 * 1.012 * cos(a), R1 * 1.012 * sin(a), zt + 1.9 * U), 2.45 * U)
    return M


def rei():
    U = 1.34;h = mapa(U, [(39.5, 0), (37, 4.5), (33.5, 11.5), (30, 18.5), (17.4, 47), (12, 57), (5.4, 80)]);k = caminhos('k')
    c = traco(k[2]);i = np.argmax(np.hypot(*(c - [32.5, 30]).T) < 1e-6);j = np.argmax((np.hypot(*(c - [22.5, 23.5]).T) < .3))
    lob = c[i:j + 1];lob = np.c_[(lob[:, 0] - CX) * U, h(lob[:, 1])];lob = lob[lob[:, 0] >= 0];lob[0] = [10 * U, h(30)]
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(lob, axis=0).T))];s = np.linspace(0, 1, 74);A = np.c_[np.interp(s, d / d[-1], lob[:, 0]), np.interp(s, d / d[-1], lob[:, 1])]
    # Quatro lóbulos em diagonal: de frente, de costas e dos lados aparecem os dois do desenho, com o coração no meio.
    # O ponto mais largo do lóbulo cresce para que, visto de frente, chegue à largura do desenho.
    A[:, 0] *= 1 + .12 * suave(h(30), h(20), A[:, 1]) * suave(0, 8 * U, A[:, 0])
    B = np.c_[np.interp(s, [0, .5, .72, 1], [10 * U, 11.6 * U, 9.4 * U, 0]), np.interp(s, [0, .5, .72, 1], [h(30), h(24), h(22.6), h(23.5)])]
    B = ndimage.gaussian_filter1d(B, 4, axis=0, mode='nearest');B[0] = A[0];B[-1] = A[-1]
    T = 224;t = np.linspace(0, 2 * pi, T, endpoint=False);w = abs(sin(2 * t)) ** .55;w = ndimage.gaussian_filter1d(w, 1.1, mode='wrap')
    Q = A[:, None] * w[None, :, None] + B[:, None] * (1 - w[None, :, None]);dist = abs((t + pi / 4) % (pi / 2) - pi / 4)
    ou = np.clip(.5 + (1.05 - dist[None] * np.maximum(Q[..., 0], 5)) / 1.2, 0, 1)
    G = grade(np.stack([Q[..., 0] * cos(t), Q[..., 0] * sin(t), Q[..., 1]], 2), ou);G.leve = np.zeros(len(G.f), bool)
    R = 10.9 * U
    M = torneia([(fundo(R), 0), (arco(R, 0, 10.7 * U, h(37), .2), 0), (arco(10.7 * U, h(37), 10.4 * U, h(33.5), .5), 0), (arco(10.4 * U, h(33.5), 10.1 * U, h(30), .5), 0), (reta((10.1 * U, h(30)), (9 * U, h(30) + .8)), 0)]) + G
    M = M + cordao(R, 1.2) + cordao(10.7 * U, h(36.7)) + cordao(10.4 * U, h(33.4)) + cordao(10.1 * U, h(30))
    # O coração: a gota do meio, do desenho.
    g = traco(k[1]);g = g[g[:, 0] >= CX - 1e-6];g = g[np.argsort(-g[:, 1], kind='stable')];g = np.c_[(g[:, 0] - CX) * U * 1.25, h(g[:, 1])];g[0, 0] = g[-1, 0] = 0
    M = M + torneia([(g, 0)]);zt = h(12)
    # A cruz do desenho é o próprio traço: haste e travessa finas, aqui com corpo, no prumo.
    e = 1.8;za, zb = zt - 2, h(5.4);zc = h(8.4) - .3
    def F(x, y, z):
        def cx(c, m):
            r = .6;q = [abs(v - a) - (b - r) for v, a, b in zip((x, y, z), c, m)];return r - np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q)) - np.minimum(np.maximum.reduce(q), 0)
        return np.maximum(cx((0, 0, (za + zb) / 2), (e, e, (zb - za) / 2)), cx((0, 0, zc), (6.3, e, e)))
    return M + rede(F, (-7.4, -3, za - 1), (7.4, 3, zb + 1), .3, lambda x, y, z:np.ones_like(x)) + cordao(2.2, zt - .1, .85)


def cavalo():
    U, V = 1.3, 1.72;z0 = 5.6;k = caminhos('n');X0 = 25.2
    mm = lambda c:np.c_[(c[:, 0] - X0) * U, z0 + (39 - c[:, 1]) * V]
    a, b = traco(k[0]), traco(k[1]);P = Plano(-31, 25, -14, z0 + 60, .3)
    a = mm(a);a2 = np.vstack([a[a[:, 1] > z0 + .01]]);ini, fim = a2[0], a2[-1]
    # O corpo continua para baixo da base, para chegar nela com a grossura toda.
    corpo = mm(traco(k[0].split('H')[0]));esq = mm(traco('M15 39c0-9 10-6.5 8-21'));corpo = np.vstack([corpo, corpo[-1] + [0, -14], esq[0] + [0, -14], esq])
    m = P.dentro(corpo) | P.dentro(mm(b))
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    f = ndimage.gaussian_filter(m.astype(float), 1.1);cs = plt.contour(P.x, P.y, f.T, [.5]).allsegs[0];cont = max(cs, key=len)[:-1]
    u, d = P.membrana(cont, .0045);u = ndimage.gaussian_filter(u, .7);K = 9.6 ** 2 / u.max()
    from scipy.spatial import cKDTree
    costas = corpo[(corpo[:, 1] > z0 - 6)];costas = costas[:26 * 2 + 200];costas = mm(traco(k[0].split('H')[0]));costas = np.vstack([costas, costas[-1] + np.outer(np.linspace(0, -5, 12), [0, 1])])
    fino = lambda c:cKDTree(np.vstack([c[:-1] + (c[1:] - c[:-1]) * s for s in np.linspace(0, 1, 8)]))
    tc, tm = fino(costas), fino(mm(traco('M24 18c.38 2.91-5.55 7.37-8 9')))
    # Olho e narina, nos lugares do desenho.
    olho, nar = mm(np.array([[14.5, 15.5]]))[0], mm(np.array([[9., 25.5]]))[0]
    def eli(x, z, c, ra, rb, g):
        p, q = x - c[0], z - c[1];return np.hypot((p * cos(g) + q * sin(g)) / ra, (-p * sin(g) + q * cos(g)) / rb)
    def ouro(x, y, z):
        q = np.c_[x, z];dc = tc.query(q)[0];dm = tm.query(q)[0]
        # A borda é uma rampa de 1 mm com o meio na linha certa: o programa corta no meio, e a linha sai lisa.
        s = np.maximum.reduce([np.minimum(.9 - abs(dc - 3.2), z0 + 47 - z), .75 - dm, (1 - eli(x, z, olho, 1.4, 2.6, -rad(28))) * 1.6, (1 - eli(x, z, nar, 1.4, 1.4, 0)) * 1.4])
        return np.clip(.5 + s, 0, 1)
    def F(x, y, z):
        c = P.le(u, x, z) * K - y * y - 1.4 * np.maximum(0, 1 - eli(x, z, olho, 2.1, 3.3, -rad(28)) ** 2);return np.minimum(c / 9, z - z0 + .4)
    M = rede(F, (-28, -11, z0 - 1.5), (20, 11, z0 + 58), .42, ouro);R = 17.4
    return torneia([(fundo(R), 0), (reta((R, 0), (R, z0 - 1)), 0), (arco(R, z0 - 1, R - 1, z0, .3), 0), (reta((R - 1, z0), (0, z0)), 0)]) + cordao(R, 1.2) + cordao(R - .2, z0 - .9, .8) + M


if __name__ == '__main__':
    F = dict(K=rei, Q=dama, B=bispo, N=cavalo, R=torre, P=peao)
    for k in sys.argv[1] if len(sys.argv) > 1 else 'KQRBNP':
        M = F[k]();grava('cburnett', k, M);grava('cburnett_l', k, parte(M, True))
        if not M.leve.all():grava('cburnett_i', k, parte(M, False))
