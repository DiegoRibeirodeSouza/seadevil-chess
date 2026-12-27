"""Mármore, o cavalo: o perfil e o relevo gerados no Vertex viram escultura. python3 marmore_cavalo.py [passo em mm]
A foto do perfil dá a silhueta; o mapa de profundidade e o de inclinação dão músculos, olho, narina e crina.
A largura de cada parte (testa, ganacha, focinho, pescoço, peito) vem de medidas de cavalo, e os dois lados são espelhados."""
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.interpolate import RBFInterpolator
import formas
from formas import rede, suave, Malha
E = os.path.expanduser('~/Documentos/seadevil-pecas-vertex/estudos/')
MM, EIXO, FUNDO, ZB = .0292, 1245, 1811, 15.5      # mm por ponto, coluna do eixo, linha de baixo, altura da base
r = 2                                              # trabalha a 1024 pontos
G = lambda n:np.asarray(Image.open(E + n).convert('RGB').resize((1024, 1024), Image.BOX), float)
prof, inc = G('relevo.png')[..., 0], G('normal.png') / 127.5 - 1
mask = nd.binary_fill_holes(nd.binary_opening(prof > 20, iterations=2));V, U = np.mgrid[0:1024, 0:1024] * float(r)
# Busto: o peito e as costas descem em curva até a gola da base.
from scipy.interpolate import PchipInterpolator
dir_ = PchipInterpolator([0, 1080, 1220, 1340, 1480, 1640, 1811, 2048], [2048, 2048, 1812, 1790, 1735, 1640, 1560, 1545])(V);esq = 935
mask &= (U < dir_) & ((V < 1500) | (U > esq - 6));mask0 = mask & (V < 1795)
faixa = (V >= 1790) & (V < 2040) & (U > esq) & (U < 1550);mask |= faixa
def borrao(a, m, s):return nd.gaussian_filter(a * m, s) / np.maximum(nd.gaussian_filter(m.astype(float), s), 1e-3)
# Quanto vale, em mm, um degrau do mapa de profundidade: sai da comparação com o mapa de inclinação.
dentro = nd.binary_erosion(mask & (V < 1780), iterations=12);nz = np.maximum(inc[..., 2], .25);gx, gy = -inc[..., 0] / nz, inc[..., 1] / nz
ps = nd.gaussian_filter(prof, 1.5);dy, dx = np.gradient(ps);q = dentro & (np.hypot(gx, gy) < 1.2)
k1, k2 = (gx[q] @ dx[q]) / (dx[q] @ dx[q]), (gy[q] @ dy[q]) / (dy[q] @ dy[q]);print('degrau: %.3f %.3f pontos; concordância %.2f %.2f' % (k1, k2, np.corrcoef(gx[q], dx[q])[0, 1], np.corrcoef(gy[q], dy[q])[0, 1]))
K = abs(k1 + k2) / 2 * r * MM * 1.05
# Detalhe fino: integra o mapa de inclinação (equação de Poisson, por Fourier). O médio vem da profundidade.
fx, fy = [a * nd.gaussian_filter(dentro.astype(float), 3) * np.sign(k) for a, k in ((gx, k1), (gy, k2))]
wx = np.fft.fftfreq(1024) * 2 * np.pi;wy = wx[:, None];lap = wx ** 2 + wy ** 2;lap[0, 0] = 1
h = np.real(np.fft.ifft2((-1j * wx * np.fft.fft2(fx) - 1j * wy * np.fft.fft2(fy)) / lap)) * r * MM
fino = h - borrao(h, mask0, 9);medio = K * (nd.gaussian_filter(prof, 1.2) - borrao(prof, mask0, 48));medio_g = borrao(medio, mask0, 9)
fino *= 1 - .65 * np.exp(-(np.hypot(U - 440, V - 1310) / 95) ** 4)
det = (medio_g + .8 * (medio - medio_g) + 1.15 * fino) * (1 - suave(1480, 1740, V))
# Boca e narina: o relevo automático as amacia demais. O sulco segue a linha dos lábios no perfil; a narina é uma cova oval.
def perto(p):
    p = np.array(p, float);d = np.full(U.shape, 1e9);s = np.zeros(U.shape);n = len(p) - 1
    for i in range(n):
        a, b = p[i], p[i + 1];ab = b - a;t = np.clip(((U - a[0]) * ab[0] + (V - a[1]) * ab[1]) / (ab @ ab), 0, 1);q = np.hypot(U - a[0] - t * ab[0], V - a[1] - t * ab[1]);m = q < d;d = np.where(m, q, d);s = np.where(m, (i + t) / n, s)
    return d, s
