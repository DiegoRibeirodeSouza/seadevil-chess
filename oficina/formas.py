"""Peças de xadrez a partir de fórmulas. Medidas em milímetros; casa de 50 mm; eixo da peça em z.

Torneadas: uma curva de perfil (r(u), z(u)) girada, com o raio e a altura modulados pelo ângulo:
    P(u,t) = ( r(u)·m(u,t)·cos t , r(u)·m(u,t)·sen t , z(u) + w(u,t) )
Esculpidas: superfície implícita. A silhueta é uma curva fechada no plano; dentro dela resolve-se a equação da
membrana (Poisson, lap u = -1, u = 0 na borda) e a peça é o conjunto dos pontos com z² = k·u(x,y). É a forma que
uma bolha de sabão tomaria presa àquele contorno, por isso não tem quina nem barriga errada.
"""
import numpy as np
from numpy import pi, sin, cos, tanh, exp, log, sqrt, cosh, arccosh
from scipy import ndimage, sparse
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.sparse.linalg import spsolve
AUREA = (1 + 5 ** .5) / 2


# ---------------------------------------------------------------- curvas
def arco(r0, z0, r1, z1, barriga, n=24):
    """Arco de circunferência entre dois pontos. barriga: flecha em relação à corda (positiva para fora)."""
    a, b = np.array([r0, z0], float), np.array([r1, z1], float)
    t = np.linspace(0, 1, n)[:, None]
    c, L = b - a, np.hypot(*(b - a))
    n_ = np.array([c[1], -c[0]]) / L
    if abs(barriga) < 1e-6:return a + c * t
    R = (L * L / 4 + barriga ** 2) / (2 * abs(barriga));h = np.sign(barriga) * (R - abs(barriga))
    o = (a + b) / 2 - n_ * h
    f0 = np.arctan2(*(a - o)[::-1]);f1 = np.arctan2(*(b - o)[::-1])
    d = (f1 - f0 + pi) % (2 * pi) - pi
    if abs(barriga) > L / 2:d -= np.sign(d) * 2 * pi
    f = f0 + d * t[:, 0]
    return np.c_[o[0] + R * cos(f), o[1] + R * sin(f)]


def catenaria(r0, z0, r1, z1, cintura, n=90):
    """r = a·cosh((z - zc)/b): a curva do cabo pendurado, que passa pelos dois raios e tem a cintura dada."""
    p, q = arccosh(r0 / cintura), arccosh(r1 / cintura)
    b = (z1 - z0) / (p + q);zc = z0 + b * p
    z = np.linspace(z0, z1, n)
    return np.c_[cintura * cosh((z - zc) / b), z]


def anel(r, z, a, n=26, de=-pi / 2, ate=pi / 2):
    """Meio toro que sobressai do corpo."""
    f = np.linspace(de, ate, n)
    return np.c_[r + a * cos(f), z + a * sin(f)]


def gota(z0, R, H, m=1.4, f0=.35, n=90):
    """Curva da lágrima: x = sen t · sen^m(t/2)."""
    t = np.linspace(pi - f0, 0, n)
    r = sin(t) * sin(t / 2) ** m
    z = (cos(pi - f0) * -1 + cos(t)) / (1 + cos(f0))
    r *= R / r.max()
    return np.c_[r, z0 + H * z]


def reamostra(pedacos, passo=.42):
    """Junta trechos (curva, ouro?) e reparte por comprimento de arco. As emendas vivas ganham um arredondado mínimo."""
    pts, ouro = [], []
    for c, o in pedacos:
        c = np.asarray(c, float)
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
        k = max(3, int(np.ceil(d[-1] / passo)) + 1)
        s = np.linspace(0, d[-1], k)
        pts.append(np.c_[np.interp(s, d, c[:, 0]), np.interp(s, d, c[:, 1])]);ouro.append(np.full(k, float(o)))
    return np.vstack(pts), np.concatenate(ouro)


# ---------------------------------------------------------------- malhas
class Malha:
    def __init__(s, v, f, n, ouro):s.v, s.f, s.n, s.ouro = v, f, n, ouro

    def __add__(a, b):return Malha(np.vstack([a.v, b.v]), np.vstack([a.f, b.f + len(a.v)]), np.vstack([a.n, b.n]), np.concatenate([a.ouro, b.ouro]))

    def move(s, d):
        s.v = s.v + np.array(d);return s

    def gira(s, ang, eixo='z'):
        c, e = cos(ang), sin(ang)
        M = {'z': [[c, -e, 0], [e, c, 0], [0, 0, 1]], 'x': [[1, 0, 0], [0, c, -e], [0, e, c]], 'y': [[c, 0, e], [0, 1, 0], [-e, 0, c]]}[eixo]
        s.v, s.n = s.v @ np.array(M).T, s.n @ np.array(M).T;return s


