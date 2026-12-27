"""Da foto à peça em 3D com textura. python3 foto3d.py vivo|barroco [KQRBP]
O contorno da foto vira corpo torneado; a frente da foto, uma faixa de 90 graus que se repete quatro vezes. Coroa, flores, cruz, pérolas,
ameias e fenda são esculpidas à parte. Cada cor tem a sua textura de 1024 pontos: cor + relevo fino (no canal da transparência).
Saídas: pecas/CONJUNTO-PEÇA.npz (v, uv, f, corte) e Gambito/arte/textura/CONJUNTO/{w,b}PEÇA.webp. As fotos dos dois conjuntos têm as mesmas medidas."""
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage as nd
H_ = os.path.expanduser('~/Documentos/');sys.path[:0] = [H_ + 'seadevil-pecas-vertex', H_ + 'seadevil-pecas-claude']
from recorte import recorta, NOMES
from formas import rede
CX, RB, LADO, FX = 1024, 333., 1024, 448            # eixo e raio da base na foto; textura; largura da faixa
ALT = dict(K=92, Q=82, B=73, R=55, P=49, N=71)
COMECO = dict(K=490, Q=408, B=0, R=462, P=0, N=1352)          # linha da foto em que o corpo torneado termina, em cima
SEN = .184;COS = np.sqrt(1 - SEN ** 2)

