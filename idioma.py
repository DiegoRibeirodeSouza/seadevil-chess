"""Textos em outro idioma. A primeira parte serve à montagem da página; a última, aos avisos do programa em uso.

Na página, a troca é feita na montagem. A tabela (idiomas/en.json) vai do texto em português, exatamente como está no código, ao traduzido.

O programa continua escrito em português. build.py troca cada texto entre aspas por este módulo e monta uma segunda página. A página em português não muda.
Quando a mesma palavra pede traduções diferentes, a chave leva o arquivo na frente: "barra.js|Abrir".
"""
import json, re
from functools import lru_cache
from pathlib import Path

ANTES_DE_REGEX = set('(,=:[!&|?{};+-*%~^<>\n')
PALAVRA_ANTES = re.compile(r'(?:^|[^\w$.])(?:return|typeof|case|in|of|delete|void|throw|new|else|do)$')
SOLTO = re.compile(r"(?:\\.|[^\\])", re.S)


def pedacos(js):
    """Os textos do código: (início, fim, aspas, conteúdo cru). Pula comentários e expressões regulares e entra nas expressões ${...}."""
    i, n, saida, pilha, ultimo = 0, len(js), [], [], '\n'
    def crase(i):
        """Do ponto i, dentro de um texto com crase, até a crase final ou o próximo ${."""
        a = i
        while True:
            c = js[i]
            if c == '\\':i += 2;continue
            if c == '`':saida.append((a, i, '`', js[a:i]));return i + 1, False
            if c == '$' and js[i + 1] == '{':saida.append((a, i, '`', js[a:i]));return i + 2, True
            i += 1
    while i < n:
        c = js[i]
        if c == '/' and js[i + 1:i + 2] == '/':
            i = js.find('\n', i);i = n if i < 0 else i;continue
        if c == '/' and js[i + 1:i + 2] == '*':i = js.index('*/', i) + 2;continue
        if c in '\'"':
            j = i + 1
            while js[j] != c:j += 2 if js[j] == '\\' else 1
            saida.append((i + 1, j, c, js[i + 1:j]));i = j + 1;ultimo = c;continue
        if c == '`':
            i, dentro = crase(i + 1)
            if dentro:pilha.append(0);ultimo = '{'
            else:ultimo = '`'
            continue
        if c == '/' and (ultimo in ANTES_DE_REGEX or PALAVRA_ANTES.search(js[max(0, i - 12):i].rstrip())):
            j, classe = i + 1, False
            while js[j] != '/' or classe:
                if js[j] == '\\':j += 1
                elif js[j] == '[':classe = True
                elif js[j] == ']':classe = False
                j += 1
            i = j + 1;ultimo = '/';continue
        if pilha and c == '{':pilha[-1] += 1
        if pilha and c == '}':
            if not pilha[-1]:
                pilha.pop();i, dentro = crase(i + 1)
                if dentro:pilha.append(0);ultimo = '{'
                else:ultimo = '`'
                continue
            pilha[-1] -= 1
        if not c.isspace():ultimo = c
        i += 1
    return saida


# Dentro de um texto com etiquetas HTML, só o que se lê: o que fica entre elas e o que está em title, aria-label, placeholder e alt.
ETIQUETA = re.compile(r'''<!--.*?-->|<[/a-zA-Z!](?:[^<>"]|"[^"]*(?:"|$))*(?:>|$)''', re.S)
RESTO = re.compile(r'''^(?:[^<>]*[="][^<>]*|[\w -]*)>''')
LIDO = re.compile(r'''\b(title|aria-label|placeholder|alt|aria-roledescription|aria-valuetext)=(\\?")([^"\\]*)''')
# Começa no meio de uma etiqueta: ' class="x" title="Abrir '.
ATRIBUTO = re.compile(r'''^[^<>]*?\b(?:title|aria-label|placeholder|alt|aria-valuetext)=\\?"''')
CODIGO = re.compile(r'[a-z_-]+')
LETRA = re.compile(r'[A-Za-zÀ-ú]')


def trechos(texto):
    """(início, fim) de cada trecho legível, sem os espaços das pontas."""
    marcas, saida, a = [], [], 0
    aberto = ATRIBUTO.match(texto)
    m = RESTO.match(texto)
    if aberto:
        a = texto.find('>') + 1 or len(texto);marcas.append((0, a));m = None
    # O fim de um title que começou em outro texto: ' derrotas"><b>'.
    if m and (f := m[0].find('"')) > 0 and '=' not in m[0][:f]:saida.append((0, f))
    if m and ('"' in m[0] or '=' in m[0] or m[0] == '>' or not m[0][:-1].strip()):marcas.append((0, m.end()));a = m.end()
    marcas += [(x.start(), x.end()) for x in ETIQUETA.finditer(texto, a)]
    fim = 0
    for x, y in marcas + [(len(texto), len(texto))]:
        saida.append((fim, x))
        for l in LIDO.finditer(texto, x, y):saida.append(l.span(3))
        fim = y
    certos = []
    for x, y in saida:
        t = texto[x:y];x += len(t) - len(t.lstrip());y = x + len(t.strip())
        if y > x and LETRA.search(texto[x:y]):certos.append((x, y))
    return sorted(certos)


def cru(t):return re.sub(r"\\(['\"`])", r'\1', t)


