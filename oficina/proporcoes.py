"""Áurea e Fibonacci em 3D: os corpos dos conjuntos planos (plano.py), agora sólidos. python3 proporcoes.py aurea|fibonacci [peças] -> malhas/

Áurea. O perfil torneado é a espiral r = a·φ^(θ/90°), a mesma do desenho plano, sem esticar: abre no pé, sobe pela haste e se enrola no
capitel. A altura de um andar é a·√5. Cada andar é o de baixo dividido por φ. A dama tem 5 pétalas e mais 5 menores (÷φ), a 36 graus: no
pentágono, a diagonal é φ vezes o lado. A torre é um retângulo áureo girado, com 5 ameias, cada uma φ vezes o vão. O cavalo-marinho é um tubo
cujo raio e cuja distância ao centro caem juntos, φ por quarto de volta.

Fibonacci. Raios 13, 8, 5, 3, 2 e, entre um e o seguinte, um quarto de círculo cujo raio é a diferença, que também é da sequência. As hastes
medem 13, 8, 5 ou 3. A ogiva do bispo vem do triângulo 5, 12, 13. A dama tem 8 pontas, a torre 5 ameias (5 cheias para 3 de vão).
O cavalo-marinho segue quartos de círculo de 21, 13, 8, 5, 3 e 2.
"""
import sys, os
from formas import *
from conjuntos import une, folha, grava
from scipy.spatial import cKDTree
PHI = AUREA
rad = np.radians
torneia_fina, rede_ = torneia, rede


# As partes torneadas já nascem leves, com um anel só onde a curva pede e arestas vivas de verdade. Só as implícitas passam por leves.py.
def poda(c, tol=.022):
    c = np.asarray(c, float)
    if len(c) < 3:return c
    d = c[-1] - c[0];L = np.hypot(*d);e = abs(d[0] * (c[:, 1] - c[0, 1]) - d[1] * (c[:, 0] - c[0, 0])) / L if L > 1e-9 else np.hypot(*(c - c[0]).T)
    k = int(e.argmax());return np.vstack([poda(c[:k + 1], tol)[:-1], poda(c[k:], tol)]) if e[k] > tol else c[[0, -1]]


def torneia(pedacos, m=None, w=None, T=0, passo=.42, tinge=None):
    """Cada trecho é uma folha própria: a normal não atravessa a emenda. m e w deformam pelo ângulo, e aí a volta tem mais divisões."""
    M = None;T = 160 if m or w else min(T, 28) if T and T <= 48 else 68;t = np.linspace(0, 2 * pi, T, endpoint=False)
    todos = np.vstack([np.asarray(c, float) for c, o in pedacos]);tot = np.hypot(*np.diff(todos, axis=0).T).sum()
    for c, o in pedacos:
        c = np.asarray(c, float)
        if np.hypot(*np.diff(c, axis=0).T).sum() < 1e-6:continue
        fina = CurvaN(c);q = poda(c)
        if m or w:q = np.vstack([np.c_[np.interp(np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / 1.3) + 1)), [0, 1], [a[0], b[0]]), np.interp(np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / 1.3) + 1)), [0, 1], [a[1], b[1]])][:-1] for a, b in zip(q[:-1], q[1:])] + [q[-1:]])
        z = np.zeros_like(q[:, :1]);R = q[:, :1] * (m(q[:, :1], q[:, 1:], t[None], z) if m else 1) * np.ones(T);Z = q[:, 1:] + (w(q[:, :1], q[:, 1:], t[None], z) if w else 0) * np.ones(T)
        g = grade(np.stack([R * cos(t), R * sin(t), Z], 2), np.full((len(q), T), float(o)))
        if not (m or w):
            n = fina(q);g.n = np.stack([n[:, :1] * cos(t), n[:, :1] * sin(t), n[:, 1:] * np.ones(T)], 2).reshape(-1, 3)
        M = g if M is None else M + g
    M.leve = np.ones(len(M.f), bool);return M


def CurvaN(c):
    """Normal exata do perfil em cada ponto dele."""
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))];k = np.r_[True, np.diff(d) > 1e-9];c, d = c[k], d[k];t = np.gradient(c, d, axis=0) if len(c) > 1 else np.array([[1, 0.]])
    from scipy.spatial import cKDTree as A
    a = A(c)
    def f(q):
        v = t[a.query(q)[1]];n = np.c_[v[:, 1], -v[:, 0]];return n / np.maximum(np.hypot(*n.T), 1e-9)[:, None]
    return f


def rede(*a, **k):
    M = rede_(*a, **k);M.leve = np.zeros(len(M.f), bool);return M


