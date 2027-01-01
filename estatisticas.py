"""Estatísticas de todas as partidas: por onde as peças andam e a qualidade de cada lance. O resto a página soma sozinha.

A classe do lance segue a do relatório (src/notas.js), com uma diferença: as partidas antigas não guardaram o melhor lance do motor,
então "melhor lance" e "excelente" contam juntos.
"""
import collections, datetime, json, re, threading, zlib
from contextlib import closing
import diagnostico, treino
from bases import INICIAL, K, N, P, PRETA, Q, R, abrir, caminho, seguir
from diagnostico import VALOR, chance, chave_da_tela, melhor_troca, nomes, troca

CLASSES = ('livro', 'brilhante', 'excelente', 'bom', 'imprecisao', 'erro', 'grave')
trava, prontas = threading.Lock(), {}


def brilhante(antes, depois, lance, vez, a, d):
    """Entrega material de verdade, não perde nada com isso, e a partida ainda não estava decidida. a e d: chance de quem jogou."""
    if a > 93 or d < 50 or a - d >= 2 or lance >> 14:return False
    para = lance >> 7 & 127
    pago, outro = VALOR[antes[para] & 7], 1 - vez
    for x, p in enumerate(depois):
        if not p or p >> 3 != vez or p & 7 in (P, K) or troca(depois, x, outro) - pago < 2:continue
        if x == para:return True
        # Uma peça que já estava perdida antes do lance não é sacrifício.
        if troca(antes, x, outro) < 2:return True
    return False


def tipo_do_final(b):
    """Que final é este, pelas peças que restam além de reis e peões."""
    pecas = {p & 7 for p in b if p and p & 7 not in (P, K)}
    return 'damas' if Q in pecas else 'peoes' if not pecas else 'torres' if pecas == {R} else 'menores' if R not in pecas else 'torre-menor'


def fatos(tags, corpo, lista, relogio, passos, fase, quadros, serie, eu):
    """O que a partida diz sobre hábitos e estilo. Cada par é [pessoa, adversário]."""
    n, d = len(lista), {}
    try:d['inicio'] = datetime.datetime.strptime(tags['UTCDate'] + ' ' + tags['UTCTime'], '%Y.%m.%d %H:%M:%S').replace(tzinfo=datetime.timezone.utc).timestamp()
    except (KeyError, ValueError):d['inicio'] = None
    lado = [int(v != eu) for v, _, _ in passos]
    d['roque'] = [next(('g' if s == 'O-O-O' else 'p' for s, l in zip(lista, lado) if l == k and s[:3] == 'O-O'), '') for k in (0, 1)]
    if quadros:
        if n >= 50:
            damas = [sum(p == (Q | (PRETA if c else 0)) for p in quadros[50][0]) for c in (0, 1)]
            d['damas'] = 'com' if all(damas) else 'sem' if not any(damas) else ''
        finais = collections.Counter(tipo_do_final(quadros[i][0]) for i in range(n) if fase[i] == 2)
        if sum(finais.values()) >= 10:d['final'] = finais.most_common(1)[0][0]
    # Estilo: lances, capturas, xeques, lances de peão e peças que entram no campo do outro.
    limpo = [x for x in re.sub(r'\{[^}]*\}|\$\d+|\d+\.+', ' ', corpo).split() if x[0] in 'PNBRQKOabcdefgh@']
    xeque = [x.rstrip('?!')[-1] in '+#' for x in limpo] if len(limpo) == n else [False] * n
    estilo = [[0] * 5, [0] * 5]
    for i, (vez, peca, casa_) in enumerate(passos):
        e = estilo[lado[i]]
        e[0] += 1
        e[1] += 'x' in lista[i]
        e[2] += xeque[i]
        e[3] += peca == P
        e[4] += peca not in (P, K) and (casa_ >> 4 < 4 if vez else casa_ >> 4 > 3)
    d['estilo'] = estilo
    # Relógio: segundos gastos em cada lance. O primeiro de cada lado não conta.
    m = re.fullmatch(r'(\d+)\+(\d+)', tags.get('TimeControl', ''))
    if m and None not in relogio and n > 2:
        base, soma = int(m[1]), int(m[2])
        d['tempo'], d['pensados'] = [[[0, 0] for _ in range(3)] for _ in range(2)], []
        d['dura'] = 2 * base - relogio[-1] - relogio[-2] + n * soma
        for i in range(2, n):
            gasto = max(0, relogio[i - 2] - relogio[i] + soma)
            c = d['tempo'][lado[i]][fase[i]]
            c[0] += 1
            c[1] += gasto
            if lado[i] or not serie or len(serie) <= i + 1:continue
            a, z = chance(serie[i]), chance(serie[i + 1])
            if eu:a, z = 100 - a, 100 - z
            d['pensados'].append((gasto, round(max(0, a - z), 1), fase[i], a, relogio[i - 2] / base if base else 0, i + 1))
        d['base'] = base
    return d