class Tabela:
    """Procura, nesta ordem: arquivo|texto inteiro, texto inteiro, arquivo|trecho, trecho.
    Uma palavra só, minúscula e sem acento ("partidas"), costuma ser código, e não texto: sozinha entre aspas, ela só muda com o arquivo na chave."""
    def __init__(self, textos):self.textos, self.usados, self.faltam = textos, set(), {}

    def um(self, arquivo, t):
        for k in (arquivo + '|' + t, t):
            if k in self.textos:self.usados.add(k);return self.textos[k]

    def texto(self, arquivo, t):
        if CODIGO.fullmatch(t):
            if (k := arquivo + '|' + t) not in self.textos:self.faltam.setdefault(t, set()).add(arquivo);return t
            self.usados.add(k);return self.textos[k]
        inteiro = self.um(arquivo, t)
        if inteiro is not None:return inteiro
        saida, fim = [], 0
        for a, b in trechos(t):
            novo = self.um(arquivo, t[a:b])
            if novo is None:self.faltam.setdefault(t[a:b], set()).add(arquivo);novo = t[a:b]
            saida += [t[fim:a], novo];fim = b
        return ''.join(saida) + t[fim:]

    def codigo(self, arquivo, js):
        saida, fim = [], 0
        for a, b, aspas, t in pedacos(js):
            limpo = cru(t);novo = self.texto(arquivo, limpo)
            if novo != limpo:saida += [js[fim:a], novo.replace(aspas, '\\' + aspas)];fim = b
        return ''.join(saida) + js[fim:]


# --- Com o programa aberto: a escolha da pessoa e os avisos que saem do servidor. ---
AQUI = Path(__file__).resolve().parent
IDIOMAS = ('pt', 'en')


def escolha():
    from bases import pasta
    return pasta() / 'idioma'


def atual():
    """O português é o idioma oficial: vale sempre que não houver outra escolha guardada."""
    try:i = escolha().read_text().strip()
    except OSError:return 'pt'
    return i if i in IDIOMAS else 'pt'


def mudar(i):
    if i not in IDIOMAS:raise ValueError('Pedido inválido.')
    escolha().write_text(i + '\n')


def pagina(i):return AQUI / ('Gambito.en.html' if i == 'en' else 'Gambito.html')


@lru_cache(None)
def avisos():
    """(frases exatas, pedaços de frase, modelos com %s)."""
    d = json.loads((AQUI / 'idiomas/servidor.en.json').read_text())
    frases, partes = d['frases'], {**d['frases'], **d['partes']}
    modelos = [(re.compile('(.*?)'.join(map(re.escape, k.split('%s'))), re.S), v) for k, v in partes.items() if '%s' in k]
    return frases, partes, sorted(modelos, key=lambda m: -len(m[0].pattern))


def modelar(t):
    for r, v in avisos()[2]:
        if m := r.fullmatch(t):return v.replace('%s', '\0').replace('\0', '%s') % tuple(pedaco(g) for g in m.groups())


def pedaco(t):
    achado = avisos()[1].get(t)
    return achado if achado is not None else modelar(t) or t


@lru_cache(4096)
def ingles(t):
    """Um aviso em inglês. O que não está na tabela, como nomes e partidas, volta igual."""
    if t in avisos()[0]:return avisos()[0][t]
    if t in nomes_de_abertura()[0]:return nomes_de_abertura()[0][t]
    if ' ' not in t or len(t) > 600 or '\n' in t:return t
    novo = modelar(t)
    if novo is None and ' · ' in t:novo = ' · '.join(ingles(p) for p in t.split(' · '))
    return t if novo is None else novo


@lru_cache(None)
def nomes_de_abertura():
    """As bases guardam o nome em português. (português para inglês, inglês para português), com a família sozinha também."""
    ida, volta = {}, {}
    def nomes(f):
        d = json.loads((AQUI / 'vendor' / f).read_text())
        lista = d['names'].split('|')
        return [lista[int(p.split(' ')[1], 36)][3:] for p in d['positions'].split('|')]
    pt, en = nomes('aberturas.json'), nomes('aberturas.en.json')
    for p, e in zip(pt, en):
        for a, b in ((p, e), (p.split(' · ')[0], e.split(' · ')[0])):
            ida.setdefault(a, b)
            volta.setdefault(b, a)
    return ida, volta


def traduzir(d, chave=''):
    """Troca os avisos de uma resposta inteira, se o idioma escolhido não for o português."""
    if isinstance(d, dict):return {k: traduzir(v, k) for k, v in d.items()}
    if isinstance(d, (list, tuple)):return [traduzir(v) for v in d]
    if not isinstance(d, str) or not d:return d
    if chave == 'pgn':return re.sub(r'(?m)^\[(White|Black) "Você"\]', r'[\1 "You"]', d)
    return pedaco(d) if chave == 'unidade' else ingles(d)


def guardavel(pgn):
    """Nas bases, a própria pessoa é sempre "Você", seja qual for o idioma da tela. É por esse nome que o Seadevil acha as partidas dela."""
    return re.sub(r'(?m)^\[(White|Black) "You"\]', r'[\1 "Você"]', pgn) if atual() == 'en' else pgn


def dizer(t):return ingles(t) if atual() == 'en' else t