def soma(a, b):
    M = Malha(np.vstack([a.v, b.v]), np.vstack([a.f, b.f + len(a.v)]), np.vstack([a.n, b.n]), np.concatenate([a.ouro, b.ouro]))
    if hasattr(a, 'leve') and hasattr(b, 'leve'):M.leve = np.concatenate([a.leve, b.leve])
    return M


Malha.__add__ = soma


def setores(perfil, meio, n, k=9):
    """Blocos em arco (ameias): o perfil fechado (r, z) varre 2·meio em volta do eixo, n vezes, e ganha tampas planas."""
    c = np.asarray(perfil, float);V, F, N = [], [], [];b = 0;L = len(c)
    ce = c.mean(0)
    for i in range(n):
        a = -pi / 2 + 2 * pi / n * i + np.linspace(-meio, meio, k)
        for j in range(L):                                             # cada lado é uma folha com a sua normal
            p, q = c[j], c[(j + 1) % L];d = q - p;nn = np.array([d[1], -d[0]]) / np.hypot(*d);nn = nn if nn @ ((p + q) / 2 - ce) > 0 else -nn
            for u in (p, q):V.append(np.c_[u[0] * cos(a), u[0] * sin(a), np.full(k, u[1])]);N.append(np.c_[nn[0] * cos(a), nn[0] * sin(a), np.full(k, nn[1])])
            for m in range(k - 1):F += [[b + m, b + m + 1, b + k + m + 1], [b + m, b + k + m + 1, b + k + m]]
            b += 2 * k
        for s in (0, -1):
            g = a[s];tn = np.array([-sin(g), cos(g), 0]) * (1 if s else -1);V.append(np.c_[c[:, 0] * cos(g), c[:, 0] * sin(g), c[:, 1]]);N.append(np.tile(tn, (L, 1)));F += [[b, b + m, b + m + 1] for m in range(1, L - 1)];b += L
    V, F, N = np.vstack(V), np.array(F), np.vstack(N);x = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]);inv = (x * N[F[:, 0]]).sum(1) < 0;F[inv] = F[inv][:, ::-1]
    M = Malha(V, F, N, np.zeros(len(V)));M.leve = np.ones(len(F), bool);return M


def ameias(L, e, z0, z1, meio, n, c=.55):
    return setores([[L, z0], [L, z1 - c], [L - c * .3, z1 - c * .3], [L - c, z1], [L - e + c, z1], [L - e + c * .3, z1 - c * .3], [L - e, z1 - c], [L - e, z0]], meio, n)


def esfera(c, r, ouro=1, T=48):
    f = np.linspace(pi, 0, 26);return torneia([(np.c_[r * sin(f), c[2] + r * cos(f)], ouro)], T=T, passo=r * .12).move([c[0], c[1], 0])


def espiral_aurea(c, a, de, ate, cresce=1, passo=3):
    """Em graus, com z para cima. O raio vale a em 'de' e multiplica (ou divide) por φ a cada quarto de volta."""
    g = np.linspace(de, ate, max(4, int(abs(ate - de) / passo)));r = a * PHI ** (cresce * abs(g - de) / 90)
    return np.c_[c[0] + r * cos(rad(g)), c[1] + r * sin(rad(g))]


def prato(R, h=3.6):
    q = np.linspace(-pi / 2, 0, 10);t = np.linspace(0, pi / 2, 10)
    return [(np.array([[0, 0], [R - 1, 0]]), 0), (np.c_[R - 1 + cos(q), 1 + sin(q)], 0), (np.array([[R, 1], [R, h - 1.1]]), 0), (np.c_[R - 1.1 + 1.1 * cos(t), h - 1.1 + 1.1 * sin(t)], 0)]


# ---------------------------------------------------------------- Áurea
def andar(z0, a, haste, volta=300, larg=.40):
    """Um andar da coluna. A espiral sai do pé (raio haste + a), passa pela haste, vira no alto e se enrola num caracol aberto.
    O pé é torneado; no alto, cinco volutas iguais, a 72 graus, que são a mesma curva com espessura."""
    px, pz = haste + a, a * PHI;H = a * (PHI + 1 / PHI)
    fora = espiral_aurea((px, pz), a * PHI, 270, 90 - volta, -1)       # 270 pé, 180 haste, 90 alto, 0 aba
    g = np.linspace(90 - volta, 90, 80);r = a * PHI ** (-(180 - g) / 90) * PHI ** (.95 * ((g - 90 + volta) / volta) ** .8)
    dentro = np.c_[px + r * cos(rad(g)), pz + r * sin(rad(g))]
    alto = dentro[-1, 1];P = Plano(-2, px + a * .62, -2, alto + 2, .09)
    cont = np.vstack([[[-1.5, 0]], fora, dentro, [[-1.5, alto]]]);d2 = P.distc(cont)
    # Núcleo: pé inteiro até a haste e, dali para cima, um fuste que abre pouco.
    pe_ = fora[:np.argmax(fora[:, 1] > pz)];zz = np.linspace(pz, alto, 20)[1:];nuc = np.r_[pe_[:, 1], zz];rn = np.r_[pe_[:, 0], haste * (1 + .55 * ((zz - pz) / (alto - pz)) ** 2)]
    w = larg * a / 2
    def F(x, y, z):
        h = z - z0;R = np.hypot(x, y);t = np.arctan2(y, x) + pi / 2;t = (t + pi / 5) % (2 * pi / 5) - pi / 5;q, l = R * cos(t), R * sin(t)
        c = np.minimum((np.interp(h, nuc, rn) - R) * .75, np.minimum(h + .3, alto - h))
        e = P.le(d2, q, np.clip(h, -1.5, alto + 1.5));m = np.minimum(w, .18 * a + .22 * q);u, v = .9 - e, abs(l) - m + .9
        b = .9 - np.sqrt(np.maximum(u, 0) ** 2 + np.maximum(v, 0) ** 2) - np.minimum(np.maximum(u, v), 0)
        return une(c, np.where(h > pz * .8, b, -9.), .9)
    L = px + a * .5
    return rede(F, (-L, -L, z0 - .6), (L, L, z0 + alto + .6), max(.26, .032 * a)), z0 + alto