CLARA, GANHA = 80, 95    # Chance de vitória que dura dois lances seguidos: vantagem clara e posição ganha.


def fundo(serie, quem, eu, lugares):
    """O que só a avaliação de cada lance mostra. Cada par é [pessoa, adversário]; o meio-lance dos exemplos é o que a página abre.
    castigo: [erros do outro, quantos foram aproveitados]. sequencia: [lances logo depois de um erro próprio, erros neles, outros lances, erros neles].
    unico: [posições em que só um lance servia, quantas vezes ele saiu]. topo: se teve vantagem clara e se teve posição ganha."""
    branca, n = [chance(v) for v in serie], len(quem)
    de = lambda vez, i: 100 - branca[i] if vez else branca[i]
    queda = [max(0, de(v, i) - de(v, i + 1)) for i, v in enumerate(quem)]
    d = dict(castigo=[[0, 0], [0, 0]], sequencia=[[0] * 4, [0] * 4], unico=[[0, 0], [0, 0]], topo=[], escapou=None, solto=[], perdido=[])
    for i, vez in enumerate(quem):
        k, antes, q = int(vez != eu), de(vez, i), queda[i]
        if i and quem[i - 1] != vez and queda[i - 1] >= 10 and 20 <= antes <= 95:
            d['castigo'][k][0] += 1
            d['castigo'][k][1] += q < 5
            if not k and q >= 10:d['solto'].append([round(q), i + 1])
        if 20 <= antes <= 80:
            logo = any(queda[j] >= 10 for j in (i - 2, i - 4, i - 6) if j >= 0)
            s = d['sequencia'][k]
            s[0 if logo else 2] += 1
            s[1 if logo else 3] += q >= 10
        if lugares and len(lugares) == n and lugares[i] in 'abcz':
            d['unico'][k][0] += 1
            d['unico'][k][1] += lugares[i] == 'a'
            if not k and lugares[i] != 'a' and q >= 10:d['perdido'].append([round(q), i + 1])
    for vez in (eu, 1 - eu):
        meu = [de(vez, i) for i in range(n + 1)]
        dura = [round(min(a, b)) for a, b in zip(meu, meu[1:])]    # Arredondado como no parecer, para os dois contarem as mesmas partidas.
        d['topo'].append([any(x >= c for x in dura) for c in (CLARA, GANHA)])
        # Onde a vantagem foi embora: o lance mais caro depois de tê-la.
        if vez == eu and d['topo'][0][0]:
            desde = next(i for i, x in enumerate(dura) if x >= CLARA)
            caros = [(queda[i], i + 1) for i in range(desde, n) if quem[i] == eu and queda[i] >= 10]
            d['escapou'] = [round(max(dura)), max(caros)[1] if caros else 0]
    return d


