"""Ícone do programa: o cavalo do Barroco sobre o azul-noite. python3 icone.py FOTO_COM_FUNDO_VERDE.png PASTA_DE_SAIDA
Grava icone-512.png (inteiro, para 48 pontos ou mais), icone-pequeno-256.png (cabeça de perto, para tamanhos menores) aba.webp (o mesmo, para a aba do navegador) e simbolo.webp (sem fundo)."""
import sys, numpy as np
from pathlib import Path
from PIL import Image, ImageFilter
from scipy import ndimage as nd
from recorte import recorta
foto, saida = recorta(sys.argv[1]), Path(sys.argv[2]);S = 1024
def cena(x0, y0, lado, s, luz=1.):
    """Quadrado da foto que começa em (x0, y0), reduzido a s pontos, com a cor já multiplicada pela transparência."""
    p = foto.copy();p[..., :3] = np.clip(p[..., :3] * luz, 0, 1) * p[..., 3:];q = np.stack([np.asarray(Image.fromarray(p[..., i].astype('f4')).transform((s, s), Image.AFFINE, (lado / s, 0, x0, 0, lado / s, y0), Image.BICUBIC)) for i in range(4)], -1);return q.clip(0, 1)
def placa(x0, y0, lado, luz, borda):
    y, x = np.mgrid[0:S, 0:S] / S;m = 14 / 512 * S;r = 107 / 512 * S
    def caixa(rec):
        a, b = np.abs(np.arange(S) + .5 - S / 2), S / 2 - m - rec;d = np.maximum(a - (b - r + rec), 0);d = np.hypot(d[:, None], d[None]);return np.clip(r - rec - d + .5, 0, 1)
    fora, dentro = caixa(0), caixa(borda);t = np.clip((x * .85 + y) / 1.7, 0, 1)[..., None];fundo = np.array([27, 46, 72]) / 255 * (1 - t) + np.array([9, 13, 20]) / 255 * t
    fundo = fundo + (np.exp(-((x - .47) ** 2 + (y - .42) ** 2) / .085)[..., None] * np.array([.10, .15, .21]))
    ouro = np.array([.80, .62, .32]) * (1.15 - .55 * t);c = cena(x0, y0, lado, S, luz);sombra = nd.gaussian_filter(np.roll(c[..., 3], (14, 18), (0, 1)), 20)[..., None]
    cor = fundo * (1 - .6 * sombra);cor = cor * (1 - c[..., 3:]) + c[..., :3];cor = ouro * (1 - dentro[..., None]) + cor * dentro[..., None];return Image.fromarray((np.dstack([cor, fora]).clip(0, 1) * 255).round().astype('u1'), 'RGBA')
placa(478, 150, 1105, 1.05, 7).resize((512, 512), Image.LANCZOS).save(saida / 'icone-512.png', optimize=True)
placa(500, 160, 900, 1.1, 16).resize((256, 256), Image.LANCZOS).save(saida / 'icone-pequeno-256.png', optimize=True)
placa(500, 160, 900, 1.1, 16).resize((128, 128), Image.LANCZOS).save(saida / 'aba.webp', quality=90, method=6)
# Símbolo da barra lateral: só o busto, com um fio escuro em volta para aparecer também no tema claro.
c = cena(470, 170, 1090, 144, 1.05);corte = np.clip((144 - np.arange(144)) / 10, 0, 1)[:, None, None];c = c * corte;A = c[..., 3];b = nd.gaussian_filter(nd.grey_dilation(A, size=3), .6) * .55 * corte[..., 0];T = A + b * (1 - A);rgb = (c[..., :3] + (b * (1 - A))[..., None] * np.array([.2, .15, .1])) / np.maximum(T, 1e-3)[..., None]
Image.fromarray((np.dstack([rgb, T]).clip(0, 1) * 255).round().astype('u1'), 'RGBA').save(saida / 'simbolo.webp', quality=90, method=6)
