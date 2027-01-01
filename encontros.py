"""Encontros: posições das partidas da pessoa que valem ser jogadas de novo.

Três origens. Um mestre esteve na mesma posição; a própria pessoa esteve nela em outra época e jogou outra coisa; ou, na falta
das duas, um momento de uma partida de mestre. A procura usa o índice de posições das bases e não vai à internet.
O motor confere cada posição antes de ela aparecer: fica de fora a que já está decidida e a que aceita qualquer lance.
"""
import collections, hashlib, json, math, random, re, sqlite3, threading, time, zlib
from contextlib import closing
import bases, diagnostico, estudo, regras

CEDO, TARDE = 9, 38          # Meios-lances. Antes disso é livro; depois, o índice das bases acaba.
FORTE = 2600                 # Nas bases de torneios, quem conta como mestre.
MS, LINHAS = 500, 5
VERSAO = 3
TABELA = 'CREATE TABLE IF NOT EXISTS encontros(chave TEXT PRIMARY KEY, dados TEXT)'
trava, prontos = threading.Lock(), {}


def etiquetas(pgn):return dict(re.findall(r'^\[(\w+) "(.*)"\]\s*$', pgn, re.M))
def corpo(pgn):return pgn.split('\n\n', 1)[-1]


def nome(s):
    """Tal, Mihail → Mihail Tal."""
    s = re.sub(r'\s*\((?:wh|bl)\)\s*$', '', s or '').strip()
    a, v, b = s.partition(',')
    return (b.strip() + ' ' + a.strip()).strip() if v else s


def minhas(ident):
    """{chave: [(partida, meio-lance, lance)]} nas vezes em que a pessoa jogava, e o resumo de cada partida."""
    onde, partidas = collections.defaultdict(list), {}
    with closing(bases.abrir(bases.caminho(ident))) as con:
        diagnostico.preparar(con)
        for i, data, cor, ponto, ritmo, contra, pgn in con.execute(
                'SELECT p.id,p.data,r.cor,r.ponto,r.ritmo,CASE r.cor WHEN "w" THEN p.pretas ELSE p.brancas END,p.pgn FROM partidas p JOIN resumos r ON r.partida=p.id'):
            texto = zlib.decompress(pgn).decode()
            if '[FEN ' in texto or cor not in ('w', 'b'):continue
            try:passos = bases.seguir(diagnostico.ler(corpo(texto))[0])
            except ValueError:continue
            partidas[i] = dict(id=i, base=ident, data=data, cor=cor, ponto=ponto, ritmo=ritmo, contra=nome(contra))
            for k in range(CEDO, min(TARDE, len(passos))):
                if k % 2 == (cor == 'b'):onde[passos[k][0]].append((i, k, passos[k][1]))
    return onde, partidas


def de_mestres():return [b for b in bases.lista() if not b['jogador'] and not b['variante'] and not b['grupo'] and b['id'] not in ('duelos', 'maquina')]


def donos(con):
    """Numa base feita dos arquivos de um jogador, quem aparece muito é o dono."""
    c = collections.Counter()
    for campo in ('brancas', 'pretas'):c.update(dict(con.execute('SELECT %s,count(*) FROM partidas GROUP BY 1 HAVING count(*)>=40' % campo)))
    return {n for n, q in c.items() if q >= 100}


def dos_mestres(chaves):
    """{chave: [visita]} com o que os mestres jogaram nas posições pedidas."""
    saida = collections.defaultdict(list)
    for b in de_mestres():
        with closing(bases.abrir(bases.caminho(b['id']))) as con:
            con.execute('CREATE TEMP TABLE quero(chave INTEGER PRIMARY KEY)')
            con.executemany('INSERT OR IGNORE INTO quero VALUES(?)', ((k,) for k in chaves))
            da_casa = donos(con) if b['fonte'] != 'torneios' and not b['id'].startswith('torneios') else set()
            for chave, lance, i, brancas, pretas, elo, info, data, res in con.execute(
                    'SELECT x.chave,x.lance,x.partida,p.brancas,p.pretas,p.elo,p.info,p.data,p.res FROM quero q CROSS JOIN posicoes x ON x.chave=q.chave JOIN partidas p ON p.id=x.partida'):
                saida[chave].append(dict(base=b['id'], id=i, uci=bases.uci(lance), brancas=brancas, pretas=pretas, elo=elo, info=info, data=data, res=res, casa=da_casa))
    return saida