def medir(pgn, cor, valores, lugares=None):
    """[(peça, casa, classe ou None, meio-lance)] da pessoa, quantos lances de cada classe fez o adversário, se foi avaliada e os fatos."""
    cabeca, _, corpo = pgn.partition('\n\n')
    tags = dict(diagnostico.re.findall(r'^\[(\w+) "((?:[^"\\]|\\.)*)"\]', cabeca, diagnostico.re.M))
    lista, evs, relogio = diagnostico.ler(corpo)
    solta = tags.get('Variant', '').lower() == 'crazyhouse'
    if solta:
        import casa
        inicial = casa.normal(tags.get('FEN') or casa.INICIAL)
        passos = [(t.vez, -l[0] if l[0] < 0 else t.b[l[0]] & 7, l[1]) for t, l in casa.passos(lista, inicial)]
        quadros, livro = None, 0
        fase = diagnostico.andar_casa(lista, tags)[0]
    else:
        inicial = tags.get('FEN') or INICIAL
        fase, *_, quadros = diagnostico.andar(lista, tags)
        vez0 = inicial.split()[1] == 'b'
        passos = [((i + vez0) % 2, b[l & 127] & 7, l >> 7 & 127) for i, (b, l) in enumerate(quadros[:-1])]
        # Livro: até o último lance que ainda está na lista de aberturas.
        livro, lista_de = 0, nomes() if inicial == INICIAL else {}
        for i in range(1, min(40, len(quadros) - 1) + 1):
            if lista_de and chave_da_tela(quadros[i][0], (i + vez0) % 2) in lista_de:livro = i
    serie, _ = diagnostico.avaliacoes(corpo, evs, valores, passos and passos[-1][0])
    eu, meus, dele = int(cor == 'b'), [], [0] * len(CLASSES)
    for i, (vez, peca, casa_) in enumerate(passos):
        classe = None
        if serie and len(serie) > i + 1:
            a, d = chance(serie[i]), chance(serie[i + 1])
            if vez:a, d = 100 - a, 100 - d
            q = a - d
            classe = 6 if q >= 15 else 5 if q >= 10 else 4 if q >= 5 else 0 if i < livro else 1 if quadros and brilhante(quadros[i][0], quadros[i + 1][0], quadros[i][1], vez, a, d) else 2 if q < 2 else 3
        if vez == eu:meus.append((peca - 1, (casa_ >> 4) * 8 + (casa_ & 7), classe, i))
        elif classe is not None:dele[classe] += 1
    f = fatos(tags, corpo, lista, relogio, passos, fase, quadros, serie, eu)
    f['onde'] = [sum(c == 6 and fase[i] == k for *_, c, i in meus) for k in range(3)]
    # Lances de máquina: fora o livro e os lances forçados. Por lado e fase, quantos foram o 1º, o 2º, o 3º do motor ou outro.
    if lugares and len(lugares) == len(passos):
        f['maquina'] = [[[0] * 4 for _ in range(3)] for _ in range(2)]
        for i, x in enumerate(lugares):
            if x != '-' and i >= livro:f['maquina'][int(passos[i][0] != eu)][fase[i]][('123'.find(x) if x < 'a' else 'abc'.find(x)) % 4] += 1
    if serie and len(serie) > 8:f['fundo'] = fundo(serie, [v for v, _, _ in passos], eu, lugares)
    return meus, dele, bool(serie), f


PAUSA = 30 * 60


def sentadas(lista):
    """Numera as partidas jogadas em seguida, sem meia hora de descanso, e anota o resultado da anterior. Vale para todos os ritmos juntos."""
    fim, ordem, antes = None, 0, None
    for f in sorted((f for f in lista if f['inicio']), key=lambda f: f['inicio']):
        seguida = fim is not None and f['inicio'] - fim <= PAUSA
        ordem = ordem + 1 if seguida else 1
        f['ordem'], f['antes'] = ordem, antes if seguida else None
        fim, antes = f['inicio'] + f.get('dura', f['lances'] * 40), f['ponto']


def grupo(lista):
    """[partidas, pontos em %, o esperado pelo rating em %]. Só entram as que têm resultado e os dois ratings."""
    boas = [f for f in lista if f['ponto'] is not None and f['dif'] is not None]
    if not boas:return [0, None, None]
    return [len(boas), round(sum(f['ponto'] for f in boas) * 100 / len(boas), 2), round(sum(1 / (1 + 10 ** (f['dif'] / 400)) for f in boas) * 100 / len(boas), 2)]


def separar(lista, chave):
    saida = collections.defaultdict(list)
    for f in lista:
        k = chave(f)
        if k is not None:saida[str(k)].append(f)
    return {k: grupo(l) for k, l in saida.items()}


