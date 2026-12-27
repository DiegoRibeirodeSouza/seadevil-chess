#!/usr/bin/env python3
"""Servidor de convites do Seadevil: o juiz de partidas entre amigos.

Quem convida usa o Seadevil. O amigo abre um link e joga pelo navegador, sem conta e sem instalar nada.
A conversa segue o formato da API de tabuleiro do Lichess (https://lichess.org/api#tag/board), aberta e documentada,
com acréscimos: o convite por link, a revanche, o resumo de uma partida e o campo youAre. O código é próprio e só usa a biblioteca padrão.

    python3 clube.py chave                  cria a chave de quem pode convidar e a mostra uma única vez
    python3 clube.py [--porta 8017] [--proxy]

Escuta só em 127.0.0.1. Na internet, fica atrás de um servidor com HTTPS (veja docs/CONVITES.md).
"""
import base64, collections, contextlib, hashlib, json, os, re, secrets, select, socket, string, sys, threading, time, unicodedata, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from regras import Tabuleiro
from versao import VERSAO

AQUI = Path(__file__).resolve().parent
CORES = ('white', 'black')
OUTRA = dict(white='black', black='white')
LETRAS = string.ascii_letters + string.digits
RITMO = re.compile(r'\d{1,5}')
VALE_CONVITE = 24 * 3600      # O link vence.
SEM_DONO = 600                # Quem convidou fechou o programa: o convite sai do ar.
SEM_LANCE = 600               # Ninguém fez os dois primeiros lances.
SUMIU, REIVINDICA = 8, 60     # Avisa que o outro saiu. Depois deste tempo, dá para reivindicar a vitória.
DEPOIS = 600                  # Terminada a partida, a conversa e a revanche ficam de pé.
GUARDA = 24 * 3600            # Depois disso a partida é apagada.
SINAL = 5  # segundos entre sinais de vida numa partida parada
# Por correspondência, o prazo é por lance e o relógio é o do calendário. Ninguém precisa estar conectado.
DIAS = (1, 2, 3, 5, 7, 10, 14)
VALE_CARTA, DEPOIS_CARTA, GUARDA_CARTA = 14 * 86400, 7 * 86400, 30 * 86400
FOLGA = 12 * 3600             # Se o servidor parar, ninguém perde o prazo antes de ter este tempo para jogar.
MAX_CARTAS = 100
MAX_PARTIDAS, MAX_LIGACOES, MAX_FLUXOS = 200, 400, 24
FINAIS = {'mate': 'mate', 'afogamento': 'stalemate'}


class Recusa(Exception):
    def __init__(self, codigo, texto):
        super().__init__(texto)
        self.codigo = codigo


def selar(chave):return hashlib.sha256(chave.encode()).hexdigest()
def sorte(n):return ''.join(secrets.choice(LETRAS) for _ in range(n))


def limpar(texto, limite):
    """Uma linha, sem caracteres de controle nem os invisíveis que embaralham a leitura."""
    texto = ''.join(' ' if c.isspace() else c for c in str(texto) if c.isspace() or unicodedata.category(c)[0] != 'C')
    return ' '.join(texto.split())[:limite].strip()