def quem_joga(v, cor):return v['brancas' if cor == 'w' else 'pretas']


def forca(v, cor):
    """Rating de quem fez o lance. O dono de uma base de jogador vale como mestre, com ou sem rating."""
    if quem_joga(v, cor) in v['casa']:return 3000
    if v['elo'] < FORTE:return 0
    with closing(bases.abrir(bases.caminho(v['base']))) as con:t = etiquetas(zlib.decompress(con.execute('SELECT pgn FROM partidas WHERE id=?', (v['id'],)).fetchone()[0]).decode())
    lado = 'White' if cor == 'w' else 'Black'
    if t.get(lado + 'Title') == 'BOT':return 0
    e = t.get(lado + 'Elo', '')
    return int(e) if e.isdigit() and int(e) >= FORTE else 0


def pontos(v, cor):return .5 if v['res'] == 1 else 1. if v['res'] == 2 * (cor == 'b') else 0. if v['res'] in (0, 2) else None


def candidatos(ident):
    """Encontros em ordem de interesse, ainda sem o motor."""
    onde, partidas = minhas(ident) if ident else ({}, {})
    fora, lista = dos_mestres(onde), []
    for chave, vezes in onde.items():
        cor = partidas[vezes[0][0]]['cor']
        meus = {l for _, _, l in vezes}
        fundo = min(k for _, k, _ in vezes)
        visitas = fora.get(chave, [])
        base = 1.5 * math.log2(1 + len(vezes)) + .12 * fundo + sum(partidas[i]['ponto'] == 0 for i, _, _ in vezes) / len(vezes)
        # Teoria batida: todo mundo passa por ali.
        base -= .5 * math.log2(1 + len(visitas))
        if visitas:
            outros = {v['uci'] for v in visitas} - {bases.uci(l) for l in meus}
            lista.append((base + 3 + (1.5 if outros else 0) + (1 if any(quem_joga(v, cor) in v['casa'] for v in visitas) else 0), 'mestre', chave, vezes, visitas))
        if len(meus) > 1:
            datas = sorted(partidas[i]['data'] for i, _, _ in vezes)
            if datas[0][:7] != datas[-1][:7]:lista.append((base + 2 + min(1.5, len(vezes) / 4), 'voce', chave, vezes, visitas))
    lista.sort(key=lambda x: (-x[0], x[2]))
    return lista, partidas


def ate(pgn, k):
    """O tabuleiro depois de k meios-lances, o último lance e os seguintes, em casas."""
    t, todos = regras.Tabuleiro(), []
    ultimo, fen = '', None
    for n, s in enumerate(diagnostico.ler(corpo(pgn))[0]):
        if n == k:fen = t.fen()
        if n >= k + 24:break
        l = t.ler_san(s)
        if not l:break
        u = regras.lance_uci(l)
        if n == k - 1:ultimo = u
        todos.append(u)
        t.jogar(l)
    return fen, ultimo, todos[k:]


def pgn_de(base, i):
    with closing(bases.abrir(bases.caminho(base))) as con:return zlib.decompress(con.execute('SELECT pgn FROM partidas WHERE id=?', (i,)).fetchone()[0]).decode()


def onde_esta(pgn, chave):
    for k, (c, _) in enumerate(bases.seguir(diagnostico.ler(corpo(pgn))[0])):
        if c == chave:return k


