"""Os dois conjuntos. python3 conjuntos.py [catenaria|nautilus] [peças]  ->  malhas/CONJUNTO-PEÇA.npz"""
import sys
from formas import *
BASE = dict(K=19.5, Q=18.6, B=16.4, N=17.6, R=17.2, P=14.2)


def pe(R, faixa=True):
    """Pé: aresta arredondada, filete de ouro e a borda de onde o corpo nasce."""
    q = np.linspace(-pi / 2, 0, 10)
    a = [(np.array([[0, 0], [R - 1, 0]]), 0), (np.c_[R - 1 + cos(q), 1 + sin(q)], 0), (np.array([[R, 1], [R, 2.6]]), 0)]
    if faixa:a += [(np.array([[R, 2.6], [R - .5, 2.75]]), 0), (anel(R - .7, 3.55, .8), 1), (np.array([[R - .7, 4.35], [R - 1.3, 4.5]]), 0)]
    return a


def gola(r0, z0, r1, r2, z2, a=.8):
    """Disco em lente com filete de ouro na aresta. Entra em (r0, z0) e sai em (r2, z2)."""
    zm = z0 + (z2 - z0) * .5
    return [(arco(r0, z0, r1, zm - a, -.35), 0), (anel(r1 - .15, zm, a), 1), (arco(r1, zm + a, r2, z2, -.35), 0)]


# ---------------------------------------------------------------- Catenária
def cruz(z0, L=6.3, H=12.4, a=1.55, b=3.0, esp=1.75):
    """Cada braço é limitado por catenárias, |y| < a·cosh(x/b): fino no meio, largo na ponta."""
    P = Plano(-L - 3, L + 3, -2, H + 3, .16)
    cy = H * .56
    X, Y = P.X, P.Y - cy
    bx = a * cosh(X / b) - abs(Y);by = a * cosh(Y / b) - abs(X)
    lim_x = L - abs(X) - .035 * Y ** 2;lim_y = np.where(Y > 0, H - cy - Y, Y + cy + 1.5) - .035 * X ** 2
    m = ((bx > 0) & (lim_x > 0)) | ((by > 0) & (lim_y > 0))
    m = ndimage.gaussian_filter(m.astype(float), 1.6)
    d = P.dist(m > .5);d = ndimage.gaussian_filter(d, .8)
    u = np.where(d > 0, d * (2.6 - np.minimum(d, 1.3)) , d * 2.6)
    k = esp ** 2 / u.max()
    M = rede(lambda x, y, z:P.le(u, x, z - z0) * k - y * y, (-L - 1.5, -2.6, z0 - 1.6), (L + 1.5, 2.6, z0 + H + 1.5), .22, lambda x, y, z:np.ones_like(x))
    return M


def cat_peao():
    R = BASE['P']
    return torneia(pe(R) + [(catenaria(R - 1.3, 4.5, 6.4, 25.2, 4.6), 0)] + gola(6.4, 25.2, 9.1, 5.2, 28.4, .7) +
                   [(arco(5.2, 28.4, 0, 46.8, 0)[:1], 0), (np.c_[9.35 * sin(np.linspace(pi - .58, 0, 60)), 37.2 + 9.35 * cos(np.linspace(pi - .58, 0, 60))], 0)])


def cat_torre():
    R = BASE['R'];n = 6
    def w(r, z, t, s):
        # Ameias: onda quadrada amaciada, -tanh(k·cos nt), só na coroa. O vão fica de frente para os lados.
        return -2.7 * tanh(3.6 * cos(n * t)) * suave(46.3, 51.8, z) * suave(6.6, 8.6, r)
    corpo = pe(R) + [(catenaria(R - 1.3, 4.5, 9.2, 36.5, 7.6), 0)] + gola(9.2, 36.5, 12.1, 9.4, 40.0) + \
        [(catenaria(9.4, 40, 13.7, 52.4, 9.2), 0), (anel(12.9, 52.4, .8, de=0, ate=pi / 2, n=10), 0), (np.array([[12.9, 53.2], [9.9, 53.2]]), 0),
         (anel(9.9, 52.4, .8, de=pi / 2, ate=pi, n=10), 0), (np.array([[9.1, 52.4], [8.6, 47.4]]), 0), (arco(8.6, 47.4, 0, 46.2, -.3), 1)]
    return torneia(corpo, w=w, T=288)


