"""Partidas contra outras pessoas, pela API de tabuleiro do Lichess (https://lichess.org/api#tag/board).

O servidor de convites (clube.py) fala a mesma língua. Numa partida com um amigo, `convite` diz com que endereço e chave falar.

Enquanto houver partida, travado() é verdadeiro e o Seadevil não analisa nada, em nenhuma aba.
"""
import http.client, json, os, re, socket, sys, threading, time, urllib.error, urllib.parse
import caixa, convite as convites, correio, lichess, ponte
from bases import pasta, pedir
from convite import Pausa

# Na procura aberta, o Lichess só aceita de rápidas para cima: minutos vezes 60, mais 40 vezes o acréscimo, a partir de 480 segundos.
RITMOS = {'pessoa': ((5, 5), (8, 0), (10, 0), (10, 5), (15, 10), (20, 0), (30, 0), (30, 20)), 'amigo': ((3, 2), (5, 0), (5, 3), (10, 0), (10, 5), (15, 10), (30, 0), (30, 20))}
RITMOS['maquina'] = RITMOS['amigo']
VARIANTES = ('standard', 'crazyhouse')
# O Lichess repete a cada 5 segundos que o adversário está fora. Calado por este tempo, ele voltou: a volta de quem usa um programa não é avisada.
CALADO = 16
# A chave do motivo com que alguém recusa um desafio.
MOTIVOS = dict(later='Agora não dá. Tente mais tarde.', toofast='Prefere um ritmo mais lento.', tooslow='Prefere um ritmo mais rápido.', timecontrol='Não quer este ritmo.', rated='Prefere valendo rating.',
    casual='Prefere amistosa.', standard='Prefere xadrez comum.', variant='Não quer esta variante.')
FINAIS = dict(mate='Mate', resign='abandono', stalemate='Empate por afogamento', timeout='saída do adversário', draw='Empate', outoftime='tempo',
    cheat='uso de ajuda proibida', noStart='falta do primeiro lance', aborted='Partida cancelada', insufficientMaterialClaim='Empate por material insuficiente')
# Sem notícia do Lichess, a trava solta quando a partida com certeza já acabou: este tempo e, no mínimo, a soma dos dois
# relógios. Uma queda de internet não deixa o Seadevil preso, e também não libera ajuda com a partida ainda correndo.
PERDIDA = 600
def limite(j):return max(PERDIDA, ((j.get('w') or 0) + (j.get('b') or 0)) / 1000 + 60)
# Depois do fim, a conversa ainda é conferida por este tempo. A conexão da partida já fechou.
DESPEDIDA = 600
# As regras do Lichess contra repetição (lila, security/Flood.scala) valem para a conta, e não para a partida: contam as duas
# últimas mensagens, mesmo de outra partida, até passar um minuto sem nenhuma tentativa. Estas frases escapam da regra.
LIVRES = {'Hello', 'Good luck', 'Have fun!', 'You too!', 'Good game', 'Well played', 'Thank you', "I've got to go", 'Bye!'}
ditas, tentou = [], 0  # (hora, texto) do que foi publicado, o mais novo primeiro; hora da última tentativa que chegou lá
# E a presença do adversário, por este. O pedido de revanche só faz sentido se ele ainda estiver por lá.
PRESENCA = 1800
# O que não sai para a tela: chaves e controle interno.
RESERVADO = ('recebido', 'contato', 'convite', 'fluxo', 'visto')
def tempo(t):return passo(t['daysPerTurn']) if t.get('daysPerTurn') else t.get('show') or 'Sem relógio'
def passo(dias):return '1 dia por lance' if dias == 1 else '%d dias por lance' % dias
trava = threading.RLock()


class Conexao:
    """Uma resposta que chega aos poucos, uma linha JSON por vez, e que dá para cortar de outra linha de execução."""
    def __init__(self, caminho, dados=None, convite=None):
        self.r, self.cortada = chamar(caminho, dados, 15 if convite else 30, convite), False

    def __iter__(self):
        try:
            for linha in self.r:
                if self.cortada:return
                yield json.loads(linha) if linha.strip() else None
        except (OSError, ValueError, AttributeError, http.client.HTTPException):
            if not self.cortada:return
        finally:self.cortar()

    def cortar(self):
        self.cortada = True
        try:self.r.fp.raw._sock.shutdown(socket.SHUT_RDWR)
        except (OSError, AttributeError):pass
        try:self.r.close()
        except (OSError, ValueError, AttributeError):pass


def chamar(caminho, dados=None, prazo=15, convite=None):
    """Pedido ao Lichess ou, com convite, ao servidor de convites. As recusas viram um texto para a tela."""
    if convite:return convites.chamar(convite, caminho, dados, prazo)
    que = caixa.pedido(caminho) if dados is not None else ''
    try:
        r = pedir(lichess.SITE + caminho, lichess.cabecalho(), None if dados is None else urllib.parse.urlencode(dados).encode(), None if dados is None else 'POST', prazo)
        if que:caixa.anotar(pedido=que, resposta='ok')
        return r
    except OSError as e:
        if not isinstance(e, urllib.error.HTTPError):
            if que:caixa.anotar(pedido=que, resposta='sem rede')
            raise
        try:motivo = json.loads(e.read())['error']
        except (ValueError, KeyError, TypeError, OSError):motivo = ''
        if not isinstance(motivo, str):motivo = json.dumps(motivo, ensure_ascii=False)
        if que or e.code in (401, 403, 429):caixa.anotar(pedido=que or 'consulta', resposta=e.code, motivo=caixa.resposta(motivo))
        # O 403 também é a resposta a quem está suspenso ou já joga outra partida. Autorizar de novo não resolveria.
        if e.code == 401 or e.code == 403 and (not motivo or 'scope' in motivo.lower()):raise ValueError('O Lichess não reconheceu a autorização para jogar. Autorize de novo.')
        if e.code == 429:raise Pausa('O Lichess pediu uma pausa. Tente de novo em um minuto.')
        if e.code not in (400, 403, 404):raise
        raise ValueError(traduzir(motivo) or ('Não encontrado no Lichess.' if e.code == 404 else 'O Lichess não aceitou o pedido.'))