def grade(P, ouro):
    """Malha de uma folha P[u,t], fechada em t. As normais saem das derivadas, não das faces."""
    U, T = P.shape[:2]
    du = np.gradient(P, axis=0);dt = np.roll(P, -1, 1) - np.roll(P, 1, 1)
    n = np.cross(dt, du);L = np.linalg.norm(n, axis=2, keepdims=True)
    # Nos polos a derivada some: vale a normal do anel vizinho, para cima ou para baixo.
    ruim = L[..., 0] < 1e-9
    n = n / np.maximum(L, 1e-12)
    for i in (0, U - 1):
        if ruim[i].any():n[i] = [0, 0, -1 if i == 0 else 1]
    a = (np.arange(U - 1)[:, None] * T + np.arange(T)).ravel()
    b = (np.arange(U - 1)[:, None] * T + (np.arange(T) + 1) % T).ravel()
    f = np.vstack([np.c_[a, b, b + T], np.c_[a, b + T, a + T]])
    v = P.reshape(-1, 3)
    A = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    return Malha(v, f[A > 1e-9], n.reshape(-1, 3), ouro.reshape(-1))


def torneia(pedacos, m=None, w=None, T=192, passo=.42, tinge=None):
    p, o = reamostra(pedacos, passo)
    t = np.linspace(0, 2 * pi, T, endpoint=False)
    r, z = p[:, :1], p[:, 1:]
    s = np.linspace(0, 1, len(p))[:, None]
    R = r * (m(r, z, t[None], s) if m else 1);Z = z + (w(r, z, t[None], s) if w else 0)
    R = np.broadcast_to(R, (len(p), T));Z = np.broadcast_to(Z, (len(p), T))
    P = np.stack([R * cos(t), R * sin(t), Z], 2)
    O = np.broadcast_to(o[:, None], (len(p), T)).copy()
    if tinge:O = np.clip(np.maximum(O, tinge(r, z, t[None], s)), 0, 1)
    return grade(P, O)


def rede(F, lo, hi, h, ouro=None):
    """Superfície F = 0 (F > 0 dentro), por redes de superfície, com os vértices levados à raiz pelo gradiente."""
    ax = [np.arange(a, b + h, h) for a, b in zip(lo, hi)]
    G = F(*np.meshgrid(*ax, indexing='ij')).astype(np.float32)
    d = G > 0
    cel = np.zeros(tuple(k - 1 for k in d.shape), int)
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):cel += d[i:d.shape[0] - 1 + i, j:d.shape[1] - 1 + j, k:d.shape[2] - 1 + k]
    viva = (cel > 0) & (cel < 8)
    idx = np.full(viva.shape, -1);idx[viva] = np.arange(viva.sum())
    c = np.argwhere(viva)
    soma = np.zeros((len(c), 3));cont = np.zeros(len(c))
    cant = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    for a in cant:
        for e in range(3):
            if a[e]:continue
            b = list(a);b[e] = 1
            ga = G[tuple((c + a).T)];gb = G[tuple((c + b).T)]
            q = (ga > 0) != (gb > 0)
            t = np.where(q, ga / np.where(q, ga - gb, 1), 0)
            pt = c + np.array(a) + np.outer(t, np.eye(3)[e])
            soma[q] += pt[q];cont[q] += 1
    v = np.array(lo) + h * soma / cont[:, None]
    fs = []
    for e in range(3):
        u, w = (e + 1) % 3, (e + 2) % 3
        s0 = [slice(None)] * 3;s1 = list(s0);s0[e] = slice(0, -1);s1[e] = slice(1, None)
        A, B = d[tuple(s0)], d[tuple(s1)]
        p = np.argwhere(A != B);p = p[(p[:, u] > 0) & (p[:, w] > 0) & (p[:, u] < d.shape[u] - 1) & (p[:, w] < d.shape[w] - 1)]
        E = np.eye(3, dtype=int)
        q = np.stack([idx[tuple((p - E[u] - E[w]).T)], idx[tuple((p - E[w]).T)], idx[tuple(p.T)], idx[tuple((p - E[u]).T)]], 1)
        inv = ~A[tuple(p.T)]
        q[inv] = q[inv][:, ::-1]
        fs += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    f = np.vstack(fs)
    # Os vértices finais usam a fórmula, e não a grade: normais sem degrau.
    def val(x):
        Plano.ordem = 3
        try:return F(*x.T)
        finally:Plano.ordem = 1
    def grad(x, e=.6 * h):return np.stack([(val(x + e * k) - val(x - e * k)) / (2 * e) for k in np.eye(3)], 1)
    for _ in range(4):
        g = grad(v);v = v - .7 * (val(v) / np.maximum((g ** 2).sum(1), 1e-9))[:, None].clip(-h, h) * g
    g = grad(v, .9 * h);n = -g / np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]
    return Malha(v, f, n, ouro(*v.T) if ouro else np.zeros(len(v)))