def cat_bispo():
    R = BASE['B'];z0 = 48.6
    G = gota(z0, 9.7, 21.6, 1.25, .5)
    def fenda(r, z, t):
        # Plano oblíquo que corta a mitra só de um lado. O corte é forrado de ouro.
        q = abs((z - 60.6) * cos(.72) - r * cos(t) * sin(.72))
        return (1 - suave(.75, 1.25, q)) * suave(.0, .9, cos(t) * r - .4) * (z > z0 + 3)
    M = torneia(pe(R) + [(catenaria(R - 1.3, 4.5, 7.2, 43.6, 4.9), 0)] + gola(7.2, 43.6, 10.4, 4.7, 47.4) + [(np.array([[4.7, 47.4], [G[0, 0], G[0, 1]]]), 0), (G, 0)],
                m=lambda r, z, t, s:1 - .2 * fenda(r, z, t), T=288, passo=.32, tinge=lambda r, z, t, s:fenda(r, z, t) * 1.)
    f = np.linspace(pi - .5, 0, 26)
    return M + torneia([(np.c_[2.15 * sin(f), z0 + 22.7 + 2.15 * cos(f)], 1)], T=64)


def cat_dama():
    R = BASE['Q'];n = 9
    # Coroa: a borda sobe e abre em n pétalas. O cosseno elevado deixa a ponta cheia e o vale estreito.
    def onda(t):return 1 - 2 * abs(sin(n * t / 2)) ** 1.35
    def m(r, z, t, s):return 1 + .075 * onda(t) * suave(66, 76, z) * (r > 5.5)
    def w(r, z, t, s):return 2.35 * onda(t) * suave(66, 75.5, z) * (r > 5.5)
    c = pe(R) + [(catenaria(R - 1.3, 4.5, 8.8, 52.4, 5.1), 0)] + gola(8.8, 52.4, 12.0, 6.6, 56.6) + \
        [(catenaria(6.6, 56.6, 14.0, 75.6, 6.3), 0), (anel(13.35, 75.6, .65, de=0, ate=pi, n=14), 1), (catenaria(12.7, 75.6, 5.6, 69.4, 5.5), 1),
         (arco(5.6, 69.4, 2.2, 74.6, -.7), 1), (np.c_[3.7 * sin(np.linspace(pi - .64, 0, 34)), 77.6 + 3.7 * cos(np.linspace(pi - .64, 0, 34))], 1)]
    return torneia(c, m=m, w=w, T=288)


def cat_rei():
    R = BASE['K']
    c = pe(R) + [(catenaria(R - 1.3, 4.5, 9.4, 56.6, 5.4), 0)] + gola(9.4, 56.6, 12.6, 7.0, 61.0) + \
        [(catenaria(7.0, 61.0, 13.4, 76.6, 6.7), 0), (anel(12.8, 77.3, .8), 1), (arco(12.6, 78.1, 2.7, 83.4, 1.7), 0), (arco(2.7, 83.4, 1.5, 85.2, -.3), 1), (np.array([[1.5, 85.2], [0, 85.4]]), 1)]
    return torneia(c) + cruz(84.6)


# ---------------------------------------------------------------- cavalo: silhueta + membrana
def espiral(cx, cy, r0, f0, voltas, giro=1, cresce=AUREA, n=400):
    """Espiral áurea: r = r0·fi^(-2f/pi). A cada quarto de volta o raio cai pela razão áurea (cresce = razão)."""
    f = np.linspace(0, voltas * 2 * pi, n)
    r = r0 * cresce ** (-2 * f / pi)
    return np.c_[cx + r * cos(f0 + giro * f), cy + r * sin(f0 + giro * f)], r


