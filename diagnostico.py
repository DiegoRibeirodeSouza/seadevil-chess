"""Resumo de cada partida do jogador: cor, ritmo, abertura, precisão, onde perdeu pontos e como acabou.

Cada partida é resumida uma vez e fica na própria base. A página recebe as linhas prontas e só soma.
"""
import json, math, re, zlib
from contextlib import closing
from pathlib import Path
from bases import B, CASA, INICIAL, K, N, P, PRETA, Q, R, RAIOS, SALTOS, abrir, caminho, montar, seguir

VERSAO = '2'
CAMPOS = 'partida,cor,ponto,ritmo,tempo,eco,abertura,meu,rival,precisao,erros,graves,fases,apuro,fim,lances,hora'
TABELAS = '''
CREATE TABLE IF NOT EXISTS resumos(partida INTEGER PRIMARY KEY, cor TEXT, ponto REAL, ritmo TEXT, tempo TEXT, eco TEXT, abertura TEXT, meu INTEGER, rival INTEGER,
  precisao INTEGER, erros INTEGER, graves INTEGER, fases TEXT, apuro TEXT, fim TEXT, lances INTEGER, hora TEXT);
CREATE TABLE IF NOT EXISTS avaliadas(partida INTEGER PRIMARY KEY, valores TEXT);
CREATE TABLE IF NOT EXISTS niveis(partida INTEGER PRIMARY KEY, nivel INTEGER);
CREATE TABLE IF NOT EXISTS detalhes(partida INTEGER PRIMARY KEY, dados TEXT);
CREATE TABLE IF NOT EXISTS pareceres(quando TEXT, filtro TEXT, dados TEXT, PRIMARY KEY(quando, filtro));
'''
LANCE = re.compile(r'\{[^}]*\}|[()]|[PNBRQ]?@[a-h][1-8]|O-O-O|O-O|[KQRBN][a-h]?[1-8]?x?[a-h][1-8]|[a-h](?:x[a-h])?[1-8](?:=?[QRBN])?')
LETRA = {P: 'p', N: 'n', B: 'b', R: 'r', Q: 'q', K: 'k'}
aberturas = {}


def chance(v):
    """Chance de vitória das brancas, em pontos de 0 a 100. A mesma conta do relatório."""
    return 100 / (1 + math.exp(-.00368208 * max(-1000, min(1000, v))))


def ler(corpo):
    """Lances da linha principal, com a avaliação e o relógio (em segundos) que acompanham cada um."""
    lista, evs, relogio, fundo = [], [], [], 0
    for t in LANCE.finditer(corpo):
        s = t[0]
        if s == '(':fundo += 1
        elif s == ')':fundo -= 1
        elif fundo:continue
        elif s[0] == '{':
            if not lista:continue
            m = re.search(r'\[%eval (#?)(-?[\d.]+)', s)
            if m:evs[-1] = (1 if float(m[2]) > 0 else -1) * (30000 - 2 * abs(int(float(m[2])))) if m[1] else round(float(m[2]) * 100)
            m = re.search(r'\[%clk (\d+):(\d\d):(\d\d)', s)
            if m:relogio[-1] = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3])
        else:
            lista.append(s)
            evs.append(None)
            relogio.append(None)
    return lista, evs, relogio


def chave_da_tela(b, vez):
    """A mesma chave de posição que a página usa para reconhecer a abertura."""
    fileiras = []
    for f in range(7, -1, -1):
        s, vazias = '', 0
        for c in range(8):
            p = b[c + 16 * f]
            if not p:
                vazias += 1
                continue
            if vazias:s += str(vazias)
            vazias = 0
            s += LETRA[p & 7] if p & PRETA else LETRA[p & 7].upper()
        fileiras.append(s + (str(vazias) if vazias else ''))
    a, c = 0x811c9dc5, 0x1b873593
    for k in ('/'.join(fileiras) + (' b' if vez else ' w')).encode():
        a = (a ^ k) * 16777619 & 0xffffffff
        c = (c ^ k) * 0x5bd1e995 & 0xffffffff
        c ^= c >> 13
    n, s = a * 1048576 + (c & 1048575), ''
    while n:n, r = divmod(n, 36);s = '0123456789abcdefghijklmnopqrstuvwxyz'[r] + s
    return s


def nomes():
    if not aberturas:
        d = json.loads((Path(__file__).resolve().parent / 'vendor/aberturas.json').read_text())
        lista = d['names'].split('|') if isinstance(d['names'], str) else d['names']
        for par in d['positions'].split('|'):
            k, i = par.split(' ')
            aberturas[k] = lista[int(i, 36)]
    return aberturas