def suspenso(minutos):
    if minutos < 120:return 'O Lichess suspendeu a sua conta de jogar por mais %d min. Isso acontece com quem cancela, não começa ou abandona partidas. A suspensão acaba sozinha.' % minutos
    if minutos < 2880:return 'O Lichess suspendeu a sua conta de jogar por mais %d h. Isso acontece com quem cancela, não começa ou abandona partidas. A suspensão acaba sozinha.' % round(minutos / 60)
    return 'O Lichess suspendeu a sua conta de jogar por mais %d dias. Isso acontece com quem cancela, não começa ou abandona partidas. A suspensão acaba sozinha.' % round(minutos / 1440)


def traduzir(m):
    preso = re.search(r'anned from playing for (\d+) minutes', m)
    if preso:return suspenso(int(preso[1]))
    for trecho, texto in (('No such user', 'Não existe jogador com esse nome no Lichess.'), ('does not accept challenges', 'Este jogador não aceita desafios seus.'),
            ('Not your game', 'Esta partida não é sua.'), ('Not your turn', 'Ainda não é a sua vez.'), ('already playing', 'Você já tem uma partida em andamento no Lichess.'), ('Invalid time control', 'O Lichess não aceita este ritmo fora do site.'),
            ('not the time to claim', 'Só dá para reivindicar na vez do adversário, depois do prazo.'), ('cannot claim', 'O Lichess não aceitou. Seu adversário pode ter voltado.'),
            ('no longer be aborted', 'A partida já começou. Agora só dá para abandonar.'), ('This game cannot be played with the Board API', 'O Lichess não deixa jogar esta partida fora do site.')):
        if trecho.lower() in m.lower():return texto
    return 'O Lichess respondeu: ' + m[:200] if m else ''