# Perfil do cavalo olhando para -x. Nuca, testa, focinho, queixo, ganacha, garganta, peito, base, dorso.
CAVALO = [(-2.6, 64.6), (-6.4, 60.4), (-10.0, 55.6), (-14.2, 49.0), (-18.2, 42.6), (-19.6, 39.0), (-18.8, 36.0), (-16.6, 34.6), (-14.4, 35.2),
          (-12.4, 36.6), (-9.0, 38.8), (-5.6, 40.2), (-2.6, 39.0), (-2.2, 35.0), (-4.6, 30.0), (-8.2, 24.6), (-10.9, 19.0), (-11.6, 13.0), (-11.2, 9.0),
          (11.6, 9.0), (13.2, 15.0), (14.2, 23.0), (13.9, 32.0), (12.0, 41.0), (9.0, 48.8), (5.2, 55.4), (1.6, 60.0)]


def une(a, b, k):
    """Máximo suave: a emenda vira uma curva de raio k em vez de um vinco."""
    return np.maximum(a, b) + np.maximum(k - abs(a - b), 0) ** 2 / (4 * k)


def folha(x, y, z, A, B, l, e, giro=0.):
    """Folha (orelha, espinho) de A até B: largura l e espessura e, com perfil sen(pi·s^.7)."""
    A, B = np.array(A, float), np.array(B, float);d = B - A;L = np.linalg.norm(d);d /= L
    lado = np.cross(d, [0, 1, 0]);lado /= np.linalg.norm(lado);nor = np.cross(d, lado)
    lado, nor = lado * cos(giro) + nor * sin(giro), nor * cos(giro) - lado * sin(giro)
    q = [x - A[0], y - A[1], z - A[2]];p = lambda v:q[0] * v[0] + q[1] * v[1] + q[2] * v[2]
    s = np.clip(p(d) / L, 0, 1);w = sin(pi * (.18 + .82 * s) ** .75) + .02
    return e * (w - np.sqrt((p(lado) / l) ** 2 + (p(nor) / e) ** 2 + ((p(d) - s * L) / e) ** 2))


def crista(c, ini, fim, alt, ondas, fundo=2.2):
    """Contorno da crina: a linha do dorso deslocada para fora por uma onda |sen|, que nasce e morre em zero."""
    i, j = [np.argmin(np.hypot(*(c - p).T)) for p in (ini, fim)]
    p = c[np.arange(i, j if j > i else j + len(c)) % len(c)][::3] if (j - i) % len(c) < len(c) / 2 else c[np.arange(j, i if i > j else i + len(c)) % len(c)][::3][::-1]
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))];s = np.linspace(0, d[-1], 400);p = np.c_[np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])]
    t = np.gradient(ndimage.gaussian_filter1d(p, 9, axis=0, mode='nearest'), axis=0);t /= np.hypot(*t.T)[:, None];n = np.c_[t[:, 1], -t[:, 0]]
    if (n[200] @ (p[200] - c.mean(0))) < 0:n = -n
    q = s / d[-1];env = np.minimum(1, sin(pi * np.clip(q, 0, 1)) ** .5 * 1.12)
    o = alt * env * (.72 + .42 * abs(sin(pi * ondas * q ** .92)) ** .8)
    return np.vstack([p + n * o[:, None], (p - n * (fundo * env)[:, None])[::-1]])