def coluna(R, a, haste, n, h=3.6):
    M = torneia(fecha(prato(R, h)));z = h - .1
    for i in range(n):
        m, z = andar(z, a / PHI ** i, haste / PHI ** i);M = M + m;z -= .25
    # Prato que recebe a cabeça: o pé do andar que viria a seguir.
    b = a / PHI ** n * 1.25;q = np.linspace(-pi / 2, pi / 2, 16)
    return M + torneia([(np.array([[0, z], [b, z]]), 0), (np.c_[b + .9 * cos(q), z + .9 + .9 * sin(q)], 1), (np.array([[b, z + 1.8], [0, z + 1.8]]), 0)]), np.array([b, z + 1.8])


def fecha(p, r=0., z=None):
    q = p[-1][0][-1];return p + [(np.array([q, [r, q[1] if z is None else z]]), 0)]


def au_peao():
    M, t = coluna(14.4, 8.0, 3.4, 2);r = 7.4;f = np.linspace(pi - .3, 0, 70)
    return M + torneia([(np.c_[r * sin(f), t[1] - .5 + r * (cos(f) - cos(f[0]))], 0)])


def au_torre():
    M, t = coluna(17.4, 9.9, 4.2, 2);p = [(np.array([[0, t[1] - .2], [t[0], t[1] - .2]]), 0)];L = 13.6;H = 2 * L / PHI;z = t[1];fundo = H / PHI ** 2;e = L / PHI ** 2 * .82
    # Retângulo áureo girado: diâmetro 2L, altura 2L/φ. As ameias medem 1/φ² da altura.
    q = np.linspace(0, pi / 2, 7)
    p += [(np.array([[t[0], t[1] - .2], [L - 5.5, z + .2]]), 0), (np.c_[L - 5.5 + 5.5 * sin(q), z + .2 + 5.5 * (1 - cos(q)) / PHI], 0), (np.array([[L, z + 3.7], [L, z + H - fundo - .4]]), 0)]
    corpo = torneia(p + [(np.array([[L, z + H - fundo - .4], [L, z + H - fundo]]), 0), (np.array([[L, z + H - fundo], [L - e, z + H - fundo]]), 0), (np.array([[L - e, z + H - fundo], [L - e, z + H - fundo - 2.4]]), 0), (np.array([[L - e, z + H - fundo - 2.4], [0, z + H - fundo - 2.9]]), 1)])
    # Cheio : vão = φ : 1, em cinco partes.
    meio = pi / 5 * PHI / (1 + PHI);z0, z1 = z + H - fundo - .8, z + H
    return M + corpo + ameias(L, e, z0, z1, meio, 5)


def gota_aurea(H):
    """A espiral que sai do eixo embaixo e volta a ele em cima. A largura decorre da curva."""
    g = np.linspace(-75, 89, 900);r = PHI ** ((g + 90) / 90);X, Z = r * cos(rad(g)), r * sin(rad(g));d = .66;k = X.argmax()
    i, j = abs(X[:k] - d).argmin(), k + abs(X[k:] - d).argmin()
    c = np.c_[X[i:j] - d, Z[i:j] - Z[i]];c[0, 0] = c[-1, 0] = 0;return c * H / c[-1, 1]


def mitra(perfil, H, U, corte):
    """Sólido torneado de perfil(h) com o corte inclinado da mitra. corte: ponto do plano xz onde ele termina."""
    d = np.array([-sin(.8), cos(.8)])
    def F(x, y, h):
        c = np.minimum((perfil(np.clip(h, 0, H)) - np.hypot(x, y)) * .8, np.minimum(h + .4, H - h))
        per = (x - corte[0]) * d[0] + (h - corte[1]) * d[1];ao = (x - corte[0]) * d[1] - (h - corte[1]) * d[0]
        return np.minimum(c, np.maximum(abs(per) - .95, ao))
    return F