class Partida:
    CAMPOS = 'id codigo criada relogio cor dono nomes selos lances tempo status vencedor empate propos conversa revanche fim dias ajuda prazo seguinte'.split()

    def __init__(self, **k):
        self.id, self.codigo, self.criada, self.relogio = sorte(8), sorte(12), time.time(), [600000, 0]
        self.cor, self.dono, self.nomes, self.selos = 'random', 'white', {}, {}
        self.lances, self.tempo, self.status, self.vencedor = [], {}, 'created', ''
        # propos: em que altura cada lado propôs empate. Vale uma proposta por lance.
        self.empate, self.propos, self.conversa, self.revanche, self.fim = '', {}, [], '', 0
        # dias: 0 é partida ao vivo. ajuda: os dois combinaram que vale usar motor. seguinte: a partida da revanche.
        self.dias, self.ajuda, self.prazo, self.seguinte = 0, False, 0, ''
        self.__dict__.update(k)
        if self.prazo:self.prazo = max(self.prazo, time.time() + FOLGA)
        agora = time.monotonic()
        # Se o servidor reiniciou, o tempo parado não sai do relógio de ninguém.
        self.desde, self.fluxos, self.avisado = agora, dict(white=0, black=0), set()
        self.saiu, self.falas = dict(white=agora, black=agora), collections.defaultdict(collections.deque)
        self.eventos, self.fechada = [], bool(self.seguinte)
        self.mesa = Tabuleiro()
        for m in self.lances:self.mesa.jogar(self.mesa.ler(m))

    def guardar(self):return {k: getattr(self, k) for k in self.CAMPOS}
    @property
    def vez(self):return CORES[self.mesa.vez]
    @property
    def comecou(self):return self.status == 'started' and len(self.lances) > 1
    @property
    def corre(self):return self.status == 'started' and bool(self.dias) or self.comecou

    def resta(self, cor):
        if self.dias and self.corre:return max(0, round((self.prazo - time.time()) * 1000)) if cor == self.vez else self.relogio[0]
        t = self.tempo.get(cor, self.relogio[0])
        return max(0, round(t - (time.monotonic() - self.desde) * 1000)) if self.corre and cor == self.vez else t

    def estado(self):
        e = dict(type='gameState', moves=' '.join(self.lances), wtime=self.resta('white'), btime=self.resta('black'),
            winc=self.relogio[1], binc=self.relogio[1], status=self.status)
        if self.vencedor:e['winner'] = self.vencedor
        if self.empate:e[self.empate[0] + 'draw'] = True
        return e

    def resumo(self, cor):
        """O bastante para uma lista de partidas, sem manter conexão aberta."""
        rival = OUTRA[cor]
        d = dict(id=self.id, status=self.status, winner=self.vencedor, opponent=self.nomes.get(rival, ''), color=cor, moves=len(self.lances), lastMove=self.lances[-1] if self.lances else '',
            isMyTurn=self.status == 'started' and self.vez == cor, millisLeft=self.resta(self.vez), draw=self.empate, rematch=self.revanche, chat=sum(x['color'] == rival for x in self.conversa), next=self.seguinte, fen=self.mesa.fen())
        if self.dias:d.update(daysPerTurn=self.dias, assist=self.ajuda)
        return d

    def inteira(self, cor):
        carta = dict(daysPerTurn=self.dias, assist=self.ajuda) if self.dias else {}
        return dict(type='gameFull', id=self.id, variant=dict(key='standard'), rated=False, createdAt=round(self.criada * 1000), initialFen='startpos',
            clock=None if self.dias else dict(initial=self.relogio[0], increment=self.relogio[1]), **carta, youAre=cor, state=self.estado(), chat=self.conversa, rematch=self.revanche,
            **{c: dict(id='', name=self.nomes[c]) for c in CORES})