# ---------------------------------------------------------------- membrana
def curva(pontos, n=900, quinas=()):
    """Curva fechada suave pelos pontos (spline cúbica por comprimento de corda). quinas: índices em que o traço dobra."""
    p = np.array(pontos, float)
    if not len(quinas):
        q = np.vstack([p, p[:1]]);d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T) ** .6)]
        return CubicSpline(d, q, bc_type='periodic')(np.linspace(0, d[-1], n, endpoint=False))
    k = sorted(quinas);p = np.roll(p, -k[0], 0);k = [i - k[0] for i in k] + [len(p)]
    q = np.vstack([p, p[:1]]);out = []
    for a, b in zip(k[:-1], k[1:]):
        s = q[a:b + 1]
        if len(s) == 2:out.append(s[0] + (s[1] - s[0]) * np.linspace(0, 1, 30, endpoint=False)[:, None]);continue
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(s, axis=0).T) ** .6)]
        out.append(CubicSpline(d, s, bc_type='natural')(np.linspace(0, d[-1], 40 * (b - a), endpoint=False)))
    return np.vstack(out)


class Plano:
    """Grade do plano da silhueta, com as contas que se fazem nela."""
    ordem = 1

    def __init__(s, x0, x1, y0, y1, h=.25):
        s.h, s.x, s.y = h, np.arange(x0, x1 + h, h), np.arange(y0, y1 + h, h)
        s.X, s.Y = np.meshgrid(s.x, s.y, indexing='ij')

    def dentro(s, c):
        from matplotlib.path import Path
        return Path(c).contains_points(np.c_[s.X.ravel(), s.Y.ravel()]).reshape(s.X.shape)

    def dist(s, m):
        """Distância com sinal até a borda (positiva dentro), com precisão menor que a da grade."""
        return s.h * (ndimage.distance_transform_edt(m) - ndimage.distance_transform_edt(~m))

    def distc(s, c):
        from scipy.spatial import cKDTree
        fino = np.vstack([c + (np.roll(c, -1, 0) - c) * t for t in (0, .25, .5, .75)])
        d = cKDTree(fino).query(np.c_[s.X.ravel(), s.Y.ravel()])[0].reshape(s.X.shape)
        return np.where(s.dentro(c), d, -d)

    def membrana(s, c, tensao=0.):
        """lap u - tensao·u = -1 dentro da curva, u = 0 na borda. Fora, u segue negativo com a mesma inclinação."""
        d = s.distc(c);m = d > 0
        idx = np.full(m.shape, -1);idx[m] = np.arange(m.sum());N = m.sum()
        # Perto da borda a distância real até ela entra na conta (Shortley-Weller simplificado): sem isso a silhueta sairia em degraus.
        li, co, va = [], [], [];diag = np.full(N, tensao * s.h ** 2)
        I = np.argwhere(m);dd = d[m]
        for e in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            J = I + e;viz = idx[tuple(J.T)];ok = viz >= 0
            li.append(np.nonzero(ok)[0]);co.append(viz[ok]);va.append(np.full(ok.sum(), -1.));diag[ok] += 1
            db = -d[tuple(J[~ok].T)];t = dd[~ok] / np.maximum(dd[~ok] + db, 1e-9)
            diag[~ok] += 1 / np.clip(t, .12, 1)
        A = sparse.csc_matrix((np.concatenate(va + [diag]), (np.concatenate(li + [np.arange(N)]), np.concatenate(co + [np.arange(N)]))), (N, N))
        u = np.zeros(m.shape);u[m] = spsolve(A, np.full(N, s.h ** 2))
        # inclinação na borda, levada para fora
        perto = m & (d > .8 * s.h) & (d < 2.6 * s.h);inc = np.where(perto, u / np.maximum(d, 1e-6), 0)
        ii = ndimage.distance_transform_edt(~perto, return_distances=False, return_indices=True)
        fora = d * ndimage.gaussian_filter(inc[tuple(ii)], 2)
        return np.where(m, u, fora), d

    def le(s, campo, x, y):
        return ndimage.map_coordinates(campo, [(x - s.x[0]) / s.h, (y - s.y[0]) / s.h], order=Plano.ordem, mode='nearest')


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1);return t * t * (3 - 2 * t)
