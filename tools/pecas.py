"""Reúne conjuntos de peças em SVG num arquivo só, enxuto: python3 -I tools/pecas.py PASTA SAIDA.json conjunto…

Cada conjunto é uma pasta com wK.svg … bP.svg. Só passam formas, degradês e recortes. Texto, imagem, script, filtro e endereço
externo ficam de fora. Os nomes internos são trocados, para dois conjuntos não se confundirem na mesma tela.
"""
import json, re, sys
import xml.etree.ElementTree as ET
from pathlib import Path

FORMAS = {'g', 'defs', 'path', 'circle', 'ellipse', 'rect', 'polygon', 'polyline', 'line', 'linearGradient', 'radialGradient', 'stop', 'clipPath'}
ATRIBUTOS = {'d', 'points', 'cx', 'cy', 'r', 'rx', 'ry', 'x', 'y', 'width', 'height', 'x1', 'y1', 'x2', 'y2', 'fx', 'fy', 'offset', 'transform', 'gradientTransform', 'gradientUnits', 'spreadMethod', 'clipPathUnits',
    'fill', 'fill-rule', 'fill-opacity', 'clip-rule', 'clip-path', 'stroke', 'stroke-width', 'stroke-linecap', 'stroke-linejoin', 'stroke-miterlimit', 'stroke-opacity', 'stroke-dasharray', 'stroke-dashoffset', 'stop-color', 'stop-opacity', 'opacity', 'display', 'visibility'}
PADRAO = {('fill-opacity', '1'), ('stroke-opacity', '1'), ('stop-opacity', '1'), ('opacity', '1'), ('fill-rule', 'nonzero'), ('clip-rule', 'nonzero'), ('stroke-dasharray', 'none'), ('stroke-dashoffset', '0'), ('stroke-miterlimit', '4'),
    ('stroke-linecap', 'butt'), ('stroke-linejoin', 'miter'), ('display', 'inline'), ('visibility', 'visible'), ('clipPathUnits', 'userSpaceOnUse'), ('spreadMethod', 'pad')}
HERDADOS = {'fill-opacity', 'stroke-opacity', 'fill-rule', 'clip-rule', 'stroke-dasharray', 'stroke-linecap', 'stroke-linejoin', 'stroke-miterlimit', 'visibility'}
NUMERO = re.compile(r'[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?')


def curto(n, casas):
    t = f'{float(n):.{casas}f}'
    if '.' in t:t = t.rstrip('0').rstrip('.')
    t = re.sub(r'^(-?)0\.', r'\1.', t)
    return '0' if t in ('-0', '-', '') else t


def junto(partes):
    saida = ''
    for p in partes:saida += p if not saida or p[0] == '-' or saida[-1].isalpha() or p[0].isalpha() else ' ' + p
    return saida


def caminho(d, casas):
    """Arredonda as coordenadas. As marcas dos arcos podem vir coladas, por isso são lidas uma a uma."""
    saida, i, comando, n = [], 0, '', 0
    while i < len(d):
        c = d[i]
        if c in ' ,\t\r\n':i += 1
        elif c.isalpha():
            if c not in 'MmLlHhVvCcSsQqTtAaZz':raise ValueError('comando ' + c)
            saida.append(c);comando, n, i = c, 0, i + 1
        elif comando in 'Aa' and n % 7 in (3, 4):
            if c not in '01':raise ValueError('arco')
            saida.append(c);n, i = n + 1, i + 1
        else:
            m = NUMERO.match(d, i)
            if not m:raise ValueError('número em ' + d[i:i + 20])
            saida.append(curto(m[0], casas));n, i = n + 1, m.end()
    return junto(saida)


def estilo(texto):
    return {k.strip(): v.strip() for k, _, v in (p.partition(':') for p in re.sub(r'/\*.*?\*/', '', texto, flags=re.S).split(';')) if v.strip()}


