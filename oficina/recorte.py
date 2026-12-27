"""python3 recorte.py vivo|barroco|egito|porcelana|fossa|sertao : tira o fundo verde e grava as 12 imagens do programa em Gambito/arte/2d. Também: marmore (das fotos do Blender)."""
import os, sys, numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as nd
SAIDA = os.path.expanduser('~/Documentos/Gambito/arte/2d/');NOMES = dict(K='rei', Q='dama', B='bispo', N='cavalo', R='torre', P='peao');ALTURA = dict(K=300, Q=291, B=275, N=284, R=243, P=190)  # Peão a dois terços do bispo: mais alto, os dois se confundem de longe.
def recorta(arq):
    a = np.asarray(Image.open(arq).convert('RGB'), float) / 255;B = np.median(a[:60].reshape(-1, 3), 0)
    ex = a[..., 1] - np.maximum(a[..., 0], a[..., 2]);e0 = B[1] - max(B[0], B[2]);al = np.clip(1 - (ex / e0 - .05) / .8, 0, 1)
    # Sombra no chão verde: escurece, mas guarda a proporção do verde.
    prop = ex / np.maximum(a.max(2), .02);l, n = nd.label((prop > .62 * e0 / B[1]) & (a.max(2) > .2));fora = np.unique(np.r_[l[0], l[-1], l[:, 0], l[:, -1]]);al[(l > 0) & np.isin(l, fora)] = 0
    l, n = nd.label(al > .3);maior = np.argmax(nd.sum(al > .3, l, range(1, n + 1))) + 1;al *= nd.binary_dilation(l == maior, iterations=14)
    c = (a - (1 - al[..., None]) * B) / np.maximum(al[..., None], .08);c[..., 1] = np.minimum(c[..., 1], np.maximum(c[..., 0], c[..., 2]) + .012)
    # Nos fios finos, tirar o verde deixa rosa: ali vermelho e azul não passam juntos do verde.
    rosa = np.clip(np.minimum(c[..., 0], c[..., 2]) - c[..., 1], 0, None) * (nd.minimum_filter(al, 9) < .97);c[..., 0] -= rosa;c[..., 2] -= rosa
    return np.dstack([np.clip(c, 0, 1), al])
def grava(p, destino, k, claro, forca=.72):
    """p: imagem com transparência, valores de 0 a 1. Base em 307 de 320, altura de cada peça igual à dos outros conjuntos."""
    ys, xs = np.where(p[..., 3] > .5);y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    e = min(ALTURA[k] / (y1 - y0), 306 / (x1 - x0));q = 4;pm = p.copy();pm[..., :3] *= pm[..., 3:]
    im = [Image.fromarray(pm[..., i].astype('f4')) for i in range(4)];lado = 320 / e;cx = (x0 + x1) / 2;topo = y1 - (264 if k == 'P' else 307) / e  # O peão fica no meio da casa.
    im = [i.transform((320 * q, 320 * q), Image.AFFINE, (lado / 320 / q, 0, cx - lado / 2, 0, lado / 320 / q, topo), Image.BICUBIC).resize((320, 320), Image.BOX) for i in im]
    f = np.dstack([np.asarray(i) for i in im]).clip(0, 1);A = f[..., 3]
    # Um fio de contorno, para a peça não sumir na casa da sua cor.
    b = np.clip(nd.gaussian_filter(nd.grey_dilation(A, size=3), .7), 0, 1) * forca;cor = np.array([.23, .17, .13] if claro else [.62, .62, .60]);b = b * (1 if claro else .45)
    total = A + b * (1 - A);rgb = (f[..., :3] + (b * (1 - A))[..., None] * cor) / np.maximum(total, 1e-3)[..., None]
    os.makedirs(SAIDA + destino, exist_ok=True);Image.fromarray((np.dstack([rgb.clip(0, 1), total]) * 255 + .5).astype('u1'), 'RGBA').save(SAIDA + f'{destino}/{"w" if claro else "b"}{k}.webp', quality=91, method=6)
if __name__ == '__main__':
    for c in sys.argv[1:]:
        for k, n in NOMES.items():
            for claro in (1, 0):
                if c == 'marmore':p = np.asarray(Image.open(os.path.expanduser(f'~/Documentos/seadevil-pecas-claude/provas/2d-marmore-{"w" if claro else "b"}{k}.png')).convert('RGBA'), float) / 255
                else:p = recorta(f'estudos/{dict(vivo="", barroco="b-").get(c, c + "-")}{n}-{"1" if claro else "p1"}.png')
                grava(p, c, k, claro)