def au_bispo():
    M, t = coluna(16.4, 9.0, 3.6, 2);z = t[1] - 1.2;H = 25.;f = mitra(interp(gota_aurea(H)), H, 1, (-3.0, 13.4))
    return M + rede(lambda x, y, zz:f(x, y, zz - z), (-12, -12, z - 1), (12, 12, z + H + 1), .32) + esfera((0, 0, z + H + .6), 2.2)


def interp(c):
    z, r = c[:, 1], c[:, 0];o = np.argsort(z);z, r = z[o], r[o]
    return lambda h:np.sqrt(np.interp(h, z, r ** 2))


def petala(L, W, abre, giro, z, r0, esp=1.5):
    """Pétala: a linha do meio é um arco da espiral áurea, e a largura, a lente entre dois arcos dela."""
    U, T = 70, 40;s = np.linspace(0, 1, U)
    e = espiral_aurea((0, 0), 1, 0, 90, 1, 1);e = e - e[0];k = e[-1];M = np.array([[k[0], k[1]], [-k[1], k[0]]]) / (k @ k);e = e @ M.T
    x = np.interp(s, e[:, 0], e[:, 0]);y = np.interp(s, e[:, 0], e[:, 1])          # corda de 0 a 1 e a barriga
    lente = np.interp(s, e[:, 0], abs(e[:, 1]));lente = lente / lente.max()
    c, q = cos(abre), sin(abre)
    # Corda inclinada para fora; a barriga também fica para fora, e a ponta volta a subir.
    R = r0 + L * (x * q + abs(y) * c * .8);Z = z + L * (x * c - abs(y) * q * .8)
    tg = np.gradient(np.c_[R, Z], axis=0);tg /= np.hypot(*tg.T)[:, None];nr, nz = tg[:, 1], -tg[:, 0]
    t = np.linspace(0, 2 * pi, T, endpoint=False);w = np.maximum(lente, 0) ** .9 * W;h = esp * np.sqrt(np.clip(lente, 0, 1))
    w[0] = w[-1] = h[0] = h[-1] = 0
    a = w[:, None] * cos(t);b = h[:, None] * sin(t) - .32 * a ** 2 / W            # em concha
    P = np.stack([R[:, None] + nr[:, None] * b, a, Z[:, None] + nz[:, None] * b], 2)
    m = grade(P, np.zeros((U, T)))
    if (m.n * (m.v - np.repeat(P.mean(1), T, 0))).sum() < 0:m.n, m.f = -m.n, m.f[:, ::-1]      # sempre para fora
    m.leve = np.zeros(len(m.f), bool);return m.gira(giro), np.array([R[-1] * cos(giro), R[-1] * sin(giro), Z[-1]])


def au_dama():
    M, t = coluna(18.8, 10.7, 4.3, 3);z = t[1] - .4
    f = np.linspace(pi - .6, 0, 40);M = M + torneia([(np.c_[4.6 * sin(f), z + 3.2 + 4.6 * cos(f)], 0)])
    for i in range(5):
        for L, W, ab, r0, g, b in ((25, 6.4, .62, 1.2, 0, 1.75), (25 / PHI ** .5, 6.4 / PHI ** .5, .24, .6, pi / 5, 0)):
            q, pt = petala(L, W, ab, i * 2 * pi / 5 + g - pi / 2, z - .4, r0);M = M + q
            if b:M = M + esfera(pt, b, T=32)
    return M + esfera((0, 0, z + 25 / PHI ** .5 + 1.6), 2.5) + torneia([(np.c_[np.linspace(3.2, 1.2, 12), np.linspace(z, z + 21, 12)], 0)], T=32)


def cruz_aurea(z0, b=6.4, esp=1.9):
    """Cruz pátea. Cada quina entre os braços é um quarto de volta da espiral."""
    t = b / PHI ** 2;P = Plano(-b - 3, b + 3, -4, 2 * b + 7, .14);cy = b * 1.18
    X, Y = abs(P.X), abs(P.Y - cy)
    lar = lambda s:t * .72 * PHI ** (2.1 * np.clip(s / b, 0, 1) ** 1.7)
    m = ((X < lar(Y)) & (P.Y < cy + b) & (P.Y > -3)) | ((Y < lar(X)) & (X < b))
    d = P.dist(ndimage.gaussian_filter(m.astype(float), 1.4) > .5);d = ndimage.gaussian_filter(d, .8)
    def F(x, y, z):
        q = P.le(d, x, z - z0);c = .8;u = np.stack([c - q, abs(y) - esp + c]);return c - np.sqrt((np.maximum(u, 0) ** 2).sum(0)) - np.minimum(u.max(0), 0)
    return rede(F, (-b - 1.5, -esp - 1, z0 - 3), (b + 1.5, esp + 1, z0 + 2 * b + 2.6), .3, lambda x, y, z:np.ones_like(x))