def visita_mestre(chave, visitas, cor, evitar=()):
    """O mestre mais forte da posição, de preferência com um lance diferente do da pessoa."""
    fortes = [(forca(v, cor), v) for v in sorted(visitas, key=lambda v: (quem_joga(v, cor) not in v['casa'], -v['elo']))[:14]]
    fortes = [(f, v) for f, v in fortes if f]
    if not fortes:return None
    f, v = max(fortes, key=lambda x: (x[1]['uci'] not in evitar, pontos(x[1], cor) != 0, x[0], x[1]['data'], x[1]['id']))
    pgn = pgn_de(v['base'], v['id'])
    k = onde_esta(pgn, chave)
    if k is None:return None
    return dict(quem=nome(quem_joga(v, cor)), contra=nome(quem_joga(v, 'b' if cor == 'w' else 'w')), onde=v['info'].split(' · ')[0], data=v['data'], ponto=pontos(v, cor),
                uci=v['uci'], base=v['base'], id=v['id'], segue=ate(pgn, k)[2], tambem=sum(x['uci'] == v['uci'] for x in visitas) - 1)


def montar(c, partidas):
    _, tipo, chave, vezes, visitas = c
    cor = partidas[vezes[0][0]]['cor']
    vezes = sorted(vezes, key=lambda x: (partidas[x[0]]['data'], x[0]))
    meus = {bases.uci(l) for _, _, l in vezes}
    mestre = visita_mestre(chave, visitas, cor, meus) if visitas else None
    if tipo == 'mestre' and not mestre:return None
    i, k, _ = vezes[-1]
    fen, ultimo, _ = ate(pgn_de(partidas[i]['base'], i), k)
    if not fen:return None
    # A continuação só da partida mais nova com cada lance: é a que a tela mostra.
    novas = {l: (i, k) for i, k, l in vezes}
    linhas = [dict(partidas[i], uci=bases.uci(l), segue=ate(pgn_de(partidas[i]['base'], i), k)[2] if novas[l] == (i, k) else []) for i, k, l in vezes[-60:]]
    return dict(tipo=tipo, fen=fen, ultimo=ultimo, cor=cor, voce=linhas, mestre=mestre)


def de_partida(vez):
    """Um momento de uma partida ganha por um mestre, para quem ainda não tem partidas ou encontros."""
    for b in sorted(de_mestres(), key=lambda b: (b['id'].startswith('torneios'), -b['total'])):
        with closing(bases.abrir(bases.caminho(b['id']))) as con:
            casa = donos(con) if not b['id'].startswith('torneios') else set()
            total = con.execute('SELECT max(id) FROM partidas').fetchone()[0] or 0
            for _ in range(60):
                r = con.execute('SELECT id,brancas,pretas,elo,info,data,res,pgn FROM partidas WHERE id>=? AND res<>1 LIMIT 1', (vez.randint(1, max(1, total)),)).fetchone()
                if not r:continue
                v = dict(base=b['id'], id=r[0], brancas=r[1], pretas=r[2], elo=r[3], info=r[4], data=r[5], res=r[6], casa=casa)
                cor = 'w' if r[6] == 0 else 'b'
                if not forca(v, cor):continue
                pgn = zlib.decompress(r[7]).decode()
                n = len(diagnostico.ler(corpo(pgn))[0])
                k = vez.randrange(24, 60)
                k += k % 2 != (cor == 'b')
                if '[FEN ' in pgn or n < k + 8:continue
                fen, ultimo, segue = ate(pgn, k)
                if not fen or not segue:continue
                yield dict(tipo='partida', fen=fen, ultimo=ultimo, cor=cor, voce=[], mestre=dict(quem=nome(quem_joga(v, cor)), contra=nome(quem_joga(v, 'b' if cor == 'w' else 'w')),
                           onde=v['info'].split(' · ')[0], data=v['data'], ponto=1., uci=segue[0], base=v['base'], id=v['id'], segue=segue, tambem=0))


