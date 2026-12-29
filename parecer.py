"""Parecer geral de um jogador: o que as partidas avaliadas dizem sobre os pontos fortes e fracos dele.

A régua são os adversários das próprias partidas, que costumam ter a mesma força e erram na mesma posição, com o mesmo relógio.
Um número só vira conclusão quando a diferença não cabe no acaso. Os textos ficam na tela; daqui saem as contas.
"""
import json, math, time
from contextlib import closing
import treino
from bases import abrir, caminho
from diagnostico import TIPOS, chance, preparar

# Diferença, em desvios, a partir da qual se afirma alguma coisa. Abaixo disso o parecer se cala.
FIRME = 1.6
MENOS_PARTIDAS, MENOS_LANCES = 12, 120
# Jogar de brancas vale uns 35 pontos de rating.
SAIDA = 35


def media(l):return sum(l) / len(l) if l else None


def esperado(cor, meu, rival):
    """Pontos que o rating previa para a partida."""
    return 1 / (1 + 10 ** ((rival - meu - (SAIDA if cor == 'w' else -SAIDA)) / 400))


def razao(pares):
    """Compara duas perdas por lance. pares: por partida, (lances e perda da pessoa, lances e perda do adversário)."""
    lados = []
    for k in (0, 1):
        n, q = sum(p[k][0] for p in pares), sum(p[k][1] for p in pares)
        jogos = sum(p[k][0] > 0 for p in pares)
        if n < MENOS_LANCES or jogos < MENOS_PARTIDAS:return None
        r = q / n
        lados.append((n, r, sum((p[k][1] - r * p[k][0]) ** 2 for p in pares) / n ** 2, jogos))
    (n, eu, v1, jogos), (_, ele, v2, _) = lados
    return dict(eu=round(eu, 2), ele=round(ele, 2), lances=n, partidas=jogos, peso=(eu - ele) * n / len(pares), z=(eu - ele) / math.sqrt(v1 + v2 or 1))


def pontos(lista, todas):
    """Compara os pontos feitos com os que o rating previa."""
    difs = [r['ponto'] - r['previsto'] for r in lista if r['previsto'] is not None]
    if len(difs) < MENOS_PARTIDAS:return None
    m = media(difs)
    desvio = max(.3, math.sqrt(sum((x - m) ** 2 for x in difs) / (len(difs) - 1)))
    com = [r for r in lista if r['previsto'] is not None]
    return dict(eu=round(100 * media([r['ponto'] for r in com])), ele=round(100 * media([r['previsto'] for r in com])), partidas=len(com),
                peso=-100 * m * len(com) / todas, z=-m / (desvio / math.sqrt(len(difs))))


def exemplos(lista, serve):
    """Três partidas em que aquilo mais custou, com o lance."""
    achados = []
    for r in lista:
        ruins = [e for e in r['erros'] if serve(e)]
        if ruins:
            e = max(ruins, key=lambda e: e[1])
            achados.append(dict(id=r['id'], contra=r['contra'], data=r['data'], lance=e[0] + 1, custo=round(e[1])))
    return sorted(achados, key=lambda e: -e['custo'])[:3]


def inteiras(lista):
    return [dict(id=r['id'], contra=r['contra'], data=r['data']) for r in lista[:3]]


def linhas(con, filtros):
    onde, valores = treino.escolha(filtros)
    saida = []
    for r in con.execute('''SELECT p.id,r.cor,r.ponto,r.abertura,r.meu,r.rival,r.fim,p.data,d.dados,a.partida IS NOT NULL,n.nivel,CASE r.cor WHEN 'w' THEN p.pretas ELSE p.brancas END FROM partidas p JOIN resumos r ON r.partida=p.id
          LEFT JOIN detalhes d ON d.partida=p.id LEFT JOIN avaliadas a ON a.partida=p.id LEFT JOIN niveis n ON n.partida=p.id WHERE %s ORDER BY p.data DESC, r.hora DESC''' % onde, valores):
        dados = json.loads(r[8]) if r[8] else None
        saida.append(dict(id=r[0], cor=r[1], ponto=r[2], abertura=(r[3] or '').split(' · ')[0], fim=r[6], data=r[7], contra=r[11], dados=dados, erros=dados['erros'] if dados else [],
                          nivel=(r[10] or 2) if r[9] else 0, previsto=esperado(r[1], r[4], r[5]) if r[2] is not None and r[4] and r[5] else None))
    return saida