def au_rei():
    M, t = coluna(19.5, 11.1, 4.6, 3);z = t[1];a = 10.4
    # Copa: o lóbulo é a espiral que sai do eixo embaixo, abre, e mergulha de novo no meio. Girada, vira uma maçã.
    g = np.linspace(-111.4, 180, 160);r = a * PHI ** (-(g + 111.4) / 90);cx = -r[0] * cos(rad(g[0]))
    c = np.c_[cx + r * cos(rad(g)), r * sin(rad(g))];c[:, 1] += z - .6 - c[0, 1];c[0, 0] = 0;k = np.argmax(c[:, 0] < .01 + (np.arange(len(c)) < 40) * -9) or len(c)
    c = c[:k];c = c[c[:, 0] >= 0]
    fundo = c[-1]
    gomo = lambda r, z, t, s:1 - .13 * (1 - abs(cos(2.5 * (t + pi / 2))) ** .7) * np.minimum(1, r / 5)
    return M + torneia([(c, 0), (np.array([fundo, [0, fundo[1] - .2]]), 1)], m=gomo, T=240) + cruz_aurea(c[:, 1].max() + 1., 5.6)


def cavalo_tubo(E, Rr, S, aneis, junta, extras, ouros, base, lim, s0, prof=.085):
    """Tubo de raio Rr(s) em volta da espinha E(s), no plano xz, com sulcos nas posições 'aneis' de s. Em 3D a seção é quase um círculo."""
    P = Plano(lim[0] - 1, lim[1] + 1, lim[2] - 1, lim[3] + 1, .2);xy = np.c_[P.X.ravel(), P.Y.ravel()];melhor = np.full(len(xy), -99.);sb = np.zeros(len(xy))
    for j in range(0, len(S), 2):
        v = Rr[j] - np.hypot(xy[:, 0] - E[j, 0], xy[:, 1] - E[j, 1]);g = v > melhor;melhor[g] = v[g];sb[g] = S[j]
    sb = sb.reshape(P.X.shape);RR = np.interp(sb, S, Rr);dp = RR - melhor.reshape(P.X.shape)
    su = np.min([abs(sb - a) / (.10 * np.interp(a, S, Rr) + .12) for a in aneis], 0)
    su = ndimage.gaussian_filter(su, .8)
    def F(x, y, z):
        r, d2, q = P.le(RR, x, z), P.le(dp, x, z), P.le(su, x, z)
        c = r * (1 - prof * exp(-q ** 2 * .8)) - np.sqrt(d2 ** 2 + (y / .92) ** 2)
        return extras(c, x, y, z)
    def ouro(x, y, z):return np.clip(np.maximum(ouros(x, y, z), junta * (1 - suave(.75, 1.25, P.le(su, x, z)))), 0, 1)
    return base + rede(F, (lim[0], -11, lim[2]), (lim[1], 11, lim[3]), .36, ouro)


def espinha(q, n=900):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))];S = np.linspace(0, d[-1], n)
    return CubicSpline(d, q[:, :2])(S), PchipInterpolator(d, q[:, 2])(S), S, d