class Clube:
    """Todas as partidas. Uma trava só: são poucas, e cada decisão leva menos de um milésimo."""
    def __init__(self, dados=None, chave=''):
        self.novidade, self.partidas = threading.Condition(), {}
        self.dados, self.pedidos = Path(dados) if dados else None, {}
        self.selo, self.vivo = selar(chave) if chave else '', True
        if self.dados:
            (self.dados / 'partidas').mkdir(parents=True, exist_ok=True, mode=0o700)
            with contextlib.suppress(OSError):self.selo = (self.dados / 'chave').read_text().strip()
            for f in (self.dados / 'partidas').glob('*.json'):
                try:p = Partida(**json.loads(f.read_text()))
                except (OSError, ValueError, TypeError):print('Partida ilegível, deixada de lado:', f.name, file=sys.stderr);continue
                self.partidas[p.id] = p
        threading.Thread(target=self.relogio, daemon=True).start()

    # --- Guardar e avisar. Sempre com a trava na mão. ---
    def mudou(self, p, **evento):
        if evento:p.eventos.append(evento)
        if self.dados:
            f = self.dados / 'partidas' / (p.id + '.json')
            novo = f.with_suffix('.novo')
            try:
                with open(os.open(novo, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as s:json.dump(p.guardar(), s)
                os.replace(novo, f)
            except OSError as e:print('Não foi possível guardar a partida:', e, file=sys.stderr)
        self.novidade.notify_all()

    def apagar(self, p):
        self.partidas.pop(p.id, None)
        p.fechada = True
        if self.dados:(self.dados / 'partidas' / (p.id + '.json')).unlink(missing_ok=True)
        self.novidade.notify_all()

    def acabou(self, p, status, vencedor=''):
        for c in CORES:p.tempo[c] = p.resta(c)
        p.status, p.vencedor, p.empate, p.fim = status, vencedor, '', time.time()
        self.mudou(p, type='gameState')

    # --- Relógio: tempo esgotado, quem sumiu, convites vencidos ---
    def relogio(self):
        while self.vivo:
            with self.novidade:
                espera = 5
                for p in list(self.partidas.values()):
                    try:espera = min(espera, self.olhar(p))
                    except Exception as e:print('Falha ao olhar a partida:', repr(e), file=sys.stderr)
                corte = time.monotonic() - 60
                for k in [k for k, v in self.pedidos.items() if not v or v[-1] < corte]:del self.pedidos[k]
                self.novidade.wait(max(.02, espera))

    def olhar(self, p):
        """Decide o que venceu nesta partida. Devolve em quantos segundos olhar de novo."""
        agora, parado = time.monotonic(), time.time()
        if p.status == 'created':
            if parado - p.criada > (VALE_CARTA if p.dias else VALE_CONVITE) or not p.dias and p.saiu[p.dono] and agora - p.saiu[p.dono] > SEM_DONO:self.apagar(p)
            return 5
        if p.fim:
            if parado - p.fim > (GUARDA_CARTA if p.dias else GUARDA):self.apagar(p)
            elif parado - p.fim > (DEPOIS_CARTA if p.dias else DEPOIS) and not p.fechada:
                p.fechada = True
                self.novidade.notify_all()
            return 5
        if not p.corre:
            if agora - p.desde > SEM_LANCE:self.acabou(p, 'aborted')
            return 5
        falta = p.resta(p.vez) / 1000
        if falta <= 0:
            if not p.comecou:
                self.acabou(p, 'aborted')
                return 5
            rival = OUTRA[p.vez]
            # Quem não tem peças para dar mate não ganha por tempo.
            self.acabou(p, 'outoftime', '' if p.mesa.sem_mate(CORES.index(rival)) else rival)
            return 5
        # Por correspondência, sair é o normal: só o prazo decide.
        if p.dias:return falta
        for c in CORES:
            fora = p.saiu[c] and agora - p.saiu[c]
            if fora and fora > SUMIU and c not in p.avisado:
                p.avisado.add(c)
                p.eventos.append(dict(type='opponentGone', gone=True, claimWinInSeconds=max(0, round(REIVINDICA - fora)), para=OUTRA[c]))
                self.novidade.notify_all()
            elif fora and c not in p.avisado:falta = min(falta, SUMIU - fora + .05)
        return falta

    # --- Presença ---
    def chegou(self, p, cor):
        p.fluxos[cor] += 1
        p.saiu[cor] = None
        if cor in p.avisado:
            p.avisado.discard(cor)
            p.eventos.append(dict(type='opponentGone', gone=False, para=OUTRA[cor]))
            self.novidade.notify_all()

    def partiu(self, p, cor):
        p.fluxos[cor] -= 1
        if not p.fluxos[cor]:
            p.saiu[cor] = time.monotonic()
            self.novidade.notify_all()

    # --- Limites de uso ---
    def frear(self, quem, quantos):
        """No máximo tantos pedidos por minuto de cada endereço."""
        with self.novidade:
            fila, agora = self.pedidos.setdefault(quem, collections.deque()), time.monotonic()
            while fila and agora - fila[0] > 60:fila.popleft()
            if len(fila) >= quantos:raise Recusa(429, 'Too many requests')
            fila.append(agora)

    # --- Quem é quem ---
    def anfitriao(self, chave):
        if not (self.selo and chave and secrets.compare_digest(selar(chave), self.selo)):raise Recusa(401, 'Invalid host key')

    def lugar(self, ident, chave):
        p = self.partidas.get(ident)
        cor = p and chave and next((c for c in CORES if secrets.compare_digest(p.selos.get(c, ''), selar(chave))), None)
        # A mesma resposta para partida que não existe e para chave errada.
        if not cor:raise Recusa(404, 'No such game')
        return p, cor

    def convite(self, codigo):
        p = next((p for p in self.partidas.values() if secrets.compare_digest(p.codigo, codigo)), None)
        if not p or p.status == 'created' and time.time() - p.criada > (VALE_CARTA if p.dias else VALE_CONVITE):raise Recusa(404, 'No such invite')
        return p

    # --- Pedidos ---
    def criar(self, q):
        dias = int(q['days']) if RITMO.fullmatch(q.get('days', '')) and int(q['days']) in DIAS else 0
        if 'days' in q and not dias:raise Recusa(400, 'Invalid time control')
        if dias:q = {**q, 'clock.limit': '10800', 'clock.increment': '0'}
        try:limite, inc = (int(q[k]) if RITMO.fullmatch(q.get(k, '')) else -1 for k in ('clock.limit', 'clock.increment'))
        except KeyError:limite = -1
        cor, nome = q.get('color', 'random'), limpar(q.get('name', ''), 24)
        if not (60 <= limite <= 10800 and 0 <= inc <= 180 and cor in ('random', *CORES)):raise Recusa(400, 'Invalid time control')
        if not nome:raise Recusa(400, 'Missing name')
        with self.novidade:
            if len(self.partidas) >= MAX_PARTIDAS:raise Recusa(503, 'Server is full')
            if dias and sum(bool(p.dias) for p in self.partidas.values()) >= MAX_CARTAS:raise Recusa(503, 'Server is full')
            if dias:limite = dias * 86400
            dono, chave = secrets.choice(CORES) if cor == 'random' else cor, secrets.token_urlsafe(32)
            p = Partida(relogio=[limite * 1000, inc * 1000], cor=cor, dono=dono, nomes={dono: nome}, selos={dono: selar(chave)}, dias=dias, ajuda=bool(dias) and q.get('assist') == 'true')
            p.tempo = dict(white=limite * 1000, black=limite * 1000)
            self.partidas[p.id] = p
            self.mudou(p)
            return dict(id=p.id, code=p.codigo, token=chave)

    def ver(self, codigo):
        with self.novidade:
            p = self.convite(codigo)
            return dict(host=p.nomes[p.dono], **(dict(daysPerTurn=p.dias, assist=p.ajuda) if p.dias else dict(clock=dict(limit=p.relogio[0] // 1000, increment=p.relogio[1] // 1000))), color='random' if p.cor == 'random' else OUTRA[p.dono],
                open=p.status == 'created', hostOnline=p.fluxos[p.dono] > 0)

    def entrar(self, codigo, q):
        nome = limpar(q.get('name', ''), 24)
        if not nome:raise Recusa(400, 'Missing name')
        with self.novidade:
            p = self.convite(codigo)
            if p.status != 'created':raise Recusa(409, 'Invite already used')
            if not p.dias and not p.fluxos[p.dono]:raise Recusa(409, 'Host is away')
            cor, chave = OUTRA[p.dono], secrets.token_urlsafe(32)
            if nome.lower() == p.nomes[p.dono].lower():nome = nome[:22] + ' 2'
            p.nomes[cor], p.selos[cor] = nome, selar(chave)
            p.status, p.desde, p.saiu[cor] = 'started', time.monotonic(), time.monotonic()
            if p.dias:p.prazo = time.time() + p.dias * 86400
            self.mudou(p, type='gameState')
            return dict(id=p.id, token=chave, color=cor)

    def cancelar(self, ident, chave):
        with self.novidade:
            p, _ = self.lugar(ident, chave)
            if p.status != 'created':raise Recusa(400, 'Game already started')
            self.apagar(p)

    def lance(self, p, cor, uci):
        if p.status != 'started' or p.vez != cor:raise Recusa(400, 'Not your turn, or game already over')
        # A bandeira caiu e o relógio ainda não tinha olhado.
        if p.corre and p.resta(cor) <= 0:
            self.olhar(p)
            raise Recusa(400, 'Not your turn, or game already over')
        m = p.mesa.ler(uci)
        if not m:raise Recusa(400, 'Illegal move')
        if p.corre and not p.dias:p.tempo[cor] = p.resta(cor) + p.relogio[1]
        p.mesa.jogar(m)
        p.lances.append(uci)
        p.desde = time.monotonic()
        if p.dias:p.prazo = time.time() + p.dias * 86400
        # Jogar sem responder recusa o empate proposto.
        if p.empate and p.empate != cor:p.empate = ''
        fim = p.mesa.fim()
        if fim:self.acabou(p, FINAIS.get(fim[1], 'draw'), {'1-0': 'white', '0-1': 'black'}.get(fim[0], ''))
        else:self.mudou(p, type='gameState')

    def comando(self, ident, chave, o_que, q):
        with self.novidade:
            p, cor = self.lugar(ident, chave)
            rival = OUTRA[cor]
            if p.status == 'created':raise Recusa(400, 'Game not started')
            if o_que.startswith('move/'):return self.lance(p, cor, o_que[5:])
            if o_que == 'chat':return self.falar(p, cor, q)
            if o_que in ('rematch/yes', 'rematch/no'):return self.revanche(p, cor, o_que.endswith('yes'))
            if p.fim:raise Recusa(400, 'Not your turn, or game already over')
            if o_que == 'resign':
                if not p.comecou:raise Recusa(400, 'Game can still be aborted')
                self.acabou(p, 'resign', rival)
            elif o_que == 'abort':
                if p.comecou:raise Recusa(400, 'Game can no longer be aborted')
                self.acabou(p, 'aborted')
            elif o_que == 'draw/yes':
                if p.empate == rival:return self.acabou(p, 'draw')
                if not p.comecou or p.propos.get(cor) == len(p.lances) // 2:raise Recusa(400, 'Draw already offered')
                p.empate, p.propos[cor] = cor, len(p.lances) // 2
                self.mudou(p, type='gameState')
            elif o_que == 'draw/no':
                if p.empate:
                    p.empate = ''
                    self.mudou(p, type='gameState')
            elif o_que == 'claim-victory':
                fora = p.saiu[rival] and time.monotonic() - p.saiu[rival]
                # Só na vez de quem sumiu: o celular pode ter dormido enquanto este lado pensava.
                if p.dias or not p.corre or p.vez != rival or not fora or fora < REIVINDICA - 1:raise Recusa(400, 'Opponent is still here')
                self.acabou(p, 'timeout', cor)
            else:raise Recusa(404, 'Not found')

    def falar(self, p, cor, q):
        texto, fila, agora = limpar(q.get('text', ''), 140), p.falas[cor], time.monotonic()
        if not texto:raise Recusa(400, 'Empty message')
        if p.fechada:raise Recusa(400, 'Chat is closed')
        while fila and agora - fila[0] > 30:fila.popleft()
        if len(fila) >= 10:raise Recusa(429, 'Too many requests')
        fila.append(agora)
        x = dict(username=p.nomes[cor], color=cor, text=texto)
        p.conversa = (p.conversa + [x])[-100:]
        self.mudou(p, type='chatLine', room='player', **x)

    def revanche(self, p, cor, sim):
        if not p.fim or p.fechada:raise Recusa(400, 'No rematch available')
        if not sim:
            if p.revanche:
                p.eventos.append(dict(type='rematch', color=cor, offer=False))
                p.revanche = ''
                self.mudou(p)
        # Por correspondência o pedido espera pelo outro, que pode voltar amanhã.
        elif not p.dias and not p.fluxos[OUTRA[cor]]:raise Recusa(409, 'Opponent left')
        elif p.revanche == OUTRA[cor]:
            # Os dois quiseram: partida nova, cores trocadas, as mesmas chaves.
            n = Partida(relogio=p.relogio, dono=OUTRA[p.dono], nomes={OUTRA[c]: v for c, v in p.nomes.items()}, selos={OUTRA[c]: v for c, v in p.selos.items()},
                tempo=dict(white=p.relogio[0], black=p.relogio[0]), status='started', dias=p.dias, ajuda=p.ajuda, prazo=time.time() + p.dias * 86400 if p.dias else 0)
            self.partidas[n.id] = n
            self.mudou(n)
            p.revanche, p.fechada, p.seguinte = '', True, n.id
            self.mudou(p, type='next', id=n.id)
        elif not p.revanche:
            p.revanche = cor
            self.mudou(p, type='rematch', color=cor, offer=True)

    def resumo(self, ident, chave):
        with self.novidade:
            p, cor = self.lugar(ident, chave)
            self.olhar(p)
            return p.resumo(cor)

    def conversa(self, ident, chave):
        with self.novidade:return self.lugar(ident, chave)[0].conversa

    def acompanhar(self, ident, chave):
        """As notícias de uma partida para um dos lados. None é só um sinal de vida."""
        with self.novidade:
            p, cor = self.lugar(ident, chave)
            if p.fluxos[cor] >= 6:raise Recusa(429, 'Too many requests')
        def linhas():
            with self.novidade:self.chegou(p, cor)
            try:
                yield None
                aberta, i, falou, foi = False, 0, time.monotonic(), False
                while True:
                    with self.novidade:
                        if not aberta and p.status != 'created':
                            aberta, i, saida = True, len(p.eventos), [p.inteira(cor)]
                            if OUTRA[cor] in p.avisado:saida.append(dict(type='opponentGone', gone=True, claimWinInSeconds=max(0, round(REIVINDICA - time.monotonic() + (p.saiu[OUTRA[cor]] or 0)))))
                        elif aberta and len(p.eventos) > i:
                            novos, i = p.eventos[i:], len(p.eventos)
                            saida = [p.estado() if e['type'] == 'gameState' else {k: v for k, v in e.items() if k != 'para'} for e in novos if e.get('para', cor) == cor]
                        elif not self.vivo:return  # O servidor está saindo: a partida continua quando ele voltar.
                        elif p.fechada:
                            # Quem estava fora quando a revanche começou fica sabendo dela ao voltar.
                            saida = [dict(type='next', id=p.seguinte)] if p.seguinte in self.partidas and not foi else []
                            saida.append(dict(type='closed'))
                        else:
                            # Conta desde a última linha desta conexão: a novidade pode ser de outra partida.
                            falta = falou + SINAL - time.monotonic()
                            if falta > 0:self.novidade.wait(falta)
                            saida = [] if time.monotonic() < falou + SINAL else [None]
                    if saida:falou, foi = time.monotonic(), foi or any(x and x['type'] == 'next' for x in saida)
                    yield from saida
                    if saida and saida[-1] and saida[-1]['type'] == 'closed':return
            finally:
                with self.novidade:self.partiu(p, cor)
        return linhas()


PARTIDA = re.compile(r'/api/board/game/([A-Za-z0-9]{8})/(move/[a-h][1-8][a-h][1-8][qrbn]?|resign|abort|draw/yes|draw/no|claim-victory|rematch/yes|rematch/no|chat)')
CONVITE = re.compile(r'/api/invite/([A-Za-z0-9]{12})(/join)?')
SOLTO = '''<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta name="robots" content="noindex"><title>Seadevil Chess</title>
<style>body{margin:0;min-height:100vh;display:grid;place-content:center;text-align:center;font:17px/1.5 system-ui;background:#161a1a;color:#f1efea}p{color:#aeada8}</style><h1>Seadevil Chess</h1><p>Abra o link de convite que você recebeu.<br>Open the invite link you received.</p></html>'''


class Atende(BaseHTTPRequestHandler):
    protocol_version, server_version, sys_version, timeout = 'HTTP/1.1', 'Seadevil', '', 30

    def log_message(self, *a):pass

    def de_onde(self):
        # Atrás do servidor com HTTPS, o endereço de verdade é o último que ele escreveu.
        if self.server.proxy:return (self.headers.get('X-Forwarded-For') or '').split(',')[-1].strip()[:60] or self.client_address[0]
        return self.client_address[0]

    def chave(self):
        a = self.headers.get('Authorization') or ''
        return a[7:].strip()[:200] if a.startswith('Bearer ') else ''

    def cabecalhos(self, codigo, tipo, tamanho=None, **mais):
        self.send_response(codigo)
        for k, v in {'Content-Type': tipo, 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff', 'Referrer-Policy': 'no-referrer', **mais}.items():self.send_header(k, v)
        if tamanho is None:
            self.close_connection = True
            self.send_header('Connection', 'close')
        else:self.send_header('Content-Length', str(tamanho))
        self.end_headers()

    def dizer(self, corpo, codigo=200):
        corpo = json.dumps(corpo).encode()
        self.cabecalhos(codigo, 'application/json', len(corpo))
        self.wfile.write(corpo)

    def pagina(self, texto, politica, codigo=200):
        corpo = texto.encode()
        self.cabecalhos(codigo, 'text/html; charset=utf-8', len(corpo), **{'Content-Security-Policy': politica, 'X-Frame-Options': 'DENY', 'X-Robots-Tag': 'noindex'})
        self.wfile.write(corpo)

    def atender(self, fazer):
        try:
            self.server.clube.frear(self.de_onde(), 600)
            fazer(urllib.parse.urlsplit(self.path).path)
        except Recusa as e:
            # O corpo de um pedido recusado pode não ter sido lido: a conexão não serve para outro.
            self.close_connection = True
            with contextlib.suppress(OSError):self.dizer(dict(error=str(e)), e.codigo)
        except OSError:self.close_connection = True

    def do_GET(self):self.atender(self.ler)
    def do_POST(self):self.atender(self.fazer)

    def ler(self, caminho):
        clube = self.server.clube
        if re.fullmatch(r'/c/[A-Za-z0-9]{12}', caminho):return self.pagina(self.server.pagina, self.server.politica)
        if caminho == '/':return self.pagina(SOLTO, "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        if caminho == '/api/account':
            clube.frear('chave ' + self.de_onde(), 20)
            clube.anfitriao(self.chave())
            return self.dizer(dict(username='host', version=VERSAO))
        m = CONVITE.fullmatch(caminho)
        if m and not m[2]:
            clube.frear('convite ' + self.de_onde(), 60)
            return self.dizer(clube.ver(m[1]))
        m = re.fullmatch(r'/api/board/game/stream/([A-Za-z0-9]{8})', caminho)
        if m:return self.correr(m[1])
        m = re.fullmatch(r'/api/board/game/([A-Za-z0-9]{8})', caminho)
        if m:return self.dizer(clube.resumo(m[1], self.chave()))
        m = re.fullmatch(r'/api/board/game/([A-Za-z0-9]{8})/chat', caminho)
        if m:return self.dizer(clube.conversa(m[1], self.chave()))
        raise Recusa(404, 'Not found')

    def correr(self, ident):
        quem = self.de_onde()
        with self.server.conta:
            if self.server.fluxos[quem] >= MAX_FLUXOS:raise Recusa(429, 'Too many requests')
            self.server.fluxos[quem] += 1
        linhas = None
        try:
            linhas = self.server.clube.acompanhar(ident, self.chave())
            # X-Accel-Buffering: o nginx entrega cada linha na hora.
            self.cabecalhos(200, 'application/x-ndjson', **{'X-Accel-Buffering': 'no'})
            self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            for x in linhas:
                # O navegador que fechou é notado aqui, sem esperar a escrita falhar.
                if select.select([self.connection], [], [], 0)[0] and not self.connection.recv(1, socket.MSG_PEEK):break
                self.wfile.write((json.dumps(x) if x else '').encode() + b'\n')
        finally:
            if linhas:linhas.close()
            with self.server.conta:
                self.server.fluxos[quem] -= 1
                if not self.server.fluxos[quem]:del self.server.fluxos[quem]

    def fazer(self, caminho):
        clube = self.server.clube
        try:tamanho = int(self.headers.get('Content-Length') or 0)
        except ValueError:tamanho = -1
        if not 0 <= tamanho <= 2000 or self.headers.get('Transfer-Encoding'):raise Recusa(413, 'Request too large')
        try:q = {k: v[0] for k, v in urllib.parse.parse_qs(self.rfile.read(tamanho).decode(), max_num_fields=12).items()}
        except ValueError:raise Recusa(400, 'Bad request')
        if caminho == '/api/challenge/open':
            clube.frear('chave ' + self.de_onde(), 20)
            clube.anfitriao(self.chave())
            return self.dizer(clube.criar(q), 201)
        m = CONVITE.fullmatch(caminho)
        if m and m[2]:
            clube.frear('convite ' + self.de_onde(), 60)
            return self.dizer(clube.entrar(m[1], q))
        m = re.fullmatch(r'/api/challenge/([A-Za-z0-9]{8})/cancel', caminho)
        if m:clube.cancelar(m[1], self.chave())
        else:
            m = PARTIDA.fullmatch(caminho)
            if not m:raise Recusa(404, 'Not found')
            clube.comando(m[1], self.chave(), m[2], q)
        self.dizer(dict(ok=True))


class Servidor(ThreadingHTTPServer):
    daemon_threads, request_queue_size = True, 64

    def __init__(self, endereco, clube, proxy=False):
        self.clube, self.proxy, self.conta, self.fluxos, self.abertas = clube, proxy, threading.Lock(), collections.Counter(), 0
        self.pagina = (AQUI / 'amigo.html').read_text(encoding='utf-8')
        # Só roda o programa que saiu daqui: nada que venha num nome ou numa mensagem vira código.
        roteiros = re.findall(r'<script>(.*?)</script>', self.pagina, re.S)
        self.politica = "default-src 'none'; script-src %s; style-src 'unsafe-inline'; img-src data:; font-src data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'" % ' '.join(
            "'sha256-%s'" % base64.b64encode(hashlib.sha256(r.encode()).digest()).decode() for r in roteiros)
        super().__init__(endereco, Atende)

    def process_request(self, pedido, endereco):
        with self.conta:
            cheio = self.abertas >= MAX_LIGACOES
            if not cheio:self.abertas += 1
        if cheio:self.shutdown_request(pedido)
        else:super().process_request(pedido, endereco)

    def process_request_thread(self, pedido, endereco):
        try:super().process_request_thread(pedido, endereco)
        finally:
            with self.conta:self.abertas -= 1

    def handle_error(self, pedido, endereco):
        e = sys.exc_info()[1]
        if not isinstance(e, OSError):print('Falha num pedido:', repr(e), file=sys.stderr)


def main(args):
    dados = Path(os.environ.get('SEADEVIL_CONVITES') or Path.home() / '.local/share/seadevil-convites')
    dados.mkdir(parents=True, exist_ok=True, mode=0o700)
    if args[:1] == ['chave']:
        chave = 'sdv_' + secrets.token_urlsafe(32)
        with open(os.open(dados / 'chave', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as f:f.write(selar(chave))
        print('Cole esta chave no Seadevil, em Jogar, Convidar um amigo. Ela não aparece de novo:\n\n' + chave + '\n\nAqui ficou só uma impressão dela. Se o servidor já estava ligado, reinicie-o.')
        return
    porta = int(args[args.index('--porta') + 1]) if '--porta' in args else 8017
    clube = Clube(dados)
    if not clube.selo:raise SystemExit('Crie antes a chave de quem pode convidar: python3 clube.py chave')
    with Servidor(('127.0.0.1', porta), clube, '--proxy' in args) as s:
        print('Convites do Seadevil', VERSAO, 'em http://127.0.0.1:%d/' % porta, flush=True)
        try:s.serve_forever()
        except KeyboardInterrupt:pass


if __name__ == '__main__':main(sys.argv[1:])