def habitos(lista):
    hora = lambda f: datetime.datetime.fromtimestamp(f['inicio']) if f['inicio'] else None
    ordem = lambda f: None if 'ordem' not in f else 4 if 4 <= f['ordem'] <= 5 else 6 if f['ordem'] > 5 else f['ordem']
    def lados(f):
        a, b = f['roque']
        return ('mesmo' if a == b else 'opostos') if a and b else None
    d = dict(geral=grupo(lista),
        turno=separar(lista, lambda f: f['inicio'] and hora(f).hour // 6), dia=separar(lista, lambda f: f['inicio'] and hora(f).weekday()),
        ordem=separar(lista, ordem), antes=separar(lista, lambda f: f.get('antes')),
        rival=separar(lista, lambda f: None if f['dif'] is None else 'fraco' if f['dif'] < -50 else 'forte' if f['dif'] > 50 else 'igual'),
        # Quem perde cedo nem chega a rocar: a comparação começa no lance 15.
        roque=separar([f for f in lista if f['lances'] >= 15], lambda f: f['roque'][0] or 'sem'), lados=separar(lista, lados),
        damas=separar(lista, lambda f: f.get('damas') or None), final=separar(lista, lambda f: f.get('final')))
    d['fins'] = {r: collections.Counter(f['fim'] or 'abandono' for f in lista if f['ponto'] == p) for r, p in (('vitoria', 1), ('derrota', 0))}
    d['estilo'] = [[sum(f['estilo'][k][j] for f in lista) for j in range(5)] for k in (0, 1)]
    d['roques'] = [sum(bool(f['roque'][k]) for f in lista if f['lances'] >= 15) for k in (0, 1)] + [sum(f['lances'] >= 15 for f in lista)]
    d['duracao'] = round(sum(f['lances'] for f in lista) / len(lista), 1) if lista else 0
    com = [f for f in lista if 'tempo' in f]
    d['tempo'] = dict(partidas=len(com), fases=[[[sum(f['tempo'][k][j][q] for f in com) for q in (0, 1)] for j in range(3)] for k in (0, 1)])
    # Pensar e acertar: depois da abertura, com a partida viva e sem aperto no relógio.
    faixas, limites = [[0, 0, 0] for _ in range(5)], (3, 10, 30, 60)
    graves, pressa, exemplos = 0, 0, []
    for f in com:
        for gasto, q, fase, a, resta, meio in f['pensados']:
            if fase and 10 <= a <= 90 and resta >= .1:
                x = faixas[sum(gasto >= l for l in limites)]
                x[0] += 1
                x[1] += q
                x[2] += q >= 10
            if q >= 15 and f['base'] >= 180:
                graves += 1
                if gasto < 5 and resta >= .25:
                    pressa += 1
                    if len(exemplos) < 12:exemplos.append(dict(id=f['id'], contra=f['contra'], data=f['data'], meio=meio))
    d['tempo'].update(faixas=[[n, round(q / n, 2) if n else None, round(e * 100 / n, 1) if n else None] for n, q, e in faixas], graves=graves, pressa=pressa, exemplos=exemplos)
    return d


def maquina(lista):
    """Quantos lances da pessoa e dos adversários o motor também faria. Na lista de exemplos, só partidas com 15 lances contados ou mais."""
    com = [f for f in lista if 'maquina' in f]
    fases = [[[sum(f['maquina'][k][j][q] for f in com) for q in range(4)] for j in range(3)] for k in (0, 1)]
    parte = lambda f: (lambda t: (sum(x[0] for x in t) / max(1, sum(map(sum, t))), sum(map(sum, t))))(f['maquina'][0])
    melhores = sorted((f for f in com if parte(f)[1] >= 15), key=lambda f: -parte(f)[0])[:8]
    return dict(partidas=len(com), fases=fases, melhores=[dict(id=f['id'], contra=f['contra'], data=f['data'], parte=round(parte(f)[0] * 100), lances=parte(f)[1]) for f in melhores])


def profundo(lista):
    """Soma o que `fundo` achou. Vantagem e resistência: [partidas, pontos feitos nelas], da pessoa e dos adversários."""
    com = [f for f in lista if 'fundo' in f]
    soma = lambda chave, tam: [[sum(f['fundo'][chave][k][j] for f in com) for j in range(tam)] for k in (0, 1)]
    fim = [f for f in com if f['ponto'] is not None]
    def tendo(k, nivel):
        l = [f for f in fim if f['fundo']['topo'][k][nivel]]
        return [len(l), sum(1 - f['ponto'] if k else f['ponto'] for f in l), sum(f['ponto'] == k for f in l), sum(f['ponto'] == k and f['fim'] == 'tempo' for f in l)]
    exemplo = lambda f, **mais: dict(id=f['id'], contra=f['contra'], data=f['data'], **mais)
    # Um exemplo por partida, os mais caros primeiro; entre iguais, os mais novos.
    piores = lambda chave: sorted((exemplo(f, custo=max(f['fundo'][chave])[0], meio=max(f['fundo'][chave])[1]) for f in com if f['fundo'][chave]), key=lambda e: (e['custo'], e['data']), reverse=True)[:8]
    fora = [exemplo(f, teve=f['fundo']['escapou'][0], meio=f['fundo']['escapou'][1], ponto=f['ponto']) for f in fim if f['fundo']['escapou'] and f['ponto'] < 1]
    salvas = [exemplo(f, meio=0, ponto=f['ponto']) for f in fim if f['fundo']['topo'][1][1] and f['ponto'] > 0]
    return dict(partidas=len(com), castigo=soma('castigo', 2), sequencia=soma('sequencia', 4), unico=soma('unico', 2), contadas=sum('maquina' in f for f in com),
                vantagem=[[tendo(k, nivel) for k in (0, 1)] for nivel in (0, 1)], solto=piores('solto'), perdido=piores('perdido'),
                fora=sorted(fora, key=lambda e: (e['teve'], e['data']), reverse=True)[:8], salvas=salvas[:8])


def todas(ident):
    """Uma vez por mudança na base. A conta das mil partidas leva alguns segundos; depois sai na hora."""
    with trava, closing(abrir(caminho(ident))) as con:
        if not diagnostico.preparar(con):raise ValueError('Esta base não é de um jogador.')
        con.executescript(treino.TABELAS)
        marca = con.execute('SELECT count(*),max(id) FROM partidas').fetchone() + con.execute('SELECT count(*),coalesce(sum(length(valores)),0) FROM avaliadas').fetchone() + con.execute('SELECT count(*),coalesce(sum(ms),0) FROM escolhas').fetchone()
        if prontas.get(ident, (0,))[0] != marca:
            tudo = []
            for i, pgn, valores, lugares, cor, ritmo, data, contra, ponto, meu, rival, fim, lances in con.execute('SELECT p.id,p.pgn,a.valores,e.lugares,r.cor,r.ritmo,p.data,CASE r.cor WHEN "w" THEN p.pretas ELSE p.brancas END,r.ponto,r.meu,r.rival,r.fim,r.lances FROM partidas p JOIN resumos r ON r.partida=p.id '
                    'LEFT JOIN avaliadas a ON a.partida=p.id LEFT JOIN escolhas e ON e.partida=p.id WHERE r.cor IS NOT NULL ORDER BY p.data DESC,r.hora DESC'):
                try:meus, dele, medida, f = medir(zlib.decompress(pgn).decode(), cor, json.loads(valores) if valores else None, lugares)
                except (ValueError, KeyError, IndexError):continue
                f.update(id=i, contra=contra, data=data, ponto=ponto, fim=fim, lances=lances, dif=rival - meu if meu and rival else None)
                tudo.append((i, cor, ritmo, data, contra, meus, dele, medida, f))
            sentadas([x[8] for x in tudo])
            prontas[ident] = marca, tudo
        return prontas[ident][1]


def somar(ident, ritmo='', meses=0):
    desde = (datetime.date.today() - datetime.timedelta(round(30.4 * min(600, int(meses))))).strftime('%Y.%m.%d') if meses else ''
    lista = [x for x in todas(ident) if (not ritmo or x[2] == ritmo) and x[3] >= desde]
    vazio = lambda: [[0] * 64 for _ in range(6)]
    pousos, falhas, medidos = {'w': vazio(), 'b': vazio()}, {'w': vazio(), 'b': vazio()}, {'w': vazio(), 'b': vazio()}
    eu, ele, exemplos, avaliadas = [0] * 7, [0] * 7, collections.defaultdict(list), 0
    for i, cor, _, data, contra, meus, dele, medida, _ in lista:
        avaliadas += medida
        ele = [a + b for a, b in zip(ele, dele)]
        for peca, casa_, classe, k in meus:
            pousos[cor][peca][casa_] += 1
            if classe is None:continue
            medidos[cor][peca][casa_] += 1
            eu[classe] += 1
            if classe >= 5:falhas[cor][peca][casa_] += 1
            if classe in (1, 6) and len(exemplos[CLASSES[classe]]) < 12:exemplos[CLASSES[classe]].append(dict(id=i, contra=contra, data=data, meio=k + 1))
    return dict(partidas=len(lista), avaliadas=avaliadas, pousos=pousos, falhas=falhas, medidos=medidos, eu=eu, ele=ele, exemplos=exemplos, habitos=habitos([x[8] for x in lista]), maquina=maquina([x[8] for x in lista]), fundo=profundo([x[8] for x in lista]),
        onde=[sum(x[8]['onde'][k] for x in lista) for k in range(3)])
