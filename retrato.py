"""As estatísticas do jogador em palavras e números com nome, para o professor. São as mesmas contas da página Estatísticas."""
from contextlib import closing
import collections
import estatisticas, parecer
from bases import abrir, caminho, sobre

ASSUNTOS = ('resumo', 'raio_x', 'lances', 'relogio', 'habitos', 'aberturas', 'pecas')
LADO, FASES, PECAS = {'w': 'brancas', 'b': 'pretas'}, ('abertura', 'meio-jogo', 'final'), ('peão', 'cavalo', 'bispo', 'torre', 'dama', 'rei')
GRUPOS = dict(turno=('hora_do_dia', {0: 'madrugada', 1: 'manhã', 2: 'tarde', 3: 'noite'}), dia=('dia_da_semana', dict(enumerate(('segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado', 'domingo')))),
    ordem=('partidas_seguidas', {1: 'a primeira', 2: 'a segunda', 3: 'a terceira', 4: 'da quarta à quinta', 6: 'da sexta em diante'}), antes=('depois_do_ultimo_resultado', {1: 'depois de vencer', .5: 'depois de empatar', 0: 'depois de perder'}),
    rival=('forca_do_adversario', dict(fraco='mais fraco', igual='do mesmo nível', forte='mais forte')), roque=('roque_da_pessoa', dict(p='pequeno', g='grande', sem='sem rocar')), lados=('roques_dos_dois', dict(mesmo='do mesmo lado', opostos='em lados opostos')),
    damas=('damas_depois_do_lance_25', dict(com='no tabuleiro', sem='trocadas')), final=('tipo_de_final', {'peoes': 'de peões', 'torres': 'de torres', 'menores': 'de peças menores', 'torre-menor': 'de torre e peça menor', 'damas': 'com damas'}))
porcento = lambda a, n: round(a * 100 / n) if n else None


def exemplos(lista):return [dict(partida=e['id'], meio_lance=e.get('meio') or 0, contra=e['contra'], data=e['data'], **({'custo': e['custo']} if 'custo' in e else {})) for e in lista[:5]]


def resumo(ident, ritmo, meses):
    saida = parecer.resumo(ident, parecer.montar(ident, {k: v for k, v in (('ritmo', ritmo), ('meses', meses)) if v}))
    with closing(abrir(caminho(ident))) as con:
        onde, valores = parecer.treino.escolha({k: v for k, v in (('ritmo', ritmo), ('meses', meses)) if v})
        linhas = con.execute('SELECT p.data,r.ritmo,r.ponto,r.meu,r.precisao FROM partidas p JOIN resumos r ON r.partida=p.id WHERE %s ORDER BY p.data,r.hora' % onde, valores).fetchall()
    meses_ = collections.OrderedDict()
    for data, rit, ponto, meu, nota in linhas:
        m = meses_.setdefault((rit, data[:7].replace('.', '-')), [0, 0, 0, None, []])
        m[0] += 1
        if ponto is not None:
            m[1] += 1
            m[2] += ponto
        m[3] = meu or m[3]
        if nota is not None:m[4].append(nota)
    por = {}
    for (rit, mes), (n, com, s, meu, notas) in meses_.items():por.setdefault(rit, []).append(dict(mes=mes, partidas=n, pontos=porcento(s, com), rating=meu, precisao=round(sum(notas) / len(notas)) if notas else None))
    saida['evolucao_por_mes'] = {r: l[-12:] for r, l in por.items()}
    return saida


def raio_x(d):
    f = d['fundo']
    if f['partidas'] < 20:raise ValueError('Só %d partidas avaliadas neste filtro. São precisas pelo menos 20. A pessoa pode avaliar mais em Estatísticas, Raio-x.' % f['partidas'])
    (eu, ele), (ganho, perdido) = f['vantagem']
    par = lambda a, b: dict(pessoa=a, adversarios=b)
    frente = lambda x: dict(partidas=x[0], pontos=porcento(x[1], x[0]), derrotas=x[2], derrotas_por_tempo_esgotado=x[3])
    salvou = lambda x: dict(partidas=x[0], pontos_salvos=porcento(x[0] - x[1], x[0]))
    c, s, u = f['castigo'], f['sequencia'], f['unico']
    return dict(partidas_avaliadas=f['partidas'], com_vantagem_clara=dict(par(frente(eu), frente(ele)), exemplos_que_escaparam=exemplos(f['fora'])), com_posicao_ganha=par(frente(ganho), frente(perdido)),
        em_desvantagem_clara=dict(par(salvou(ele), salvou(eu)), exemplos_salvos=exemplos(f['salvas'])),
        erros_do_outro_aproveitados=dict(par(*(dict(vezes=x[0], aproveitou=porcento(x[1], x[0])) for x in c)), exemplos_que_passaram=exemplos(f['solto'])),
        erros_a_cada_cem_lances=par(*(dict(logo_depois_de_um_erro=porcento(x[1], x[0]), no_resto_da_partida=porcento(x[3], x[2])) for x in s)),
        posicoes_de_lance_unico=dict(par(*(dict(vezes=x[0], achou=porcento(x[1], x[0])) for x in u)), exemplos_que_nao_viu=exemplos(f['perdido'])),
        como_ler='Porcentagens. Sempre a pessoa e os adversários das mesmas partidas. Vantagem clara: 80% de chance por dois lances seguidos; ganha: 95%. Diferenças de 1 a 3 pontos podem ser acaso.')