def peca(arquivo, marca):
    raiz = ET.fromstring(arquivo.read_bytes())
    nome = lambda e: e.tag.split('}')[-1]
    # <use> vira a própria forma: cada peça fica inteira, sem apontar para outra.
    formas = {e.get('id'): e for e in raiz.iter() if e.get('id') and nome(e) in ('path', 'circle', 'ellipse', 'rect')}
    for e in list(raiz.iter()):
        if nome(e) != 'use':continue
        alvo = formas[e.attrib.pop('href', None).lstrip('#')]
        e.tag = alvo.tag
        for k, v in alvo.attrib.items():
            if k != 'id':e.attrib.setdefault(k, v)
    for defs in [e for e in raiz.iter() if nome(e) == 'defs']:
        for e in [e for e in defs if nome(e) not in ('linearGradient', 'radialGradient', 'clipPath')]:defs.remove(e)
    quadro = raiz.get('viewBox') or '0 0 %s %s' % tuple(NUMERO.match(raiz.get(k))[0] for k in ('width', 'height'))
    x, y, largura, altura = (float(v) for v in re.split(r'[ ,]+', quadro.strip()))
    casas = 0 if largura > 2000 else 1 if largura > 400 else 2 if largura > 60 else 3
    regras = []
    for e in raiz.iter():
        if nome(e) == 'style':regras += [(s.strip(), estilo(corpo)) for seletor, corpo in re.findall(r'([^{}]+)\{([^}]*)\}', e.text or '') for s in seletor.split(',')]
    for s, _ in regras:
        if not re.fullmatch(r'\.[\w-]+|\w+', s):raise ValueError(f'{arquivo}: regra {s}')
    nomes = {}
    novo = lambda n: nomes.setdefault(n, marca + 'abcdefghijklmnopqrstuvwxyz'[len(nomes) % 26] + ('' if len(nomes) < 26 else str(len(nomes) // 26)))
    def valores(e):
        v = {k: t for k, t in e.attrib.items() if k in ATRIBUTOS}
        for alvo, corpo in regras:
            if alvo == nome(e) or alvo[0] == '.' and alvo[1:] in e.get('class', '').split():v.update(corpo)
        v.update(estilo(e.get('style', '')))
        v = {k: re.sub(r'\s*!important', '', t).strip() for k, t in v.items() if k in ATRIBUTOS}
        ref = next((t for k, t in e.attrib.items() if k.split('}')[-1] == 'href'), None)
        if ref:
            if not ref.startswith('#') or nome(e) not in ('linearGradient', 'radialGradient'):raise ValueError(f'{arquivo}: endereço {ref[:40]}')
            v['href'] = '#' + novo(ref[1:])
        for k in list(v):
            if 'url(' in v[k]:
                m = re.match(r'url\(["\']?#([^)"\']+)["\']?\)', v[k])
                if not m:raise ValueError(f'{arquivo}: endereço externo')
                v[k] = f'url(#{novo(m[1])})'
        return v
    def escreve(e, pai):
        n = nome(e)
        if n not in FORMAS:return ''
        v = valores(e)
        if v.get('display') == 'none':return ''
        if v.get('stroke') == 'none' and pai.get('stroke', 'none') == 'none':
            for k in [k for k in v if k.startswith('stroke')]:v.pop(k)
        for k in list(v):
            if (k, v[k]) in PADRAO and (k not in HERDADOS or k not in pai):v.pop(k)
        if e.get('id') and n in ('linearGradient', 'radialGradient', 'clipPath'):v['id'] = novo(e.get('id'))
        agora = {**pai, **{k: t for k, t in v.items() if k in HERDADOS or k in ('fill', 'stroke')}}
        dentro = ''.join(escreve(f, agora) for f in e)
        if n in ('g', 'defs') and not dentro:return ''
        if n == 'path':
            if not v.get('d'):return ''
            v['d'] = caminho(v['d'], casas)
        for k, t in v.items():
            if k in ('d', 'id', 'href') or 'url(' in t:continue
            if re.fullmatch(r'[+-]?[\d.]+(e-?\d+)?(px)?', t):v[k] = curto(t.removesuffix('px'), 3 if 'opacity' in k or k in ('offset', 'r') else casas + 1)
            elif k == 'points':v[k] = junto(curto(m, casas) for m in NUMERO.findall(t))
            elif k in ('transform', 'gradientTransform'):v[k] = NUMERO.sub(lambda m: curto(m[0], 5), t).replace(', ', ' ').replace(',', ' ')
            else:
                t = t.lower() if t.startswith('#') else t
                if re.fullmatch(r'#(.)\1(.)\2(.)\3', t):t = '#' + t[1] + t[3] + t[5]
                v[k] = t
        if n == 'g' and not v:return dentro
        if any(re.search(r'[<>"]', t) for t in v.values()):raise ValueError(f'{arquivo}: valor estranho')
        return '<' + n + ''.join(f' {k}="{t}"' for k, t in v.items()) + ('>' + dentro + f'</{n}>' if dentro else '/>')
    # Um recorte do tamanho da folha não recorta nada.
    folha = {c.get('id') for c in raiz.iter() if nome(c) == 'clipPath' and len(c) == 1 and re.fullmatch(r'M[\d. ]+h(\d+)v\1h-\1z', c[0].get('d') or '') and float(re.search(r'h(\d+)', c[0].get('d'))[1]) >= largura}
    for e in raiz.iter():
        if (e.get('clip-path') or '')[5:-1] in folha:e.attrib.pop('clip-path')
    fora = {k: t for k, t in valores(raiz).items() if k not in ('width', 'height', 'x', 'y') and (k, t) not in PADRAO}
    corpo = ''.join(escreve(e, fora) for e in raiz)
    if fora:corpo = '<g' + ''.join(f' {k}="{t}"' for k, t in fora.items()) + '>' + corpo + '</g>'
    usados = set(re.findall(r'#(' + re.escape(marca) + r'\w+)', corpo))
    # Degradê que ninguém usa só ocupa lugar. Um pode depender do outro.
    while True:
        limpo = re.sub(r'<(linearGradient|radialGradient|clipPath)([^>]*? id="([^"]+)"[^>]*?)(/>|>.*?</\1>)', lambda m: m[0] if m[3] in set(re.findall(r'#(' + re.escape(marca) + r'\w+)', corpo)) else '', corpo)
        if limpo == corpo:break
        corpo = limpo
    corpo = corpo.replace('<defs></defs>', '')
    if usados - set(re.findall(r' id="([^"]+)"', corpo)):raise ValueError(f'{arquivo}: falta uma definição')
    return ' '.join(curto(v, 3) for v in (x, y, largura, altura)), corpo


if __name__ == '__main__':
    pasta, saida, conjuntos = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
    tudo = json.loads(saida.read_text()) if saida.exists() else {}
    for c in conjuntos:
        marca = re.sub(r'\W', '', c)[:3]
        tudo[c] = {cor + t.lower(): peca(pasta / c / f'{cor}{t}.svg', f'{marca}{cor}{t}') for cor in 'wb' for t in 'KQRBNP'}
        print(c, len(json.dumps(tudo[c])), 'bytes')
    saida.write_text(json.dumps(tudo, ensure_ascii=False, separators=(',', ':')))