d, s = perto([(497, 1255), (478, 1266), (452, 1292), (424, 1322), (398, 1351), (374, 1386), (366, 1402)])
fundo_ = 1.25 * (1 - .35 * s) * suave(0, .1, s + .06);det += .42 * np.exp(-((d - 21) / 11) ** 2) * (d < 60) - fundo_ * np.exp(-(d / 8.5) ** 2)
# Olho: um globo liso entre as pálpebras, como na escultura clássica.
a = np.radians(12);X, Y = U - 637, V - 731;eo = np.sqrt(((X * np.cos(a) + Y * np.sin(a)) / 40) ** 2 + ((-X * np.sin(a) + Y * np.cos(a)) / 29) ** 2)
q = 1 - suave(.78, 1.02, eo);det = det * (1 - q) + q * (np.median(det[eo < 1]) - .12 + .6 * np.sqrt(np.clip(1.15 - eo ** 2, 0, None)) - .55 * np.exp(-(np.hypot(X + 5, Y + 3) / 11.5) ** 4))
# Vinco das pálpebras, que o relevo automático quase apaga.
det -= .30 * np.exp(-((eo - 1.12) / .10) ** 2)
a = np.radians(58);X, Y = U - 293, V - 1214;e = np.sqrt(((X * np.cos(a) + Y * np.sin(a)) / 47) ** 2 + ((-X * np.sin(a) + Y * np.cos(a)) / 27) ** 2)
det += -1.9 * (1 - suave(.45, 1.05, e)) + .38 * np.exp(-((e - 1.3) / .22) ** 2)
# Meia largura em mm: pontos medidos sobre o perfil.
P = np.array([(250, 1200, 3.4), (300, 1340, 3.0), (430, 1330, 2.7), (330, 1080, 3.2), (420, 850, 3.4), (540, 1050, 3.8), (560, 620, 5.0), (640, 740, 5.9), (620, 440, 4.7), (800, 620, 5.7), (860, 980, 5.7), (700, 900, 5.0), (980, 860, 5.2), (820, 400, 4.5), (1000, 400, 4.0), (1200, 480, 4.1),
              (1080, 700, 4.9), (1010, 1150, 5.0), (1300, 700, 4.9), (1450, 700, 4.3), (1600, 950, 4.7), (1300, 1000, 6.2), (1100, 1350, 6.7), (1450, 1300, 7.9), (1700, 1300, 6.2), (960, 1450, 6.2), (1250, 1550, 9.0), (1600, 1550, 8.4), (1000, 1800, 8.9), (1250, 1800, 9.8), (1540, 1800, 8.9), (1250, 2030, 9.8), (1000, 2030, 8.9), (1540, 2030, 8.9)])
L = RBFInterpolator(P[:, :2], P[:, 2], smoothing=2e2, kernel='thin_plate_spline')(np.c_[U.ravel(), V.ravel()]).reshape(U.shape).clip(2, 10.5)
R0 = np.array([(250, 1250, 120), (600, 500, 120), (420, 850, 150), (300, 1080, 140), (700, 1150, 130), (1000, 1200, 190), (1000, 1600, 330), (1250, 420, 90), (1550, 750, 95), (1750, 1200, 110), (1700, 1600, 330), (1250, 1800, 330)])
ro = RBFInterpolator(R0[:, :2], R0[:, 2], smoothing=1e3)(np.c_[U.ravel(), V.ravel()]).reshape(U.shape).clip(80, 330)
from PIL import ImageDraw
def poli(p):
    i = Image.new('L', (1024, 1024));ImageDraw.Draw(i).polygon([(a / r, b / r) for a, b in p], fill=1);return np.asarray(i) > 0
orelha = nd.binary_opening(mask & poli([(640, 120), (780, 120), (935, 335), (905, 500), (800, 500), (716, 400)]), iterations=2)
cabeca = nd.binary_opening(nd.binary_closing(mask & ~poli([(560, 100), (980, 100), (925, 325), (800, 372), (715, 398), (690, 330)]), iterations=6), iterations=3)
sd = lambda m:nd.gaussian_filter(nd.distance_transform_edt(m) - nd.distance_transform_edt(~m), 1.6) * r
def bojo(d, ro):x = np.clip(1 - d / ro, 0, None);return np.where(d < 0, 2 * d / ro, 1 - x * x)
W2 = bojo(sd(cabeca), ro) * np.maximum(L + det, .9) ** 2
O2 = np.maximum(bojo(sd(orelha), 62.), -3) * np.maximum(1.45 + 1.2 * (medio - borrao(medio, orelha, 14)), .5) ** 2
W2, O2 = [np.clip(a, -40, None).astype('f4') for a in (W2, O2)]
def ler(A, x, z):return nd.map_coordinates(A, [((FUNDO - (z - ZB) / MM) / r).ravel(), ((x / MM + EIXO) / r).ravel()], order=1 if x.size > 3e6 else 3, mode='nearest', prefilter=x.size <= 3e6).reshape(x.shape)
CO = None
def F(x, y, z):
    if x.ndim == 3:
        a = ler(W2, x[:, 0], z[:, 0])[:, None];o = ler(O2, x[:, 0], z[:, 0])[:, None]
    else:a, o = ler(W2, x, z), ler(O2, x, z)
    yo = 2.75 + .16 * np.clip(z - (ZB + (FUNDO - 480) * MM), -2, 12)
    A = a - y * y;B = (o - (np.abs(y) - yo) ** 2) * 2.2
    return np.maximum(np.maximum(A, B), np.where(np.minimum(A, B) > -2.5, .5 * (A + B + np.sqrt((A - B) ** 2 + .8)) , -99))
if __name__ == '__main__':
    h = float(sys.argv[1]) if len(sys.argv) > 1 else .3
    M = rede(F, (-32, -11.6, 9.), (19.5, 11.6, 65.), h);print(len(M.v), len(M.f), M.v.min(0), M.v.max(0))
    np.savez_compressed('malhas/marmore_i-N.npz', v=M.v.astype('f4'), f=M.f.astype('i4'), n=M.n.astype('f4'), ouro=M.ouro.astype('f4'))