def au_cavalo():
    R = 17.6;k = 1.;topo = 28.5;cx, cz = -1.6, 3.6 + topo * PHI ** (-200 / 90 * 0 - 2) * 1 + 11.6
    base = torneia(fecha(prato(R, 3.6) + [(np.array([[R - 1.1, 3.6], [10.5, 3.6]]), 0), (espiral_aurea((10.5, 3.6 + 4.2), 4.2, 270, 180, -1), 0)]))
    # g cresce para dentro: 0 no alto, 90 nas costas (direita), 180 embaixo, 270 à esquerda, 360 de novo em cima.
    r = lambda g:topo * PHI ** (-g / 90)
    m = (1 + 1 / PHI) / 2;l = (1 - 1 / PHI) / 2
    g = np.arange(-22, 470, 6.);C = np.c_[cx + m * r(g) * sin(rad(g)), cz + m * r(g) * cos(rad(g)), l * r(g) * 1.06]
    baixo = (C[:, 1] - C[:, 2]).min();C[:, 1] += 6.6 - baixo;cz_ = cz + 6.6 - baixo
    f = C[0];Rc = f[2] * PHI ** .1;ax = np.array([-cos(.66), -sin(.66)]);L = Rc * PHI ** 1.62;o = f[:2] + ax * 1.2
    # Cabeça e focinho: a meia largura cai φ³ do olho à ponta.
    cab = np.array([[*(o + ax * L * s), Rc * PHI ** (-2.45 * s)] for s in np.linspace(1, 0, 9)])
    q = np.vstack([cab, C[2:]]);E, Rr, S, d = espinha(q);gs = d[len(cab):]
    aneis = np.interp(np.cumsum(np.r_[8., 90 / PHI ** 2 * np.ones(12)]) - 22, g[2:], gs)
    olho = o + np.array([.3, 1.1]);yo = .92 * np.sqrt(max(Rc ** 2 - 1.2, 1))
    def extras(c, x, y, z):
        for i in range(6):
            a = 2 + i * 21.;b0 = np.array([cx + .95 * r(a) * sin(rad(a)), 0, cz_ + .95 * r(a) * cos(rad(a))]);h = r(a) * PHI ** -2.9 + 1.2
            v = np.array([sin(rad(a - 16)), 0, cos(rad(a - 16))]);c = une(c, folha(x, y, z, b0 - v * 1.4, b0 + v * h, .26 * h, 1.35, 0), .5)
        for s in (-1, 1):c = une(c, 2.0 - np.sqrt((x - olho[0]) ** 2 + (z - olho[1]) ** 2 + (y - s * (yo - .9)) ** 2), .4)
        w = cab[0];return une(c, 2.0 - np.sqrt((((x - w[0]) * ax[0] + (z - w[1]) * ax[1]) * 1.9) ** 2 + ((x - w[0]) * ax[1] - (z - w[1]) * ax[0]) ** 2 + y ** 2), .6)
    def ouros(x, y, z):
        o1 = (np.sqrt((x - olho[0]) ** 2 + (z - olho[1]) ** 2 + (abs(y) - yo - .5) ** 2) < 1.35).astype(float)
        rr = np.hypot(x - cx, z - cz_);a = np.degrees(np.arctan2(x - cx, z - cz_));fora = (a > -14) & (a < 118) & (rr > 1.035 * r(a))
        return np.maximum(o1, fora)
    return cavalo_tubo(E, Rr, S, aneis, 1, extras, ouros, base, (q[:, 0].min() - 4, cx + topo + 7, 5.2, q[:, 1].max() + 14), 0, .07)


# ---------------------------------------------------------------- Fibonacci
class Torno:
    """Monta o perfil em unidades da sequência. Cada trecho começa onde o anterior parou."""
    def __init__(s, U, r):s.U, s.r, s.z, s.p = U, r, 0., [(np.array([[0, 0], [r * U - .5, 0]]), 0), (np.array([[r * U - .5, 0], [r * U, .5]]), 0)]
    def sobe(s, h, tom=0):
        a = s.p[-1][0][-1];s.z += h;s.p.append((np.array([a, [s.r * s.U, s.z * s.U]]), tom));return s
    def arco(s, r1, tom=0, cheio=False):
        d = abs(r1 - s.r);t = np.linspace(0, pi / 2, 28);sg = np.sign(r1 - s.r)
        # Cavado: sai na horizontal quando encolhe (e chega na vertical). Cheio: o contrário, como um quarto de esfera.
        if (sg < 0) != cheio:x, y = s.r + sg * d * sin(t), s.z + d * (1 - cos(t))
        else:x, y = s.r + sg * d * (1 - cos(t)), s.z + d * sin(t)
        s.p.append((np.c_[x, y] * s.U, tom));s.r, s.z = r1, s.z + d;return s
    def plano(s, r1, tom=0):s.p.append((np.array([[s.r, s.z], [r1, s.z]]) * s.U, tom));s.r = r1;return s


def fi_pe(U, haste, tres=True):
    t = Torno(U, 13).sobe(3, 1).arco(8).arco(5)
    if tres:t.arco(3)
    return t.sobe(haste, 0)


def fi_peao():
    U = 1.8;t = Torno(U, 8).sobe(2, 1).arco(5).arco(3).sobe(5).arco(5).sobe(1, 1).plano(4, 1);r = 5;f = np.linspace(pi - np.arcsin(.6), 0, 80)
    return torneia(t.p + [(np.array([[4, t.z], [3, t.z]]) * U, 1), (np.c_[r * sin(f), t.z + 4 + r * cos(f)] * U, 0)])


def fi_torre():
    U = 1.36;t = fi_pe(U, 8, False).arco(8).arco(13).sobe(3);z = t.z * U;L, e = 13 * U, 5 * U
    c = torneia(t.p + [(np.array([[L, z], [L - e, z]]), 0), (np.array([[L - e, z], [L - e, z - 2 * U]]), 0), (np.array([[L - e, z - 2 * U], [0, z - 2 * U]]), 1)])
    meio = pi / 5 * 5 / 8;z0, z1 = z - .8, z + 5 * U                   # 5 de ameia para 3 de vão
    return c + ameias(L, e, z0, z1, meio, 5)