class Mesa:
    def __init__(self):
        # amigo: a última partida por convite, enquanto a conexão dela está de pé. Por ali vem a revanche.
        self.eventos = self.busca = self.fluxo = self.jogo = self.amigo = None
        self.ligada = self.vigiando = False
        self.desafios, self.andamento, self.aviso, self.recusado = {}, {}, '', ''
        # As últimas partidas terminadas: um aviso atrasado delas não trava a análise.
        self.acabadas = []

    # --- O que a tela mostra ---
    def retrato(self):
        with trava:
            j = self.jogo
            return dict(cartas=correio.retrato(), ligada=self.ligada, busca=self.busca and self.busca['texto'], desafios=list(self.desafios.values()), aviso=self.aviso, travado=self.travado(),
                revanche=self.revanches(), convite=self.busca and self.busca.get('link') and dict(link=self.busca['link'], ritmo=self.busca['ritmo'], ensaio=self.busca['convite']['ensaio'], conectado=self.busca['conectado']) or None,
                andamento=[a for a in self.andamento.values() if not j or a['id'] != j['id']],
                jogo=j and dict({k: v for k, v in j.items() if k not in RESERVADO}, aberta=j is self.amigo, passou=round((time.monotonic() - j['recebido']) * 1000)))

    def revanches(self):
        """O pedido de revanche que está de pé: o que chegou, ou o que saiu daqui."""
        d = next((d for d in self.desafios.values() if d['revanche']), None)
        if d:return dict(d, de='dele')
        j = self.amigo
        if j and j['fim'] and j['pedido']:
            rival = j['pretas' if j['cor'] == 'w' else 'brancas']['nome']
            return dict(de=j['pedido'], id='amigo ' + j['id'], rival=rival, ritmo=j['ritmo'], vale=False, casa=False, cor='b' if j['cor'] == 'w' else 'w')
        return dict(de='sua', rival=self.busca['revanche']) if self.busca and self.busca.get('revanche') else None

    def travado(self):
        # Por correspondência, só trava a partida combinada sem motor, e só enquanto ela está no tabuleiro.
        with trava:return bool(self.andamento or self.jogo and not self.jogo['fim'])

    def mostrar(self, aviso=None):
        if aviso is not None:self.aviso = aviso
        ponte.avisar()

    # --- Eventos da conta: começo de partida e desafios ---
    def ligar(self):
        with trava:
            if self.ligada:return
            if not lichess.conta().get('jogar'):raise ValueError('Autorize o Seadevil a jogar com a sua conta.')
            self.eventos, self.ligada, self.aviso = Conexao('/api/stream/event'), True, ''
        threading.Thread(target=self.ouvir, daemon=True).start()
        self.vigiar()
        self.mostrar()

    def ouvir(self):
        while self.ligada:
            for e in self.eventos:
                if e:self.evento(e)
            espera = 1
            while self.ligada:
                time.sleep(espera)
                espera = min(15, espera * 2)
                try:
                    nova = Conexao('/api/stream/event')
                    with trava:
                        if not self.ligada:nova.cortar()
                        # O Lichess repete o que está valendo ao abrir.
                        # Só os pedidos de revanche não vêm de novo.
                        self.eventos, self.andamento, self.desafios = nova, {}, {k: v for k, v in self.desafios.items() if v['revanche']}
                    break
                except Pausa:espera = 60
                except ValueError as erro:
                    self.ligada = False
                    self.mostrar(str(erro))
                except OSError:pass
        with trava:self.andamento, self.desafios = {}, {}
        self.mostrar()

    def evento(self, e):
        tipo, eu = e.get('type'), lichess.conta().get('nome', '').lower()
        caixa.anotar(conta=caixa.limpar(e))
        with trava:
            if tipo == 'gameStart':
                p = e['game']
                # Partida por correspondência dura dias e não trava a análise. O Seadevil não a joga.
                if p.get('speed') == 'correspondence':return
                # Um aviso atrasado da partida que acabou de acabar não trava a análise de novo.
                if p['gameId'] in self.acabadas:return
                self.andamento[p['gameId']] = dict(id=p['gameId'], rival=nome(p.get('opponent')), serve=bool(p.get('compat', {}).get('board')) and p.get('variant', {}).get('key') in VARIANTES)
                b = self.busca
                if b and self.andamento[p['gameId']]['serve'] and b.get('id') in (None, p['gameId']) and not self.jogando():
                    self.busca = None
                    if b.get('conexao'):b['conexao'].cortar()
                    self.abrir(p['gameId'])
                elif not self.jogando():ao_travar()
            elif tipo == 'gameFinish':
                p = e['game']
                self.andamento.pop(p['gameId'], None)
                if self.jogo and self.jogo['id'] == p['gameId'] and p.get('ratingDiff') is not None:self.jogo['variacao'] = p['ratingDiff']
            elif tipo == 'challenge':
                d = e['challenge']
                if d.get('challenger') and d['challenger']['id'] != eu:
                    # O que não dá para jogar aqui também aparece, para ser recusado ou aceito no site.
                    serve = bool(e.get('compat', d.get('compat', {})).get('board') and d['variant']['key'] in VARIANTES and d['timeControl'].get('type') == 'clock')
                    if d.get('rematchOf') and serve:
                        # Só o pedido mais novo de cada um vale. Se os dois pediram, a partida começa.
                        for v in [v for v in self.desafios.values() if v['revanche']]:del self.desafios[v['id']]
                    self.desafios[d['id']] = dict(id=d['id'], serve=serve, revanche=bool(d.get('rematchOf')) and serve, casa=d['variant']['key'] == 'crazyhouse', variante='' if d['variant']['key'] in VARIANTES else d['variant'].get('name') or d['variant']['key'], rival=nome(d['challenger']), ritmo=tempo(d['timeControl']), vale=d.get('rated', False), cor=d.get('finalColor') and ('w' if d['finalColor'] == 'black' else 'b') if d.get('color') != 'random' else '')
                    if serve and d.get('rematchOf') and self.busca and self.busca.get('partida') == d['rematchOf']:threading.Thread(target=self.combinar, args=(d['id'],), daemon=True).start()
            elif tipo in ('challengeCanceled', 'challengeDeclined'):
                d = e['challenge']
                self.desafios.pop(d['id'], None)
                motivo = MOTIVOS.get(str(d.get('declineReasonKey')).lower(), '')
                if self.busca and self.busca.get('id') == d['id']:
                    self.aviso = (self.recusa() + ' ' + motivo).strip() if tipo == 'challengeDeclined' else 'O desafio foi cancelado.'
                    self.busca = None
                # A recusa pode chegar antes pela conexão do desafio, que não traz o motivo.
                elif motivo and self.recusado == d['id'] and not self.busca:self.aviso, self.recusado = self.aviso + ' ' + motivo, ''
        self.mostrar()

    def recusa(self):
        return 'Seu adversário não quis a revanche.' if self.busca and self.busca.get('revanche') else 'O desafio foi recusado.'

    def jogando(self):
        """Uma partida ao vivo. A de correspondência cede o tabuleiro a qualquer hora."""
        return bool(self.jogo and not self.jogo['fim'] and not self.jogo['carta'])

    # --- Vigia: sem aba aberta, nenhuma procura fica no ar ---
    def vigiar(self):
        with trava:
            if self.vigiando:return
            self.vigiando = True
        threading.Thread(target=self.vigia, daemon=True).start()

    def vigia(self):
        ausente = 0
        while True:
            with trava:
                if not (self.ligada or self.busca or self.amigo or self.jogando()):
                    self.vigiando = False
                    return
                b = self.busca
            time.sleep(1)
            ausente = 0 if ponte.ouvindo() else ausente + 1
            # Quem convidou pode estar trocando de janela para mandar o link.
            if b and ausente > (60 if b.get('convite') else 2):self.cancelar()
            if ausente > 40 and self.ligada and not self.jogando():self.desligar()
            if ausente > 60 and self.amigo and not self.amigo['carta'] and not self.jogando():self.soltar()
            j = self.jogo
            if self.jogando() and not j['convite'] and j.get('sumiu') and time.monotonic() - j['visto'] > CALADO:
                j['sumiu'] = None
                self.mostrar()
            if self.jogando() and time.monotonic() - j['contato'] > limite(j):self.terminar(j, 'Sem contato com o ' + ('servidor de convites' if j['convite'] else 'Lichess'))

    def desligar(self):
        if not (self.busca and self.busca.get('convite')):self.cancelar()
        with trava:self.ligada, c = False, self.eventos
        if c:c.cortar()

    # --- Procurar adversário ---
    def procurar(self, tipo, minutos, incremento, vale, cor='random', nome_='', nivel=1, casa=False):
        if tipo not in ('pessoa', 'amigo', 'maquina') or (minutos, incremento) not in RITMOS[tipo] or cor not in ('random', 'white', 'black'):raise ValueError('Pedido inválido.')
        if tipo == 'amigo' and not re.fullmatch(r'[\w-]{2,30}', nome_):raise ValueError('Escreva o nome de usuário do seu amigo no Lichess.')
        self.ligar()
        with trava:
            if self.travado():raise ValueError('Você já tem uma partida em andamento.')
            if self.busca:raise ValueError('Já há uma procura em andamento.')
            texto = '%s%d+%d · %s' % ('crazyhouse · ' if casa else '', minutos, incremento, 'valendo rating' if vale else 'amistosa')
            b = self.busca = dict(texto=('Procurando adversário' if tipo == 'pessoa' else 'Esperando ' + nome_ if tipo == 'amigo' else 'Começando') + ' · ' + texto, id=None)
        variante = dict(variant='crazyhouse') if casa else {}
        relogio = {'clock.limit': minutos * 60, 'clock.increment': incremento, 'color': cor, **variante}
        if tipo == 'pessoa':self.enviar(b, '/api/board/seek', dict(rated=str(vale).lower(), time=minutos, increment=incremento, **variante))
        elif tipo == 'maquina':self.enviar(b, '/api/challenge/ai', dict(relogio, level=max(1, min(8, nivel))))
        else:self.enviar(b, '/api/challenge/' + nome_, dict(relogio, rated=str(vale).lower(), keepAliveStream='true'))

    def enviar(self, b, caminho, dados):
        try:
            if caminho == '/api/challenge/ai':
                with chamar(caminho, dados) as r:ident = json.load(r)['id']
                with trava:
                    if self.busca is b:self.busca = None
                    if not self.jogando():self.abrir(ident)
            else:
                # O fluxo do desafio também o mantém de pé. Fechar a conexão desiste.
                b['conexao'] = Conexao(caminho, dados)
                threading.Thread(target=self.esperar, args=(b,), daemon=True).start()
        except BaseException:
            with trava:
                if self.busca is b:self.busca = None
            self.mostrar()
            raise
        self.mostrar('')

    def esperar(self, b):
        fim = ''
        for linha in b['conexao']:
            if not linha:continue
            if linha.get('id') or linha.get('challenge'):b['id'] = linha.get('id') or linha['challenge']['id']
            fim = linha.get('done', fim)
        # O aviso de que a partida começou vem pela outra conexão e pode demorar um instante.
        limite = time.monotonic() + (0 if fim in ('declined', 'canceled') else 6)
        while self.busca is b and time.monotonic() < limite:time.sleep(.1)
        with trava:
            if self.busca is not b:return
            aviso, self.busca, self.recusado = self.recusa(), None, b['id'] if fim == 'declined' else ''
        self.mostrar(aviso if fim == 'declined' else 'Ninguém aceitou desta vez. Tente de novo ou mude o ritmo.')

    def cancelar(self):
        with trava:b, self.busca, j = self.busca, None, self.amigo
        if not b:
            if j and j['pedido'] == 'sua':self.pedir(j, 'rematch/no')
            return
        if b.get('conexao'):b['conexao'].cortar()
        if b.get('id'):
            try:chamar('/api/challenge/%s/cancel' % b['id'], {}, 4 if b.get('convite') else 15, b.get('convite')).close()
            except (OSError, ValueError):pass
        self.mostrar('')

    # --- Partida com um amigo, por convite ---
    def convidar(self, minutos, incremento, cor, nome_):
        nome_ = ' '.join(nome_.split())[:24]
        if (minutos, incremento) not in convites.RITMOS or cor not in ('random', 'white', 'black'):raise ValueError('Pedido inválido.')
        if not nome_:raise ValueError('Escreva o seu nome. É como o seu amigo vai ver você.')
        ritmo = '%d+%d' % (minutos, incremento)
        with trava:
            if self.travado():raise ValueError('Você já tem uma partida em andamento.')
            if self.busca:raise ValueError('Já há um convite ou uma procura em andamento.')
            b = self.busca = dict(texto='Convite para um amigo · ' + ritmo, id=None, ritmo=ritmo, convite=None, conectado=True)
        try:
            lugar = convites.destino()
            with chamar('/api/challenge/open', {'clock.limit': minutos * 60, 'clock.increment': incremento, 'color': cor, 'name': nome_}, convite=lugar) as r:d = json.load(r)
            assento = dict(site=lugar['site'], chave=d['token'], ensaio=lugar['ensaio'])
            # A conexão aberta é o que diz ao servidor que há alguém esperando.
            conexao = Conexao('/api/board/game/stream/' + d['id'], convite=assento)
            with trava:
                if self.busca is not b:raise ValueError('O convite foi cancelado.')
                b.update(id=d['id'], convite=assento, conexao=conexao, link=lugar['site'] + '/c/' + d['code'])
        except BaseException:
            with trava:
                if self.busca is b:self.busca = None
            self.mostrar()
            raise
        convites.anotar(nome=nome_)
        threading.Thread(target=self.esperar_amigo, args=(b,), daemon=True).start()
        self.vigiar()
        self.mostrar('')

    def esperar_amigo(self, b):
        espera, aviso = 1, 'O convite venceu ou saiu do ar. Crie outro.'
        while self.busca is b:
            for e in b['conexao']:
                if e and e['type'] == 'gameFull':
                    with trava:
                        if self.busca is not b:return
                        self.busca = None
                        # Uma partida aberta no Lichess enquanto isso não impede: o amigo já está no tabuleiro.
                        if not self.jogando():self.abrir(b['id'], b['convite'])
                    b['conexao'].cortar()
                    ao_chegar()
                    return
                espera = 1
            while self.busca is b:
                if b['conectado']:
                    b['conectado'] = False
                    self.mostrar()
                time.sleep(espera)
                espera = min(15, espera * 2)
                try:
                    nova = Conexao('/api/board/game/stream/' + b['id'], convite=b['convite'])
                    with trava:
                        if self.busca is not b:nova.cortar()
                        b.update(conexao=nova, conectado=True)
                    self.mostrar()
                    break
                except Pausa:espera = 60
                except ValueError:
                    with trava:
                        if self.busca is not b:return
                        self.busca = None
                    return self.mostrar(aviso)
                except OSError:pass

    def pedir(self, j, o_que):
        chamar('/api/board/game/%s/%s' % (j['id'], o_que), {}, convite=j['convite']).close()

    def soltar(self):
        """Encerra a conversa com o servidor sobre a última partida por convite. Um pedido de revanche não fica para trás."""
        with trava:j, self.amigo = self.amigo, None
        if not j:return
        def sair():
            try:
                # Por correspondência, o pedido espera o outro voltar.
                if j['pedido'] == 'sua' and not j['carta']:self.pedir(j, 'rematch/no')
            except (OSError, ValueError):pass
            if j.get('fluxo'):j['fluxo'].cortar()
        threading.Thread(target=sair, daemon=True).start()
        self.mostrar()

    def responder(self, ident, aceitar):
        j = self.amigo
        if j and ident == 'amigo ' + j['id']:
            if aceitar and self.travado():raise ValueError('Você já tem uma partida em andamento.')
            if aceitar:self.cancelar()
            return self.pedir(j, 'rematch/yes' if aceitar else 'rematch/no')
        if ident not in self.desafios:raise ValueError('Este desafio não vale mais.')
        if aceitar and not self.desafios[ident]['serve']:raise ValueError('Este tipo de partida só abre no site do Lichess.')
        if aceitar and self.travado():raise ValueError('Você já tem uma partida em andamento.')
        if aceitar:
            self.cancelar()
            with trava:b = self.busca = dict(texto='Aceitando o desafio', id=ident)
            espera = threading.Timer(15, self.passou, (b,))
            espera.daemon = True
            espera.start()
        revanche = self.desafios[ident]['revanche']
        try:chamar('/api/challenge/%s/%s' % (ident, 'accept' if aceitar else 'decline'), {}).close()
        except BaseException:
            with trava:
                if aceitar:self.busca = None
                if revanche:self.desafios.pop(ident, None)
            self.mostrar()
            raise
        with trava:self.desafios.pop(ident, None)
        self.mostrar('')

    def passou(self, b):
        """O Lichess aceitou o pedido, mas a partida não veio: o outro lado já tinha saído."""
        with trava:
            if self.busca is not b:return
            self.busca = None
        self.mostrar('A partida não começou. Seu adversário pode ter saído.')

    # --- Revanche ---
    def revanche(self):
        """O botão de revanche do Lichess só atende o site e o aplicativo deles. Daqui sai um desafio igual, com as cores trocadas."""
        j = self.jogo
        if not j or not j['fim'] or not j['pronta']:raise ValueError('A partida ainda não terminou.')
        if j['convite']:
            if self.amigo is not j:raise ValueError('Seu adversário já saiu.')
            if self.travado() or self.busca:raise ValueError('Já há uma partida, um convite ou uma procura em andamento.')
            return self.pedir(j, 'rematch/yes')
        dele = next((d['id'] for d in self.desafios.values() if d['revanche']), None)
        if dele:return self.responder(dele, True)
        rival = j['pretas' if j['cor'] == 'w' else 'brancas']
        if not j['relogio'] or not (rival['id'] or rival['nivel']):raise ValueError('Esta partida não aceita revanche fora do site do Lichess.')
        self.ligar()
        with trava:
            if self.travado():raise ValueError('Você já tem uma partida em andamento.')
            if self.busca:raise ValueError('Já há uma procura em andamento.')
            b = self.busca = dict(texto='Revanche pedida a ' + rival['nome'], id=None, revanche=rival['nome'], partida=j['id'])
        dados = {'clock.limit': j['relogio'][0] // 1000, 'clock.increment': j['relogio'][1] // 1000, 'color': 'black' if j['cor'] == 'w' else 'white', **(dict(variant='crazyhouse') if j['casa'] else {})}
        self.enviar(b, '/api/challenge/ai' if rival['nivel'] else '/api/challenge/' + rival['id'], dict(dados, level=rival['nivel']) if rival['nivel'] else dict(dados, rated=str(j['vale']).lower(), keepAliveStream='true'))

    def combinar(self, ident):
        try:self.responder(ident, True)
        except (OSError, ValueError) as erro:self.mostrar(str(erro) if isinstance(erro, ValueError) else 'Sem conexão com o Lichess.')

    # --- Conversa com o adversário ---
    def ler_conversa(self, j):
        for _ in range(3):
            antes = j['conversa']
            with chamar('/api/board/game/%s/chat' % j['id']) as r:linhas = [x for x in (fala(l.get('user'), l.get('text')) for l in json.load(r)) if x][-100:]
            with trava:
                # Uma linha que chegou pela outra conexão durante a leitura não se perde: lê de novo.
                if j['conversa'] is not antes:continue
                if linhas == antes:return
                j['conversa'] = linhas
            return self.mostrar()

    def acompanhar_conversa(self, j, limite=0):
        """Sem limite, lê uma vez, o que foi dito antes de conectar. Com limite, segue lendo depois do fim."""
        limite += time.monotonic()
        avisou = False
        while True:
            espera = 5
            try:self.ler_conversa(j)
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as erro:
                espera = 30
                if not avisou:print('Leitura da conversa: ' + repr(erro), file=sys.stderr)
                avisou = True
            if time.monotonic() > limite:return
            time.sleep(espera)
            while self.jogo is j and not ponte.ouvindo() and time.monotonic() < limite:time.sleep(1)
            if self.jogo is not j:return

    def falar(self, texto):
        try:self.escrever(texto)
        except (OSError, ValueError) as erro:
            # O motivo fica no registro de falhas. A mensagem, não.
            print('Conversa da partida: ' + (str(erro) if isinstance(erro, ValueError) else repr(erro)), file=sys.stderr)
            raise

    def escrever(self, texto):
        j, texto = self.jogo, ' '.join(texto.split())
        if not j or not j['pronta'] or j['contra_maquina']:raise ValueError('Não há com quem conversar agora.')
        if not 0 < len(texto) <= 140:raise ValueError('A mensagem pode ter até 140 letras.')
        minhas = lambda: sum(x['de'] == 'eu' for x in j['conversa'])
        antes = minhas()
        if not j['convite']:self.conferir_repeticao(texto)
        chamar('/api/board/game/%s/chat' % j['id'], dict(room='player', text=texto), convite=j['convite']).close()
        # O Lichess responde que sim até quando não publica. Só vale o que voltar escrito na conversa.
        limite = time.monotonic() + (0 if j['fim'] and not j['convite'] else 1.5)
        while minhas() == antes and time.monotonic() < limite:time.sleep(.05)
        # O servidor de convites só confirma o que publicou.
        if j['convite']:return
        global tentou
        tentou = time.monotonic()
        for i in range(4):
            if minhas() > antes:break
            if i:time.sleep(.7)
            self.ler_conversa(j)
        if minhas() > antes:
            ditas.insert(0, (tentou, texto))
            del ditas[5:]
            return
        repetida = texto not in LIVRES and any(parecidas(texto, x) for x in [x['texto'] for x in j['conversa'] if x['de'] == 'eu'][-2:])
        caixa.anotar(conversa='repetida' if repetida else 'calada', letras=len(texto), publicadas=antes)
        if repetida:raise ValueError('O Lichess não publica mensagens quase iguais em seguida. Escreva de outro jeito ou espere um minuto.')
        raise ValueError('O Lichess recebeu a mensagem, mas não a publicou, e não disse por quê. Tente pelo site: se lá também não sair, a restrição é da sua conta.')

    def conferir_repeticao(self, texto):
        """O que o Lichess descartaria calado nem é enviado: cada tentativa recusada faz o minuto de espera recomeçar."""
        agora = time.monotonic()
        if agora - tentou >= 60:ditas.clear()
        if len(ditas) == 5 and agora - ditas[4][0] < 10:
            caixa.anotar(conversa='depressa')
            raise ValueError('Muitas mensagens seguidas. O Lichess aceita cinco a cada dez segundos.')
        if texto not in LIVRES and any(parecidas(texto, t) for _, t in ditas[:2]):
            caixa.anotar(conversa='repetida')
            raise ValueError('Quase igual a uma das suas duas últimas mensagens, e o Lichess não publicaria. Escreva de outro jeito ou espere %d s.' % (61 - agora + tentou))

    # --- A partida ---
    def abrir(self, ident, convite=None, carta=False):
        if not re.fullmatch(r'\w{8}', ident):raise ValueError('Partida inválida.')
        with trava:
            if self.jogando():raise ValueError('Você já tem uma partida em andamento.')
            self.soltar()
            self.aviso, self.desafios = '', {k: v for k, v in self.desafios.items() if not v['revanche']}
            agora = time.monotonic()
            j = self.jogo = dict(id=ident, pronta=False, fim='', lances=[], conversa=[], contra_maquina=False, recebido=agora, contato=agora, conectado=False, convite=convite, amigo=bool(convite), carta=carta, dias=0, pedido='', presenca='', sumiu=None, visto=agora, comeco=None, propos=None, empate='', volta='')
            if convite:self.amigo = j
            # A de correspondência volta pela lista, e não sozinha.
            if not carta:
                with open(os.open(guardada(), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as f:json.dump(dict(id=ident, quando=time.time(), convite=convite), f)
        ao_travar()
        threading.Thread(target=self.acompanhar, args=(j,), daemon=True).start()
        self.vigiar()
        self.mostrar()

    def acompanhar(self, j):
        espera = .5
        # Por convite, a conexão continua depois do fim: é por ela que vêm a conversa e a revanche.
        segue = lambda: self.amigo is j if j['carta'] or j['convite'] and j['fim'] else not j['fim']
        while segue():
            try:
                self.fluxo = j['fluxo'] = Conexao('/api/board/game/stream/' + j['id'], convite=j['convite'])
                for e in j['fluxo']:
                    j['contato'], espera = time.monotonic(), .5
                    if e:self.lance_novo(j, e)
                    if not segue():return
            except Pausa:espera = 60
            except ValueError as erro:
                self.terminar(j, str(erro))
                if self.amigo is j:self.soltar()
                return
            except OSError:pass
            if not segue():return
            if j['conectado']:
                j['conectado'] = False
                if not j['convite']:caixa.anotar(partida='conexão caiu')
                self.mostrar()
            time.sleep(espera)
            espera = min(10, espera * 2)

    def lance_novo(self, j, e):
        fim = None
        if not j['convite']:caixa.anotar(partida=caixa.limpar(e))
        if e['type'] == 'next':
            with trava:
                j['pedido'] = ''
                if j['carta']:correio.trocar(j['id'], e['id'])
                if self.amigo is j and not self.jogando():self.abrir(e['id'], j['convite'], j['carta'])
            return
        if e['type'] == 'closed':
            j['pedido'] = ''
            return self.soltar() if self.amigo is j else None
        inteira = e['type'] == 'gameFull'
        minha = 'white' if e.get('youAre', j.get('cor')) in ('white', 'w') else 'black'
        with trava:
            if e['type'] == 'gameFull':
                eu = lichess.conta().get('nome', '').lower()
                lado = lambda p: dict(nome=nome(p), rating=p.get('rating') or '', id=p.get('id', ''), nivel=p.get('aiLevel') or 0)
                j.update(pronta=True, brancas=lado(e['white']), pretas=lado(e['black']), cor=minha[0] if j['convite'] else 'b' if e['black'].get('id') == eu else 'w', vale=e.get('rated', False), casa=e.get('variant', {}).get('key') == 'crazyhouse',
                    inicial='' if e.get('initialFen', 'startpos') == 'startpos' else e['initialFen'], criada=e.get('createdAt', 0),
                    relogio=[e['clock']['initial'], e['clock']['increment']] if e.get('clock') else None, contra_maquina=bool(e['white'].get('aiLevel') or e['black'].get('aiLevel')),
                    ritmo='%g+%g' % (e['clock']['initial'] / 60000, e['clock']['increment'] / 1000) if e.get('clock') else passo(e['daysPerTurn']) if e.get('daysPerTurn') else 'Sem relógio', dias=e.get('daysPerTurn') or 0)
                if j['convite']:j.update(conversa=[dict(de='eu' if x['color'] == minha else 'rival', texto=x['text'][:300]) for x in e['chat']], pedido=e['rematch'] and ('sua' if e['rematch'] == minha else 'dele'))
                e = dict(e['state'], type='gameState')
                if not j['contra_maquina'] and not j['convite']:threading.Thread(target=self.acompanhar_conversa, args=(j,), daemon=True).start()
            j['conectado'] = True
            if e['type'] == 'gameState':
                outro = 'b' if j['cor'] == 'w' else 'w'
                lances, comeca, prazo = e['moves'].split(), j['inicial'].split()[1] if j['inicial'] else 'w', e.get('expiration')
                # Quem acabou de jogar está de volta.
                jogou = len(lances) > len(j['lances']) and (len(lances) % 2 == 1) == (comeca == outro)
                # O Lichess só aceita outra proposta de empate depois de vinte lances, somando os dois lados.
                if e.get(j['cor'] + 'draw') and j['empate'] != 'seu':j['propos'] = len(lances)
                j.update(lances=lances, w=e['wtime'], b=e['btime'], inc=e['winc'], recebido=time.monotonic(),
                    # O servidor de convites só avisa quando a presença muda.
                    sumiu=None if inteira or jogou and not j['convite'] else j['sumiu'],
                    # Sem o primeiro lance até aqui, o Lichess cancela a partida.
                    comeco=time.time() + max(0, prazo['millisToMove'] - prazo['idleMillis']) / 1000 if prazo else None,
                    empate='seu' if e.get(j['cor'] + 'draw') else 'dele' if e.get(outro + 'draw') else '', volta='seu' if e.get(j['cor'] + 'takeback') else 'dele' if e.get(outro + 'takeback') else '')
                if e['status'] not in ('created', 'started'):fim = desfecho(e['status'], e.get('winner')), e.get('winner', '')
            elif e['type'] == 'chatLine' and e.get('room') == 'player':
                x = dict(de='eu' if e['color'] == minha else 'rival', texto=e['text'][:300]) if j['convite'] else fala(e.get('username'), e.get('text'))
                if x:j['conversa'] = (j['conversa'] + [x])[-100:]
            elif e['type'] == 'rematch':
                if not e['offer'] and j['pedido'] == 'sua' and e['color'] != minha:self.aviso = 'Seu adversário não quis a revanche.'
                j['pedido'] = ('sua' if e['color'] == minha else 'dele') if e['offer'] else ''
            elif e['type'] == 'opponentGone':
                falta, antes = e.get('claimWinInSeconds', 0), j['sumiu']
                novo = time.time() + falta if e.get('gone') else None
                # O prazo vem em segundos inteiros e repetido: sem isto, a contagem na tela tremeria.
                if novo and antes and (abs(novo - antes) < 4 or not falta and antes < novo):novo = antes
                j.update(sumiu=novo, visto=time.monotonic())
        if j['carta']:
            correio.ler(j['id'], sum(x['de'] == 'rival' for x in j['conversa']), fim or j['fim'])
            correio.acorda.set()
        if fim:self.terminar(j, *fim)
        else:self.mostrar()

    def terminar(self, j, texto, vencedor=''):
        with trava:
            if j['fim']:return
            if not j['convite']:caixa.anotar(partida='fim na tela', texto=texto)
            j.update(fim=texto, venceu={'white': 'w', 'black': 'b'}.get(vencedor, ''))
            self.andamento.pop(j['id'], None)
            self.acabadas = [*self.acabadas[-20:], j['id']]
            if not j['carta']:guardada().unlink(missing_ok=True)
        self.mostrar()
        if j['pronta'] and not j['convite']:threading.Thread(target=self.despedida, args=(j,), daemon=True).start()

    def despedida(self, j):
        """Terminada a partida, a conversa continua e a revanche pode chegar pela conexão da conta."""
        try:self.ligar()
        except (OSError, ValueError):pass
        if j['contra_maquina']:return
        threading.Thread(target=self.observar, args=(j,), daemon=True).start()
        self.acompanhar_conversa(j, DESPEDIDA)

    def observar(self, j):
        """O adversário ainda está no Lichess? A consulta é pública e diz se a pessoa está no site e se já joga outra partida."""
        rival, comeco = j['pretas' if j['cor'] == 'w' else 'brancas']['id'], time.monotonic()
        while rival and self.jogo is j and time.monotonic() - comeco < PRESENCA:
            # Depois de alguns minutos, ou sem ninguém olhando, não há pressa.
            espera = 6 if time.monotonic() - comeco < 180 or self.busca and self.busca.get('revanche') else 20
            try:
                with chamar('/api/users/status?' + urllib.parse.urlencode(dict(ids=rival))) as r:d = next((x for x in json.load(r) if x.get('id') == rival), None)
                agora = '' if d is None else 'jogando' if d.get('playing') else 'online' if d.get('online') else 'fora'
            except Pausa:agora, espera = j['presenca'], 60
            except (OSError, ValueError, KeyError, TypeError, AttributeError):agora, espera = '', 30
            if agora != j['presenca']:
                j['presenca'] = agora
                self.mostrar()
            time.sleep(espera)
            while self.jogo is j and not ponte.ouvindo() and time.monotonic() - comeco < PRESENCA:time.sleep(1)
        if j['presenca']:
            j['presenca'] = ''
            self.mostrar()

    def comando(self, caminho):
        if not self.jogo or self.jogo['fim']:raise ValueError('A partida já terminou.')
        j = self.jogo
        antes = j['empate'], j['volta'], len(j['lances'])
        try:chamar('/api/board/game/%s/%s' % (j['id'], caminho), {}, convite=j['convite']).close()
        except ValueError:
            # Reivindicada a vitória sem peças para dar mate, o Lichess dá empate e responde que não.
            if caminho.startswith('claim') and self.mudou(lambda: j['fim'], 1):return
            raise
        # A estes pedidos o Lichess responde que sim até quando não faz nada.
        if j['convite'] or caminho not in ('draw/yes', 'takeback/yes') or self.mudou(lambda: j['fim'] or (j['empate'], j['volta'], len(j['lances'])) != antes):return
        raise ValueError('O Lichess não aceitou a proposta de empate agora.' if caminho == 'draw/yes' else 'O Lichess não aceitou. Um de vocês pode ter desligado a volta de lances nas preferências do site.')

    def mudou(self, sinal, prazo=2.5):
        ate = time.monotonic() + prazo
        while not sinal() and time.monotonic() < ate:time.sleep(.05)
        return bool(sinal())

    def lance(self, m):
        if not re.fullmatch(r'[a-h][1-8][a-h][1-8][qrbn]?|[PNBRQ]@[a-h][1-8]', m):raise ValueError('Lance inválido.')
        self.comando('move/' + m)

    def fechar(self):
        with trava:
            if self.jogando():raise ValueError('A partida ainda não terminou.')
            j, self.jogo = self.jogo, None
        # Guardar uma partida por correspondência é só sair dela. A lista continua cuidando do prazo.
        if j and j['carta'] and self.amigo is j:
            with trava:self.amigo = None
            if j.get('fluxo'):j['fluxo'].cortar()
            correio.acorda.set()
        self.mostrar()

    def abrir_carta(self, ident):
        c = correio.achar(ident)
        if c['estado']['status'] == 'created':raise ValueError('Seu amigo ainda não aceitou o convite.')
        if self.travado() and not (self.jogo and self.jogo['carta']):raise ValueError('Você já tem uma partida em andamento.')
        self.abrir(ident, correio.lugar(c), True)

    def retomar(self):
        """O programa fechou no meio de uma partida: a trava e a partida voltam."""
        try:
            d = json.loads(guardada().read_text())
            c = d.get('convite')
            if time.time() - d['quando'] > 6 * 3600 or not c and not lichess.conta().get('jogar'):raise ValueError
            # O servidor de ensaio fecha com o programa e volta com ele, talvez noutro endereço.
            if c and c['ensaio']:c['site'] = convites.ensaio()['site']
            self.abrir(d['id'], c)
        except (OSError, ValueError, KeyError, TypeError):guardada().unlink(missing_ok=True)


COMANDOS = dict(abandonar='resign', cancelar='abort', empate='draw/yes', recusar='draw/no', devolver='takeback/yes', manter='takeback/no', reivindicar='claim-victory', repartir='claim-draw')
ao_travar = lambda: None
ao_chegar = lambda: None
mesa = Mesa()
correio.aberta = lambda: mesa.jogo['id'] if mesa.jogo and mesa.jogo['carta'] and ponte.ouvindo() else None


def guardada():
    return pasta() / 'jogando.json'


def nome(p):
    if not p:return 'Anônimo'
    if p.get('aiLevel') or p.get('ai'):return 'Computador do Lichess, nível %s' % (p.get('aiLevel') or p['ai'])
    return ' '.join(x for x in (p.get('title'), p.get('name') or p.get('username')) if x) or 'Anônimo'


def parecidas(a, b):
    """O Lichess recusa a mensagem que muda poucas letras em relação às duas anteriores. Em textos curtos, basta uma letra igual: "oi" e "ok"."""
    linha = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        antes, linha[0] = linha[0], i
        for k, y in enumerate(b, 1):antes, linha[k] = linha[k], min(linha[k] + 1, linha[k - 1] + 1, antes + (x != y))
    return linha[-1] < max(2, min(len(a), len(b)) >> 3)


def fala(quem, texto):
    """Uma linha da conversa. Os avisos do Lichess que a tela já mostra de outro jeito ficam de fora."""
    if not isinstance(quem, str) or not isinstance(texto, str):return None
    if quem.lower() == 'lichess':return None if re.search('takeback|draw|rematch', texto, re.I) else dict(de='site', texto=texto[:300])
    return dict(de='eu' if quem.lower() == lichess.conta().get('nome', '').lower() else 'rival', texto=texto[:300])


def desfecho(status, vencedor):
    if status == 'aborted':return FINAIS[status]
    if not vencedor:return 'Empate por tempo sem material' if status == 'outoftime' else 'Empate por saída do adversário' if status == 'timeout' else FINAIS[status] if FINAIS.get(status, '').startswith('Empate') else 'Partida encerrada'
    lado = 'Brancas' if vencedor == 'white' else 'Pretas'
    return 'Mate · %s vencem' % lado if status == 'mate' else lado + ' vencem' + (' por ' + FINAIS[status] if status in FINAIS else '')


def acao(req):
    """Pedidos da tela."""
    try:return atender(req)
    except OSError:
        com_amigo = req.get('o que') in ('convidar', 'servidor', 'corresponder', 'carta', 'tirar carta') or mesa.jogo and mesa.jogo['convite'] or str(req.get('id', '')).startswith('amigo ')
        if com_amigo:raise ValueError('Sem conexão com o servidor de convites. Tente de novo.') from None
        raise


def atender(req):
    o = req.get('o que')
    if o == 'ligar':mesa.ligar()
    elif o == 'procurar':mesa.procurar(str(req['tipo']), int(req['minutos']), int(req['incremento']), req.get('vale') is True, str(req.get('cor') or 'random'), str(req.get('nome', '')).strip().removeprefix('@'), int(req.get('nivel') or 1), req.get('casa') is True)
    elif o == 'convites':return dict(convites.ajuste(), chave=bool(convites.ajuste()['servidor'] and convites.chaves.ler('convites')))
    elif o == 'servidor':
        convites.configurar(str(req.get('endereco') or ''), str(req.get('chave') or ''))
        return dict(convites.ajuste(), chave=bool(req.get('endereco')))
    elif o == 'convidar':mesa.convidar(int(req['minutos']), int(req['incremento']), str(req.get('cor') or 'random'), str(req.get('nome') or ''))
    elif o == 'corresponder':return correio.convidar(int(req['dias']), str(req.get('cor') or 'random'), str(req.get('nome') or ''))
    elif o == 'carta':mesa.abrir_carta(str(req['id']))
    elif o == 'tirar carta':correio.tirar(str(req['id']))
    elif o == 'desistir':mesa.cancelar()
    elif o == 'responder':mesa.responder(str(req['id']), req.get('aceitar') is True)
    elif o == 'continuar':mesa.abrir(str(req['id']))
    elif o == 'lance':mesa.lance(str(req['lance']))
    elif o == 'revanche':mesa.revanche()
    elif o == 'falar':mesa.falar(str(req['texto']))
    elif o == 'fechar':mesa.fechar()
    elif o in COMANDOS:mesa.comando(COMANDOS[o])
    else:raise ValueError('Pedido desconhecido.')
    return mesa.retrato()