def cat_cavalo():
    R = BASE['N']
    base = torneia(pe(R) + [(arco(R - 1.3, 4.5, 12.4, 10.2, -1.6), 0)] + [(anel(12.0, 11.0, .8), 1), (np.array([[12, 11.8], [0, 12.2]]), 0)])
    P = Plano(-24, 22, 4, 72, .2)
    c = curva(CAVALO, quinas=(0, 18, 19));u, d = P.membrana(c, .004)
    larg = 8.8 + 3.3 * exp(-((P.Y - 9) / 13) ** 2) - 2.6 * suave(-6, -19, P.X) * suave(30, 40, P.Y) - 1.9 * suave(50, 66, P.Y)
    def bola(x, y, a, b, g):
        X, Y = P.X - x, P.Y - y;U, W = X * cos(g) + Y * sin(g), -X * sin(g) + Y * cos(g)
        return np.clip(1 - (U / a) ** 2 - (W / b) ** 2, 0, None)
    h2 = larg ** 2 * u / u.max()
    h = np.sqrt(np.clip(h2, 0, None))
    # ganacha (o osso redondo da mandíbula), arcada do olho e osso da face entram como calotas; o resto são sulcos
    rel = 1.9 * np.sqrt(bola(-4.4, 45.4, 7.4, 6.2, .5)) + .9 * bola(-9.2, 53.2, 4.6, 2.2, .9) + .7 * bola(-13.6, 44.6, 6.5, 1.5, .95) + .7 * bola(-17, 39.4, 2.8, 2.4, .9)
    sul = 1.7 * suave(0, .45, bola(-8.6, 51.8, 2.2, 1.15, .7)) + 1.2 * suave(0, .5, bola(-17.2, 40.6, 1.45, .75, 1.1))
    bx = np.linspace(-20.5, -12.2, 60);boca = np.min([np.hypot(P.X - a, P.Y - (36.9 + .23 * (a + 20) + .02 * (a + 20) ** 2)) for a in bx], 0)
    sul = sul + .95 * exp(-(boca / .5) ** 2)
    dentro = suave(0, 1.6, d);h = np.clip(h + (rel - sul) * dentro, .0, None)
    h2 = np.where(d > 0, np.where(dentro > 0, h ** 2, h2), h2)
    yo = float(P.le(h, np.array([-8.7]), np.array([51.7]))[0]) + .45
    def F(x, y, z):
        f = P.le(h2, x, z) - y * y;k = np.sqrt(np.maximum(f, 0) + y * y) - abs(y)
        corpo = np.where(f > 0, k, np.maximum(f, -9) / 3)
        for l in (-1, 1):
            corpo = une(corpo, folha(x, y, z, (-2.2, l * 2.6, 57.5), (-3.2, l * 4.1, 69.4), 2.5, 1.5, l * .5), .8)
            corpo = np.maximum(corpo, 1.0 - np.sqrt((x + 8.7) ** 2 + (z - 51.7) ** 2 + (abs(y) - yo + .25) ** 2))
        return corpo
    def ouro(x, y, z):return (np.sqrt((x + 8.7) ** 2 + (z - 51.7) ** 2 + (abs(y) - yo + .25) ** 2) < 1.12).astype(float)
    M = base + rede(F, (-22, -14, 10.5), (17, 14, 72), .36, ouro)
    cr = crista(c, (-4.8, 62), (13.6, 17), 3.6, 9)
    v, e = P.membrana(cr, .25);K = 1.75 ** 2 / v.max()
    return M + rede(lambda x, y, z:P.le(v, x, z) * K - y * y, (-12, -2.6, 12), (21, 2.6, 71), .3, lambda x, y, z:np.ones_like(x))


# ---------------------------------------------------------------- Nautilus
ANG = 2 * pi / AUREA ** 2  # ângulo áureo, 137,5 graus


def cordas(n, giro, z0, z1, A=.085, p=.55):
    """Cordões em hélice: raio multiplicado por 1 - A(1 - |cos|^p). O sulco leva um fio de metal."""
    fase = lambda z, t:n / 2 * (t - giro * log(np.maximum(z + 12, 1) / 12))
    lim = lambda z:suave(z0, z0 + 4, z) * (1 - suave(z1 - 3, z1, z))
    m = lambda r, z, t, s:1 - A * lim(z) * (1 - abs(cos(fase(z, t))) ** p)
    tinge = lambda r, z, t, s:lim(z) * (1 - suave(.10, .20, abs(cos(fase(z, t))))) * (r > 2)
    return m, tinge


def nau_corpo(k, h, r1, cint):
    R = BASE[k];return pe(R) + [(catenaria(R - 1.3, 4.5, r1, h, cint), 0)] + gola(r1, h, r1 + 3.1, r1 - 1.9, h + 3.6)


def nau_peao():
    n = 89;i = np.arange(n) + .5
    # Filotaxia: cada semente gira o ângulo áureo em relação à anterior, como no miolo do girassol.
    cz = 1 - 2 * i / n;sem = np.c_[np.sqrt(1 - cz ** 2) * cos(ANG * i), np.sqrt(1 - cz ** 2) * sin(ANG * i), cz]
    f = np.linspace(pi - .58, 0, 110);m, tg = cordas(5, 1.7, 5, 25)
    c = nau_corpo('P', 25.2, 6.4, 4.7);c[-1:] = [];c += [(arco(9.5, 27.8, 5.2, 28.6, -.3), 0)]
    from scipy.spatial import cKDTree
    arv = cKDTree(sem)
    t = np.linspace(0, 2 * pi, 256, endpoint=False);S = np.stack([sin(f)[:, None] * cos(t), sin(f)[:, None] * sin(t), np.broadcast_to(cos(f)[:, None], (110, 256))], 2)
    q = arv.query(S)[0];b = np.sqrt(np.clip(1 - (q / .235) ** 2, 0, 1))
    esf = grade(S * (8.75 + 1.05 * b)[..., None] + [0, 0, 37.4], np.zeros((110, 256)))
    return torneia(c, m=m, tinge=tg) + esf