def fi_bispo():
    U = 1.34;t = fi_pe(U, 8).arco(5).plano(8).sobe(2, 1).plano(5);z = t.z * U
    # Ogiva: dois círculos de raio 13 com os centros 5 além do eixo; a altura dá 12 exatos (5² + 12² = 13²). Embaixo, arco de raio 3.
    h = np.linspace(0, 15, 400);r = np.where(h < 3, 8 - np.sqrt(np.clip(9 - h ** 2, 0, None)), np.sqrt(np.clip(169 - (h - 3) ** 2, 0, None)) - 5)
    f = mitra(lambda v:np.interp(v / U, h, r) * U, 15 * U, U, (-3 * U, 7.2 * U))
    return torneia(fecha(t.p)) + rede(lambda x, y, zz:f(x, y, zz - z), (-13, -13, z - 1), (13, 13, z + 15 * U + 1), .34) + esfera((0, 0, z + 16 * U), 2 * U)


def fi_dama():
    U = 1.42;t = fi_pe(U, 13).arco(5).arco(8).arco(13);z0 = t.z;t.sobe(8);n = 8;R = 13 * U;pl = 2 * pi / n
    # Oito mordidas em meio círculo e oito pontas.
    raio = R * pl / 2 * .86
    def w(r, z, a, s):
        q = ((a + pl / 2) % pl - pl / 2) * R;corte = np.sqrt(np.clip(1 - (q / raio) ** 2, 0, None)) * raio
        return -corte * suave(z0 * U + .3, t.z * U, z) * (r > 7 * U)
    e = 1.9;zt = t.z * U
    p = t.p + [(anel(R - e / 2, zt, e / 2, de=0, ate=pi, n=14), 0), (np.array([[R - e, zt], [R - e, z0 * U + 1]]), 0), (np.array([[R - e, z0 * U + 1], [7 * U, (z0 - 3) * U]]), 1), (np.array([[7 * U, (z0 - 3) * U], [0, (z0 - 3) * U]]), 1)]
    k = len(t.p) - 1;M = torneia(p[:k]) + torneia(p[k:k + 3], w=w) + torneia(p[k + 3:])
    for i in range(n):
        a = pl * (i + .5) - pi / 2;M = M + esfera(((R - e / 2) * cos(a), (R - e / 2) * sin(a), zt + 1.5 * U), 2 * U * .92, T=32)
    f = np.linspace(pi - .3, 0, 40);return M + torneia([(np.array([[0, (z0 - 3) * U], [3 * U, (z0 - 3) * U]]), 0), (np.array([[3 * U, (z0 - 3) * U], [2 * U, (z0 + 6) * U]]), 0), (np.c_[3 * U * sin(f), (z0 + 8.6) * U + 3 * U * cos(f)], 1)])


def fi_rei():
    U = 1.45;t = fi_pe(U, 13).arco(5).arco(8).arco(13).sobe(2, 1).arco(8, 0, True).arco(5, 0, True).arco(3, 1, True);z = t.z * U
    def F(x, y, zz):
        # Cruz de barras 3 (haste) por 8 de altura e 8 de braço.
        def cx(c, h):
            k = .45;q = [abs(v - m) - (g - k) for v, m, g in zip((x, y, zz - z), c, h)]
            return k - np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q)) - np.minimum(np.maximum.reduce(q), 0)
        return np.maximum(cx((0, 0, 4 * U), (1.5 * U, 1.5 * U, 4.4 * U)), cx((0, 0, 5 * U), (4 * U, 1.5 * U, 1.5 * U)))
    return torneia(fecha(t.p), T=224) + rede(F, (-4 * U - 1, -1.5 * U - 1, z - 2), (4 * U + 1, 1.5 * U + 1, z + 8 * U + 2), .3, lambda x, y, z:np.ones_like(x))


