"""Partidas por correspondência: dias por lance, sem ninguém precisar ficar conectado.

A lista mora em cartas.json, com a chave do lugar de cada partida. De tempos em tempos o Seadevil pergunta ao servidor
de convites como está cada uma e avisa quando a vez chega. O tabuleiro de uma delas abre pela mesma porta da partida ao vivo (jogar.py).
"""
import json, os, threading, time
import convite as convites, ponte
from bases import pasta
from regras import Tabuleiro

DIAS = (1, 2, 3, 5, 7, 10, 14)
PASSO, PASSO_CASA = 40, 4     # segundos entre uma consulta e outra; no ensaio, neste computador, é mais curto
LIVRE = 6                     # meios-lances: até aqui é abertura, e a posição aparece em qualquer estudo
trava, acorda = threading.RLock(), threading.Event()
cartas, ligado = None, False
avisar = lambda texto: None


def arquivo():return pasta() / 'cartas.json'


def todas():
    global cartas
    with trava:
        if cartas is None:
            try:cartas = {c['id']: c for c in json.loads(arquivo().read_text()) if isinstance(c, dict) and c.get('chave')}
            except (OSError, ValueError, KeyError, TypeError):cartas = {}
        return cartas


def guardar():
    novo = arquivo().with_suffix('.novo')
    with open(os.open(novo, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as f:json.dump(list(todas().values()), f, ensure_ascii=False)
    os.replace(novo, arquivo())


def lugar(c):
    """O servidor de ensaio volta com o programa, talvez noutro endereço."""
    return dict(site=convites.ensaio()['site'] if c['ensaio'] else c['site'], chave=c['chave'], ensaio=c['ensaio'])


def retrato():
    """O que a tela mostra. Nenhuma chave sai daqui."""
    with trava:
        saida = []
        for c in todas().values():
            e = c['estado']
            saida.append(dict(id=c['id'], rival=e.get('opponent', ''), dias=c['dias'], ajuda=c['ajuda'], cor=e.get('color', '')[:1], ensaio=c['ensaio'], link=lugar(c)['site'] + '/c/' + c['codigo'],
                situacao=e['status'], minha=bool(e.get('isMyTurn')), venceu=e.get('winner', '')[:1], lances=e.get('moves', 0), falta=max(0, round(c['prazo'] - time.time())), empate=bool(e.get('draw')) and e['draw'] != e['color'],
                revanche=bool(e.get('rematch')) and e['rematch'] != e['color'], novas=max(0, e.get('chat', 0) - c['lidas']), vista=c['vista'], sem_rede=c.get('sem_rede', False)))
        ordem = lambda c: (c['situacao'] == 'created', c['situacao'] != 'started', not c['minha'], c['falta'])
        return sorted(saida, key=ordem)


def anotar(c, e):
    """Guarda o que o servidor contou. Devolve o recado para a área de trabalho, se houver novidade."""
    antes, c['estado'], c['sem_rede'] = c['estado'], e, False
    c['prazo'] = time.time() + e.get('millisLeft', 0) / 1000
    rival = e.get('opponent') or 'Seu amigo'
    fim = e['status'] not in ('created', 'started')
    if fim and antes['status'] in ('created', 'started'):return 'A partida contra %s terminou.' % rival
    if antes['status'] == 'created' and e['status'] == 'started':return '%s aceitou o convite.' % rival + (' Você começa.' if e['isMyTurn'] else '')
    if e['isMyTurn'] and (not antes.get('isMyTurn') or antes.get('moves') != e['moves']):return 'Sua vez na partida contra %s.' % rival
    if e.get('draw') and e['draw'] != e['color'] and antes.get('draw') != e['draw']:return '%s propõe empate.' % rival
    if e.get('rematch') and e['rematch'] != e['color'] and antes.get('rematch') != e['rematch']:return '%s quer revanche.' % rival
    if e.get('chat', 0) > antes.get('chat', 0):return 'Mensagem de %s.' % rival


def consultar(c):
    """Pergunta ao servidor por uma partida. Devolve o recado, ou None."""
    try:
        with convites.chamar(lugar(c), '/api/board/game/' + c['id']) as r:e = json.load(r)
    except (convites.Pausa, OSError):
        c['sem_rede'] = True
        return None
    except ValueError:
        # Venceu, foi cancelada, ou o servidor já a apagou. A cópia de uma partida terminada está em Estudos.
        with trava:
            if todas().pop(c['id'], None):guardar()
        return 'O convite por correspondência venceu.' if c['estado']['status'] == 'created' else None
    with trava:
        if c['id'] not in todas():return None
        recado = anotar(c, e)
        if e.get('next'):
            trocar(c['id'], e['next'])
            acorda.set()
            recado = 'A revanche contra %s começou.' % e['opponent']
        guardar()
    return recado


def trocar(velha, nova):
    """A revanche começou: a partida nova ocupa o lugar da antiga, com a mesma chave."""
    with trava:
        c = todas().pop(velha, None)
        if not c or nova in todas():return
        c.update(id=nova, lidas=0, vista=False, prazo=time.time() + c['dias'] * 86400, estado=dict(status='started', opponent=c['estado'].get('opponent', '')))
        todas()[nova] = c
        guardar()


def ligar():
    """Começa a vigiar, se houver o que vigiar."""
    global ligado
    with trava:
        if ligado or not todas():return
        ligado = True
    threading.Thread(target=vigiar, daemon=True).start()


def vigiar():
    global ligado
    while True:
        with trava:
            lista = list(todas().values())
            if not lista:
                ligado = False
                return
        antes, recados = json.dumps(retrato()), []
        for c in lista:
            try:recado = consultar(c)
            except Exception as erro:
                print('Correspondência:', repr(erro))
                recado = None
            if recado and aberta() != c['id']:recados.append(recado)
        if json.dumps(retrato()) != antes:ponte.avisar()
        if recados:avisar(recados[0] if len(recados) == 1 else recados[0] + ' Há mais %d novidade%s.' % (len(recados) - 1, 's' * (len(recados) > 2)))
        acorda.wait(PASSO_CASA if all(c['ensaio'] for c in lista) else PASSO)
        acorda.clear()


aberta = lambda: None


def convidar(dias, ajuda, cor, nome):
    nome = ' '.join(nome.split())[:24]
    if dias not in DIAS or cor not in ('random', 'white', 'black'):raise ValueError('Pedido inválido.')
    if not nome:raise ValueError('Escreva o seu nome. É como o seu amigo vai ver você.')
    if len(todas()) >= 30:raise ValueError('Você já tem 30 partidas por correspondência. Termine alguma antes.')
    onde = convites.destino()
    with convites.chamar(onde, '/api/challenge/open', {'days': dias, 'assist': str(ajuda).lower(), 'color': cor, 'name': nome}) as r:d = json.load(r)
    convites.anotar(nome=nome)
    c = dict(id=d['id'], codigo=d['code'], site=onde['site'], chave=d['token'], ensaio=onde['ensaio'], dias=dias, ajuda=ajuda, prazo=0, lidas=0, vista=False, estado=dict(status='created', color='' if cor == 'random' else cor))
    with trava:
        todas()[c['id']] = c
        guardar()
    ligar()
    ponte.avisar()
    return dict(id=c['id'], link=onde['site'] + '/c/' + d['code'])


def achar(ident):
    c = todas().get(ident)
    if not c:raise ValueError('Esta partida não está mais na lista.')
    return c


def ler(ident, conversa, fim):
    """A partida está aberta no tabuleiro: o que chegou já foi visto."""
    with trava:
        c = todas().get(ident)
        if not c or c['lidas'] >= conversa and (c['vista'] or not fim):return
        c['lidas'], c['vista'] = max(c['lidas'], conversa), c['vista'] or bool(fim)
        guardar()


def tirar(ident):
    """Cancela o convite que ninguém aceitou, ou tira da lista a partida terminada."""
    c = achar(ident)
    if c['estado']['status'] == 'started':raise ValueError('Esta partida está em andamento. Abra-a para jogar ou abandonar.')
    if c['estado']['status'] == 'created':
        try:convites.chamar(lugar(c), '/api/challenge/%s/cancel' % ident, {}).close()
        except ValueError as erro:
            # O amigo entrou neste instante.
            if 'não existe mais' not in str(erro):
                acorda.set()
                raise ValueError('Seu amigo acabou de entrar. A partida começou.') from None
    with trava:
        todas().pop(ident, None)
        guardar()
    ponte.avisar()


def protegida(fen):
    """A posição é de uma partida combinada sem motor? Devolve o nome do adversário.
    Vale a posição atual e as que ficam a um lance dela. Não impede quem quiser burlar: evita a ajuda sem querer."""
    chave = ' '.join(str(fen).split()[:2])
    with trava:
        for c in todas().values():
            e = c['estado']
            if c['ajuda'] or e['status'] != 'started' or e.get('moves', 0) < LIVRE or not e.get('fen'):continue
            if c.get('de') != e['fen']:
                c['de'], perto = e['fen'], {' '.join(e['fen'].split()[:2])}
                for m in Tabuleiro(e['fen']).legais():
                    t = Tabuleiro(e['fen'])
                    t.jogar(m)
                    perto.add(' '.join(t.fen().split()[:2]))
                c['perto'] = sorted(perto)
            if chave in c['perto']:return e['opponent'] or 'seu amigo'
    return ''


def protegida_em(inicial, lances, indices):
    """A mesma pergunta para um exame de várias posições da mesma partida."""
    with trava:
        if not any(not c['ajuda'] and c['estado']['status'] == 'started' and c['estado'].get('moves', 0) >= LIVRE for c in todas().values()):return ''
    quais, t = set(indices), Tabuleiro(inicial)
    for i in range(len(lances) + 1):
        if i in quais:
            rival = protegida(t.fen())
            if rival:return rival
        if i < len(lances):
            m = t.ler(lances[i])
            if not m:return ''
            t.jogar(m)
    return ''