def nau_torre():
    R = BASE['R'];n = 8;m, tg = cordas(8, 1.5, 5, 37)
    def w(r, z, t, s):return -2.5 * tanh(3.4 * cos(n * t)) * suave(46.3, 51.8, z) * suave(6.6, 8.6, r)
    c = nau_corpo('R', 36.5, 9.3, 7.9) + [(catenaria(7.4, 40.1, 13.9, 52.2, 7.3), 0), (anel(13.1, 52.2, .8, de=0, ate=pi / 2, n=10), 0), (np.array([[13.1, 53], [10.1, 53]]), 0),
         (anel(10.1, 52.2, .8, de=pi / 2, ate=pi, n=10), 0), (np.array([[9.3, 52.2], [8.7, 47.4]]), 0), (arco(8.7, 47.4, 0, 46.2, -.3), 1)]
    return torneia(c, m=m, w=w, tinge=tg, T=320)


def nau_bispo():
    m0, tg0 = cordas(8, 1.9, 5, 44);z0, H = 48.4, 24.5
    G = gota(z0, 9.9, H, 1.05, .5, 150)
    # Concha turritela: a volta seguinte é a anterior reduzida por uma razão fixa, logo a hélice é logarítmica.
    volta = lambda z, t:np.log(np.maximum(z0 + H + 5 - z, .5) / 5) / log(1.255) + t / (2 * pi)
    dz = lambda z:suave(z0 + .6, z0 + 3.5, z)
    m = lambda r, z, t, s:m0(r, z, t, s) * (1 - .17 * dz(z) * (1 - abs(sin(pi * volta(z, t))) ** .62))
    tg = lambda r, z, t, s:np.maximum(tg0(r, z, t, s), dz(z) * (1 - suave(.1, .2, abs(sin(pi * volta(z, t))))))
    f = np.linspace(pi - .5, 0, 26)
    return torneia(nau_corpo('B', 43.6, 7.2, 5.1) + [(G, 0)], m=m, tinge=tg, T=288, passo=.3) + torneia([(np.c_[2.0 * sin(f), z0 + H + 1.1 + 2.0 * cos(f)], 1)], T=64)


def nau_dama():
    m0, tg0 = cordas(13, 2.0, 5, 53);n = 8;tw = .5
    # Borda de anêmona: o comprimento da borda cresce mais depressa que o raio, e ela ondula (superfície hiperbólica).
    on = lambda z, t:cos(n * (t - tw * suave(58, 78, z)))
    m = lambda r, z, t, s:m0(r, z, t, s) * (1 + .13 * on(z, t) * suave(64, 77, z) * (r > 5.6))
    w = lambda r, z, t, s:2.1 * on(z, t) * suave(66, 77, z) * (r > 5.6)
    c = nau_corpo('Q', 52.4, 8.6, 5.4) + [(catenaria(6.7, 56, 14.3, 76, 6.2), 0), (anel(13.65, 76, .65, de=0, ate=pi, n=14), 1), (catenaria(13, 76, 5.7, 69, 5.6), 1),
         (arco(5.7, 69, 2.2, 75, -.7), 1), (np.c_[4.1 * sin(np.linspace(pi - .57, 0, 34)), 78.4 + 4.1 * cos(np.linspace(pi - .57, 0, 34))], 0)]
    fz = lambda z, t:n * (t - .06 * (z - 58))
    li = lambda z:suave(57, 60, z) * (1 - suave(68, 74, z))
    tg = lambda r, z, t, s:np.maximum(tg0(r, z, t, s), li(z) * (1 - suave(.1, .2, abs(cos(fz(z, t))))) * (r > 6.2) * (s < .75))
    m1 = lambda r, z, t, s:m(r, z, t, s) * (1 - .06 * li(z) * (r > 6.2) * (s < .75) * (1 - abs(cos(fz(z, t))) ** .55))
    return torneia(c, m=m1, w=w, tinge=tg, T=320)