def fi_cavalo():
    U = 1.36;t = Torno(U, 13).sobe(3, 1).arco(8).plano(0);raios = [21, 13, 8, 5, 3, 2];dentro = [13, 8, 5, 3, 2, 1]
    # Quartos de círculo a partir do alto, no sentido do relógio; o centro anda F(n) − F(n+1).
    cx, cz, ang = -7., 0., 90.;pts, junta, cen = [], [], []
    larg = [(a - b) / 2 for a, b in zip(raios, dentro)]
    for i, (a, b) in enumerate(zip(raios, dentro)):
        prox = larg[i + 1] if i < 5 else .45;cen.append((cx, cz, ang))
        for s in np.linspace(0, 1, 10)[:-1]:
            # Por fora a curva é a espiral exata; a largura passa de uma placa à outra ao longo do quarto.
            l = larg[i] + (prox - larg[i]) * suave(.55, 1, s);m = a - l;g = rad(ang - 90 * s);pts.append([cx + m * cos(g), cz + m * sin(g), l])
        pr = raios[i + 1] if i < 5 else 1;g = rad(ang - 90);cx, cz, ang = cx + (a - pr) * cos(g), cz + (a - pr) * sin(g), ang - 90;junta.append(len(pts))
    q = np.array(pts);dz = 5.2 + 2.6 - (q[:, 1] - q[:, 2]).min();q[:, 1] += dz;ce = np.array([cen[0][0], cen[0][1] + dz])
    ax = np.array([-cos(.36), -sin(.36)]);o = q[0, :2] + np.array([-1.4, 0])
    cab = np.array([[*(o + ax * s * 13), r] for s, r in ((1, 1.05), (.85, 1.0), (.66, 1.2), (.48, 2.0), (.3, 3.6), (.12, 4.9), (0, 5.))]);nc = len(cab)
    q = np.vstack([cab, q[3:]]) * U;E, Rr, S, d = espinha(q);ce = ce * U
    # Placas: em cada quarto, juntas a distâncias que caem com a sequência.
    aneis = [d[min(nc - 3 + 9 * i + int(9 * f), len(d) - 1)] for i in range(5) for f in (0, 1 / 3, 2 / 3) if nc - 3 + 9 * i + int(9 * f) > nc + 1]
    olho = o * U + np.array([.2, 1.2]);yo = .92 * 5 * U
    bar = [(82, 5), (64, 5), (47, 3), (32, 3), (19, 2)]
    pt = lambda a, m:ce + m * U * np.array([cos(rad(a)), sin(rad(a))])
    def extras(c, x, y, z):
        for a, h in bar:
            A_, B_ = pt(a, 19.8), pt(a + 4, 21 + h * .95);c = une(c, folha(x, y, z, (A_[0], 0, A_[1]), (B_[0], 0, B_[1]), 1.0 + .38 * h, 1.4), .4)
        for s in (-1, 1):c = une(c, 2.7 - np.sqrt((x - olho[0]) ** 2 + (z - olho[1]) ** 2 + (y - s * (yo - 1.3)) ** 2), .35)
        w = q[0];return une(c, 2.0 - np.sqrt((((x - w[0]) * ax[0] + (z - w[1]) * ax[1]) * 1.9) ** 2 + ((x - w[0]) * ax[1] - (z - w[1]) * ax[0]) ** 2 + y ** 2), .5)
    def ouros(x, y, z):
        o1 = (np.sqrt((x - olho[0]) ** 2 + (z - olho[1]) ** 2 + (abs(y) - yo - .9) ** 2) < 1.75).astype(float)
        rr = np.hypot(x - ce[0], z - ce[1]);a = np.degrees(np.arctan2(z - ce[1], x - ce[0]));return np.maximum(o1, (a > 6) & (a < 92) & (rr > 21.7 * U))
    return cavalo_tubo(E, Rr, S, aneis, 1, extras, ouros, torneia(t.p), (q[:, 0].min() - 4, ce[0] + 25 * U, 10.2, q[:, 1].max() + 14), 0, .07)


PECAS = {'aurea': dict(K=au_rei, Q=au_dama, B=au_bispo, N=au_cavalo, R=au_torre, P=au_peao), 'fibonacci': dict(K=fi_rei, Q=fi_dama, B=fi_bispo, N=fi_cavalo, R=fi_torre, P=fi_peao)}
def parte(M, leve):
    f = M.f[M.leve == leve];u, i = np.unique(f, return_inverse=True);return Malha(M.v[u], i.reshape(-1, 3), M.n[u], M.ouro[u])


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'junta':
        # Depois de leves.py: une as implícitas simplificadas às torneadas.
        for k in 'KQRBNP':
            a, b = np.load(f'malhas/{sys.argv[2]}_l-{k}.npz'), np.load(f'leves/{sys.argv[2]}_i-{k}.npz') if os.path.exists(f'leves/{sys.argv[2]}_i-{k}.npz') else None
            d = {x:a[x] for x in ('v', 'f', 'n', 'ouro')}
            if b is not None:d = dict(v=np.vstack([a['v'], b['v']]), f=np.vstack([a['f'], b['f'] + len(a['v'])]), n=np.vstack([a['n'], b['n']]), ouro=np.concatenate([a['ouro'], b['ouro']]))
            np.savez_compressed(f'leves/{sys.argv[2]}-{k}.npz', **d);print(k, len(d['v']), len(d['f']))
        sys.exit()
    for k in sys.argv[2] if len(sys.argv) > 2 else 'KQRBNP':
        M = PECAS[c][k]();grava(c, k, M);grava(c + '_l', k, parte(M, True))
        if not M.leve.all():grava(c + '_i', k, parte(M, False))