# Para quem abre o programa pela primeira vez, sem nenhuma base. Partidas em domínio público.
CLASSICAS = [
    ('Paul Morphy', 'Duque Karl e Conde Isouard', 'Ópera de Paris', '1858', 'w', 'e4 e5 Nf3 d6 d4 Bg4 dxe5 Bxf3 Qxf3 dxe5 Bc4 Nf6 Qb3 Qe7 Nc3 c6 Bg5 b5 Nxb5 cxb5 Bxb5+ Nbd7 O-O-O Rd8 Rxd7 Rxd7 Rd1 Qe6 Bxd7+ Nxd7 Qb8+ Nxb8 Rd8#', (18, 24, 30)),
    ('Adolf Anderssen', 'Jean Dufresne', 'Berlim', '1852', 'w', 'e4 e5 Nf3 Nc6 Bc4 Bc5 b4 Bxb4 c3 Ba5 d4 exd4 O-O d3 Qb3 Qf6 e5 Qg6 Re1 Nge7 Ba3 b5 Qxb5 Rb8 Qa4 Bb6 Nbd2 Bb7 Ne4 Qf5 Bxd3 Qh5 Nf6+ gxf6 exf6 Rg8 Rad1 Qxf3 Rxe7+ Nxe7 Qxd7+ Kxd7 Bf5+ Ke8 Bd7+ Kf8 Bxe7#', (40, 42)),
]


def classicas():
    for quem, contra, onde, data, cor, lances, ks in CLASSICAS:
        for k in ks:
            fen, ultimo, segue = ate('\n\n' + lances, k)
            yield dict(tipo='partida', fen=fen, ultimo=ultimo, cor=cor, voce=[], mestre=dict(quem=quem, contra=contra, onde=onde, data=data, ponto=1., uci=segue[0], base='', id=0, segue=segue, tambem=0))


# O motor dá a nota do ponto de vista de quem joga na posição.
chance = diagnostico.chance