def ritmo(tc):
    # O Chess.com omite o acréscimo quando não há: 180 em vez de 180+0.
    m = re.fullmatch(r'(\d+)(?:\+(\d+))?', tc or '')
    if not m:return 'correspondencia' if tc and tc != '-' else ''
    t = int(m[1]) + 40 * int(m[2] or 0)
    return 'bullet' if t < 180 else 'blitz' if t < 480 else 'rapida' if t < 1500 else 'classica'


def desvio(l):
    m = sum(l) / len(l)
    return math.sqrt(sum((x - m) ** 2 for x in l) / len(l))


def precisao(valores, branca):
    """Precisão de um lado, pela fórmula publicada pelo Lichess. branca(i): o lance i foi das brancas?"""
    ganho = [chance(v) for v in valores]
    janela = max(2, min(8, (len(ganho) - 1) // 10))
    lista = []
    for i in range(1, len(ganho)):
        if not branca(i):continue
        de = min(max(0, i - janela + 1), max(0, len(ganho) - janela))
        peso = max(.5, min(12, desvio(ganho[de:de + janela])))
        lista.append((i, peso))
    return ganho, lista


# Quanto vale cada peça numa troca. O rei nunca é trocado.
VALOR = (0, 1, 3, 3, 5, 9, 100)


def atacante(b, casa, por):
    """A casa da peça menos valiosa de um lado que alcança outra casa, ou None. Não considera cravadas."""
    cor = por * PRETA
    for x in ((casa + 15, casa + 17) if por else (casa - 15, casa - 17)):
        if not x & 0x88 and b[x] == P | cor:return x
    for x in SALTOS[N, casa]:
        if b[x] == N | cor:return x
    achadas = []
    for tipo in (B, R):
        for raio in RAIOS[tipo, casa]:
            for x in raio:
                if b[x]:
                    if b[x] in (tipo | cor, Q | cor):achadas.append((b[x] & 7, x))
                    break
    if achadas:return min(achadas)[1]
    return next((x for x in SALTOS[K, casa] if b[x] == K | cor), None)


def troca(b, casa, por):
    """Quanto um lado ganha se começar a tomar naquela casa, com os dois tomando sempre com a peça menos valiosa."""
    de = atacante(b, casa, por)
    if de is None:return 0
    vitima = b[casa]
    b[casa], b[de] = b[de], 0
    ganho = max(0, VALOR[vitima & 7] - troca(b, casa, 1 - por))
    b[de], b[casa] = b[casa], vitima
    return ganho


def melhor_troca(b, por):
    return max((troca(b, x, por) for x in CASA.values() if b[x] and b[x] >> 3 != por and b[x] & 7 != K), default=0)


# O que explica um erro, na ordem em que é procurado.
TIPOS = ('mate', 'solta', 'passou', 'tatica', 'outro')


def material(b, lado):
    return sum(VALOR[p & 7] * (1 if p >> 3 == lado else -1) for p in b if p and p & 7 != K)


def tipo_do_erro(quadros, i, vez, a, d):
    """a e d: avaliação antes e depois do lance i, do ponto de vista de quem errou."""
    if d <= -29000 or a >= 29000 > d:return 'mate'
    if not quadros:return 'outro'
    (antes, lance), depois, para = quadros[i], quadros[i + 1][0], quadros[i][1] >> 7 & 127
    tomou = VALOR[antes[para] & 7]
    if melhor_troca(depois, 1 - vez) - tomou >= 2:return 'solta'
    # Só o que o lance feito ganhou de fato conta como material aproveitado.
    if melhor_troca(antes, vez) - max(0, tomou - troca(depois, para, 1 - vez)) >= 2:return 'passou'
    # Nada estava à vista, mas o material se foi nos lances seguintes da própria partida.
    tinha = material(antes, vez)
    return 'tatica' if any(material(quadros[k][0], vez) <= tinha - 2 for k in (i + 3, i + 5) if k < len(quadros)) else 'outro'


def andar(lista, tags):
    """Fase, lado e peça de cada lance, o tabuleiro antes de cada um e o nome da abertura."""
    inicial = tags.get('FEN') or INICIAL
    b, vez = montar(inicial)[:2]
    # Abertura até o lance 10, final com até seis peças além de reis e peões.
    fase, eco, nome, quem, peca, quadros = [], tags.get('ECO', ''), '', [], [], []
    livro = nomes() if inicial == INICIAL else {}
    pecas = sum(1 for p in b if p and p & 7 not in (P, K))
    for i, (_, l) in enumerate(seguir(lista, inicial, 9999)):
        fase.append(2 if pecas <= 6 else 0 if i < 20 else 1)
        quem.append(vez)
        quadros.append((b[:], l))
        de, para, promo = l & 127, l >> 7 & 127, l >> 14
        p, tomada = b[de], b[para]
        peca.append((p & 7) - 1)
        if p & 7 == P and de & 7 != para & 7 and not tomada:b[para + (16 if vez else -16)] = 0
        if p & 7 == K and abs(para - de) == 2:
            torre, pouso = (para + 1, para - 1) if para > de else (para - 2, para + 1)
            b[pouso], b[torre] = b[torre], 0
        b[de], b[para] = 0, (promo | (PRETA if vez else 0)) if promo else p
        if tomada and tomada & 7 not in (P, K):pecas -= 1
        if promo:pecas += 1
        vez = 1 - vez
        if livro and i < 24:
            achada = livro.get(chave_da_tela(b, vez))
            if achada:eco, nome = achada[:3], achada[3:]
    quadros.append((b, 0))
    return fase, quem, eco, nome, peca, quadros


def andar_casa(lista, tags):
    """O mesmo no crazyhouse. As peças nunca acabam, então não há final: as três partes são até o lance 10, até o 25 e o resto."""
    import casa
    inicial = casa.normal(tags.get('FEN') or casa.INICIAL)
    fase, eco, nome, quem, peca = [], tags.get('ECO', ''), '', [], []
    livro = nomes() if inicial == casa.INICIAL else {}
    for i, (t, l) in enumerate(casa.passos(lista, inicial)):
        fase.append(0 if i < 20 else 1 if i < 50 else 2)
        quem.append(t.vez)
        peca.append((-l[0] if l[0] < 0 else t.b[l[0]] & 7) - 1)
        # O nome vale até a primeira peça solta. Dali em diante a posição já não é a do xadrez comum.
        if l[0] < 0:livro = {}
        if livro and i < 24:
            achada = livro.get(chave_da_tela(t.b, t.vez))
            if achada:eco, nome = achada[:3], achada[3:]
    # Com peças que voltam ao tabuleiro, a conta das trocas não vale.
    return fase, quem, eco, nome, peca, None


def medir_lado(serie, lado, fase, quem, peca, relogio, limite):
    """Precisão e perdas de um dos lados: por fase, por peça movida e com pouco tempo. Também a lista (lance, perda)."""
    ganho, pesos = precisao(serie, lambda i: quem[i - 1] == lado)
    sinal = -1 if lado else 1
    notas, fases, pecas, apuro, perdas = [], [[0, 0], [0, 0], [0, 0]], [[0, 0] for _ in range(6)], [[0, 0], [0, 0]], []
    for i, peso in pesos:
        q = max(0, (ganho[i - 1] - ganho[i]) * sinal)
        notas.append((100 if q <= 0 else max(0, min(100, 103.1668 * math.exp(-.04354415 * q) - 3.1669 + 1)), peso))
        perdas.append((i - 1, q))
        contas = [fases[fase[i - 1]], pecas[peca[i - 1]]]
        # Com pouco tempo: menos de 10% do tempo inicial no relógio ao terminar o lance.
        if limite and relogio[i - 1] is not None:contas.append(apuro[relogio[i - 1] < limite])
        for c in contas:
            c[0] += 1
            c[1] += q
    acerto = None
    if notas:
        media = sum(x * w for x, w in notas) / sum(w for _, w in notas)
        acerto = round((media + len(notas) / sum(1 / max(x, 1) for x, _ in notas)) / 2)
    curto = lambda l: [[n, round(q, 1)] for n, q in l]
    return acerto, curto(fases), curto(pecas), curto(apuro), perdas


def avaliacoes(corpo, evs, valores, ultimo):
    """A avaliação antes do primeiro lance e depois de cada um, ou None. ultimo: o lado que fez o último lance."""
    mate = bool(re.search(r'#(?:\s|\{[^}]*\}|\$\d+|1-0|0-1)*$', corpo))
    if mate and evs:evs[-1] = -30000 if ultimo else 30000
    # A que o exame com o motor deixou guardada ou, sem ela, a que veio do Lichess.
    if valores and len(valores) == len(evs) + 1:return valores, mate
    if None in evs:return None, mate
    return [15] + evs, mate


def resumir(pgn, jogador, valores=None):
    """Uma linha da tabela resumos, sem o número da partida, e os detalhes para o parecer. None se o jogador não está nela."""
    cabeca, _, corpo = pgn.partition('\n\n')
    tags = dict(re.findall(r'^\[(\w+) "((?:[^"\\]|\\.)*)"\]', cabeca, re.M))
    de_pretas = tags.get('Black', '').lower() == jogador
    if not de_pretas and tags.get('White', '').lower() != jogador:return None
    cor = 'b' if de_pretas else 'w'
    res = {'1-0': 1, '0-1': 0, '1/2-1/2': .5}.get(tags.get('Result'))
    ponto = None if res is None else 1 - res if de_pretas else res
    lista, evs, relogio = ler(corpo)
    fase, quem, eco, nome, peca, quadros = (andar_casa if tags.get('Variant', '').lower() == 'crazyhouse' else andar)(lista, tags)
    serie, mate = avaliacoes(corpo, evs, valores, quem and quem[-1])
    acerto, erros, graves, fases, apuro, detalhe = None, None, None, None, None, None
    m = re.fullmatch(r'(\d+)(?:\+\d+)?', tags.get('TimeControl', ''))
    limite = int(m[1]) * .1 if m else None
    if serie and len(serie) > 8:
        eu, detalhe = int(de_pretas), {}
        for lado in (eu, 1 - eu):
            nota, f, p, a, perdas = medir_lado(serie, lado, fase, quem, peca, relogio, limite)
            sinal, tipos, piores = -1 if lado else 1, {}, []
            for i, q in perdas:
                if q < 10:continue
                tipo = tipo_do_erro(quadros, i, lado, serie[i] * sinal, serie[i + 1] * sinal)
                tipos[tipo] = tipos.get(tipo, 0) + 1
                piores.append([i, round(q, 1), peca[i], fase[i], tipo])
            detalhe['eu' if lado == eu else 'ele'] = dict(nota=nota, fases=f, pecas=p, apuro=a, tipos=tipos)
            if lado == eu:
                acerto, erros, graves = nota, sum(10 <= q < 15 for _, q in perdas), sum(q >= 15 for _, q in perdas)
                fases, apuro, detalhe['erros'] = json.dumps(f), json.dumps(a), piores
        # A melhor e a pior chance da pessoa que duraram pelo menos dois lances seguidos, e como ela saiu da abertura.
        meu = [100 - chance(v) if de_pretas else chance(v) for v in serie]
        pares = list(zip(meu, meu[1:]))
        detalhe.update(pico=round(max(min(p) for p in pares)), vale=round(min(max(p) for p in pares)),
                       saida=[serie[k] * (-1 if de_pretas else 1) if k < len(serie) else None for k in (12, 20, 30, 40)])
        if nota is None or acerto is None:detalhe = None
    fim = 'tempo' if tags.get('Termination') == 'Time forfeit' or tags.get('Termination', '').endswith('won on time') else 'mate' if mate else ''
    numero = lambda k: int(tags[k]) if tags.get(k, '').isdigit() else None
    linha = (cor, ponto, ritmo(tags.get('TimeControl')), tags.get('TimeControl', ''), eco, nome or tags.get('Opening', ''),
            numero('BlackElo' if de_pretas else 'WhiteElo'), numero('WhiteElo' if de_pretas else 'BlackElo'),
            acerto, erros, graves, fases, apuro, fim, (len(lista) + 1) // 2, tags.get('UTCTime', ''))
    return linha, detalhe


def preparar(con):
    """Resume o que ainda não foi resumido. Devolve o nome do jogador da base, ou vazio."""
    sobre = dict(con.execute('SELECT * FROM sobre'))
    jogador = sobre.get('jogador', '').lower()
    if not jogador:return ''
    con.executescript(TABELAS)
    if sobre.get('resumos') != VERSAO:
        con.execute('DELETE FROM resumos')
        con.execute('DELETE FROM detalhes')
        con.execute('INSERT OR REPLACE INTO sobre VALUES("resumos",?)', (VERSAO,))
    faltam = con.execute('SELECT p.id,p.pgn,a.valores FROM partidas p LEFT JOIN avaliadas a ON a.partida=p.id WHERE p.id NOT IN (SELECT partida FROM resumos)').fetchall()
    for numero, pgn, valores in faltam:
        try:linha = resumir(zlib.decompress(pgn).decode(), jogador, json.loads(valores) if valores else None)
        except (ValueError, KeyError, IndexError):linha = None
        linha, detalhe = linha or (None, None)
        con.execute('INSERT OR REPLACE INTO resumos VALUES(' + ','.join('?' * 17) + ')', (numero, *(linha or (None,) * 16)))
        con.execute('INSERT OR REPLACE INTO detalhes VALUES(?,?)', (numero, json.dumps(detalhe, separators=(',', ':')) if detalhe else None))
    con.commit()
    return jogador


def linhas(ident):
    """Todas as partidas do jogador, da mais nova à mais antiga."""
    with closing(abrir(caminho(ident))) as con:
        if not preparar(con):raise ValueError('Esta base não é de um jogador.')
        lista = con.execute('SELECT ' + ','.join('r.' + c for c in CAMPOS.split(',')) + ',p.brancas,p.pretas,p.data FROM resumos r JOIN partidas p ON p.id=r.partida WHERE r.cor IS NOT NULL ORDER BY p.data DESC,r.hora DESC').fetchall()
    ler_json = lambda t: json.loads(t) if t else None
    return dict(base=ident, partidas=[dict(id=r[0], cor=r[1], ponto=r[2], ritmo=r[3], tempo=r[4], eco=r[5], abertura=r[6], meu=r[7], rival=r[8], precisao=r[9], erros=r[10], graves=r[11],
        fases=ler_json(r[12]), apuro=ler_json(r[13]), fim=r[14], lances=r[15], contra=r[18] if r[1] == 'w' else r[17], data=r[19]) for r in lista])


def raiox(ident, cor, nome):
    """Onde uma abertura desanda: a chance média a cada lance, como a pessoa saiu dela e as posições que mais custaram."""
    if cor not in ('w', 'b') or not nome:raise ValueError('Pedido inválido.')
    with closing(abrir(caminho(ident))) as con:
        if not preparar(con):raise ValueError('Esta base não é de um jogador.')
        fila = con.execute("""SELECT p.id,p.pgn,a.valores,r.ponto,CASE r.cor WHEN 'w' THEN p.pretas ELSE p.brancas END,p.data,r.meu,r.rival FROM resumos r JOIN partidas p ON p.id=r.partida LEFT JOIN avaliadas a ON a.partida=p.id
            WHERE r.cor=? AND (r.abertura=? OR substr(r.abertura,1,?)=?) ORDER BY p.data DESC,r.hora DESC""", (cor, nome, len(nome) + 3, nome + ' · ')).fetchall()
    from bases import uci
    from parecer import esperado, media
    minha = lambda k: (k % 2 == 0) == (cor == 'w')
    curva, nos, saidas, avaliadas, jogos = {}, {}, [], 0, []
    for numero, pgn, valores, ponto, contra, data, meu, rival in fila:
        cabeca, _, corpo = zlib.decompress(pgn).decode().partition('\n\n')
        if '[FEN ' in cabeca:continue
        lista, evs, _ = ler(corpo)
        serie, _ = avaliacoes(corpo, evs, json.loads(valores) if valores else None, (len(lista) - 1) % 2)
        jogos.append((ponto, esperado(cor, meu, rival) if meu and rival and ponto is not None else None))
        minhas = [chance(v) if cor == 'w' else 100 - chance(v) for v in serie] if serie else None
        if minhas:
            avaliadas += 1
            for k in range(0, min(41, len(minhas)), 2):curva.setdefault(k, []).append(minhas[k])
            if len(minhas) > 20 and ponto is not None:saidas.append((minhas[20], ponto))
        feitos = []
        for k, (chave, l) in enumerate(seguir(lista, INICIAL, 34)):
            if minha(k):
                no = nos.setdefault(chave, dict(caminho=feitos[:], n=0, lances={}, exemplo=None))
                no['n'] += 1
                j = no['lances'].setdefault(uci(l), [0, 0, 0, 0])
                j[0] += 1
                j[1] += ponto if ponto is not None else .5
                if minhas:
                    perda = max(0, minhas[k] - minhas[k + 1])
                    j[2] += 1
                    j[3] += perda
                    if not no['exemplo'] or perda > no['exemplo']['custo']:no['exemplo'] = dict(id=numero, contra=contra, data=data, lance=k + 1, custo=round(perda))
            feitos.append(uci(l))
    momentos = []
    for no in nos.values():
        medidos, perda = sum(j[2] for j in no['lances'].values()), sum(j[3] for j in no['lances'].values())
        # Repetida, a perda mostra um hábito. Uma vez só, precisa ter sido grande.
        if medidos and (medidos >= 2 and perda / medidos >= 4 or perda / medidos >= 15):
            momentos.append(dict(caminho=no['caminho'], n=no['n'], medidos=medidos, custo=round(perda / medidos, 1), total=perda, exemplo=no['exemplo'],
                                 lances=[dict(uci=u, n=j[0], pontos=round(100 * j[1] / j[0]), custo=round(j[3] / j[2], 1) if j[2] else None) for u, j in sorted(no['lances'].items(), key=lambda x: -x[1][0])[:4]]))
    momentos.sort(key=lambda m: (-(m['medidos'] >= 2), -m.pop('total')))
    # Uma só partida desastrosa não pode ocupar a lista inteira.
    vezes, variados = {}, []
    for m in momentos:
        de = m['exemplo']['id']
        vezes[de] = vezes.get(de, 0) + 1
        if m['medidos'] >= 2 or vezes[de] <= 2:variados.append(m)
    fechados, com = [p for p, _ in jogos if p is not None], [x for x in jogos if x[1] is not None]
    bem, mal = [p for c, p in saidas if c >= 50], [p for c, p in saidas if c < 50]
    parte = lambda l: dict(n=len(l), pontos=round(100 * media(l))) if l else dict(n=0, pontos=None)
    return dict(cor=cor, nome=nome, total=len(jogos), avaliadas=avaliadas, pontos=round(100 * media(fechados)) if fechados else None, previsto=round(100 * media([x[1] for x in com])) if com else None,
                curva=[[k, round(media(v), 1), len(v)] for k, v in sorted(curva.items()) if len(v) >= max(2, avaliadas * .4)], saida=round(media([c for c, _ in saidas])) if len(saidas) >= 3 else None,
                bem=parte(bem), mal=parte(mal), momentos=variados[:6])


def sugerir(ident, cor, nome=''):
    """As linhas de abertura que a pessoa mais joga com uma cor. Nos lances dela vale o mais frequente; nos do adversário, todos os comuns.
    Com o nome de uma abertura, só as partidas dela, e até o lance 14."""
    fundo, minimo = (28, 2) if nome else (12, 3)
    if cor not in ('w', 'b'):raise ValueError('Pedido inválido.')
    with closing(abrir(caminho(ident))) as con:
        if not preparar(con):raise ValueError('Esta base não é de um jogador.')
        ler_todas = lambda extra: con.execute('SELECT p.pgn FROM resumos r JOIN partidas p ON p.id=r.partida WHERE r.cor=? AND p.pgn IS NOT NULL' + extra, (cor, *mais)).fetchall()
        mais = (nome, len(nome) + 3, nome + ' · ') if nome else ()
        dela = ' AND (r.abertura=? OR substr(r.abertura,1,?)=?)' if nome else ''
        fila = ler_todas(dela + ' AND r.ritmo<>"bullet"')
        if len(fila) < 60:fila = ler_todas(dela)
    raiz = [0, {}]
    for (pgn,) in fila:
        cabeca, _, corpo = zlib.decompress(pgn).decode().partition('\n\n')
        if '[FEN ' in cabeca:continue
        no = raiz
        no[0] += 1
        for _, l in seguir(ler(corpo)[0], INICIAL, fundo):
            no = no[1].setdefault(l, [0, {}])
            no[0] += 1
    from bases import uci
    saida = []

    def descer(no, caminho_, minha):
        filhos = sorted(no[1].items(), key=lambda x: -x[1][0])
        piso = max(minimo, raiz[0] * .015)
        bons = [f for f in filhos if f[1][0] >= piso]
        bons = bons[:1] if minha else [f for f in bons if f[1][0] >= no[0] * .06][:4]
        if not bons or len(caminho_) >= fundo:
            # Uma linha só serve se terminar num lance da própria pessoa.
            meus = caminho_ if not minha else caminho_[:-1]
            if len(meus) >= 3:saida.append((no[0], meus))
            return
        for l, f in bons:descer(f, caminho_ + [uci(l)], not minha)
    descer(raiz, [], cor == 'w')
    # O começo de uma linha maior não precisa aparecer sozinho.
    comecos = {tuple(l[:k]) for _, l in saida for k in range(1, len(l))}
    vistas, limpas = set(), []
    for n, l in sorted(saida, key=lambda x: -x[0]):
        if tuple(l) in vistas or tuple(l) in comecos:continue
        vistas.add(tuple(l))
        limpas.append(dict(partidas=n, lances=l))
    return dict(total=raiz[0], linhas=limpas[:14])