def lances(d):
    total = lambda l: sum(l)
    m = d['maquina']
    return dict(qualidade_dos_lances={q: {n: porcento(x, total(l)) for n, x in zip(estatisticas.CLASSES, l)} for q, l in (('pessoa', d['eu']), ('adversarios', d['ele']))},
        igual_ao_motor=dict(partidas=m['partidas'], por_fase={q: {f: dict(zip(('primeiro', 'segundo', 'terceiro', 'outro'), (porcento(x, sum(l)) for x in l))) for f, l in zip(FASES, m['fases'][k])} for k, q in enumerate(('pessoa', 'adversarios'))}) if m.get('partidas') else None,
        exemplos={k: exemplos(v) for k, v in d['exemplos'].items()}, partidas_avaliadas=d['avaliadas'], como_ler='Porcentagem dos lances de cada lado. "primeiro" é o lance preferido do motor, fora do livro.')


def relogio(d):
    t = d['habitos']['tempo']
    nomes = ('menos de 3 s', '3 a 9 s', '10 a 29 s', '30 a 59 s', 'um minuto ou mais')
    fins = {r: dict(c) for r, c in d['habitos']['fins'].items()}
    return dict(partidas_com_relogio=t['partidas'], segundos_por_lance={q: {f: round(s / n, 1) if n else None for f, (n, s) in zip(FASES, t['fases'][k])} for k, q in enumerate(('pessoa', 'adversarios'))},
        tempo_pensado_e_erros=[dict(pensou=n, lances=x[0], erros_a_cada_cem=x[2]) for n, x in zip(nomes, t['faixas'])], erros_graves=t['graves'], erros_graves_jogados_em_menos_de_5_segundos_com_tempo_sobrando=t['pressa'], exemplos_de_pressa=exemplos(t['exemplos']), como_terminaram=fins)


def habitos(d):
    h, saida = d['habitos'], {}
    for chave, (nome, partes) in GRUPOS.items():
        linhas = []
        for k, texto in partes.items():
            n, s, e = next((v for q, v in h[chave].items() if str(q) in (str(k), str(float(k)) if isinstance(k, (int, float)) else str(k))), [0, None, None])
            if not n:continue
            z = (s - e) * n ** .5 / 49
            linhas.append(dict(grupo=texto, partidas=n, pontos=round(s), esperado=round(e), firme=n >= 20 and abs(z) >= (2.5 if len(partes) > 4 else 2)))
        if linhas:saida[nome] = linhas
    return dict(saida, duracao_media_em_lances=h['duracao'], como_ler='Pontos em %, contra o que os ratings previam. Só trate como conclusão o que tem firme=true. O resto pode ser acaso.')


def aberturas(d):
    lista = [dict(nome=o['nome'], cor=LADO[o['cor']], partidas=o['n'], pontos=o['pontos'], previsto=o['previsto'], avaliadas=o['avaliadas'], chance_no_lance_10=o['saida'][0], chance_no_lance_15=o['saida'][1]) for o in d['aberturas']]
    return dict(aberturas=lista, como_ler='Pontos em %. "chance" é a chance média de vitória segundo o motor ao chegar àquele lance. Com menos de 12 partidas, a porcentagem engana. Para saber em que lance a abertura desanda, use raio_x_da_abertura.')


def pecas(d):
    nome = lambda s: 'abcdefgh'[s & 7] + str((s >> 3) + 1)
    def casas(l, base=None):
        top = sorted((i for i in range(64) if l[i]), key=lambda i: -l[i])[:6]
        return [dict(casa=nome(i), vezes=l[i], **({'de': base[i]} if base else {})) for i in top]
    return {LADO[c]: {PECAS[k]: dict(casas_mais_usadas=casas(d['pousos'][c][k]), casas_com_mais_erros=casas(d['falhas'][c][k], d['medidos'][c][k])) for k in range(6)} for c in 'wb'}


def montar(ident, assunto, ritmo='', meses=0):
    if assunto not in ASSUNTOS:raise ValueError('Assunto desconhecido.')
    filtro = {k: v for k, v in (('ritmo', ritmo), ('meses', meses)) if v}
    if assunto == 'resumo':saida = resumo(ident, ritmo, meses)
    elif assunto == 'aberturas':saida = aberturas(parecer.montar(ident, filtro))
    else:
        d = estatisticas.somar(ident, ritmo, meses)
        if not d['partidas']:raise ValueError('Nenhuma partida com esse filtro.')
        saida = dict({'raio_x': raio_x, 'lances': lances, 'relogio': relogio, 'habitos': habitos, 'pecas': pecas}[assunto](d), partidas=d['partidas'])
    return dict(saida, assunto=assunto, base=ident, jogador=sobre(ident).get('jogador', ''), filtro=filtro or 'todas as partidas')
