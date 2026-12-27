"""Fotos 2D (640 px) -> imagens do programa (320 px). As brancas ganham um contorno fino e escuro, para não sumirem nas casas claras."""
import os
from PIL import Image, ImageFilter
D = os.path.expanduser('~/Documentos/Gambito/arte/2d/')
for c in ('catenaria', 'nautilus'):
    for l in 'wb':
        for k in 'KQRBNP':
            im = Image.open(f'provas/2d-{c}-{l}{k}.png').convert('RGBA');a = im.getchannel('A')
            if l == 'w':
                b = a.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1.6)).point(lambda v:int(v * .78))
                f = Image.new('RGBA', im.size, (58, 42, 32, 0));f.putalpha(b);im = Image.alpha_composite(f, im)
            im.resize((320, 320), Image.LANCZOS).save(D + f'{c}/{l}{k}.webp', quality=90, method=6)