def aberturas(todas):
    """Por cor e família: pontos, o que o rating previa e a chance média ao sair da abertura, no lance 10 e no 15."""
    grupos = {}
    for r in todas:
        if r['abertura'] and r['ponto'] is not None:grupos.setdefault((r['cor'], r['abertura']), []).append(r)
    saida = []
    for (cor, nome), l in sorted(grupos.items(), key=lambda x: -len(x[1])):
        if len(l) < 3:break
        com = [r for r in l if r['previsto'] is not None]
        sai = [[chance(r['dados']['saida'][k]) for r in l if r['dados'] and r['dados']['saida'][k] is not None] for k in (1, 2)]
        saida.append(dict(cor=cor, nome=nome, n=len(l), pontos=round(100 * media([r['ponto'] for r in l])), previsto=round(100 * media([r['previsto'] for r in com])) if com else None,
                          avaliadas=sum(bool(r['dados']) for r in l), saida=[round(media(s)) if len(s) >= 3 else None for s in sai]))
    return saida[:24]


def evolucao(boas):
    """As partidas avaliadas em ordem de data, em até seis partes iguais de pelo menos dez."""
    l = boas[::-1]
    n = min(6, len(l) // 10)
    if n < 2:return []
    cortes = [round(k * len(l) / n) for k in range(n + 1)]
    return [dict(de=p[0]['data'], ate=p[-1]['data'], n=len(p), eu=round(media([r['dados']['eu']['nota'] for r in p]), 1), ele=round(media([r['dados']['ele']['nota'] for r in p]), 1))
            for p in (l[a:b] for a, b in zip(cortes, cortes[1:]))]


def montar(ident, filtros):
    with closing(abrir(caminho(ident))) as con:
        con.executescript(treino.TABELAS)
        jogador = preparar(con)
        if not jogador:raise ValueError('Esta base não é de um jogador.')
        todas = linhas(con, filtros)
        boas, fechadas = [r for r in todas if r['dados']], [r for r in todas if r['ponto'] is not None]
        n, achados = len(boas), []

        def achar(tipo, conta, onde=None, ver=()):
            if conta and abs(conta['z']) >= (FIRME + .2 if tipo == 'abertura' else FIRME) and abs(conta['peso']) >= .1:achados.append(dict(conta, tipo=tipo, onde=onde, peso=round(conta['peso'], 2), z=round(conta['z'], 1), exemplos=ver if conta['peso'] > 0 else []))
            return conta

        par = lambda chave, k: [(r['dados']['eu'][chave][k], r['dados']['ele'][chave][k]) for r in boas]
        fases = [achar('fase', razao(par('fases', k)), k, exemplos(boas, lambda e: e[3] == k)) for k in range(3)]
        pecas = [achar('peca', razao(par('pecas', k)), k, exemplos(boas, lambda e: e[2] == k)) for k in range(6)]
        apuro = [razao(par('apuro', k)) for k in (0, 1)]
        achar('apuro', apuro[1])
        # Quem esteve com boa vantagem por dois lances seguidos e quanto fez dela. O adversário passou pelo mesmo do outro lado.
        frente, atras = [r for r in boas if r['dados']['pico'] >= 80 and r['ponto'] is not None], [r for r in boas if r['dados']['vale'] <= 20 and r['ponto'] is not None]
        vantagem = None
        if len(frente) >= MENOS_PARTIDAS and len(atras) >= MENOS_PARTIDAS:
            a, b = [r['ponto'] for r in frente], [1 - r['ponto'] for r in atras]
            dif, erro = media(b) - media(a), math.sqrt(sum(max(.02, media([(x - media(l)) ** 2 for x in l])) / len(l) for l in (a, b)))
            vantagem = achar('vantagem', dict(eu=round(100 * media(a)), ele=round(100 * media(b)), partidas=len(a), atras=len(b), peso=100 * dif * len(a) / n, z=dif / erro), None,
                             inteiras([r for r in frente if r['ponto'] < 1]))
        caiu, ganhou = [r for r in fechadas if r['fim'] == 'tempo' and r['ponto'] == 0], [r for r in fechadas if r['fim'] == 'tempo' and r['ponto'] == 1]
        if len(caiu) + len(ganhou) >= 10:
            achar('relogio', dict(eu=len(caiu), ele=len(ganhou), partidas=len(fechadas), peso=50 * (len(caiu) - len(ganhou)) / len(fechadas), z=(len(caiu) - len(ganhou)) / math.sqrt(len(caiu) + len(ganhou))), None, inteiras(caiu))
        cores = {c: achar('cor', pontos([r for r in fechadas if r['cor'] == c], len(fechadas)), c) for c in 'wb'}
        tabela = aberturas(todas)
        for o in tabela:
            l = [r for r in fechadas if r['cor'] == o['cor'] and r['abertura'] == o['nome']]
            achar('abertura', pontos(l, len(fechadas)), [o['cor'], o['nome']], inteiras([r for r in l if r['ponto'] == 0]))
        # No máximo dois do mesmo tipo: três peças diferentes diriam a mesma coisa.
        def tres(sinal):
            lista, vistos = [], {}
            fila = sorted((a for a in achados if a['peso'] * sinal > 0), key=lambda a: -abs(a['peso']))
            # Uma abertura aparece em poucas partidas e pesaria sempre menos que uma fase. Se houver alguma, a principal tem lugar.
            dela = next((a for a in fila if a['tipo'] == 'abertura'), None)
            if dela and dela not in fila[:3]:
                fila.remove(dela)
                fila.insert(2, dela)
            for a in fila:
                if vistos.get(a['tipo'], 0) == 2:continue
                vistos[a['tipo']] = vistos.get(a['tipo'], 0) + 1
                lista.append(a)
            return lista[:3]
        nota = [round(media([r['dados'][q]['nota'] for r in boas]), 1) for q in ('eu', 'ele')] if boas else None
        com = [r for r in fechadas if r['previsto'] is not None]
        saida = dict(jogador=dict(con.execute('SELECT * FROM sobre')).get('jogador', ''), total=len(todas), avaliadas=n, niveis=[sum(r['nivel'] == k for r in boas) for k in range(4)], nota=nota,
                     pontos=round(100 * media([r['ponto'] for r in fechadas])) if fechadas else None, previsto=round(100 * media([r['previsto'] for r in com])) if len(com) >= MENOS_PARTIDAS else None,
                     fases=fases, pecas=pecas, apuro=apuro, vantagem=vantagem, cores=cores,
                     tipos=[[t, *(sum(r['dados'][q]['tipos'].get(t, 0) for r in boas) for q in ('eu', 'ele'))] for t in TIPOS],
                     fortes=tres(-1), fracos=tres(1), aberturas=tabela, evolucao=evolucao(boas), de=todas[-1]['data'] if todas else '', ate=todas[0]['data'] if todas else '')
        # Um retrato por dia e por filtro, para o próximo parecer mostrar o que mudou.
        chave, hoje = json.dumps(filtros, sort_keys=True), time.strftime('%Y-%m-%d')
        velho = con.execute('SELECT quando,dados FROM pareceres WHERE filtro=? AND quando<? ORDER BY quando DESC LIMIT 1', (chave, hoje)).fetchone()
        if velho:saida['antes'] = dict(json.loads(velho[1]), quando=velho[0])
        if n >= 10:
            con.execute('INSERT OR REPLACE INTO pareceres VALUES(?,?,?)', (hoje, chave, json.dumps(dict(nota=nota, avaliadas=n, niveis=saida['niveis'], fases=[f and [f['eu'], f['ele']] for f in fases]))))
            con.commit()
    return saida


def resumo(base, r):
    """O parecer em palavras simples, para o professor."""
    fase, peca, lado = ('abertura', 'meio-jogo', 'final'), ('peão', 'cavalo', 'bispo', 'torre', 'dama', 'rei'), {'w': 'brancas', 'b': 'pretas'}
    par = lambda c: c and dict(pessoa=c['eu'], adversarios=c['ele'], partidas=c['partidas'])
    def ponto(a):
        onde = fase[a['onde']] if a['tipo'] == 'fase' else peca[a['onde']] if a['tipo'] == 'peca' else lado[a['onde']] if a['tipo'] == 'cor' else a['onde'][1] + ', de ' + lado[a['onde'][0]] if a['tipo'] == 'abertura' else ''
        return dict(par(a), assunto=a['tipo'], onde=onde, exemplos=[dict(partida=e['id'], meio_lance=e.get('lance') or 0, contra=e['contra']) for e in a['exemplos']])
    return dict(base=base, partidas=r['total'], avaliadas=r['avaliadas'], de=r['de'], ate=r['ate'], precisao=dict(pessoa=r['nota'][0], adversarios=r['nota'][1]), pontos_feitos=r['pontos'], pontos_previstos_pelo_rating=r['previsto'],
                custo_por_fase={n: par(c) for n, c in zip(fase, r['fases'])}, custo_por_peca={n: par(c) for n, c in zip(peca, r['pecas'])}, erros={t: dict(pessoa=a, adversarios=b) for t, a, b in r['tipos']},
                fortes=[ponto(a) for a in r['fortes']], fracos=[ponto(a) for a in r['fracos']],
                aberturas=[dict(nome=o['nome'], cor=lado[o['cor']], partidas=o['n'], pontos=o['pontos'], previsto=o['previsto'], chance_no_lance_10=o['saida'][0]) for o in r['aberturas'][:12]],
                como_ler='Custo em pontos de chance de vitória perdidos por lance: menor é melhor. Fases, peças e apuro comparam com os adversários das mesmas partidas; cor e abertura comparam os pontos feitos (pessoa) com os previstos pelo rating (adversarios). Só entram em fortes e fracos as diferenças que não parecem sorte. Para ver um exemplo, use abrir_partida.')