def conferir(e, motor):
    """Junta a opinião do motor. Devolve False se a posição não merece a página."""
    r = motor(e['fen'], MS, LINHAS)
    linhas = [dict(uci=l['pv'][0], v=l['score'], pv=l['pv'][:12]) for l in r.get('lines', []) if l.get('pv')]
    if not linhas:return False
    melhor = chance(linhas[0]['v'])
    custo = {l['uci']: max(0, melhor - chance(l['v'])) for l in linhas}
    notas = {l['uci']: l['v'] for l in linhas}
    t = regras.Tabuleiro(e['fen'])
    for u in {x['uci'] for x in e['voce']} | ({e['mestre']['uci']} if e['mestre'] else set()):
        if u in custo:continue
        l = t.ler(u)
        if not l:return False
        d = regras.Tabuleiro(e['fen'])
        d.jogar(l)
        q = None if d.fim() else motor(d.fen(), MS // 2, 1).get('lines')
        if q:notas[u], custo[u] = -q[0]['score'], max(0, melhor - (100 - chance(q[0]['score'])))
    e.update(linhas=linhas, custo={k: round(v, 1) for k, v in custo.items()}, notas=notas, chance=round(melhor))
    pior = max((custo.get(x['uci'], 0) for x in e['voce']), default=0)
    # A escolha importa: o quarto lance já é bem pior, ou a pessoa já errou aqui.
    aperto = melhor - chance(linhas[min(3, len(linhas) - 1)]['v'])
    if e['tipo'] == 'partida' and custo.get(e['mestre']['uci'], 99) > 2.5:return False
    if e['tipo'] == 'mestre' and custo.get(e['mestre']['uci'], 99) > 8:return False
    if e['tipo'] == 'mestre':
        # A pessoa já joga como o mestre, e joga bem: não há o que comparar.
        usual = collections.Counter(x['uci'] for x in e['voce']).most_common(1)[0][0]
        if usual == e['mestre']['uci'] and custo.get(usual, 0) < 5:return False
    # Retomar uma peça é quase sempre obrigatório, e não ensina nada.
    casa = e['ultimo'][2:4]
    if linhas[0]['uci'][2:4] == casa and aperto > 12 and all(x['uci'] == linhas[0]['uci'] for x in e['voce']):return False
    return (18 if e['tipo'] != 'partida' else 35) <= melhor <= (86 if e['tipo'] != 'partida' else 97) and (aperto >= 5 or pior >= 6)


def marca(e):return hashlib.sha1(' '.join(e['fen'].split()[:4]).encode()).hexdigest()[:12]


def assinatura(ident):return json.dumps([VERSAO, ident, sorted((b['id'], b['total']) for b in bases.lista())])


def lista(ident):
    a = assinatura(ident)
    if prontos.get('a') != a:prontos.update(a=a, l=candidatos(ident))
    return prontos['l']


def fila(ident, dia):
    """A ordem do dia: sobretudo encontros com mestres, de vez em quando a pessoa contra ela mesma ou uma partida de mestre."""
    todos, partidas = lista(ident)
    vez = random.Random(dia)
    por = {t: [c for c in todos if c[1] == t][:140] for t in ('mestre', 'voce')}
    # Os melhores vêm antes, mas não sempre na mesma ordem.
    for l in por.values():l.sort(key=lambda c: -c[0] - 1.6 * vez.random())
    prova = de_partida(vez)
    ordem = ['mestre', 'mestre', 'voce', 'mestre', 'partida', 'voce']
    k = vez.randrange(3)
    vazio, saiu = 0, set()
    while vazio < 6:
        t = ordem[k % 6]
        k += 1
        if t == 'partida':e = next(prova, None)
        else:
            # Posições vizinhas das mesmas partidas não aparecem no mesmo dia.
            c = next((c for c in por[t] if sum(i in saiu for i, _, _ in c[3]) * 2 < len(c[3])), None)
            if c:
                por[t].remove(c)
                saiu.update(i for i, _, _ in c[3])
            e = montar(c, partidas) if c else 0
        if e == 0 or t == 'partida' and e is None:vazio += 1
        else:
            vazio = 0
            if e:yield e
    yield from classicas()


def do_dia(ident, motor, vistos=(), dia=None):
    """A próxima posição ainda não vista. O resultado fica guardado, com o que o motor disse."""
    dia, vistos = dia or time.strftime('%Y-%m-%d'), set(vistos)
    with trava, closing(estudo.abrir()) as con:
        con.execute(TABELA)
        a, fim = hashlib.sha1(assinatura(ident).encode()).hexdigest()[:8], time.monotonic() + 25
        for e in fila(ident, dia):
            m = marca(e)
            if m in vistos:continue
            r = con.execute('SELECT dados FROM encontros WHERE chave=?', (a + m,)).fetchone()
            if r:
                d = json.loads(r[0])
                if d:return d
                continue
            try:bom = conferir(e, motor)
            except PermissionError:raise
            except ValueError:continue
            e['marca'] = m
            con.execute('INSERT OR REPLACE INTO encontros VALUES(?,?)', (a + m, json.dumps(e if bom else None)))
            con.commit()
            if bom:return e
            if time.monotonic() > fim:break
    return {}


def lance(fen, u, melhor, motor):
    """Quanto custa o lance da pessoa, quando ele não está entre os que o motor já olhou."""
    d = regras.Tabuleiro(fen)
    l = d.ler(u)
    if not l:raise ValueError('Lance inválido.')
    d.jogar(l)
    f = d.fim()
    if f:return dict(custo=0 if f[1] == 'mate' else round(max(0, chance(melhor) - 50), 1), nota=30000 if f[1] == 'mate' else 0, segue=[u])
    q = motor(d.fen(), MS, 1).get('lines')
    if not q:raise ValueError('O motor não respondeu.')
    return dict(custo=round(max(0, chance(melhor) - (100 - chance(q[0]['score']))), 1), nota=-q[0]['score'], segue=[u, *q[0]['pv'][:9]])
