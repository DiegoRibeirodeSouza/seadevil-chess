"""Canal entre este programa e as abas abertas do Seadevil.

Cada aba mantém um pedido em espera em /escuta. Por ele chegam as novidades da partida do Lichess
e as perguntas do professor. Parado, não custa nada à análise.
"""
import itertools, secrets, threading, time

mudanca = threading.Condition()
versao = 1
abas, pedidos, numero = {}, [], itertools.count(1)
educada = False


def avisar():
    """Acorda as abas. Chame depois de mudar o que elas mostram."""
    global versao
    with mudanca:
        versao += 1
        mudanca.notify_all()


def ouvindo(prazo=5):
    """Há alguma aba aberta, ou que acabou de buscar uma resposta?"""
    with mudanca:return any(a['esperas'] or time.monotonic() - a['vista'] < prazo for a in abas.values())


def despedir(aba):
    """A página avisou que está fechando."""
    global educada
    with mudanca:
        abas.pop(str(aba)[:40], None)
        educada = True


def despediu():
    """Todas as abas avisaram ao fechar? Se alguma sumiu calada, pode só estar adormecida."""
    with mudanca:return educada and not abas


def tocar():
    """Uma janela nova está a caminho."""
    global educada
    with mudanca:educada = False


def escuta(aba, desde, foco, retrato, desligou=lambda: False, prazo=25):
    """Espera uma novidade para esta aba. Devolve o retrato da partida e as perguntas pendentes."""
    aba = str(aba)[:40]
    with mudanca:
        a = abas.setdefault(aba, dict(esperas=0))
        a['foco'], a['esperas'] = time.monotonic() - max(0, foco) / 1000, a['esperas'] + 1
        fim = time.monotonic() + prazo
        try:
            while True:
                novos = [p for p in pedidos if p['aba'] == aba and not p['entregue']]
                falta = fim - time.monotonic()
                if novos or desde != versao or falta <= 0:break
                mudanca.wait(min(1, falta))
                if desligou():raise InterruptedError('Aba fechada')
            for p in novos:p['entregue'] = True
            atual = versao
            a['vista'] = time.monotonic()
        except InterruptedError:
            a['vista'] = 0
            raise
        finally:
            a['esperas'] -= 1
            for k in [k for k, v in abas.items() if not v['esperas'] and time.monotonic() - v.get('vista', 0) > 3 * 3600]:del abas[k]
    return dict(versao=atual, partida=retrato(), pedidos=[dict(id=p['id'], nome=p['nome'], dados=p['dados']) for p in novos])


def perguntar(nome, dados, prazo):
    """Leva um pedido do professor à aba usada por último e espera a resposta."""
    with mudanca:
        vivas = {k: a for k, a in abas.items() if a['esperas'] or time.monotonic() - a.get('vista', 0) < 5}
        if not vivas:raise ValueError('Não há nenhuma aba do Seadevil aberta no navegador. Peça à pessoa que abra http://127.0.0.1:17864/.')
        p = dict(id='%d-%s' % (next(numero), secrets.token_hex(4)), aba=max(vivas, key=lambda k: vivas[k]['foco']), nome=nome, dados=dados, entregue=False)
        pedidos.append(p)
        mudanca.notify_all()
        fim = time.monotonic() + prazo
        try:
            while 'resposta' not in p:
                falta = fim - time.monotonic()
                if falta <= 0:raise ValueError('A aba do Seadevil não respondeu. Peça à pessoa que a deixe visível e tente de novo.')
                mudanca.wait(falta)
        finally:pedidos.remove(p)
    if p['resposta'].get('erro'):raise ValueError(str(p['resposta']['erro']))
    return p['resposta']


def responder(ident, resposta):
    with mudanca:
        for p in pedidos:
            if p['id'] == ident and p['entregue']:
                p['resposta'] = resposta
                mudanca.notify_all()