class Peca:
    def __init__(s, conj, k):
        s.k, s.conj, s.V, s.UV, s.F, s.n = k, conj, [], [], [], 0;p = 'b-' if conj == 'barroco' else ''
        os.chdir(H_ + 'seadevil-pecas-vertex');n = p + NOMES[k] if k != 'N' else ('b' if p else 'v') + '-perfil';s.sen = SEN if k != 'N' else .1;s.fotos = [recorta(f'estudos/{n}-{q}.png') for q in ('1', 'p1') if os.path.exists(f'estudos/{n}-{q}.png')]
        a = s.fotos[0][..., 3] > .5;ys = np.where(a.any(1))[0];s.topo, s.pe = ys[0], ys[-1] - RB * s.sen;x = np.where(a[ys[-1] - 90])[0];s.cx = CX if k != 'N' else (x[0] + x[-1]) / 2;s.esc = ALT[k] / (s.pe - s.topo);s.at = [np.zeros((LADO, LADO, 4)) for _ in s.fotos]
    def z(s, y):return (s.pe - y) * s.esc
    def poe(s, v, uv, f):
        s.V.append(v);s.UV.append(uv);s.F.append(np.asarray(f) + s.n);s.n += len(v)
    # ---- textura
    def pinta(s, i, img, x, y):s.at[i][y:y + img.shape[0], x:x + img.shape[1]] = img
    def relevo(s, c, wrap=False, g=2.2):
        m = ('nearest', 'wrap') if wrap else 'nearest';l = c.mean(2);return np.clip(.5 + (nd.gaussian_filter(l, .8, mode=m) - nd.gaussian_filter(l, 7, mode=m)) * g, 0, 1)
    def cheia(s, i, larga=5):
        """A foto sem buracos: fora da peça vale a cor do ponto mais próximo."""
        p = s.fotos[i];m = nd.binary_erosion(p[..., 3] > .6, iterations=larga);j = nd.distance_transform_edt(~m, return_distances=False, return_indices=True);return p[j[0], j[1], :3]
    def amostra(s, x, y, w, h, onde, tam, ganho=1.):
        """Um retalho da foto (centro x, y) para o que não tem frente própria: ouro, veludo, pedra, pérola."""
        X, Y, W, H = *onde, *tam
        for i in range(len(s.fotos)):
            c = np.asarray(Image.fromarray((s.cheias[i][y - h // 2:y + h // 2, x - w // 2:x + w // 2] * 255).astype('u1')).resize((W, H), Image.LANCZOS), float) / 255 * ganho
            s.pinta(i, np.dstack([c.clip(0, 1), s.relevo(c)]), X, Y)
        return ((X + 6) / LADO, (Y + 6) / LADO, (W - 12) / LADO, (H - 12) / LADO)
    def corpo(s, T=33, N=150):
        a = s.fotos[0][..., 3] > .5;k = s.k;y0 = max(s.topo, COMECO[k]);ys = np.arange(y0, int(s.pe) + 1)
        larg = np.array([(lambda q:(q[-1] - q[0] + 1) / 2 if len(q) else 0)(np.where(a[y])[0]) for y in ys], float)
        r = nd.gaussian_filter1d(nd.median_filter(larg, 5), 1.);r[-1] = r[-3:].max()
        if COMECO[k] == 0:r[0] = 0
        d = np.r_[0, np.cumsum(np.hypot(np.diff(r), np.diff(ys)))];L = d[-1]
        # Textura: linhas por comprimento de arco, colunas por ângulo, com emenda suave a cada 90 graus.
        t = np.linspace(0, L, LADO);yt, rt = np.interp(t, d, ys), np.interp(t, d, r);th = (np.arange(FX) - 4) / (FX - 8) * np.pi / 2 - np.pi / 4
        s.cheias = [s.cheia(i) for i in range(len(s.fotos))]
        for i in range(len(s.fotos)):
            f = s.cheias[i];cor = 0;peso = 0;b = .11
            for q in (-1, 0, 1):
                g = th - q * np.pi / 2;w = np.clip((np.pi / 4 + b - abs(g)) / (2 * b), 0, 1);w = w * w * (3 - 2 * w)
                X, Y = s.cx + rt[:, None] * np.sin(g), yt[:, None] + rt[:, None] * np.cos(g) * s.sen;c = np.stack([nd.map_coordinates(f[..., j], [Y, X], order=1, mode='nearest') for j in range(3)], -1)
                cor = cor + c * w[None, :, None];peso = peso + w
            cor = cor / peso[None, :, None]
            if k == 'B':
                # A mitra: só o lado sem a fenda, espelhado; a fenda é cortada de verdade depois.
                g = np.radians(9 + 38 * (1 - abs(th) / (np.pi / 4)));X, Y = CX + rt[:, None] * np.sin(g), yt[:, None] + rt[:, None] * np.cos(g) * SEN
                c = np.stack([nd.map_coordinates(f[..., j], [Y, X], order=1, mode='nearest') for j in range(3)], -1);w = (np.clip((yt - 300) / 14, 0, 1) * np.clip((672 - yt) / 14, 0, 1))[:, None, None];cor = cor * (1 - w) + c * w
            if k == 'R':cor[:14] = cor[14:15]
            luz = nd.gaussian_filter1d(np.median(cor.mean(2), 0), 14, mode='wrap');cor = np.clip(cor * (np.median(luz) / luz)[None, :, None], 0, 1)
            s.pinta(i, np.dstack([cor, s.relevo(cor, True, .5 if s.conj == 'vivo' and k != 'R' else 2.2)]), 0, 0)
        # Malha: mais anéis onde o perfil dobra; o relevo médio também mexe na superfície.
        dr, dy = np.gradient(rt), np.gradient(yt);ang = np.unwrap(np.arctan2(dy, dr));dens = 1 / LADO + .055 * nd.gaussian_filter1d(abs(np.gradient(ang)), 2);ac = np.cumsum(dens);j = np.unique(np.round(np.interp(np.linspace(ac[0], ac[-1], N), ac, np.arange(LADO))).astype(int));j[0] = 0;j[-1] = LADO - 1
        l = s.at[0][:, 4:FX - 4, :3].mean(2);rel = np.clip(nd.gaussian_filter(l, 3, mode=('nearest', 'wrap')) - nd.gaussian_filter(l, 14, mode=('nearest', 'wrap')), -.1, .1) * (2.6 if s.conj == 'barroco' else .5)
        U = np.linspace(0, 1, T);rr = rt[j, None] * s.esc + nd.map_coordinates(rel, np.meshgrid(j, U * (FX - 9), indexing='ij'), order=1, mode='nearest') * np.clip(rt[j, None] * s.esc / 3, 0, 1);rr[:, -1] = rr[:, 0]
        for q in range(4):
            a = (U - .5) * np.pi / 2 + q * np.pi / 2;v = np.stack([rr * np.sin(a), -rr * np.cos(a), np.repeat(s.z(yt[j])[:, None], T, 1)], -1).reshape(-1, 3)
            uv = np.stack([np.repeat(((4 + U * (FX - 9) + .5) / LADO)[None], len(j), 0), np.repeat((j[:, None] + .5) / LADO, T, 1)], -1).reshape(-1, 2)
            s.poe(v, uv, s.malha(len(j), T))
        s.r = lambda y:np.interp(y, ys, r) * s.esc
        # Fundo da base.
        R = rr[-1].mean();s.disco(R, 0., (4 / LADO, 1 - 3 / LADO, .02, .002), baixo=True)
    @staticmethod
    def malha(H, W):
        a = (np.arange(H - 1)[:, None] * W + np.arange(W - 1)).ravel();return np.vstack([np.c_[a, a + W, a + W + 1], np.c_[a, a + W + 1, a + 1]])
    def disco(s, R, z, uv, baixo=False, r0=0., n=128):
        a = np.linspace(0, 2 * np.pi, n + 1);v = np.vstack([np.c_[r0 * np.sin(a), -r0 * np.cos(a), a * 0 + z], np.c_[R * np.sin(a), -R * np.cos(a), a * 0 + z]]);x = v / max(R, 1e-6) * .5 + .5
        f = s.malha(2, n + 1);s.poe(v, np.c_[uv[0] + uv[2] * x[:, 0], uv[1] + uv[3] * x[:, 1]], f[:, ::-1] if baixo else f)
    def torno(s, rz, uv, voltas=1, n=48):
        """Perfil (r, z) de cima para baixo, com um retalho de textura."""
        rz = np.asarray(rz, float);a = np.linspace(0, 2 * np.pi, n + 1);m = len(rz);v = np.stack([rz[:, :1] * np.sin(a), -rz[:, :1] * np.cos(a), np.repeat(rz[:, 1:], n + 1, 1)], -1).reshape(-1, 3)
        t = abs((a / 2 / np.pi * voltas * 2 + 1) % 2 - 1);x = np.stack([np.repeat((uv[0] + uv[2] * t)[None], m, 0), np.repeat((uv[1] + uv[3] * np.linspace(0, 1, m))[:, None], n + 1, 1)], -1).reshape(-1, 2);s.poe(v, x, s.malha(m, n + 1))
    def bola(s, c, R, uv, m=9, n=14):
        b = np.linspace(0, np.pi, m);a = np.linspace(0, 2 * np.pi, n + 1);v = np.stack([np.sin(b)[:, None] * np.sin(a), -np.sin(b)[:, None] * np.cos(a), np.repeat(np.cos(b)[:, None], n + 1, 1)], -1).reshape(-1, 3)
        x = np.stack([np.repeat((uv[0] + uv[2] * a / 2 / np.pi)[None], m, 0), np.repeat((uv[1] + uv[3] * b / np.pi)[:, None], n + 1, 1)], -1).reshape(-1, 2);s.poe(v * R + np.array(c), x, s.malha(m, n + 1))
    def chapa(s, caixa, mascara, grosso, onde, tam, passo=.17):
        """Um enfeite recortado da foto (flor-de-lis, cruz) vira relevo dos dois lados. Devolve v (x, y, linha da foto) e uv."""
        x0, y0, x1, y1 = caixa;m = mascara[y0:y1, x0:x1];X, Y, W, H = *onde, *tam
        for i in range(len(s.fotos)):
            j = nd.distance_transform_edt(~nd.binary_erosion(m, iterations=2), return_distances=False, return_indices=True);c = s.fotos[i][y0:y1, x0:x1, :3][j[0], j[1]]
            c = np.asarray(Image.fromarray((c * 255).astype('u1')).resize((W, H), Image.LANCZOS), float) / 255;s.pinta(i, np.dstack([c, s.relevo(c)]), X, Y)
        d = nd.gaussian_filter(nd.distance_transform_edt(np.pad(m, 8)) - nd.distance_transform_edt(~np.pad(m, 8)), 1.1);ro = grosso * 1.1;q = np.clip(1 - d / ro, 0, None);A = np.where(d < 0, 2 * d / ro, 1 - q * q) * (grosso * s.esc) ** 2;e = s.esc
        def F(x, y, z):return nd.map_coordinates(A, [(-z / e + 8).ravel(), (x / e + 8).ravel()], order=1, mode='nearest').reshape(x.shape) - y * y
        M = rede(F, (-4 * e, -(grosso + 3) * e, -(y1 - y0 + 4) * e), ((x1 - x0 + 4) * e, (grosso + 3) * e, 4 * e), passo);v = M.v
        uv = np.c_[(X + np.clip(v[:, 0] / e / (x1 - x0), .01, .99) * W) / LADO, (Y + np.clip(-v[:, 2] / e / (y1 - y0), .01, .99) * H) / LADO]
        return np.c_[v[:, 0] / e + x0, v[:, 1], -v[:, 2] / e + y0], uv, M.f
    def ouro(s, sat=.30):
        p = s.fotos[0];mx, mn = p[..., :3].max(2), p[..., :3].min(2);return ((mx - mn) / np.maximum(mx, .05) > sat) & (p[..., 0] > p[..., 2]) & (p[..., 3] > .5)
    def pN(s):
        from PIL import ImageDraw
        from scipy.interpolate import RBFInterpolator
        e, b = s.esc, s.conj == 'barroco';V, U = np.mgrid[0:2048:2, 0:2048:2].astype(float);meio = lambda a:np.asarray(Image.fromarray(a.astype('f4')).resize((1024, 1024), Image.BOX), float)
        m = meio(s.fotos[0][..., 3]) > .5;prof = np.asarray(Image.open(f"estudos/{'b' if b else 'v'}-perfil-relevo.png").convert('L').resize((1024, 1024), Image.BOX), float) / 255
        def poli(p):
            i = Image.new('L', (1024, 1024));ImageDraw.Draw(i).polygon([(x / 2, y / 2) for x, y in p], fill=1);return np.asarray(i) > 0
        if b:ore, fora = [(907, 190), (950, 230), (981, 279), (1009, 335), (1009, 370), (981, 398), (939, 349), (911, 293), (903, 237)], [(764, 180), (764, 300), (799, 345), (855, 314), (907, 310), (960, 317), (1010, 330), (1016, 180)]
        else:ore, fora = [(826, 190), (872, 237), (911, 275), (950, 335), (957, 391), (904, 405), (855, 342), (828, 286)], [(750, 180), (750, 286), (785, 334), (844, 317), (883, 310), (926, 294), (926, 180)]
        # Fios soltos e a corrente do freio saem do contorno; continuam na textura.
        disco = np.hypot(*np.mgrid[-11:12, -11:12]) <= 11;cab = nd.binary_opening(nd.binary_fill_holes(m & ~poli(fora)), disco[4:19, 4:19] if not b else disco);l, _ = nd.label(cab);cab = l == np.argmax(np.bincount(l.ravel())[1:]) + 1
        orelha = nd.binary_opening(m & poli(ore), iterations=1)
        # Meia largura de cada parte do cavalo, em pontos da foto: testa larga, chanfro estreito, pescoço e peito que se abrem até a base.
        P = np.array([(165, 285, 60), (190, 285, 78), (205, 312, 56), (205, 225, 74), (240, 262, 60), (240, 178, 128), (228, 150, 108), (285, 215, 100), (305, 238, 82), (290, 108, 78), (350, 150, 78), (400, 200, 82), (320, 280, 98), (440, 310, 78), (340, 330, 140), (300, 370, 178), (258, 385, 140), (313, 410, 198), (410, 330, 104), (313, 460, 198)], float)
        if b:P[(P[:, 1] < 300) & (P[:, 0] < 330), 0] += 15
        W = RBFInterpolator(P[:, :2] * 3.303, P[:, 2], smoothing=2e2, kernel='thin_plate_spline')(np.c_[U.ravel(), V.ravel()]).reshape(U.shape).clip(50, 205)
        bor = lambda a, k, q:nd.gaussian_filter(a * k, q) / np.maximum(nd.gaussian_filter(k.astype(float), q), 1e-3)
        det = np.clip((nd.gaussian_filter(prof, 1.6) - bor(prof, cab, 34)) * 230, -24, 30) * np.clip((1330 - V) / 90, 0, 1)
        def campo(k, w, d_, sua):
            d = nd.gaussian_filter(nd.distance_transform_edt(k) - nd.distance_transform_edt(~k), sua) * 2;ro = np.maximum(w, 24);q = np.clip(1 - d / ro, 0, None);w = w + d_ * np.clip(d / 40, 0, 1);return np.where(d < 0, 2 * d / ro, 1 - q * q) * (w * e) ** 2
        A = campo(cab, W, det, 2.2);B = campo(orelha, np.full(W.shape, 24.) , det * .3, 1.2);x0, z0 = s.cx, s.pe
        def onde(x, z):return [(z0 - z / e).ravel() / 2, (x / e + x0).ravel() / 2]
        F = lambda x, y, z:nd.map_coordinates(A, onde(x, z), order=1, mode='nearest').reshape(x.shape) - y * y
        # A orelha nasce no alto da cabeça e abre para fora.
        G = lambda x, y, z:nd.map_coordinates(B, onde(x, z), order=1, mode='nearest').reshape(x.shape) - (y - (44 + np.clip(395 - (z0 - z / e), 0, None) * .16) * e) ** 2
        ys, xs = np.where(cab);M = rede(F, ((xs.min() * 2 - 12 - x0) * e, -10.5, s.z(1366)), ((xs.max() * 2 + 12 - x0) * e, 10.5, s.z(ys.min() * 2 - 12)), .40);ys, xs = np.where(orelha);O = rede(G, ((xs.min() * 2 - 10 - x0) * e, 0., s.z(ys.max() * 2 + 10)), ((xs.max() * 2 + 10 - x0) * e, 5.5, s.z(ys.min() * 2 - 10)), .32)
        # Textura: a foto de lado, com as bordas preenchidas para dentro do contorno.
        X0, Y0, L, H, px, py, pw, ph = 480, 180, 1064, 1210, 462, 0, 562, 640
        k = np.asarray(Image.fromarray(nd.binary_erosion(cab | orelha, iterations=4)).resize((2048, 2048), Image.NEAREST));j = nd.distance_transform_edt(~k, return_distances=False, return_indices=True)
        # Perto do contorno a foto de lado se estica pela frente e pela nuca: ali a cor fica lisa e sem relevo.
        gr = lambda a:np.asarray(Image.fromarray(a.astype('f4')).resize((2048, 2048), Image.BILINEAR), float);dd = gr(nd.distance_transform_edt(cab) * 2);t = np.clip((dd - 8) / 44, 0, 1);liso = (1 - t * t * (3 - 2 * t)) * (1 - gr(nd.gaussian_filter(nd.binary_dilation(orelha, iterations=4).astype(float), 3)));kf = k.astype(float);pb = nd.gaussian_filter(kf, 20)
        for i, f in enumerate(s.fotos):
            f = f[..., :3].copy();f[..., 1] = np.minimum(f[..., 1], (f[..., 0] + f[..., 2]) / 2 + .008);bl = np.dstack([nd.gaussian_filter(f[..., q] * kf, 20) / np.maximum(pb, 1e-3) for q in range(3)])
            c = f[j[0], j[1]];bl = np.where((pb > .05)[..., None], bl, c);c = c * (1 - liso[..., None]) + bl * liso[..., None];c = c[Y0:Y0 + H, X0:X0 + L];c = np.asarray(Image.fromarray((c * 255).astype('u1')).resize((pw, ph), Image.LANCZOS), float) / 255;w = np.asarray(Image.fromarray(liso[Y0:Y0 + H, X0:X0 + L].astype('f4')).resize((pw, ph)), float);s.pinta(i, np.dstack([c, .5 + (s.relevo(c, g=1.5) - .5) * (1 - w)]), px, py)
        s.disco(s.r(1354) + .02, s.z(1354), ((px + pw * .42) / LADO, (py + ph * .93) / LADO, 60 / LADO, 24 / LADO))
        for v, f in ((M.v, M.f), (O.v, O.f), (O.v * [1, -1, 1], O.f[:, ::-1])):
            u = (v[:, 0] / e + x0 - X0) / L;t = (z0 - v[:, 2] / e - Y0) / H;s.poe(v, np.c_[(px + u.clip(.002, .998) * pw) / LADO, (py + t.clip(.002, .998) * ph) / LADO], f)
    # ---- peças
    def monta(s):
        s.corpo();getattr(s, 'p' + s.k)();v, uv, f = np.vstack(s.V), np.vstack(s.UV), np.vstack(s.F);os.makedirs('3d/pecas', exist_ok=True);np.savez_compressed(f'3d/pecas/{s.conj}-{s.k}.npz', v=v.astype('f4'), uv=uv.astype('f4'), f=f.astype('i4'), fenda=np.array(getattr(s, 'fenda', []), float))
        D = H_ + f'Gambito/arte/textura/{s.conj}/';os.makedirs(D, exist_ok=True)
        for i, c in enumerate('wb'[:len(s.fotos)]):
            a = s.at[i];vaz = a.sum(2) == 0;j = nd.distance_transform_edt(vaz, return_distances=False, return_indices=True);a = a[j[0], j[1]];a[..., 3] = .02 + .98 * a[..., 3];Image.fromarray((a.clip(0, 1) * 255).round().astype('u1'), 'RGBA').save(f'{D}{c}{s.k}.webp', quality=88, method=5, exact=True)
        print(s.conj, s.k, 'vértices', len(v), 'faces', len(f), 'altura %.1f raio %.1f' % (v[:, 2].max(), abs(v[:, :2]).max()), 'KB', [os.path.getsize(D + c + s.k + '.webp') // 1024 for c in 'wb'[:len(s.fotos)]], flush=True)
    def pP(s):pass
    def pB(s):
        # Fenda: um corte reto que atravessa a mitra, medido na foto (centro do fundo, direção, meia largura), em mm.
        e = s.esc;s.fenda = [(995 - CX) * e, s.z(515), (917 - CX) * e, s.z(330), 21 * e];s.uvf = s.amostra(1100, 400, 60, 60, (470, 640), (128, 128)) if s.conj == 'vivo' else s.amostra(1024, 262, 50, 26, (470, 640), (128, 128))
        s.fenda += [s.uvf[0] + s.uvf[2] / 2, s.uvf[1] + s.uvf[3] / 2]
    def pR(s):
        e = s.esc;pedra = s.amostra(905, 492, 90, 48, (470, 0), (256, 128));barroco = s.conj == 'barroco'
        topo = s.amostra(906, 456, 84, 12, (470, 140), (128, 32)) if barroco else s.amostra(906, 492, 90, 40, (470, 140), (128, 32));liso = s.amostra(906, 492, 90, 48, (470, 190), (160, 128))
        R, z0, z1, zp = s.r(480), s.z(462), s.z(384), s.z(500);Ri = R - 56 * e;s.disco(R, z0, pedra, r0=Ri) if not barroco else s.disco(R, z0, topo, r0=Ri)
        s.torno([(Ri, z0), (Ri, zp)], pedra, 4, 64);s.disco(Ri, zp, pedra)
        cap = 11 * e if barroco else 0
        for q in range(8):
            a0 = np.pi / 8 + q * np.pi / 4;h = np.radians(12.6)
            def bloco(r0, r1, h, za, zb, uv, uvt):
                a = np.linspace(a0 - h, a0 + h, 9);P = lambda r, z:np.c_[r * np.sin(a), -r * np.cos(a), a * 0 + z];t = np.linspace(0, 1, 9)
                def lado(A, B, u, inv=False):
                    n = len(A);f = s.malha(2, n);x = np.linspace(0, 1, n);s.poe(np.vstack([A, B]), np.vstack([np.c_[u[0] + u[2] * x, x * 0 + u[1]], np.c_[u[0] + u[2] * x, x * 0 + u[1] + u[3]]]), f[:, ::-1] if inv else f)
                lado(P(r1, zb), P(r1, za), uv);lado(P(r0, zb), P(r0, za), uv, True);lado(P(r0, zb), P(r1, zb), uvt);lado(P(r0, za), P(r1, za), uvt, True)
                for j, inv in ((0, False), (-1, True)):lado(np.array([P(r0, zb)[j], P(r1, zb)[j]]), np.array([P(r0, za)[j], P(r1, za)[j]]), uv, inv)
            bloco(Ri, R, h, z0, z1 - cap, liso, topo)
            if cap:bloco(Ri - 4 * e, R + 5 * e, h * 1.05, z1 - cap, z1, topo, topo)
    def pQ(s):
        e = s.esc;pedra = s.amostra(1024, 640, 200, 120, (470, 420), (256, 192));per = s.amostra(953, 360, 16, 16, (740, 420), (48, 48));t = np.linspace(0, np.pi / 2, 14)
        s.disco(s.r(410), s.z(408), s.amostra(1024, 433, 200, 24, (470, 630), (256, 40)))
        # O domo e a bola de cima.
        s.torno(np.vstack([[(0, s.z(302) + .01)], np.c_[128 * np.sin(t) * e, s.z(420) + (420 - 302) * np.cos(t) * e]]), pedra, 4, 64);s.bola((0, 0, s.z(257)), 49 * e, pedra, 16, 32)
        if s.conj == 'barroco':s.bola((0, 0, s.z(191)), 20 * e, per, 12, 20)
        c = (978, 252, 1070, 418);m = s.ouro();m = nd.binary_fill_holes(nd.binary_closing(m[:, :], iterations=2));w = np.zeros_like(m);w[c[1]:c[3], c[0]:c[2]] = nd.binary_opening(m[c[1]:c[3], c[0]:c[2]], iterations=1);l, n = nd.label(w);w = l == (1 + np.argmax(nd.sum(w, l, range(1, n + 1))))
        v, uv, f = s.chapa(c, w, 9, (740, 0), (184, 332))
        for q in range(8):
            a = q * np.pi / 4;k = np.clip((418 - v[:, 2]) / (418 - 258), 0, 1.05);R = (163 + (190 - 163) * k ** 1.2) * e - 9 * e + v[:, 1] * -1;x = (v[:, 0] - 1024) * e;z = s.z(408) + k * (408 - 285 + 4) * e
            s.poe(np.c_[x * np.cos(a) + R * np.sin(a), x * np.sin(a) - R * np.cos(a), z], uv, f);b = a + np.pi / 8;s.bola((170 * e * np.sin(b), -170 * e * np.cos(b), s.z(372)), 12 * e, per)
    def pK(s):
        e = s.esc;vel = s.amostra(1080, 386, 44, 44, (470, 420), (256, 256), 1.75);our = s.amostra(1024, 520, 24, 12, (740, 420), (64, 64)) if s.conj == 'x' else s.amostra(1000, 296, 22, 14, (740, 420), (64, 64));per = s.amostra(964, 461, 14, 14, (820, 420), (48, 48));t = np.linspace(0, np.pi / 2, 14)
        s.disco(s.r(494), s.z(490), our)
        # O veludo, com gomos entre os arcos.
        P = np.vstack([[(0, s.z(366) + .01)], np.c_[156 * np.sin(t) ** .8 * e, s.z(490) + 124 * np.cos(t) * e]]);i = len(s.V);s.torno(P, vel, 4, 64);v = s.V[i];a = np.arctan2(v[:, 0], -v[:, 1]);v[:, :2] *= (1 + .035 * np.cos(8 * a + np.pi))[:, None]
        # Oito arcos com pérolas ou contas de ouro.
        from scipy.interpolate import CubicSpline
        p = np.array([(153, 488), (176, 430), (187, 372), (168, 326), (120, 306), (70, 316), (34, 330)], float);g = CubicSpline(np.linspace(0, 1, len(p)), p)(np.linspace(0, 1, 26));tg = np.gradient(g, axis=0);tg /= np.hypot(*tg.T)[:, None];nr = np.c_[-tg[:, 1], tg[:, 0]];nr *= np.sign(nr[8, 0]) or 1
        sec = [(np.cos(b) * 17, np.sin(b) * 7) for b in np.linspace(0, 2 * np.pi, 11)]
        for q in range(8):
            a = q * np.pi / 4;ca, sa = np.cos(a), np.sin(a);v, uv = [], []
            for j in range(len(g)):
                for o, (l, h) in enumerate(sec):
                    R, Y = g[j] + nr[j] * h;v.append(((l * ca + R * sa) * e, (l * sa - R * ca) * e, s.z(Y)));uv.append((our[0] + our[2] * abs(o / 5 - 1), our[1] + our[3] * abs(j / 25 * 4 % 2 - 1)))
            f = s.malha(len(g), len(sec));s.poe(np.array(v), np.array(uv), f)
            for j in range(4, 24, 2):
                R, Y = g[j] + nr[j] * 9;s.bola((R * sa * e, -R * ca * e, s.z(Y)), 7.5 * e, our if s.conj == 'vivo' else per, 6, 8)
            b = a + np.pi / 8;s.bola((158 * e * np.sin(b), -158 * e * np.cos(b), s.z(478)), 11 * e, per, 7, 10)
        s.bola((0, 0, s.z(297)), 38 * e, our, 14, 28)
        m = s.fotos[0][..., 3] > .5;w = np.zeros_like(m);c = (955, s.topo - 2, 1093, 278);w[c[1]:c[3], c[0]:c[2]] = m[c[1]:c[3], c[0]:c[2]];v, uv, f = s.chapa(c, w, 11, (740, 0), (276, int(276 * (c[3] - c[1]) / 138)));s.poe(np.c_[(v[:, 0] - 1024) * e, v[:, 1], s.z(v[:, 2])], uv, f)
        # As flores da faixa, no pé de cada arco.
        c = (982, 404, 1066, 486);m = nd.binary_fill_holes(nd.binary_closing(s.ouro(.33) & ~((s.fotos[0][..., 0] > .30) & (s.fotos[0][..., 1] < .14)), iterations=2));w = np.zeros_like(m);w[c[1]:c[3], c[0]:c[2]] = nd.binary_opening(m[c[1]:c[3], c[0]:c[2]], iterations=2);v, uv, f = s.chapa(c, w, 9, (470, 690), (256, 250), .22)
        for q in range(8):
            a = q * np.pi / 4;R = (163 + 6 * np.clip((486 - v[:, 2]) / 82, 0, 1)) * e - v[:, 1];x = (v[:, 0] - 1024) * e;s.poe(np.c_[x * np.cos(a) + R * np.sin(a), x * np.sin(a) - R * np.cos(a), s.z(v[:, 2] + 14)], uv, f)
if __name__ == '__main__':
    for k in (sys.argv[2] if len(sys.argv) > 2 else 'KQRBNP'):Peca(sys.argv[1], k).monta()