def nau_rei():
    m0, tg0 = cordas(13, 2.2, 5, 57);n = 13
    fz = lambda z, t:n / 2 * (t - .085 * (z - 60))
    lim = lambda z:suave(62, 66, z) * (1 - suave(82.5, 84, z)) * (1 - (z > 75.8) * (z < 78.2))
    m = lambda r, z, t, s:m0(r, z, t, s) * (1 - .10 * lim(z) * (1 - abs(cos(fz(z, t))) ** .55))
    tg = lambda r, z, t, s:np.maximum(tg0(r, z, t, s), lim(z) * (1 - suave(.1, .2, abs(cos(fz(z, t))))) * (r > 3))
    c = nau_corpo('K', 56.6, 9.2, 5.8) + [(catenaria(7.3, 60.2, 13.6, 76, 6.8), 0), (anel(13.0, 76.8, .8), 1), (arco(12.9, 77.6, 2.7, 84.4, 2.6), 0), (arco(2.7, 84.4, 1.5, 86, -.3), 1), (np.array([[1.5, 86], [0, 86.2]]), 1)]
    return torneia(c, m=m, tinge=tg, T=320) + cruz(85.2)


def nau_cavalo():
    """Cavalo-marinho. A espinha é uma spline com raio variável; a cauda é uma espiral áurea."""
    R = BASE['N']
    base = torneia(pe(R) + [(arco(R - 1.3, 4.5, 12.4, 9.4, -1.6), 0)] + [(anel(12.0, 10.2, .8), 1), (np.array([[11.9, 11.0], [11.3, 10.9], [11.0, 10.3], [10.6, 10.2]]), 0), (arco(10.6, 10.2, 0, 11.9, .5), 0)])
    cx, cz, r0 = -3.4, 20.4, 9.4
    esp, _ = espiral(cx, cz, r0, 0, 1.3, -1, n=60)
    ang = np.linspace(0, 1.3 * 2 * pi, 60)
    # x, z, raio, raio lateral
    pts = [(-18.6, 47.4, 2.1), (-16.6, 48.6, 1.95), (-12.8, 50.9, 2.25), (-9.4, 53.0, 3.7), (-5.2, 55.6, 5.7), (-.6, 55.8, 5.6), (3.4, 52.4, 4.9), (4.8, 47.2, 4.9), (3.6, 41.4, 6.4), (2.0, 35.0, 7.7), (2.6, 28.6, 6.6), (5.2, 23.6, 4.7)]
    cauda = [(a, b, 3.75 * AUREA ** (-1.15 * g / pi)) for (a, b), g in zip(esp[2::4], ang[2::4])]
    q = np.array(pts + cauda);dd = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]
    S = np.linspace(0, dd[-1], 700);E = CubicSpline(dd, q[:, :2])(S);Rr = PchipInterpolator(dd, q[:, 2])(S)
    from scipy.spatial import cKDTree
    arv = cKDTree(E);P = Plano(-24, 20, 6, 74, .2)
    # No plano: campo de cada ponto da espinha; em 3D, a seção é um círculo de raio R(s) com os anéis do corpo.
    xy = np.c_[P.X.ravel(), P.Y.ravel()];di, ii = arv.query(xy, k=1)
    melhor = np.full(len(xy), -99.);sb = np.zeros(len(xy))
    for j in range(0, 700, 2):
        v = Rr[j] - np.hypot(xy[:, 0] - E[j, 0], xy[:, 1] - E[j, 1]);g = v > melhor;melhor[g] = v[g];sb[g] = S[j]
    sb = sb.reshape(P.X.shape);RR = np.interp(sb, S, Rr);dp = RR - melhor.reshape(P.X.shape)
    s0 = dd[7];an = np.where(sb > s0, sb - s0, 0)
    # Anéis cada vez mais juntos: o espaço entre eles acompanha o raio.
    acum = np.cumsum(np.where(S > s0, 1 / (Rr * .62), 0)) * (S[1] - S[0]);fa = np.interp(sb, S, acum)
    forca = suave(s0 - 1, s0 + 6, sb)
    # Distância em mm até o sulco: a fase dividida pela inclinação dela. O fio fica com a mesma largura em toda parte.
    gx, gy = np.gradient(ndimage.gaussian_filter(fa, 1.5), P.h);fio = abs((fa % 1) - .5) / np.maximum(np.hypot(gx, gy), .02)
    def F(x, y, z):
        r, d2, f, a = P.le(RR, x, z), P.le(dp, x, z), P.le(fa, x, z), P.le(forca, x, z)
        rr = r * (1 + a * (.085 * abs(cos(pi * f)) ** .6 - .03))
        corpo = rr - np.sqrt(d2 ** 2 + (y / .92) ** 2)
        for l in (-1, 1):
            corpo = une(corpo, 2.1 - np.sqrt((x + 6.6) ** 2 + (z - 56.4) ** 2 + (y - l * 3.9) ** 2), .5)
        for i in range(5):
            g = -.35 + i * .42;b0 = np.array([-3.4 + 1.7 * i, 0, 59.4 - .35 * abs(i - 1) ** 1.6]);corpo = une(corpo, folha(x, y, z, b0, b0 + 7.4 * (1 - .09 * abs(i - 1.4)) * np.array([sin(g - .2), 0, cos(g - .2)]), 1.5, 1.5), .5)
        # ponta do focinho, em corneta
        return une(corpo, 2.6 - np.sqrt(((x + 19.2) * .84 + (z - 47) * .54) ** 2 * 4.5 + ((z - 47) * .84 - (x + 19.2) * .54) ** 2 + y ** 2), .7)
    def ouro(x, y, z):
        o = (np.sqrt((x + 6.9) ** 2 + (z - 56.5) ** 2 + (abs(y) - 5.7) ** 2) < 1.25).astype(float)
        topo = suave(60.9, 61.6, z + .8 * np.maximum(x, 0))
        su = P.le(forca, x, z) * (1 - suave(.22, .42, P.le(fio, x, z)))
        return np.clip(np.maximum(np.maximum(o, topo), su), 0, 1)
    M = base + rede(F, (-24, -10, 8.6), (17, 10, 71), .34, ouro)
    # Barbatana dorsal em leque, canelada
    leque = curva([(7.2, 28.5), (13.2, 27.6), (16.4, 31.6), (16.6, 37), (14.0, 41.8), (8.0, 43.6), (6.4, 36)], quinas=(0, 5))
    v, e = P.membrana(leque, .25);K = 1.35 ** 2 / v.max();fa2 = np.arctan2(P.Y - 36, P.X - 2)
    v2 = np.where(v > 0, v * (1 - .55 * abs(sin(9 * fa2)) ** 3), v)
    return M + rede(lambda x, y, z:P.le(v2, x, z) * K - y * y, (3, -2.4, 24), (20, 2.4, 47), .28, lambda x, y, z:np.ones_like(x))


# O Diego escolheu o cavalo-marinho nos dois conjuntos (25/12/2026). O cavalo de crina dourada fica em 'cavalo'.
PECAS = {'cavalo': dict(N=cat_cavalo), 'catenaria': dict(K=cat_rei, Q=cat_dama, B=cat_bispo, N=nau_cavalo, R=cat_torre, P=cat_peao),
         'nautilus': dict(K=nau_rei, Q=nau_dama, B=nau_bispo, N=nau_cavalo, R=nau_torre, P=nau_peao)}


def grava(c, k, M):
    np.savez_compressed(f'malhas/{c}-{k}.npz', v=M.v.astype('f4'), f=M.f.astype('i4'), n=M.n.astype('f4'), ouro=M.ouro.astype('f4'))
    print(c, k, len(M.v), 'vértices', len(M.f), 'faces', np.round(np.r_[M.v.min(0), M.v.max(0)], 1), flush=True)


if __name__ == '__main__':
    c = sys.argv[1]
    for k in sys.argv[2] if len(sys.argv) > 2 else 'KQRBNP':grava(c, k, PECAS[c][k]())
