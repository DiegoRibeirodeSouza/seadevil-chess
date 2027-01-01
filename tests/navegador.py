#!/usr/bin/env python3
"""Roteiro no Chrome real com o motor real. Usa perfil temporário e portas livres.

python3 -B tests/navegador.py            todos os cenários, em paralelo
python3 -B tests/navegador.py relogio    só um cenário
Requer google-chrome (ou CHROME=caminho), python3-websockets e um Stockfish.
"""
import atexit, base64, contextlib, json, os, shutil, signal, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(os.environ.get('GAMBITO_RAIZ') or Path(__file__).resolve().parents[1])
SHOTS = os.environ.get('GAMBITO_TELAS')
CHROME = os.environ.get('CHROME') or shutil.which('google-chrome') or shutil.which('chromium')
sys.path.insert(0, str(ROOT))
# As bases e a conta de quem usa o computador ficam fora dos testes.
DADOS = tempfile.TemporaryDirectory(prefix='gambito-dados-')
os.environ['GAMBITO_DADOS'] = DADOS.name
# O chaveiro da pessoa nunca entra em teste.
os.environ['GAMBITO_SEM_CHAVEIRO'] = '1'
# Sem um Lichess de imitação, qualquer pedido ao site falha em vez de sair do computador.
for nome in ('CHESSCOM', 'LICHESS', 'EXPLORADOR', 'FINAIS', 'BASES'):os.environ['GAMBITO_' + nome] = 'http://127.0.0.1:9'


class Page:
    """Uma aba controlada pelo protocolo de depuração do Chrome."""
    def __init__(self, url, size=(1360, 900)):
        from websockets.sync.client import connect
        self.dir = tempfile.mkdtemp(prefix='gambito-teste-')
        atexit.register(self.close)
        self.chrome = subprocess.Popen([CHROME, '--headless=new', '--remote-debugging-port=0', '--no-first-run', *([] if os.environ.get('GAMBITO_OUVIR') else ['--mute-audio']), *os.environ.get('GAMBITO_CHROME', '').split(),
            '--user-data-dir=' + self.dir, '--window-size=%d,%d' % size, 'about:blank'],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=dict(os.environ, LANGUAGE='pt_BR'))
        port = Path(self.dir, 'DevToolsActivePort')
        self.wait(lambda: port.exists() and port.read_text().count('\n'), 20, 'Chrome não abriu')
        address = 'http://127.0.0.1:' + port.read_text().split('\n')[0]
        tab = next(t for t in json.load(urllib.request.urlopen(address + '/json')) if t['type'] == 'page')
        self.ws = connect(tab['webSocketDebuggerUrl'], max_size=None)
        self.seq, self.errors = 0, []
        self.cdp('Runtime.enable')
        self.cdp('Page.enable')
        self.open(url)

    def open(self, url):
        self.cdp('Page.navigate', url=url)
        self.until('typeof base==="string"&&document.readyState==="complete"', 15)

    def cdp(self, method, **params):
        self.seq += 1
        self.ws.send(json.dumps(dict(id=self.seq, method=method, params=params)))
        while True:
            msg = json.loads(self.ws.recv(timeout=40))
            if msg.get('method') == 'Runtime.exceptionThrown':
                d = msg['params']['exceptionDetails']
                self.errors.append(d.get('exception', {}).get('description') or d['text'])
            if msg.get('id') == self.seq:
                if 'error' in msg:raise RuntimeError(msg['error'])
                return msg['result']

    def js(self, code):
        r = self.cdp('Runtime.evaluate', expression=code, awaitPromise=True, returnByValue=True, userGesture=True)
        if 'exceptionDetails' in r:
            raise RuntimeError(code[:120] + ' -> ' + r['exceptionDetails'].get('exception', {}).get('description', '?'))
        return r['result'].get('value')

    @staticmethod
    def wait(test, limit, message):
        end = time.monotonic() + limit
        while time.monotonic() < end:
            if test():return
            time.sleep(.03)
        raise AssertionError('Prazo esgotado: ' + message)

    def until(self, code, limit=10):
        self.wait(lambda: self.js(code), limit, code)

    def click(self, ident):
        """Clique de mouse de verdade. Falha se algo cobrir o botão."""
        # Uma mensagem que chega empurra os botões: espera a posição assentar.
        onde, antes = '(()=>{const r=$(%r).getBoundingClientRect();return [r.x,r.y]})()' % ident, None
        for _ in range(20):
            agora = self.js(onde)
            if agora == antes:break
            antes = agora
            time.sleep(.08)
        x, y = self.js('(()=>{const e=$(%r);e.scrollIntoView({block:"nearest"});const r=e.getBoundingClientRect(),'
            'x=r.x+r.width/2,y=r.y+r.height/2,t=document.elementFromPoint(x,y);'
            'if(e.disabled||!r.width||!(t===e||e.contains(t)))throw Error("Botão inacessível: "+e.id);return [x,y]})()' % ident)
        self.press(x, y)

    def press(self, x, y, button='left', to=None):
        send = lambda kind, a, b, **k: self.cdp('Input.dispatchMouseEvent', type=kind, x=a, y=b, button=button, clickCount=1, **k)
        send('mousePressed', x, y)
        if to:
            for i in (1, 2, 3):send('mouseMoved', x + (to[0] - x) * i / 3, y + (to[1] - y) * i / 3, buttons=1 if button == 'left' else 2)
        send('mouseReleased', *(to or (x, y)))

    def place(self, square):
        # GAMBITO_3D=1 repete qualquer cenário com o tabuleiro inclinado.
        if os.environ.get('GAMBITO_3D'):self.js("in3d()||(cfg.view=1,draw())")
        if self.js('in3d()'):return self.js('(()=>{const r=$("board").getBoundingClientRect(),[x,y]=xy(%r),c=g.get(%r),q=project(x+.5,y+.5,c?Math.min(1.5,tall3[c.type]*.86):0);return [r.x+(q.x+(c?.17*tilt.side/8*q.k:0))*r.width,r.y+q.y*r.height]})()' % (square, square))
        return self.js('(()=>{const r=$("board").getBoundingClientRect(),[x,y]=xy(%r);return [r.x+(x+.5)*r.width/8,r.y+(y+.5)*r.height/8]})()' % square)

    def play(self, m, drag=False):
        a, b = self.place(m[:2]), self.place(m[2:4])
        if drag:return self.press(*a, to=b)
        self.press(*a)
        self.press(*b)

    def key(self, key):
        code = {'Escape': 27, 'ArrowLeft': 37, 'ArrowRight': 39}.get(key, ord(key[0].upper()) if key[0].isalnum() and key[0].isascii() or key == ' ' else 0)
        extra = dict(windowsVirtualKeyCode=code, code=key, **(dict(text=key) if len(key) == 1 else {}))
        self.cdp('Input.dispatchKeyEvent', type='keyDown', key=key, **extra)
        self.cdp('Input.dispatchKeyEvent', type='keyUp', key=key, windowsVirtualKeyCode=code)

    def shot(self, name):
        if SHOTS:Path(SHOTS, name + '.png').write_bytes(base64.b64decode(self.cdp('Page.captureScreenshot')['data']))

    def close(self):
        atexit.unregister(self.close)
        self.chrome.terminate()
        self.chrome.wait(timeout=10)
        # Os processos auxiliares do Chrome ainda gravam por um instante.
        for _ in range(20):
            shutil.rmtree(self.dir, ignore_errors=True)
            time.sleep(.1)
            if not Path(self.dir).exists():break


def serve(engine=None):
    """Mesma ponte do iniciador, em porta livre."""
    import gambito as app
    if engine:app.ENGINE = str(engine)
    app.Handler.log_message = lambda *a: None
    server = app.ThreadingHTTPServer(('127.0.0.1', 0), app.Handler)
    server.address = '127.0.0.1:%d' % server.server_port
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return app, 'http://' + server.address + '/'


def check(got, want, label=''):
    if got != want:raise AssertionError('%s: obtido %r, esperado %r' % (label, got, want))


READY = 'lastDone===true&&rows.length>0'
# O primeiro lance de cada linha é legal aqui e a melhor seta sai da casa certa.
COHERENT = '''(()=>{const legal=new Set(g.moves({verbose:true}).map(coord));
 if(!rows.every(l=>legal.has(l.pv[0])))return 'lance ilegal';
 if(!$('arrows').innerHTML.includes(arrow(rows[0].pv[0].slice(0,2),rows[0].pv[0].slice(2,4),colors[0],0).slice(0,60)))return 'seta divergente';
 const s=new Chess(g.fen()).move(obj(rows[0].pv[0])).san;
 return $('lines').querySelector('strong').textContent===local(s)?'ok':'texto divergente'})()'''


def analise():
    """Italiana, navegação rápida, variantes, pretas na vez e tabuleiro virado."""
    app, url = serve()
    p = Page(url)
    p.until(READY)
    check(p.js('$("engineName").textContent').startswith('Stockfish'), True, 'motor nativo')
    check(p.js(COHERENT), 'ok')
    p.shot('analise')
    pid = app.session.process.pid
    for k in ['ArrowLeft'] * 5 + ['ArrowRight'] * 3 + ['ArrowLeft'] * 2:p.key(k)
    fen = p.js('g.fen()')
    check(p.js('at'), 4)
    p.until(READY)
    check((p.js('g.fen()'), p.js(COHERENT)), (fen, 'ok'))
    check(app.session.process.pid, pid, 'cancelar uma busca não reinicia o motor')
    p.play('f1b5', drag=True)
    check(p.js('path[at].san'), 'Bb5')
    p.key('f')
    p.until(READY)
    check((p.js('g.turn()'), p.js('flip'), p.js(COHERENT)), ('b', True, 'ok'))
    p.js('chooseBranch(5,path[4].kids[0])')
    p.js('chooseBranch(5,path[4].kids[1]);chooseBranch(5,path[4].kids[0])')
    p.until(READY)
    check((p.js('path[at].san'), p.js('path.length'), p.js(COHERENT)), ('Bc4', 9, 'ok'))
    # Mate das pretas favorece as pretas.
    p.js("readGame('1. f3 e5 2. g4 *')")
    p.until(READY)
    check((p.js('rows[0].pv[0]'), p.js('path[at].ev<-29000')), ('d8h4', True))
    p.js("readGame('6k1/5ppp/8/8/8/8/6PP/4R1K1 w - - 0 1')")
    p.play('e1e8')
    check(p.js('ended'), 'Mate · Brancas vencem')
    # Variantes e comentários no próprio painel. Clicar neles leva à posição.
    p.js("readGame('1. e4 {Centro} e5 (1... c5 2. Nf3 (2. c3 {Alapin} d5) 2... d6) 2. Nf3 Nc6 *')")
    check(p.js("$('moves').querySelectorAll('.var').length"), 2, 'variantes visíveis')
    check(p.js("$('moves').textContent.includes('Alapin')&&$('moves').textContent.includes('Centro')"), True, 'comentários visíveis')
    x, y = p.js("(()=>{const r=[...$('moves').querySelectorAll('button')].find(b=>b.textContent.includes('c3')).getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
    p.press(x, y)
    check((p.js('at'), p.js('path.slice(1).map(n=>n.san).join(" ")'), p.js("$('moves').querySelector('.active').textContent")), (3, 'e4 c5 c3 d5', '2. c3'))
    p.key('ArrowRight')
    check(p.js("$('moves').querySelector('.active').textContent"), '2… d5')
    # A revisão percorre a partida toda e termina.
    p.js("readGame('1. e4 e5 2. Nf3 Nc6 *')")
    p.click('review')
    p.until('!reviewing', 15)
    check(p.js('path.every(n=>n.ev!=null)'), True, 'revisão completa')
    return p


def rapidez():
    """Limites de velocidade com folga. O uso normal fica bem abaixo."""
    app, url = serve()
    p = Page(url)
    p.until(READY)
    first = p.js("""(async()=>{const out=[];for(const i of [3,4,5,6,2]){const t=performance.now();nav(i)
     while(!rows.length&&performance.now()-t<3000)await new Promise(r=>setTimeout(r,3))
     out.push(Math.round(performance.now()-t));await new Promise(r=>setTimeout(r,500))}return out})()""")
    print('primeira seta (ms):', first)
    check(sorted(first)[2] < 350, True, 'primeira seta demorou %r' % first)
    check(p.js('!!lastDone'), False, 'a primeira seta vem antes do fim do cálculo')
    # Posição já visitada volta na hora e não regride para profundidade menor.
    p.js('nav(5)')
    p.until(READY)
    depth = p.js('lastDepth')
    p.js('nav(4);nav(5)')
    check(p.js('rows.length>0&&lastDepth>=%d' % depth), True, 'resultado guardado')
    # Clicar numa linha enquanto a lista se atualiza joga o lance que estava visível.
    p.js("cfg.ms=4000;nav(2)")
    p.until('rows.length===3')
    p.js("window.trocas=0;new MutationObserver(()=>trocas++).observe($('lines'),{childList:true})")
    x, y, san = p.js("(()=>{const e=$('lines').querySelectorAll('.line')[1],r=e.getBoundingClientRect();return [r.x+90,r.y+15,'']})()")
    send = lambda kind: p.cdp('Input.dispatchMouseEvent', type=kind, x=x, y=y, button='left', clickCount=1)
    send('mousePressed')
    san = p.js("$('lines').querySelectorAll('strong')[1].textContent")
    before = p.js('trocas')
    time.sleep(.5)
    check(p.js('trocas'), before, 'lista parada durante o clique')
    send('mouseReleased')
    check((p.js('at'), p.js('local(path[3].san)')), (3, san), 'lance clicado')
    # Partida longa: cada passo cabe em um quadro da tela.
    step = p.js("""(()=>{const b=new Chess(),ms=[];let x=7;while(ms.length<240&&!b.game_over()){const l=b.moves();x=(x*31+11)%997;const m=l[x%l.length];b.move(m);ms.push(m)}
     setup(start,ms);power=false;path.slice(0,-1).forEach(n=>{for(let k=0;k<12;k++)n.kids.push({m:'a2a3',san:'a3',kids:[],note:'comentário'})});historyUI();const t=performance.now();for(let i=ms.length-1;i>ms.length-31;i--)nav(i);return (performance.now()-t)/30})()""")
    print('passo em partida longa (ms): %.1f' % step)
    check(step < 30, True, 'passo de %.1f ms' % step)
    return p


def relogio():
    """3+2, tempo esgotado, ritmos assimétricos e aba com a tela atrasada."""
    app, url = serve()
    p = Page(url)
    p.click('play')
    p.js("document.querySelector('[data-for=kind][value=\"1\"]').click()")
    p.click('tcClock')
    p.click('preset2')
    p.click('begin')
    time.sleep(.6)
    p.play('e2e4')
    w = p.js('matchClock.left.w')
    check(180000 < w < 181500, True, 'um acréscimo só, menos o tempo gasto: %d' % w)
    p.play('e2e4')
    p.play('e7e4')
    check((p.js('at'), p.js('matchClock.left.w')), (1, w), 'lance ilegal não mexe no saldo')
    time.sleep(.3)
    p.play('e7e5')
    b = p.js('matchClock.left.b')
    check(180000 < b < 181800, True, 'acréscimo das pretas %d' % b)
    # A tela atrasada não salva quem já perdeu por tempo.
    p.js("setup(start,[],{power:false,timing:{type:'clock',w:300,b:60000,winc:5000,binc:0}});clearInterval(clockTimer)")
    time.sleep(.5)
    p.js("move('e4')")
    check((p.js('at'), p.js('ended')), (0, 'Pretas vencem por tempo'))
    for w, b, wi, bi in ((300, 300, 0, 0), (900, 900, 10, 10), (180, 60, 2, 1)):
        p.js("setup(start,[],{power:false,timing:{type:'clock',w:%d,b:%d,winc:%d,binc:%d}});move('d4');move('d5')" % (w*1000, b*1000, wi*1000, bi*1000))
        left = p.js('matchClock.left')
        check([round(left[c] / 1000) for c in 'wb'], [w + wi, b + bi])
    # Partida contra o motor com relógio: responde e recebe um acréscimo.
    # Saldo baixo: com minutos no relógio o Stockfish pode pensar mais de 15 s no primeiro lance.
    p.js("setup(start,[],{mode:'play',human:'b',power:false,timing:{type:'clock',w:6000,b:6000,winc:1000,binc:1000}})")
    p.until('at===1', 8)
    check(p.js('matchClock.turn'), 'b')
    return p


def maquina():
    """Dois lados pela máquina: pausa, retomada, observação e motor ausente."""
    with tempfile.TemporaryDirectory() as d:
        import gambito
        exe = Path(d, 'motor')
        exe.write_text('#!/bin/sh\nexec "%s"\n' % gambito.ENGINE)
        exe.chmod(0o700)
        app, url = serve(exe)
        p = Page(url)
        p.js('go(3)')
        original = p.js('JSON.stringify(path[3].kids.map(n=>n.m))')
        p.js("startDuel({type:'fixed',ms:1000,delay:3000})")
        time.sleep(.4)
        p.click('duel')
        time.sleep(1.6)
        check((p.js('at'), p.js('!!duel')), (3, False), 'pausa no cálculo')
        p.click('duel')
        p.until('duel&&lastDone', 8)
        p.shot('maquina')
        p.key('Escape')
        time.sleep(3.3)
        check(p.js('at'), 3, 'pausa na observação')
        p.click('takeOver')
        check((p.js('mode'), p.js('human')), ('play', 'b'))
        p.play('g8f6')
        check(p.js('at'), 4)
        check(p.js('path[3].kids[0].m'), json.loads(original)[0], 'linha original primeiro')
        p.js("startDuel({type:'clock',w:20000,b:20000,winc:0,binc:0,delay:1000})")
        p.until('duel&&lastDone', 8)
        a = p.js('readBalances()')
        time.sleep(.5)
        check(p.js('readBalances()'), a, 'observação não gasta relógio')
        p.until('at===6', 10)
        exe.write_text('#!/bin/sh\nexit 1\n')
        app.session.process.kill()
        p.until('!duel', 15)
        n = p.js('at')
        time.sleep(1.3)
        check((p.js('at'), p.js('pausedDuel'), p.js('native')), (n, True, True), 'motor ausente pausa')
        p.js('clearClocks();pausedDuel=false;recentAnalysis.clear();go(1)')
        p.until('!native&&' + READY, 15)
        check(p.js('$("engineName").textContent'), 'Motor local')
    return p


def aparencia():
    """Aparência, promoção, desenhos, janela pequena e uso direto do arquivo."""
    p = Page((ROOT / 'Gambito.html').as_uri())
    p.until(READY)
    check((p.js('native'), p.js(COHERENT)), (False, 'ok'), 'arquivo direto usa o motor didático')
    before = p.js('JSON.stringify(cfg)')
    p.key('t')
    p.click('boardOpt4')
    p.click('setOpt6')
    p.shot('aparencia')
    p.key('Escape')
    check((p.js('$("modal").open'), p.js('JSON.stringify(cfg)')), (False, before), 'cancelar')
    p.click('appearance')
    p.click('boardOpt4')
    p.click('setOpt1')
    p.click('saveLook')
    p.open((ROOT / 'Gambito.html').as_uri())
    check((p.js('cfg.theme'), p.js('cfg.pieceStyle'), p.js('at')), (4, 1, 8), 'escolha guardada ao reabrir')
    p.click('settings')
    p.click('openLooks')
    p.click('defaultLook')
    p.click('saveLook')
    p.until('$("modal").open&&$("dialogTitle").textContent==="Preferências"', 3)
    p.click('close')
    for c, piece in zip('qrbn', 'QRBN'):
        p.js("readGame('7k/P7/8/8/8/8/8/7K w - - 0 1')")
        p.play('a7a8')
        p.click('prom' + c)
        check((p.js('path[1].m'), p.js('path[1].san')[:4]), ('a7a8' + c, 'a8=' + piece))
    p.js("readGame('4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 2')")
    p.play('e5d6', drag=True)
    check((p.js('path[1].m'), p.js('g.get("d5")')), ('e5d6', None), 'en passant')
    for m in ('e1g1', 'e1c1'):
        p.js("readGame('r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1')")
        p.play(m)
        check(p.js('path[1].m'), m, 'roque')
    p.js("readGame('1. Nf3 Nf6 2. Ng1 Ng8 3. Nf3 Nf6 4. Ng1 Ng8 *')")
    check(p.js('ended'), 'Empate por repetição')
    p.js('demo()')
    p.press(*p.place('c4'), button='right', to=p.place('f7'))
    check(p.js('path[at].drawings'), {'c4f7': 'R'}, 'seta própria')
    p.js("path[at].note='Meu plano: jogar d4';go(6);move('d3');go(8)")
    p.js('go(6);chooseBranch(7,path[6].kids[0]);go(8);window.antes=JSON.stringify(path[0].kids);window.texto=pgn()')
    p.js('setup();readGame(texto)')
    check(p.js('pgn()===texto'), True, 'PGN reimportado')
    now = p.js('pgn()')
    p.click('import')
    p.js("$('raw').value='1. e4 e5 2. Ke3 *'")
    p.click('load')
    check((p.js('$("err").textContent!==""'), p.js('pgn()')), (True, now), 'PGN inválido preserva o estudo')
    p.click('close')
    for w, h in ((390, 780), (1024, 640)):
        p.cdp('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=1, mobile=False)
        check(p.js('document.documentElement.scrollWidth<=innerWidth'), True, 'sem rolagem lateral em %d' % w)
        p.shot('janela-%d' % w)
    return p


def treino():
    """Critério de aceite: três tentativas e o estudo volta igual."""
    app, url = serve()
    p = Page(url)
    p.js("go(7);path[7].note='Decidir d6 ou Cf6';path[7].drawings={g8f6:'G'};remember();render()")
    before, text = p.js('JSON.stringify({...snapshot(),root:0})'), p.js('pgn()')
    p.until(READY)
    # 1. Brancas, com as pretas na vez: a máquina começa.
    p.click('trainHere')
    p.shot('treino-escolha')
    p.click('sidew')
    p.click('beginTrial')
    check((p.js('rows.length'), p.js('$("arrows").innerHTML')), (0, ''), 'sem resposta antecipada')
    p.until('at===8', 8)
    move = p.js('coord(g.moves({verbose:true})[0])')
    p.play(move)
    p.until('at===10', 8)
    p.shot('treino')
    # 2. Troca de lado, com volta e outro lance.
    p.click('trialSwap')
    check((p.js('at'), p.js('human'), p.js('flip'), p.js('trial.attempts.length')), (7, 'b', True, 1))
    p.play('d7d6')
    p.until('at===9', 8)
    for _ in range(4):p.key('ArrowLeft')
    check(p.js('at'), 7, 'não volta além do início da tentativa')
    p.play('g8f6')
    p.until('at===9', 8)
    check(p.js('trial.attempts.length'), 2)
    # 3. Máquina nos dois lados, por um botão comum, e fechar a janela no meio.
    p.click('trialMode')
    p.click('sideboth')
    p.js("$('moveSecs').value='0.3';$('watchDelay').value='0'")
    p.click('beginTrial')
    p.until('at>=10', 12)
    p.click('duel')
    n = p.js('at')
    p.open(url)
    check((p.js('at'), p.js('trial.attempts.length'), p.js('trial.side')), (n, 3, 'both'), 'treino retomado ao reabrir')
    # Os outros botões levam à comparação.
    p.click('library')
    check(p.js('$("dialogTitle").textContent'), 'Comparar tentativas')
    p.js("$('cmp1_1').click()")
    p.shot('treino-comparar')
    p.click('endTrial')
    p.until('!trial', 2)
    check((p.js('JSON.stringify({...snapshot(),root:0})'), p.js('pgn()')), (before, text), 'estudo intacto')
    # Final com as pretas na vez, relógio e uma tentativa guardada.
    p.js("readGame('8/8/4k3/8/8/4K3/4P3/8 b - - 4 50')")
    p.click('trainHere')
    p.click('sideb')
    p.click('tcClock')
    p.js("$('whiteMin').value='0.1'")
    p.click('beginTrial')
    p.play('e6e5')
    p.until('at===2', 10)
    p.click('trialEnd')
    p.js("$('keep0').click()")
    check(p.js('$("endTrial").textContent'), 'Guardar 1 e voltar ao estudo')
    p.click('endTrial')
    p.until('!trial', 2)
    check((p.js('g.fen()'), p.js('at'), p.js('path[1].san'), p.js('matchClock')), ('8/8/4k3/8/8/4K3/4P3/8 b - - 4 50', 0, 'Ke5', None))
    for w in (390, 1024):
        p.cdp('Emulation.setDeviceMetricsOverride', width=w, height=780, deviceScaleFactor=1, mobile=False)
        p.js("startTrial('b',{type:'none'},1)")
        check(p.js('document.documentElement.scrollWidth<=innerWidth'), True, 'largura %d' % w)
        p.shot('treino-%d' % w)
        p.js('finishTrial()')
        p.shot('estudo-%d' % w)
    return p


def relatorio():
    """Revisão, relatório, treino dos erros, ameaça, colar partida e várias partidas."""
    app, url = serve()
    p = Page(url)
    morphy = ('[Event "Paris"]\n[White "Morphy"]\n[Black "Duque"]\n[Result "1-0"]\n\n1. e4 e5 2. Nf3 d6 3. d4 Bg4 4. dxe5 Bxf3 5. Qxf3 dxe5 6. Bc4 Nf6 '
              '7. Qb3 Qe7 8. Nc3 c6 9. Bg5 b5 10. Nxb5 cxb5 11. Bxb5+ Nbd7 12. O-O-O Rd8 13. Rxd7 Rxd7 14. Rd1 Qe6 15. Bxd7+ Nxd7 16. Qb8+ Nxb8 17. Rd8# 1-0')
    paste = lambda t: p.js('(()=>{const d=new DataTransfer();d.setData("text",%s);document.dispatchEvent(new ClipboardEvent("paste",{clipboardData:d,bubbles:true,cancelable:true}))})()' % json.dumps(t))
    paste(morphy)
    check((p.js('at'), p.js("path[0].headers.White")), (33, 'Morphy'), 'colar abre a partida')
    t = time.time()
    p.click('review')
    p.until('!reviewing', 40)
    print('revisão de 33 meios-lances (s): %.1f' % (time.time() - t))
    r = p.js('report()')
    check(r['w']['accuracy'] > r['b']['accuracy'], True, 'Morphy jogou melhor')
    check(p.js("$('report').hidden"), False)
    p.click('openReport')
    check(p.js("$('dialogTitle').textContent"), 'Relatório da partida')
    p.shot('relatorio')
    # A análise funda refaz a partida com mais tempo e não oferece de novo o que já fez.
    check(p.js("[!!$('deepen'),path[0].deep]"), [True, False])
    t = time.time()
    p.click('deepen')
    p.until('reviewing', 5)
    p.until('!reviewing', 60)
    print('análise aprofundada (s): %.1f, prevista em %s' % (time.time() - t, p.js('deepTime()')))
    r = p.js('report()')
    check(r['w']['accuracy'] > r['b']['accuracy'], True, 'Morphy continua melhor')
    p.click('openReport')
    check(p.js("[!!$('deepen'),path[0].deep]"), [False, True])
    check(p.js('path.some((n,i)=>i&&path[i-1].best?.[0]===n.m&&verdict(path[i-1],n,whiteMoved(i)))'), False, 'lance do motor não é erro')
    n = p.js("practice('b').length")
    check(n > 0, True)
    p.js("document.querySelector('[data-drill=b]').click()")
    check((p.js('drill.list.length'), p.js('flip'), p.js('power')), (n, True, False))
    p.shot('erros')
    before = p.js('pgn()')
    # O lance da partida é recusado e o melhor é aceito, com cliques no tabuleiro.
    recusado(p, p.js('path[drill.list[0]].m')[:4], 'erros')
    check(p.js('drill.state'), 'find')
    p.play(p.js('path[at].best[0]')[:4])
    p.js("$('modal').open&&$('promq')?.click()")
    check(p.js('drill.state'), 'done')
    p.shot('erro-resolvido')
    p.click('drillEnd')
    check((p.js('drill'), p.js('power'), p.js('flip'), p.js('pgn()') == before), (None, True, False, True))
    # Ameaça em 3...Cf6: seta própria e sugestões voltam ao desligar.
    p.js("readGame('1. e4 e5 2. Bc4 Nc6 3. Qh5 *')")
    p.until(READY)
    p.key('x')
    p.until("threat?.pv", 6)
    check(p.js("$('lines').textContent.includes('Dxf7')"), True, 'ameaça de mate')
    p.shot('ameaca')
    p.key('x')
    p.until(READY)
    check(p.js('threat'), None)
    # A peça desliza ao andar um lance. Um salto troca a posição de uma vez.
    moving = "$('grid').getAnimations({subtree:true}).filter(a=>!(a instanceof CSSTransition)).length"
    check(p.js("(()=>{nav(2);nav(3);return %s})()" % moving), 1, 'deslize em um lance')
    check(p.js("(()=>{nav(2);return %s})()" % moving), 1, 'deslize ao voltar')
    check(p.js("(()=>{nav(5);return %s})()" % moving), 0, 'salto sem deslize')
    # Fundo claro em Preferências.
    p.click('settings')
    p.js("document.querySelector('[data-for=tone][value=\"1\"]').click();$('apply').click()")
    check(p.js("document.documentElement.dataset.tone"), 'light')
    p.js("cfg.tone=0;put('cfg',cfg);theme()")
    # Arquivo com várias partidas.
    paste(morphy + '\n\n' + morphy.replace('Morphy', 'Anderssen'))
    check(p.js("$('found').children.length"), 2)
    p.js("$('find').value='anders';$('find').oninput()")
    p.shot('partidas')
    p.js("$('found').children[0].click()")
    check((p.js("$('modal').open"), p.js("path[0].headers.White"), p.js('at')), (False, 'Anderssen', 0))
    p.click('library')
    check(p.js("!!$('recent0')"), True, 'o estudo anterior ficou em Recentes')
    p.shot('biblioteca')
    p.click('pageClose')
    return p


def fim():
    """Casas de destino inteiras e saída para análise quando a partida acaba."""
    app, url = serve()
    p = Page(url)
    # Dama com várias casas livres: toda casa mantém o mesmo tamanho e a própria cor.
    p.js("readGame('1. e4 c5 2. Nf3 d6 3. d4 cxd4 4. Nxd4 Nf6 5. Nc3 g6 6. Be3 Bg7 7. Bc4 Ng4');select('d1')")
    whole = """(()=>{const c=[...$('grid').children],w=$('grid').clientWidth/8;return [c.length,c.filter(e=>e.classList.contains('dot')).length,
      c.every(e=>Math.abs(e.offsetWidth-w)<1.5&&Math.abs(e.offsetHeight-w)<1.5),new Set(c.map(e=>getComputedStyle(e).backgroundColor)).size]})()"""
    check(p.js(whole), [64, 6, True, 2], 'casas de destino')
    p.shot('destinos')
    # Derrota contra o computador, com relógio.
    p.js("""setup(start,'f3 e5 g4'.split(' '),{mode:'play',human:'w',power:false,timing:{type:'clock',w:60000,b:60000,winc:0,binc:0}});
      running?.();move('Qh4#',true)""")
    check((p.js('ended'), p.js("$('overBar').hidden")), ('Mate · Pretas vencem', False))
    p.shot('fim')
    p.click('overReview')
    check((p.js('at'), p.js('mode'), p.js('reviewing')), (0, 'analysis', True), 'análise desde o início')
    p.until('!reviewing', 20)
    check((p.js('at'), p.js("$('overBar').hidden"), p.js("$('report').hidden")), (0, True, False))
    # Derrota no tempo e revanche com as cores trocadas.
    p.js("setup(start,['e4'],{mode:'play',human:'b',power:false,timing:{type:'clock',w:60000,b:200,winc:0,binc:0}})")
    p.until('ended', 5)
    p.click('overAgain')
    check((p.js('human'), p.js('at'), p.js('matchClock.spec.w'), p.js('flip')), ('w', 0, 60000, False), 'revanche')
    p.js("setup(start,'f3 e5 g4 Qh4#'.split(' '),{mode:'play',human:'w',power:false})")
    p.click('overStart')
    check((p.js('at'), p.js('mode'), p.js('path.length')), (0, 'analysis', 5), 'voltar ao início')
    # No treino, as tentativas entram no estudo e a última fica aberta.
    p.js("""setup(start,'f3 e5 e4 Nc6'.split(' '),{gameName:'Meu estudo'});go(2);startTrial(g.turn(),{type:'none'},0);running?.();
      move('d3');running?.();move('d5',true);startTrial(g.turn(),{type:'none'},0);running?.();move('g4');running?.();move('Qh4#',true)""")
    check((p.js('ended'), p.js("$('overAgain').hidden")), ('Mate · Pretas vencem', True))
    p.click('overReview')
    check((p.js('!!trial'), p.js('gameName'), p.js('path.slice(1).map(n=>n.san).join(" ")'), p.js('path[2].kids.map(n=>n.san).join(" ")')),
          (False, 'Meu estudo', 'f3 e5 g4 Qh4#', 'e4 d3 g4'), 'estudo preservado com as tentativas')
    return p


class FalsoLichess:
    """Imita só as respostas que o Gambito usa. Nada sai do computador."""
    def __init__(self):
        import hashlib
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        from urllib.parse import parse_qs, urlsplit
        game = lambda i, moves, res, w='Capablanca, Jose', b='Rival %d', extra='': ('[Event "Copa %d"]\n[Site "https://lichess.org/abcd%04d"]\n[Date "2026.11.%02d"]\n[White "%s"]\n[Black "%s"]\n[Result "%s"]\n[UTCDate "2026.11.%02d"]\n[UTCTime "10:00:00"]\n[WhiteElo "%d"]\n[BlackElo "2400"]\n%s\n%s %s\n\n'
            % (i % 7, i, i % 28 + 1, w, b % i if '%' in b else b, res, i % 28 + 1, 2300 + i % 400, extra, moves, res))
        lines = ['1. e4 { [%eval 0.3] [%clk 0:03:00] } 1... c5 { [%eval 0.3] } 2. Nf3 (2. c3 d5) d6 3. d4 cxd4 4. Nxd4 Nf6', '1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 4. Ba4 Nf6 5. O-O', '1. d4 d5 2. c4 e6']
        month = ''.join(game(i, lines[i % 3], ['1-0', '1/2-1/2', '0-1'][i % 3]) for i in range(900)) + game(990, '1. e4 Ke4', '*') + game(991, '1. e4 e5', '*', extra='[Variant "Chess960"]\n')
        # Os meses recentes do Lichess começam por um quadro que os leitores devem pular.
        self.pack = b'P*M\x18\x04\x00\x00\x00abcd' + subprocess.run(['zstd', '-qc'], input=month.encode(), capture_output=True, check=True).stdout
        self.sum, self.asked, self.slow, me = hashlib.sha256(self.pack).hexdigest(), [], 0, self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):pass
            def say(self, body, code=200, **head):
                self.send_response(code)
                for k, v in head.items():self.send_header(k, v)
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            def do_GET(self):
                u = urlsplit(self.path)
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                me.asked.append((u.path, q, dict(self.headers)))
                if u.path == '/oauth':
                    me.challenge = q['code_challenge']
                    return self.say(b'', 303, Location=q['redirect_uri'] + ('?error=access_denied&state=' if me.deny else '?code=cod1&state=') + q['state'])
                if u.path == '/api/account':
                    return self.say(json.dumps(dict(username='Aluno_X', perfs=dict(blitz=dict(games=9, rating=1512), rapid=dict(games=0, rating=1500)))).encode())
                if u.path.startswith('/api/user/'):
                    if u.path.endswith('ninguem'):return self.say(b'', 404)
                    return self.say(json.dumps(dict(perfs=dict(blitz=dict(games=3), crazyhouse=dict(games=len(me.casa))))).encode())
                if u.path.startswith('/api/games/user/') and q.get('perfType') == 'crazyhouse':
                    # Da mais nova à mais antiga, como o site, dentro da janela pedida.
                    from sites import instante
                    lista = [(instante('2026.10.%02d' % d), t) for d, t in sorted(me.casa, reverse=True)]
                    lista = [t for i, t in lista if int(q.get('since', 0)) <= i <= int(q.get('until', 9e15))][:int(q.get('max', 9999))]
                    return self.say(''.join(lista).encode())
                if u.path.startswith('/player/'):
                    if '/ninguem/' in u.path:return self.say(b'{}', 404)
                    if u.path.endswith('/archives'):return self.say(json.dumps(dict(archives=['https://api.chess.com/pub/player/x/games/' + m for m in sorted(me.meses)])).encode())
                    return self.say(json.dumps(dict(games=me.meses[u.path[-7:]])).encode())
                if u.path.startswith('/api/games/user/'):
                    if u.path.endswith('ninguem'):return self.say(b'', 404)
                    if 'since' in q:return self.say(game(29, lines[1], '1-0', 'Outro', 'Aluno_X').encode())
                    return self.say(''.join(game(i, lines[0], '0-1', 'Outro', 'Aluno_X') for i in range(3)).encode())
                if u.path == '/masters':
                    return self.say(json.dumps(dict(white=5, draws=3, black=2, moves=[dict(uci='e1h1', white=5, draws=3, black=2)],
                        topGames=[dict(id='AbCdEf12', winner=None, white=dict(name='A', rating=2700), black=dict(name='B', rating=2701), year=1999)])).encode())
                if u.path == '/lichess':
                    return self.say(json.dumps(dict(white=6, draws=2, black=2, moves=[dict(uci='e2e4', white=6, draws=2, black=2)], topGames=[])).encode())
                if u.path == '/api/cloud-eval':
                    pv = me.nuvem.get(' '.join(q['fen'].split()[:3]))
                    if me.cheio:return self.say(b'{"error":"Too many requests"}', 429)
                    return self.say(json.dumps(dict(fen=q['fen'], knodes=9, depth=60, pvs=pv[:int(q['multiPv'])])).encode()) if pv else self.say(b'{"error":"No cloud evaluation available for that position"}', 404)
                if u.path == '/masters/pgn/AbCdEf12':return self.say(game(1, lines[1], '1/2-1/2').encode())
                name = u.path.rsplit('/', 1)[-1]
                if name == 'counts.txt':return self.say(b'lichess_db_broadcast_2026-10.pgn.zst 35430\nlichess_db_broadcast_2026-11.pgn.zst 902\n')
                if name == 'sha256sums.txt':return self.say(('%s  lichess_db_broadcast_2026-11.pgn.zst\n%s  lichess_db_broadcast_2026-10.pgn.zst\n' % (me.sum, '0' * 64)).encode())
                if '2026-10' in name:
                    # Download demorado, para cancelar no meio.
                    self.send_response(200)
                    self.send_header('Content-Length', '40000000')
                    self.end_headers()
                    try:
                        for _ in range(300):
                            self.wfile.write(bytes(131072))
                            time.sleep(.05)
                    except OSError:pass
                    return
                self.say(me.pack)
            def do_POST(self):
                import base64, hashlib
                q = {k: v[0] for k, v in parse_qs(self.rfile.read(int(self.headers['Content-Length'])).decode()).items()}
                good = base64.urlsafe_b64encode(hashlib.sha256(q['code_verifier'].encode()).digest()).rstrip(b'=').decode() == me.challenge
                self.say(b'{"access_token":"teste-sem-valor","token_type":"Bearer","expires_in":9}' if good and q['code'] == 'cod1' else b'{}', 200 if good else 400)
            def do_DELETE(self):
                me.asked.append(('DELETE ' + self.path, {}, dict(self.headers)))
                self.say(b'', 204)
        self.deny, self.casa, self.meses, self.nuvem, self.cheio = False, [], {}, {}, False
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), H)
        self.url = 'http://127.0.0.1:%d' % self.server.server_port
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        os.environ.update(GAMBITO_CHESSCOM=self.url, GAMBITO_LICHESS=self.url, GAMBITO_EXPLORADOR=self.url, GAMBITO_BASES=self.url + '/broadcast/')


def partidas():
    """Bases: baixar, cancelar, importar, explorar, procurar e excluir. Conta: entrar, atualizar e sair."""
    fake = FalsoLichess()
    app, url = serve()
    p = Page(url)
    p.until(READY)
    check([a for a in fake.asked], [], 'abrir o programa não acessa a internet')
    done = "!task&&!$('stopTask')"
    p.click('database')
    p.until("view==='partidas'")
    p.shot('partidas-vazio')
    p.click('showCatalog')
    p.until("$('catalog').querySelectorAll('[data-month]').length===2")
    # Cancelar no meio do download não deixa resto.
    p.js("$('catalog').querySelector('[data-month=\"2026-10\"]').click()")
    p.until("task?.fase==='Baixando'&&task.feito>200000", 10)
    p.shot('partidas-baixando')
    p.click('stopTask')
    p.until("view&&!task&&!!$('showCatalog')")
    check([f.name for f in Path(DADOS.name).rglob('*') if f.is_file() and not f.name.startswith('estudo.sqlite')], [], 'nada fica pela metade')
    p.click('showCatalog')
    p.until("!!$('catalog').querySelector('[data-month]')")
    p.js("$('catalog').querySelector('[data-month=\"2026-11\"]').click()")
    p.until("baseList.length===1&&" + done, 15)
    check((p.js('baseList[0].total'), p.js('baseList[0].nome')), (900, 'Torneios · nov 2026'), 'partida ilegal e outra modalidade ficam de fora')
    # Arquivo do usuário, em Latin-1 e sem compactação.
    p.js("""(()=>{const t='[Event "S\\xe3o Paulo"]\\n[White "Jo\\xe3o"]\\n[Black "Z"]\\n[Result "1-0"]\\n\\n1. e4 c6 2. d4 1-0\\n',d=new DataTransfer();
      d.items.add(new File([Uint8Array.from(t,c=>c.charCodeAt(0))],'Clube São João.pgn'));$('baseFile').files=d.files;$('baseFile').onchange()})()""")
    p.until("baseList.length===2&&" + done, 15)
    check(sorted(p.js('baseList.map(b=>b.id)')), ['clube-sao-joao', 'torneios-2026-11'])
    p.shot('partidas')
    # Procurar sem acento e abrir.
    p.js("searchBase(baseList.find(b=>b.id==='clube-sao-joao'))")
    p.until("$('foundCount')?.textContent==='1 partida encontrada.'")
    p.js("$('find').value='joao';$('find').oninput()")
    p.until("$('foundCount').textContent==='1 partida encontrada.'")
    # A busca anterior ainda está no prazo de espera. Ela não pode aparecer na janela nova.
    p.js("$('find').value='jo';$('find').oninput();searchBase(baseList.find(b=>b.id==='torneios-2026-11'))")
    p.until("!!$('moreGames')")
    time.sleep(.4)
    check(p.js("$('foundCount').textContent"), '900 partidas encontradas.')
    p.js("$('moreGames').click()")
    p.until("$('found').querySelectorAll('[data-game]').length===120")
    p.until("!!$('peek').querySelector('.sq')")
    p.shot('procurar')
    p.key('Escape')
    check(p.js('view'), '', 'Esc volta ao tabuleiro')
    # O que foi jogado na posição. Clicar num lance joga, clicar numa partida abre no mesmo ponto.
    p.js("setup(start,['e4'])")
    p.click('explore')
    p.until("$('exBody').querySelectorAll('[data-play]').length===3")
    check(p.js("[...$('exBody').querySelectorAll('[data-play]')].map(b=>b.dataset.play+' '+b.querySelector('small').textContent).sort()"), ['c7c5 300', 'c7c6 1', 'e7e5 300'])
    p.shot('explorador')
    p.js("$('exBody').querySelector('[data-play=c7c5]').click()")
    p.until("$('exBody').querySelectorAll('[data-play]').length===1&&$('exBody').querySelector('[data-play]').dataset.play==='g1f3'")
    p.js("$('exBody').querySelector('[data-game]').click()")
    p.until("path.length===9")
    check((p.js('at'), p.js('path[1].evalTag'), p.js('path[1].clk')), (2, '0.3', '0:03:00'), 'partida aberta na mesma posição, com avaliação e relógio')
    # Passar depressa pelos lances só consulta onde parou.
    p.js("window.pedidos=0;const f=fetch;window.fetch=(u,o)=>{if(u==='/dados')pedidos++;return f(u,o)};explored.clear();exShown='';for(let i=0;i<9;i++)nav(i)")
    p.until("explored.size===1")
    check(p.js('pedidos'), 1, 'uma consulta')
    # Fonte da internet: só depois de escolhida. O roque do Lichess vira o roque comum.
    check([a[0] for a in fake.asked if a[0] == '/masters'], [])
    p.js("readGame('1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 4. Ba4 Nf6 *');$('exSource').value='masters';$('exSource').onchange()")
    p.until("$('exBody').querySelector('[data-play]')?.dataset.play==='e1g1'")
    p.js("$('exBody').querySelector('[data-game]').click()")
    p.until("path.length===10&&at===8")
    # Conta: a recusa volta com aviso, a entrada guarda a autorização só no arquivo protegido.
    fake.deny = True
    p.click('database')
    p.until("!!$('login')")
    p.click('login')
    p.until("typeof baseList==='object'&&view==='partidas'&&$('baseErr')?.textContent.includes('recusada')", 10)
    check(p.js('location.search'), '', 'código fora do endereço')
    fake.deny = False
    p.click('login')
    p.until("typeof account==='object'&&account?.nome==='Aluno_X'&&!!$('syncMine')", 10)
    time.sleep(.3)
    p.shot('partidas-conta')
    # Jogadores do Lichess: por faixa, e a da própria pessoa sai do rating da conta.
    p.js("hidePage();setup(start,[]);cfg.explorer=true;$('exSource').value='lichess';$('exSource').onchange()")
    p.until("$('exBody').querySelector('[data-play]')?.dataset.play==='e2e4'&&!$('exLevel').hidden")
    faixas = lambda: [a[1].get('ratings') for a in fake.asked if a[0] == '/lichess']
    check((faixas(), p.js("$('exLevel').options[0].textContent"), p.js("$('exLevel').value")), ([None], 'Meu nível: 1400 a 1599', ''), 'todos os níveis no começo')
    p.js("$('exLevel').value='meu';$('exLevel').onchange()")
    Page.wait(lambda: faixas() == [None, '1400'], 5, 'faixa pedida')
    p.js("$('exLevel').value='2000,2200,2500';$('exLevel').onchange()")
    Page.wait(lambda: faixas()[-1] == '2000,2200,2500', 5, 'outra faixa')
    p.shot('v46-nivel')
    check(p.js("$('exLevel').getBoundingClientRect().right<=$('explorer').getBoundingClientRect().right"), True, 'cabe na coluna')
    p.js("$('exSource').value='todas';$('exSource').onchange();$('explore').click()")
    check(p.js("$('exLevel').hidden"), True)
    p.click('database')
    p.until("!!$('syncMine')")
    saved = Path(DADOS.name, 'conta.json')
    check((oct(saved.stat().st_mode & 0o777), p.js("document.documentElement.innerHTML.includes('teste-sem-valor')")), ('0o600', False), 'autorização protegida')
    check(p.js("fetch('/lichess?code=x&state=errado',{redirect:'manual'}).then(r=>r.type)"), 'opaqueredirect')
    check(json.loads(saved.read_text())['nome'], 'Aluno_X', 'volta forjada não troca a conta')
    p.click('syncMine')
    p.until("baseList.some(b=>b.id==='lichess-aluno_x'&&b.total===3)&&" + done, 15)
    p.click('syncMine')
    p.until("baseList.some(b=>b.id==='lichess-aluno_x'&&b.total===4)&&" + done, 15)
    asks = [a for a in fake.asked if a[0].startswith('/api/games/user/') and a[1]['perfType'] != 'crazyhouse']
    check((asks[0][1]['max'], 'since' in asks[1][1], asks[1][2].get('Authorization')), ('1000', True, 'Bearer teste-sem-valor'), 'só o que falta')
    p.js("searchBase(baseList.find(b=>b.id==='lichess-aluno_x'))")
    p.until("!!$('found').querySelector('[data-game]')")
    # Partidas da própria pessoa: a linha traz cor, resultado e ritmo, e os filtros se somam.
    check(p.js("[...$('found').querySelectorAll('[data-game]')].map(b=>b.querySelector('.pip').title+'|'+!!b.querySelector('.pawnDot.b')).sort().join()"), ','.join(['Derrota|true'] + ['Vitória|true'] * 3))
    p.js("$('pageBody').querySelector('[data-filter=derrotas]').click()")
    p.until("$('foundCount').textContent.startsWith('1 partida')")
    p.js("$('pageBody').querySelector('[data-filter=vitorias]').click()")
    p.until("$('foundCount').textContent.startsWith('3 partidas')")
    p.js("$('pageBody').querySelector('[data-filter=brancas]').click()")
    p.until("$('foundCount').textContent==='Nenhuma partida encontrada.'&&$('peek').hidden")
    p.js("for(const f of ['brancas','vitorias'])$('pageBody').querySelector('[data-filter='+f+']').click()")
    p.until("$('found').querySelectorAll('[data-game]').length===4")
    p.js("$('found').querySelector('[data-game]').click()")
    p.until("!view")
    check(p.js('flip'), True, 'tabuleiro do lado do jogador')
    p.click('database')
    p.until("!!$('player')")
    p.js("$('player').value='ninguem';$('playerForm').requestSubmit()")
    p.until("$('baseErr')?.textContent.includes('Confira o nome')", 10)
    p.click('logout')
    p.until("!!$('login')")
    check((saved.exists(), any(a[0] == 'DELETE /api/token' for a in fake.asked)), (False, True), 'saída cancela a autorização')
    p.js("confirm=()=>true;$('pageBody').querySelector('[data-drop=\"0\"]').click()")
    p.until('baseList.length===2')
    return p


def prontas():
    """Análises prontas do Lichess: só com a escolha da pessoa, sem a conta, e nunca durante uma partida."""
    fake = FalsoLichess()
    fake.nuvem = {'rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq': [dict(moves='e7e5 g1f3', cp=22), dict(moves='c7c6 d2d4', cp=27), dict(moves='c7c5 g1f3', cp=32), dict(moves='e7e6', cp=40), dict(moves='g7g6', cp=50)],
        'r1bqkbnr/1ppp1ppp/p1n5/4p3/B3P3/5N2/PPPP1PPP/RNBQK2R b KQkq': [dict(moves='g8f6 e1h1 f8e7', cp=15)],
        '6k1/5ppp/8/8/8/8/5PPP/R5K1 w -': [dict(moves='a1a8', mate=1)], '6k1/5ppp/8/8/8/8/5PPP/r5K1 w -': [dict(moves='g1h1', cp=5)]}
    app, url = serve()
    p = Page(url)
    p.until(READY)
    idas = lambda: [a for a in fake.asked if a[0] == '/api/cloud-eval']
    p.js("cfg.n=3;cfg.ms=1500;setup(start,['e4'])")
    time.sleep(1)
    check(idas(), [], 'desligada, nada sai')
    p.js("toggleCloud()")
    p.until("$('depth').textContent.startsWith('Lichess · 60')")
    check((p.js('rows.length'), p.js('rows[0].pv[0]'), p.js('rows[0].score'), p.js("$('lines').querySelector('.line b').textContent")), (3, 'e7e5', -22, '+0,22'), 'a nota é a das brancas')
    check([k for k in idas()[0][2] if k.lower() == 'authorization'], [], 'vai sem a conta')
    p.shot('v46-pronta')
    # O motor daqui termina mais raso: a análise mais funda fica, e as reticências somem.
    p.until("$('depth').textContent==='Lichess · 60'", 6)
    n = len(idas())
    p.js("nav(0);nav(1)")
    p.until("$('depth').textContent.startsWith('Lichess')")
    time.sleep(.5)
    check(len([a for a in idas() if '4P3' in a[1]['fen']]), 1, 'a mesma posição não é pedida de novo')
    # Uma posição que ele não tem, ou com menos linhas do que as pedidas, fica com o motor daqui.
    p.js("setup(start,['e4','e5','Nf3','Nc6','Bb5','a6','Ba4'])")
    p.until("rows.length===3&&$('depth').textContent.startsWith('Prof.')")
    time.sleep(.6)
    check(p.js("$('depth').textContent.startsWith('Prof.')"), True)
    p.js("cfg.n=1;think()")
    p.until("$('depth').textContent.startsWith('Lichess')")
    check(p.js("rows[0].pv.join(' ')"), 'g8f6 e1g1 f8e7', 'roque comum')
    p.js("setup('6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1')")
    p.until("rows[0]?.score>29990")
    check(p.js("$('lines').querySelector('.line b').textContent"), 'M1')
    # Excesso de consultas: descansa, sem aviso nem erro.
    fake.cheio = True
    n = len(idas())
    p.js("setup(start,['d4'])");time.sleep(.6);p.js("setup(start,['c4'])");time.sleep(.6)
    check(len(idas()), n + 1, 'uma recusa basta')
    check(p.js("ask('nuvem',{fen:start,n:1}).then(d=>d.pausa)"), True)
    fake.cheio = False
    # Durante uma partida contra outra pessoa, o programa recusa.
    import jogar, lichess
    lichess.descanso, solta = 0, jogar.mesa.travado
    jogar.mesa.travado = lambda: True
    n = len(idas())
    check(p.js("ask('nuvem',{fen:start,n:1}).catch(e=>e.message)")[:7], 'Durante', 'recusada')
    check(len(idas()), n, 'nada sai durante a partida')
    jogar.mesa.travado = solta
    # Preferências.
    p.click('settings')
    p.until("!!$('cloudKind')")
    time.sleep(.6)
    check(p.js("$('cloudKind').value"), '1')
    p.shot('v46-preferencias')
    check(p.js("[...$('dialogBody').querySelectorAll('.seg')].filter(s=>s.scrollWidth>s.clientWidth+1).map(s=>s.textContent)"), [], 'nenhuma opção sai da caixa')
    p.cdp('Emulation.setDeviceMetricsOverride', width=390, height=844, deviceScaleFactor=1, mobile=False)
    time.sleep(.4)
    p.shot('v46-preferencias-390')
    check(p.js("[...$('dialogBody').querySelectorAll('.seg')].filter(s=>s.scrollWidth>s.clientWidth+1).map(s=>s.textContent)"), [], 'nem na tela estreita')
    p.cdp('Emulation.setDeviceMetricsOverride', width=1360, height=813, deviceScaleFactor=1, mobile=False)
    p.js("choose('cloudKind',0);$('apply').click()")
    check((p.js('cfg.cloud'), p.js("menuTree().flatMap(x=>x[1]).find(x=>x?.t==='Análises prontas do Lichess').on")), (False, False))
    return p


def avisos_lichess():
    """Suspensão, outra partida em curso, desafios que não dá para jogar aqui e o registro local, sem nomes nem conversa."""
    fake = FalsaMesa()
    Path(DADOS.name, 'conta.json').write_text(json.dumps(dict(token='teste-sem-valor', nome='Aluno_X', ratings=[], jogar=True)))
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.js("openLobby()")
    p.until("!!$('findGame')&&room?.ligada")
    check(p.js("[...document.querySelectorAll('[data-for=livePace]')].map(b=>b.textContent).join()"), '5 + 5,8 + 0,10 + 0,10 + 5,15 + 10,20 + 0,30 + 0,30 + 20')
    p.js("choose('livePace',1)")
    p.shot('v46-sala')
    for motivo, texto in (('Banned from playing for 35 minutes. Reason: Too many aborts, unplayed games, or rage quits.', 'por mais 35 min.'), ('Banned from playing for 4300 minutes. Reason: x', 'por mais 3 dias.'),
            ('You are already playing Fulano_Secreto', 'já tem uma partida em andamento no Lichess'), ('Missing scope: board:play', 'Autorize de novo')):
        fake.barra = motivo
        p.click('findGame')
        p.until("$('lobbyErr').textContent.includes(%s)" % json.dumps(texto))
    p.shot('v46-suspensa')
    fake.barra = ''
    # Correspondência e variantes aparecem, com o caminho para o site e o botão de recusar.
    desafio = lambda i, **k: fake.tell(type='challenge', challenge=dict(dict(id=i, challenger=dict(id='fulano_secreto', name='Fulano_Secreto'), variant=dict(key='standard', name='Standard'), rated=False,
        speed='correspondence', timeControl=dict(type='correspondence', daysPerTurn=3), color='random'), **k), compat=dict(board=True, bot=False))
    desafio('carta001')
    p.until("$('lobbyNews').textContent.includes('3 dias por lance')")
    check((p.js("$('lobbyNews').querySelectorAll('[data-accept]').length"), p.js("$('lobbyNews').querySelector('a').href")), (0, 'https://lichess.org/carta001'))
    p.shot('v46-desafio')
    p.cdp('Emulation.setDeviceMetricsOverride', width=390, height=844, deviceScaleFactor=1, mobile=False)
    time.sleep(.4)
    p.shot('v46-desafio-390')
    p.cdp('Emulation.setDeviceMetricsOverride', width=1360, height=813, deviceScaleFactor=1, mobile=False)
    check(p.js("act('responder',{id:'carta001',aceitar:true}).catch(e=>e.message)"), 'Este tipo de partida só abre no site do Lichess.')
    p.js("$('lobbyNews').querySelector('[data-decline]').click()")
    p.until("!room.desafios.length")
    p.js('closeModal()')
    # Com a sala fechada, o desafio avisa uma vez.
    desafio('atomica1', variant=dict(key='atomic', name='Atomic'), timeControl=dict(type='clock', show='5+3'))
    p.until("$('toast').textContent.includes('Fulano_Secreto desafiou você')")
    p.click('toastGo')
    p.until("$('lobbyNews')?.textContent.includes('Atomic · 5+3')")
    p.js('closeModal()')
    # Uma partida com conversa e saída, para ver o que fica no registro.
    p.js("openLobby()")
    p.until("!!$('findGame')")
    p.click('findGame')
    Page.wait(lambda: fake.seeking, 5, 'procura')
    check([a[1] for a in fake.asked if a[0] == 'POST /api/board/seek'][-1]['time'], '8')
    fake.begin('segredo1', 'white')
    p.until("live&&room.jogo?.pronta", 10)
    p.play('e2e4')
    Page.wait(lambda: fake.game['moves'], 5, 'lance')
    fake.dizer('Rival', 'mensagem particular')
    time.sleep(.4)
    fake.sumir(90)
    p.until("$('liveWait')&&!$('liveWait').hidden")
    fake.end('resign', 'white')
    p.until("live?.over", 10)
    time.sleep(.5)
    f = Path(DADOS.name, 'lichess-partidas.log')
    t = f.read_text()
    check(oct(f.stat().st_mode & 0o777), '0o600')
    check([x for x in ('segredo1', 'Rival', 'rival', 'Aluno', 'aluno', 'Secreto', 'secreto', 'particular', 'teste-sem-valor', 'carta001') if x in t], [], 'nada pessoal no registro')
    check([x for x in ('"pedido":"move/e2e4","resposta":"ok"', '"claimWinInSeconds":90', '"status":"resign"', 'anned from playing for 35', '"daysPerTurn":3', '"ultimo":"e2e4"', '"pedido":"procura"') if x not in t], [], 'o que serve para entender está lá')
    p.js('health()')
    p.until("$('dialogBody').textContent.includes('lichess-partidas.log')")
    return p


def motores():
    """Motores: baixar, recusar arquivo trocado, cancelar, indicar, analisar com outro e disputar com cores trocadas."""
    import hashlib, io, tarfile, gambito
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    # Motor de verdade com outro nome, dentro de um pacote como os publicados.
    script = ("#!/bin/sh\n'%s' | sed -u 's/^id name .*/id name Motor Teste 1/'\n" % gambito.ENGINE).encode()
    pack = io.BytesIO()
    with tarfile.open(fileobj=pack, mode='w:gz') as t:
        for name, data in (('x/LEIA', b'nada'), ('x/motor-linux', script)):
            i = tarfile.TarInfo(name)
            i.size = len(data)
            t.addfile(i, io.BytesIO(data))
    pack, junk = pack.getvalue(), b'#!/bin/sh\necho oi\n'
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):pass
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            if self.path != '/lento':return self.wfile.write(pack if self.path == '/bom' else junk)
            try:
                for _ in range(300):
                    self.wfile.write(bytes(131072))
                    time.sleep(.05)
            except OSError:pass
    web = ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    sha, at = lambda b: hashlib.sha256(b).hexdigest(), 'http://127.0.0.1:%d' % web.server_port
    row = lambda i, nome, path, h, n: dict(id=i, nome=nome, nota='Para o teste.', licenca='MIT', tamanho=n, precisa=[], url=at + path, sha=h, dentro='x/motor-linux')
    catalog = Path(DADOS.name, 'catalogo.json')
    catalog.write_text(json.dumps([row('bom', 'Motor Teste', '/bom', sha(pack), len(pack)), row('trocado', 'Motor Trocado', '/bom', '0' * 64, len(pack)),
        row('falso', 'Motor Falso', '/falso', sha(junk), len(junk)), row('lento', 'Motor Lento', '/lento', '0' * 64, 40000000)]))
    os.environ['GAMBITO_CATALOGO'] = str(catalog)
    app, url = serve()
    p = Page(url)
    p.until(READY)
    get = lambda i: p.js("$('dialogBody').querySelector('[data-get=%s]').click()" % i)
    left = lambda: [f.name for f in Path(DADOS.name).iterdir() if f.name.startswith('baixando')]
    p.click('engineName')
    p.until("$('modal').open&&$('dialogBody').querySelectorAll('[data-get]').length===4")
    p.shot('motores')
    for i, text in (('trocado', 'não confere'), ('falso', 'não respondeu como um motor')):
        get(i)
        p.until("!task&&$('baseErr')?.textContent.includes(%r)" % text, 20)
        check((left(), p.js("motorList.some(m=>m.origem==='baixado')")), ([], False), i)
    get('lento')
    p.until("task?.feito>200000", 10)
    p.shot('motor-baixando')
    p.click('stopTask')
    p.until("!task&&$('dialogBody').querySelectorAll('[data-get]').length===4")
    Page.wait(lambda: not left(), 5, 'cancelar não deixa resto')
    p.until("$('modal').open&&!$('stopTask')")
    time.sleep(.3)
    get('bom')
    p.until("motorList.some(m=>m.id==='bom')&&$('dialogBody').querySelectorAll('[data-get]').length===3", 20)
    # Caminho indicado pelo usuário.
    for f, text in (('/nao/existe', 'Não há um arquivo'), ('/etc/passwd', 'não está marcado como executável'), ('/bin/true', 'não respondeu')):
        p.js("$('motorPath').value=%r;$('motorForm').requestSubmit()" % f)
        p.until("$('baseErr').textContent.includes(%r)" % text)
    # Analisar com o motor baixado e voltar.
    p.js("$('dialogBody').querySelectorAll('[data-use]')[motorList.findIndex(m=>m.id==='bom')].click()")
    p.until("cfg.engine==='bom'&&$('dialogBody').querySelector('[aria-pressed=true]')?.parentElement.textContent.includes('Motor Teste')")
    p.shot('motor-instalado')
    p.click('close')
    p.until(READY + "&&$('engineName').textContent==='Motor Teste 1'")
    check(p.js(COHERENT), 'ok')
    p.js("remember();location.reload()")
    time.sleep(.5)
    p.until("typeof base==='string'&&" + READY + "&&$('engineName').textContent==='Motor Teste 1'")
    # O adversário com níveis continua no motor padrão, mesmo com outro na análise.
    p.js("setup(start,[],{mode:'play',human:'b',power:false,level:3})")
    p.until('at===1', 8)
    check(p.js("motorNames['']").startswith('Stockfish'), True)
    # Motor que some no meio do uso: a análise volta ao padrão sem parar.
    p.js("ask('remover',{id:'bom'})")
    time.sleep(.2)
    p.js("recentAnalysis.clear();seen=new WeakMap();setup(start,['e4'])")
    p.until(READY + "&&!cfg.engine&&native")
    p.js('openMotors()')
    p.until("$('modal').open&&!!$('dialogBody').querySelector('[data-get=bom]')")
    get('bom')
    p.until("motorList.some(m=>m.id==='bom')&&!task", 20)
    p.shot('motores-dois')
    # Disputa em duas partidas, escolhida na tela. A abertura se repete e as cores trocam.
    p.click('toDuel')
    p.until("!$('duelists').hidden&&[...$('engB').options].some(o=>o.value==='bom')")
    p.js("choose('games',1);$('engW').value='';$('engB').value='bom';$('moveSecs').value='0.1';$('watchDelay').value='0'")
    p.shot('duelo-novo')
    p.js("$('begin').scrollIntoView()")
    p.click('begin')
    p.until('duel&&series?.n===1&&at>9', 15)
    p.shot('duelo')
    first = p.js("({w:path[0].headers.White,b:path[0].headers.Black,m:path.slice(1,7).map(n=>n.m).join()})")
    check((first['w'].startswith('Stockfish'), first['b']), (True, 'Motor Teste 1'), 'nomes no PGN')
    check(p.js("$('top').textContent.includes('Motor Teste 1')||$('bottom').textContent.includes('Motor Teste 1')"), True)
    check(len(app.outras), 1, 'dois motores abertos ao mesmo tempo')
    # Pausar e continuar mantém os motores.
    p.click('duel')
    check(p.js('[!!duel,pausedDuel,!!series]'), [False, True, True])
    p.click('duel')
    check(p.js("duel.spec.engines"), {'w': '', 'b': 'bom'})
    # Vantagem decisiva nos dois motores encerra a partida.
    p.js("haltDuel();for(let i=Math.max(0,at-6);i<at;i++)path[i].ev=1500;startDuel(pausedSpec,true)")
    p.until("series.n===2&&!!duel", 10)
    check(p.js("series.score"), [1, 0], 'vitória das brancas')
    second = p.js("({w:path[0].headers.White,b:path[0].headers.Black,m:path.slice(1,7).map(n=>n.m).join()})")
    check((second['w'], second['b'], second['m']), (first['b'], first['w'], first['m']), 'cores trocadas, mesma abertura')
    p.until('at>8', 10)
    p.js("haltDuel();for(let i=Math.max(0,at-6);i<at;i++)path[i].ev=1500;startDuel(pausedSpec,true)")
    p.until("series.done", 10)
    check((p.js('series.score'), p.js("$('duelBar').hidden"), p.js("$('overBar').hidden")), ([1, 1], True, True), 'placar por motor')
    p.until("baseList.find(b=>b.id==='duelos')?.total===2")
    p.shot('duelo-fim')
    p.click('matchGames')
    p.until("view==='partidas'&&$('found').children.length===2")
    p.js("$('found').children[0].click()")
    p.until("!view&&path[0].headers.Termination==='adjudication'")
    check((p.js('!!series'), p.js("['1-0','0-1'].includes(path[0].headers.Result)")), (False, True))
    return p


def erros():
    """Treino dos próprios erros: examinar partidas baixadas, treinar, repetir em outro dia e voltar ao estudo."""
    import bases
    from contextlib import closing
    # O segundo jogo já traz a avaliação do Lichess. No primeiro, o motor confere tudo.
    a = ('[Event "Paris"]\n[Site "https://lichess.org/aaaaaaaa"]\n[Date "2026.12.01"]\n[White "Morphy"]\n[Black "Aluno"]\n[Result "1-0"]\n\n1. e4 e5 2. Nf3 d6 3. d4 Bg4 4. dxe5 Bxf3 5. Qxf3 dxe5 '
         '6. Bc4 Nf6 7. Qb3 Qe7 8. Nc3 c6 9. Bg5 b5 10. Nxb5 cxb5 11. Bxb5+ Nbd7 12. O-O-O Rd8 13. Rxd7 Rxd7 14. Rd1 Qe6 15. Bxd7+ Nxd7 16. Qb8+ Nxb8 17. Rd8# 1-0\n\n')
    b = ('[Event "Casual"]\n[Site "https://lichess.org/bbbbbbbb"]\n[Date "2026.12.02"]\n[White "Aluno"]\n[Black "Rival"]\n[Result "0-1"]\n\n1. e4 { [%eval 0.2] } e5 { [%eval 0.2] } 2. Bc4 { [%eval 0.1] } Nc6 { [%eval 0.1] } '
         '3. Nf3 { [%eval 0.1] } Nd4 { [%eval 0.4] } 4. Nxe5 { [%eval -1.5] } Qg5 { [%eval -1.5] } 5. Nxf7 { [%eval -5.0] } Qxg2 { [%eval -5.0] } 6. Rf1 { [%eval -9.0] } Qxe4+ { [%eval -9.0] } 7. Be2 { [%eval #-1] } Nf3# 0-1\n\n')
    # Aqui a dama é entregue. Qualquer motor, com qualquer tempo, aponta o erro.
    c = ('[Event "Rapida"]\n[Site "https://lichess.org/cccccccc"]\n[Date "2026.12.03"]\n[White "Aluno"]\n[Black "Outro"]\n[Result "0-1"]\n\n1. e4 e5 2. Qh5 Nc6 3. Qxf7+ Kxf7 4. d3 Nf6 5. Nf3 d6 0-1\n\n')
    f = bases.pasta() / 'bases' / 'lichess-aluno.sqlite'
    f.parent.mkdir()
    with closing(bases.abrir(f, True)) as con:
        check(bases.importar(con, (a + b + c).encode().splitlines(True)), (3, 0))
        con.executemany('INSERT OR REPLACE INTO sobre VALUES(?,?)', [('nome', 'Partidas de Aluno'), ('jogador', 'Aluno')])
        con.commit()
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.js("setup(start,['d4','d5','c4'],{gameName:'Meu estudo'})")
    study = p.js('pgn()')
    p.click('training')
    p.until("!!$('errorsFind')")
    p.shot('erros-inicio')
    p.click('errorsFind')
    p.until("!!task?.fase")
    p.click('pageClose')
    # O exame segue com a página fechada e não atrapalha a análise.
    p.until(READY)
    p.until("!task&&$('toast').textContent.includes('encontrado')", 45)
    p.click('training')
    p.until("!!$('errorsGo')")
    check((p.js('errorsLeft'), p.js("!!$('errorsFind')")), (0, False), 'todas examinadas')
    total = p.js('errorList.length')
    check(p.js("errorList.some(e=>e.id===2&&e.lances.at(-1)==='e5f7')&&errorList.some(e=>e.id===3&&e.lances.at(-1)==='h5f7')"), True, 'erros conhecidos encontrados')
    check(p.js("errorList.every(e=>e.melhor[0]!==e.lances.at(-1)&&new Chess(e.inicial).turn()==='w')"), True)
    p.shot('erros-prontos')
    p.click('errorsGo')
    check((p.js('deck.list.length'), p.js("$('drillBar').hidden"), p.js("get('session').gameName")), (total, False, 'Meu estudo'))
    p.shot('erro-treino')
    p.key('ArrowLeft')
    check(p.js('!!deck'), True, 'setas não tiram do treino')
    # De primeira: volta em alguns dias. Depois de errar: volta amanhã.
    p.play(p.js('path[at].best[0]')[:4])
    p.js("$('modal').open&&$('promq')?.click()")
    check(p.js('drill.state'), 'done')
    p.until("!!errorList.find(e=>e.cartao?.reps)")
    p.shot('erro-acerto')
    good = p.js("deck.list[0].cartao.scheduled_days")
    p.click('drillNext')
    p.play(p.js('path[drill.list[0]].m')[:4])
    check((p.js('drill.state'), p.js('drill.missed')), ('find', True))
    p.click('drillShow')
    check((p.js("deck.list[1].cartao.scheduled_days") < good, p.js("$('drillText').textContent.includes('Volta amanhã')")), (True, True), 'errou, volta antes')
    p.click('drillEnd')
    check((p.js('!!deck'), p.js('gameName'), p.js('pgn()') == study, p.js('power')), (False, 'Meu estudo', True, True), 'estudo de volta')
    time.sleep(.3)
    # O calendário fica na base. Hoje restam só os não vistos, e amanhã volta o que foi errado.
    p.js('loadErrors()')
    check(p.js('[dueToday(errorList).length,errorList.filter(e=>e.cartao).length]'), [total - 2, 2])
    check(p.js("dueToday(errorList,new Date(Date.now()+864e5))[0].cartao.lapses+dueToday(errorList,new Date(Date.now()+864e5))[0].cartao.reps"), 1)
    # Não repetir tira a posição do treino. Ver partida abre o jogo inteiro no lance.
    p.js('startDeck(errorList)')
    p.click('drillDrop')
    check(p.js('deck.k'), 1)
    p.click('drillShow')
    ply, game = p.js('deck.list[deck.k].lance+1'), p.js('deck.list[deck.k].id')
    p.shot('erro-resposta')
    p.click('drillOpen')
    p.until("!deck&&path[0].headers?.Event==='%s'&&at===%d" % ({1: 'Paris', 2: 'Casual', 3: 'Rapida'}[game], ply))
    check(p.js("get('recent',[]).some(s=>s.gameName==='Meu estudo')"), True, 'estudo em Recentes')
    p.js('loadErrors()')
    check(p.js('errorList.filter(e=>e.cartao?.fora).length'), 1)
    return p


def finais():
    """Finais básicos contra o motor, tabela de finais, símbolo do Gambito e menu com janela aberta."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    pedidos = []
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):pass
        def do_GET(self):
            pedidos.append(self.path)
            corpo = json.dumps(dict(category='win', dtm=17, moves=[dict(uci='e1e7', category='loss', dtm=-16), dict(uci='a1a2', category='draw', dtm=0)])).encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(corpo)
    web = ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    os.environ['GAMBITO_FINAIS'] = 'http://127.0.0.1:%d' % web.server_port
    app, url = serve()
    p = Page(url)
    p.until(READY)
    # As 192 posições: legais, na vez do aluno e nas quatro versões espelhadas.
    check(p.js("""endings.map(e=>e.list.length).join()+'|'+endings.flatMap(e=>e.list.flatMap(([f])=>[[0,0],[1,0],[0,1],[1,1]].map(([m,s])=>{
        const t=turned(f,m,s),b=new Chess();try{checkFen(t)}catch(x){return t}return b.load(t)&&b.moves().length&&!b.game_over()&&b.turn()===(s?'b':'w')?'':t}))).filter(Boolean).slice(0,3).join()"""), ','.join(['16'] * 12) + '|', 'posições')
    p.js("setup(start,['e4','e5','Nf3'],{gameName:'Meu estudo'})")
    p.until(READY)
    home = p.js('JSON.stringify(path[0])')
    p.click('training')
    p.until("view==='treino'&&$('endings').querySelectorAll('article').length===12&&!!$('repAdd')")
    p.shot('finais')
    p.click('end0')
    p.until("ending?.id==='dama'&&!$('endingBar').hidden")
    check(p.js("[mode,power,g.turn()===human,$('lines').querySelectorAll('.line').length,$('training').classList.contains('active'),$('save').disabled,$('trainHere').disabled,$('duel').disabled]"),
          ['play', False, True, 0, True, True, True, True])
    p.shot('final-treino')
    # O estudo aberto não vai para o disco trocado pelo exercício.
    check(p.js("get('session').gameName"), 'Meu estudo')
    # O aluno joga com o próprio motor até o mate. O adversário é o motor de verdade.
    p.js("Math.random=()=>.9;startEnding('dama')")
    p.js("""window.solo=()=>new Promise(done=>{const e=ending;let turn=-1;const step=()=>{if(ending!==e||e.done)return done([!!e.done,e.ok,e.text,e.helped,at]);
        if(g.turn()===human&&!ended&&turn!==at){turn=at;request(g.fen(),180,1,d=>{if(d.done&&at===turn)move(obj(d.lines[0].pv[0]))})}setTimeout(step,25)};step()})""")
    r = p.js('solo()')
    check((r[0], r[1], r[2].startswith('Mate! Final ganho em'), r[3]), (True, True, True, False), 'mate de dama')
    check((p.js("get('finais').dama.length"), p.js("$('overBar').hidden"), p.js("$('endingNext').textContent")), (1, True, 'Próxima posição'))
    p.shot('final-ganho')
    k = p.js('ending.k')
    p.click('endingNext')
    p.until('!ending.done&&at===0')
    check(p.js('ending.k') != k, True, 'posição seguinte')
    # Deixar escapar: entrega a dama. O aviso vem com a resposta do motor e voltar o lance o desfaz.
    p.js("ending.fen='8/8/8/3k4/8/8/1Q6/K7 w - - 0 1';startEnding('dama',true)")
    p.play('b2d4')
    p.until("at===2&&!!ending.slip||!!ending.done")
    check(p.js("ending.helped"), True)
    p.js("startEnding('dama',true)")
    p.play('b2b7')
    p.until("at===2")
    check(p.js("[!!ending.slip,ending.helped]"), [False, False])
    p.click('endingBack')
    check(p.js('at'), 0)
    p.play('b2d4')
    p.until("ending.helped")
    p.click('endingRetry')
    p.until("at===0&&!ending.helped&&path.length===1")
    p.click('endingHint')
    p.until("ending.text.startsWith('Um bom lance é')&&!!$('arrows').innerHTML", 5)
    check(p.js('ending.helped'), True)
    # Segurar o empate com o rei na frente do peão.
    p.js("startEnding('peao-defesa')")
    check(p.js("$('endingTitle').textContent.includes('Segure o empate')"), True)
    r = p.js('solo()')
    check((r[0], r[1]), (True, True), 'defesa: ' + r[2])
    # Analisar leva o final para o estudo livre. O estudo de antes fica nos recentes.
    p.click('endingStudy')
    p.until("!ending&&mode==='analysis'&&power&&gameName.startsWith('Final')")
    check(p.js("get('recent').some(s=>s.gameName==='Meu estudo')"), True)
    # Encerrar devolve o estudo como estava.
    p.js("replace(get('recent').find(s=>s.gameName==='Meu estudo'));startEnding('torre')")
    p.click('endingEnd')
    p.until("!ending&&gameName==='Meu estudo'&&at===3")
    check(p.js('JSON.stringify(path[0].kids[0].m)'), json.dumps(json.loads(home)['kids'][0]['m']))
    # Tabela de finais: só consulta o site quando a pessoa pede.
    p.js("setup('3k4/8/8/8/8/8/8/K3R3 w - - 0 1');cfg.source='todas';if(!cfg.explorer)$('explore').click()")
    p.until("!!$('seeTable')||!!$('getBases')")
    p.until("!!$('seeTable')")
    check(pedidos, [])
    p.click('seeTable')
    p.until("$('exBody').textContent.includes('Brancas vencem, mate em 9')")
    check(('Te7' in p.js("$('exBody').textContent"), 'Vence, mate em 8' in p.js("$('exBody').textContent"), 'Empata' in p.js("$('exBody').textContent"), len(pedidos)), (True, True, True, 1))
    p.shot('tabela-de-finais')
    p.js("setup(start,['e4','c5','Nf3'],{gameName:'Siciliana de teste'})")
    time.sleep(.6)
    check(len(pedidos), 1, 'sem consulta fora dos finais')
    # O símbolo leva ao tabuleiro novo, inclusive com uma janela ou uma página aberta por cima.
    p.click('library')
    p.until("view==='estudos'")
    p.click('settings')
    p.until("$('modal').open")
    x, y = p.js("(()=>{const r=$('home').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
    p.press(x, y)
    p.until("!$('modal').open&&!view&&base===start&&path.length===1&&mode==='analysis'&&power")
    check((p.js("get('recent')[0].gameName"), p.js("$('toast').textContent.startsWith('Tabuleiro novo')")), ('Siciliana de teste', True))
    p.until(READY)
    p.shot('inicio')
    for setting in ("setup(start,[],{mode:'play',human:'w',power:false,level:1,timing:{type:'clock',w:60000,b:60000,winc:0,binc:0}})", "train();$('p0').click()",
                    "startEnding('dama')", "setup();startDuel({type:'move',ms:100,delay:0})", "$('home').click()"):
        p.js(setting)
        time.sleep(.1)
        p.click('home')
        p.until("mode==='analysis'&&power&&!puzzle&&!ending&&!duel&&!matchClock&&base===start&&path.length===1", 5)
    # Durante um treino da posição, o símbolo passa antes pela comparação de tentativas.
    p.js("setup(start,['e4']);startTrial('b',{type:'none'},3)")
    p.click('home')
    p.until("$('modal').open&&!!$('endTrial')")
    p.js("$('endTrial').click()")
    p.click('home')
    p.until("base===start&&path.length===1&&!trial")
    p.until(READY)
    check(p.js('native'), True, 'o motor não caiu em nenhum momento')
    return p


def maia():
    """Maia: baixar em níveis, jogar contra ela, voltar depois de recarregar, treinar, disputar, falhar e apagar. Usa um motor de verdade no lugar da rede."""
    import hashlib, io, tarfile, gambito
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    pack = io.BytesIO()
    with tarfile.open(fileobj=pack, mode='w:gz') as t:
        i = tarfile.TarInfo('lc0/1/lc0')
        i.size = 4
        t.addfile(i, io.BytesIO(b'nada'))
    pack = pack.getvalue()
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):pass
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(pack if self.path == '/a' else b'rede')
    web = ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    sha, at = lambda b: hashlib.sha256(b).hexdigest(), 'http://127.0.0.1:%d' % web.server_port
    niveis = [1100, 1500, 1900]
    catalog = Path(DADOS.name, 'catalogo.json')
    catalog.write_text(json.dumps([dict(id='maia', nome='Maia', nota='Para o teste.', licenca='GPL-3.0', tamanho=len(pack), precisa=[], url=at, niveis=niveis, forca=0,
        comando="#!/bin/sh\n'%s' | sed -u 's/^id name .*/id name Lc0/'\n" % gambito.ENGINE,
        partes=[dict(url=at + '/a', sha=sha(pack), leva={'lc0/*/lc0': 'lc0'}), dict(url=at + '/b', sha=sha(b'rede'), guarda='maia-1500.pb.gz')])]))
    os.environ['GAMBITO_CATALOGO'] = str(catalog)
    app, url = serve()
    p = Page(url)
    p.until(READY)
    # Sem ela instalada, a partida leva ao download.
    p.js("newGame()")
    p.until("!!$('skillKind')")
    p.js("$('skillKind').value='1';$('skillKind').onchange()")
    p.until("!$('skillGet').hidden&&$('skillMaia').hidden&&$('skill').parentElement.hidden")
    p.shot('maia-baixar')
    p.click('skillLoad')
    p.until("!!$('dialogBody').querySelector('[data-get=maia]')")
    p.js("$('dialogBody').querySelector('[data-get=maia]').click()")
    p.until("humans().length===3&&!!$('playMaia')&&!$('dialogBody').querySelector('[data-get=maia]')", 20)
    check(p.js("[...$('dialogBody').querySelectorAll('[data-use]')].some(b=>b.parentElement.textContent.includes('Maia'))"), False, 'não é oferecida para análise')
    p.shot('maia-instalada')
    p.click('playMaia')
    p.until("!!$('skillMaia')&&!$('skillMaia').hidden&&$('skillKind').value==='1'")
    p.js("$('skillRating').value='maia-1100'")
    p.shot('maia-partida')
    p.click('begin')
    p.until("mode==='play'&&rival==='maia-1100'")
    p.js("move({from:'e2',to:'e4'})")
    p.until("path.length===3&&g.turn()==='w'", 10)
    check(p.js("document.body.textContent.includes('Maia 1100')"), True, 'nome do adversário')
    p.shot('maia-jogando')
    p.js("remember();location.reload()")
    time.sleep(.5)
    p.until("typeof rival==='string'&&rival==='maia-1100'&&path.length===3")
    p.until("$('pauseClock').textContent.includes('Retomar')")
    p.click('pauseClock')
    p.js("move(g.moves({verbose:true})[0])")
    p.until("path.length===5&&g.turn()==='w'", 10)
    # Treino da posição.
    p.js("startTrial(g.turn(),{type:'none'},3,'maia-1900')")
    p.until("!!trial&&rival==='maia-1900'")
    p.js("move(g.moves({verbose:true})[0])")
    p.until("g.turn()==='w'&&path.length>1", 10)
    # Disputa entre dois níveis.
    p.js("setup();startDuel({type:'fixed',ms:300,delay:0,engines:{w:'maia-1100',b:'maia-1900'}})")
    p.until("path.length>8", 20)
    check(p.js("[path[0].headers?.White,path[0].headers?.Black]"), ['Maia 1100', 'Maia 1900'], 'nomes na disputa')
    p.js("setup(start,[],{mode:'analysis'})")
    p.until(READY)
    check(p.js(COHERENT), 'ok', 'análise volta ao motor padrão')
    # Apagada no meio, o motor padrão assume a partida.
    p.js("window.confirm=()=>true;openMotors()")
    p.until("!!$('dropMaia')")
    p.click('dropMaia')
    p.until("!$('dropMaia')&&!humans().length&&!!$('dialogBody').querySelector('[data-get=maia]')")
    check(Path(DADOS.name, 'motores', 'maia').exists(), False, 'apagou a pasta')
    p.click('close')
    p.js("setup(start,[],{mode:'play',human:'w',power:false,level:3,rival:'maia-1500'});move({from:'d2',to:'d4'})")
    p.until("path.length===3&&rival===''", 15)
    check(p.errors, [], 'erros')
    p.close()
    app.fechar()
    web.shutdown()


def ajustes():
    """Ajustes do motor: ler opções, aplicar, recusar valor ruim, restaurar. Tabelas de finais."""
    import hashlib, motores, uci
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    tabelas_ = {'KPvK.rtbw': bytes(range(200)) * 9, 'KPvK.rtbz': b'z' * 700, 'KQvK.rtbw': b'q' * 900}
    ruim = [True]
    class H(BaseHTTPRequestHandler):
        def log_message(self, *x):pass
        def do_GET(self):
            nome = self.path.rsplit('/', 1)[1]
            corpo = tabelas_[nome]
            if nome == 'KQvK.rtbw' and ruim[0]:corpo = b'x' * 900
            self.send_response(200)
            self.end_headers()
            self.wfile.write(corpo)
    web = ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    raiz, sha = 'http://127.0.0.1:%d/' % web.server_port, lambda x: hashlib.sha256(x).hexdigest()
    Path(DADOS.name, 'catalogo.json').write_text('[]')
    Path(DADOS.name, 'lista.json').write_text(json.dumps({n: [len(v), sha(v)] for n, v in tabelas_.items()}))
    os.environ.update(GAMBITO_CATALOGO=str(Path(DADOS.name, 'catalogo.json')), GAMBITO_SYZYGY=raiz, GAMBITO_SYZYGY_LISTA=str(Path(DADOS.name, 'lista.json')))
    enviado, manda = [], uci.Engine._send
    uci.Engine._send = lambda self, m: (enviado.append(m), manda(self, m))[1]
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.click('engineName')
    p.until("$('modal').open&&!!$('dialogBody').querySelector('[data-tune]')&&!!$('getTables')")
    # Tabelas: arquivo trocado é recusado, o que já chegou fica, e a segunda tentativa completa.
    p.js("$('getTables').click()")
    p.until("!task&&$('baseErr')?.textContent.includes('não confere')", 15)
    check(motores.de_tabelas(), {}, 'tabela incompleta não é usada')
    ruim[0] = False
    p.js("$('getTables').click()")
    p.until("!task&&!!$('dropTables')", 15)
    check(sorted(f.name for f in Path(DADOS.name, 'finais').iterdir()), ['KPvK.rtbw', 'KPvK.rtbz', 'KQvK.rtbw', 'pronta'])
    p.shot('motores-com-tabelas')
    enviado.clear()
    p.js("freshAnalysis();think()")
    p.until("lastDone===true")
    check('setoption name SyzygyPath value ' + str(Path(DADOS.name, 'finais')) in enviado, True, 'motor recebe as tabelas')
    # Tela de ajustes com as opções que o motor declara.
    p.js("$('dialogBody').querySelectorAll('[data-tune]')[motorList.findIndex(m=>m.principal)].click()")
    p.until("!!$('saveTune')", 15)
    p.shot('ajustes-motor')
    texto = p.js("$('tuneForm').textContent")
    check(('Threads' in texto, 'Hash' in texto, 'MultiPV' in texto, 'Skill Level' in texto, 'Clear Hash' in texto), (True, True, False, False, False))
    campo = lambda nome: "[...$('tuneForm').querySelectorAll('label')].find(l=>l.textContent.includes(%r)).querySelector('input,select')" % nome
    p.js(campo('Hash') + ".value='999999999'")
    p.js("$('saveTune').click()")
    check('use um número de' in p.js("$('baseErr').textContent"), True)
    p.js(campo('Hash') + ".value='64';" + campo('Threads') + ".value='1'")
    enviado.clear()
    p.click('saveTune')
    p.until("motorList.find(m=>m.principal)?.ajustes===2&&$('dialogBody').textContent.includes('2 ajustes seus')", 25)
    p.click('close')
    p.until("lastDone===true")
    check(('setoption name Hash value 64' in enviado, 'setoption name Threads value 1' in enviado), (True, True), 'valores enviados')
    n = len(enviado)
    p.js("go(0)")
    p.until("lastDone===true")
    check([m for m in enviado[n:] if m == 'uci'], [], 'não reabre o motor à toa')
    # Direto no programa local: nomes desconhecidos, tipos trocados e quebra de linha não passam.
    principal = p.js("motorList.find(m=>m.principal).id")
    for ruins in ({'Nada': 1}, {'Hash': '64'}, {'Hash': 0}, {'SyzygyPath': 'a\nquit'}, {'Hash': True}):
        try:motores.ajustar(principal, ruins)
        except ValueError:continue
        raise AssertionError('aceitou %r' % ruins)
    p.js("openMotors()")
    p.until("$('modal').open&&!!$('dialogBody').querySelector('[data-tune]')")
    p.js("tuneMotor(motorList.find(m=>m.principal))")
    p.until("!!$('resetTune')", 15)
    p.click('resetTune')
    p.click('saveTune')
    p.until("motorList.find(m=>m.principal)?.ajustes===0&&!!$('dropTables')", 25)
    p.js("window.confirm=()=>true;$('dropTables').click()")
    p.until("!!$('getTables')")
    check(Path(DADOS.name, 'finais').exists(), False)
    return p


def encerrar():
    """O iniciador leva o motor junto ao sair, por qualquer sinal comum."""
    # Em segundo plano ou com nohup, o teste herdaria do terminal a ordem de ignorar estes sinais.
    code = "import sys,signal;signal.signal(2,signal.default_int_handler);signal.signal(1,signal.SIG_DFL);sys.path.insert(0,%r);import gambito as a;H=a.Servidor\n" \
           "a.Servidor=lambda x,h:H(('127.0.0.1',0),h)\n" \
           "a.analyse('4k3/8/8/8/8/8/8/R3K3 w - - 0 1',100,1,-1);print(a.session.process.pid,flush=True);a.main()" % str(ROOT)
    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        q = subprocess.Popen([sys.executable, '-B', '-c', code, '--sem-navegador'], stdout=subprocess.PIPE, text=True)
        pid = int(q.stdout.readline())
        q.stdout.readline()
        time.sleep(.2)
        q.send_signal(sig)
        try:q.wait(timeout=8)
        finally:q.kill()
        q.stdout.close()
        Page.wait(lambda: not Path('/proc/%d' % pid).exists(), 5, 'motor vivo após ' + sig.name)


class FalsaMesa:
    """Imita a API de tabuleiro do Lichess: conta, procura, desafios e uma partida por vez."""
    def __init__(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        from urllib.parse import parse_qs, urlsplit
        self.cond, self.events, self.asked, self.game, self.seeking, self.refuse, self.cut = threading.Condition(), [], [], None, 0, False, 0
        self.streams = 0
        self.chat, self.mudo, self.desafio, self.vencido, self.ditas, self.enviadas = [], False, None, False, [], 0
        self.variante = 'standard'
        # surdo: responde que sim e não faz nada. fora: o adversário já perdeu o prazo.
        self.surdo = self.fora = False
        self.barra = ''
        # Presença do adversário depois do fim, e as partidas que a conta já publicou.
        self.rival, self.publicadas = dict(online=True), []
        me = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):pass
            def say(self, body, code=200, **head):
                body = body if isinstance(body, bytes) else json.dumps(body).encode()
                self.send_response(code)
                for k, v in head.items():self.send_header(k, v)
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            def flow(self, source):
                """Manda linhas até a fonte acabar. Linha vazia serve para notar que o outro lado saiu."""
                self.send_response(200)
                self.end_headers()
                try:
                    for x in source:
                        self.wfile.write((json.dumps(x) if x else '').encode() + b'\n')
                        self.wfile.flush()
                except OSError:pass
            def do_GET(self):
                u = urlsplit(self.path)
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                me.asked.append((u.path, q))
                if u.path == '/oauth':return self.say(b'', 303, Location=q['redirect_uri'] + '?code=cod1&state=' + q['state'])
                if u.path == '/api/account':return self.say(dict(username='Aluno_X', perfs={}))
                if u.path.endswith('/chat'):return self.say(me.chat)
                if u.path == '/api/users/status':return self.say([dict(id=q['ids'], name='Rival', **me.rival)])
                if u.path.startswith('/api/user/'):return self.say(dict(perfs=dict(rapid=dict(games=len(me.publicadas)))))
                if u.path.startswith('/api/games/user/'):return self.say(('' if q.get('perfType') == 'crazyhouse' else ''.join(me.publicadas)).encode())
                if u.path == '/api/stream/event':
                    def run():
                        i = len(me.events)
                        if me.game and me.game['status'] == 'started':yield me.start()
                        while True:
                            with me.cond:
                                me.cond.wait_for(lambda: len(me.events) > i, .2)
                                new, i = me.events[i:], len(me.events)
                            yield from new or [None]
                    return self.flow(run())
                if u.path.startswith('/api/board/game/stream/'):
                    def run():
                        g, cut, me.streams = me.game, me.cut, me.streams + 1
                        seen = g['n']
                        yield dict(type='gameFull', id=g['id'], variant=dict(key=me.variante), rated=True, createdAt=1798000000000, white=g['white'], black=g['black'], initialFen='startpos',
                            clock=dict(initial=600000, increment=0), state=me.state())
                        while g['status'] == 'started' and me.cut == cut:
                            with me.cond:me.cond.wait_for(lambda: g['n'] != seen or me.cut != cut, .2)
                            if me.cut != cut:return
                            if g['n'] == seen:yield None
                            else:
                                seen = g['n']
                                yield g.pop('extra', None) or me.state()
                    return self.flow(run())
                self.say(b'', 404)
            def do_POST(self):
                q = {k: v[0] for k, v in parse_qs(self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode()).items()}
                me.asked.append(('POST ' + self.path, q))
                if self.path == '/api/token':return self.say(dict(access_token='teste-sem-valor'))
                if self.path == '/api/board/seek' and me.barra:return self.say(dict(error=me.barra), 403)
                if self.path == '/api/board/seek':
                    def run():
                        me.seeking += 1
                        try:
                            while not me.game:
                                time.sleep(.05)
                                yield None
                        finally:me.seeking -= 1
                    return self.flow(run())
                if self.path == '/api/challenge/ai':
                    novo = 'bbbbbbbb' if q['color'] == 'black' else 'aaaaaaaa'
                    me.begin(novo, 'black' if q['color'] == 'black' else 'white', dict(aiLevel=int(q['level'])))
                    return self.say(dict(id=novo), 201)
                if self.path == '/api/challenge/ninguem':return self.say(dict(error='No such user: ninguem'), 404)
                if self.path == '/api/challenge/rival':
                    # O desafio fica de pé enquanto a conexão durar, até a resposta.
                    d = me.desafio = dict(id='desaf%03d' % len(me.asked), cor=q['color'], resposta='')
                    def run():
                        yield dict(id=d['id'], status='created')
                        while not d['resposta']:
                            time.sleep(.05)
                            yield None
                        yield dict(done=d['resposta'])
                    return self.flow(run())
                if self.path.endswith('/chat'):
                    # Como o Lichess: responde que sim mesmo quando descarta, lembra por conta e não por partida.
                    import jogar
                    ditas, t = me.ditas, q['text']
                    me.enviadas += 1
                    if not me.mudo and (t in jogar.LIVRES or not any(jogar.parecidas(t, x) for x in ditas[:2])):
                        ditas.insert(0, t)
                        me.dizer('Aluno_X', t)
                    return self.say(dict(ok=True))
                if self.path.endswith('/accept') and me.vencido:return self.say(dict(error='No such challenge'), 404)
                if self.path.endswith('/accept'):
                    me.begin(self.path.split('/')[3], 'black')
                    return self.say(dict(ok=True))
                if self.path.startswith('/api/board/game/'):
                    g, what = me.game, self.path.split('/', 5)[5]
                    if me.refuse:return self.say(dict(error='Not your turn, or game already over'), 400)
                    if what.startswith('move/'):me.move(what[5:])
                    elif what == 'resign':me.end('resign', 'white' if g['mine'] == 'black' else 'black')
                    elif what == 'abort':me.end('aborted')
                    elif what == 'draw/yes' and g.get('offer'):me.end('draw')
                    elif what in ('draw/yes', 'takeback/yes') and not me.surdo:
                        g['pedi'] = what.split('/')[0]
                        me.change()
                    elif what == 'takeback/no':
                        g['pedi'] = ''
                        me.change()
                    elif what.startswith('claim'):
                        # Como lá: só na vez do adversário e com o prazo vencido.
                        if (len(g['moves']) % 2 == 0) == (g['mine'] == 'white') or not me.fora:return self.say(dict(error='This is not the time to claim victory'), 400)
                        me.end('timeout', g['mine'] if what == 'claim-victory' else '')
                    elif what == 'draw/no':
                        g['offer'] = False
                        me.change()
                    return self.say(dict(ok=True))
                self.say(dict(ok=True))
            def do_DELETE(self):
                me.asked.append(('DELETE ' + self.path, {}))
                self.say(b'', 204)
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), H)
        self.url = 'http://127.0.0.1:%d' % self.server.server_port
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        os.environ['GAMBITO_LICHESS'] = self.url

    def change(self):
        with self.cond:
            self.game['n'] += 1
            self.cond.notify_all()

    def dizer(self, quem, texto, sala='player'):
        if sala == 'player':self.chat.append(dict(user=quem, text=texto))
        if self.game['status'] == 'started':
            while 'extra' in self.game:time.sleep(.01)
            self.game['extra'] = dict(type='chatLine', room=sala, username=quem, text=texto)
            self.change()

    def pedir(self, ident='revan001', **k):
        """O adversário aperta Revanche no site: chega aqui como um desafio que cita a partida anterior."""
        self.tell(type='challenge', compat=dict(board=True), challenge=dict(dict(id=ident, challenger=dict(id='rival', name='Rival', rating=1523), variant=dict(key=self.variante), rated=True, speed='rapid',
            timeControl=dict(type='clock', show='10+0'), color='white', finalColor='white', rematchOf=self.game['id']), **k))

    def tell(self, **e):
        with self.cond:
            self.events.append(e)
            self.cond.notify_all()

    def start(self, kind='gameStart', **k):
        g = self.game
        return dict(type=kind, game=dict(gameId=g['id'], fullId=g['id'] + 'zzzz', color=g['mine'], speed='rapid', compat=dict(bot=False, board=True), variant=dict(key=self.variante), opponent=dict(id='rival', username='Rival'), **k))

    def begin(self, ident, mine, foe=None):
        eu, foe = dict(id='aluno_x', name='Aluno_X', rating=1500), foe or dict(id='rival', name='Rival', rating=1523)
        self.game = dict(id=ident, mine=mine, white=eu if mine == 'white' else foe, black=foe if mine == 'white' else eu, moves=[], w=600000, b=600000, status='started', n=0)
        self.tell(**self.start())

    def state(self):
        g = self.game
        other = 'b' if g['mine'] == 'white' else 'w'
        meu = g['mine'][0]
        return dict(type='gameState', moves=' '.join(g['moves']), wtime=g['w'], btime=g['b'], winc=0, binc=0, status=g['status'], **{meu + k: True for k in ('draw', 'takeback') if g.get('pedi') == k}, **(dict(expiration=g['prazo']) if g.get('prazo') and len(g['moves']) < 2 else {}), **(dict(winner=g['winner']) if g.get('winner') else {}), **({other + 'draw': True} if g.get('offer') else {}))

    def move(self, m):
        g = self.game
        g['w' if len(g['moves']) % 2 == 0 else 'b'] -= 4000
        g['moves'].append(m)
        g['pedi'] = ''
        self.change()

    def sumir(self, falta=None):
        while 'extra' in self.game:time.sleep(.01)
        self.fora = falta == 0
        self.game['extra'] = dict(type='opponentGone', gone=False) if falta is None else dict(type='opponentGone', gone=True, claimWinInSeconds=falta)
        self.change()

    def end(self, status, winner=''):
        self.game.update(status=status, winner=winner)
        self.change()
        # O Lichess manda a variação do rating por outro caminho, e ela pode chegar depois do fim.
        late = self.start('gameFinish', ratingDiff=7)
        threading.Timer(.6, lambda: self.tell(**late)).start()


def revanche():
    """Lichess: conversa durante e depois da partida, revanche pedida, recusada, desistida, recebida, vencida e combinada."""
    fake = FalsaMesa()
    import lichess, jogar
    app, url = serve()
    app.publicar(url[7:-1])
    p = Page(url, (1360, 900))
    p.until(READY)
    p.click('play')
    p.click('toLichess')
    p.until("!!$('allowPlay')")
    p.click('allowPlay')
    p.until("typeof account==='object'&&!!$('findGame')&&room?.ligada", 15)
    fake.chat = [dict(user='lichess', text='Takeback sent'), dict(user='lichess', text='Seja gentil no chat'), dict(user='Rival', text='antes de conectar')]
    p.click('findGame')
    Page.wait(lambda: fake.seeking == 1, 5, 'procura no ar')
    fake.begin('jogo0001', 'black')
    p.until("liveOn()&&human==='b'&&$('chatLines').children.length===2", 10)
    linhas = "[...$('chatLines').children].map(x=>x.className+' '+x.textContent)"
    check(p.js(linhas), ['site Seja gentil no chat', 'rival Rival antes de conectar'])
    # O que o outro escreve é texto. Conversa de quem assiste não entra.
    p.js("window.toques=0;{const s=sound;sound=(k,...a)=>{if(k==='talk')toques++;return s(k,...a)}}")
    fake.dizer('Rival', '<img src=x onerror="window.furou=1"> https://golpe.example/')
    p.until("$('chatLines').children.length===3")
    check(p.js("[window.furou??null,$('chatLines').querySelectorAll('img,a').length,toques]"), [None, 0, 1])
    fake.dizer('Alguem', 'cochicho', 'spectator')
    # Frase pronta e texto escrito. As letras digitadas não viram atalhos.
    p.js("$('chatQuick').querySelector('button').click()")
    p.until("$('chatLines').children.length===4")
    check(p.js(linhas)[-1], 'eu Você Hello')
    check(p.js("[...$('chatQuick').children].some(b=>b.textContent==='Hello')"), False, 'frase usada sai')
    p.js("$('chatText').focus()")
    virado = p.js('flip')
    for c in 'fxt bah':p.cdp('Input.dispatchKeyEvent', type='keyDown', key=c, text=c)
    p.shot('v21-conversa')
    check(p.js("[$('chatText').value,flip,view,$('modal').open]"), ['fxt bah', virado, None, False] if p.js('view') is None else ['fxt bah', virado, p.js('view'), False])
    p.js("$('chatForm').requestSubmit()")
    p.until("$('chatLines').children.length===5&&$('chatText').value===''")
    # O Lichess às vezes aceita e não publica: a pessoa fica sabendo e o texto volta.
    fake.mudo = True
    p.js("$('chatText').value='perdida';$('chatForm').requestSubmit()")
    p.until("$('chatErr').textContent.includes('Tente pelo site')&&$('chatErr').querySelector('a')?.href==='https://lichess.org/jogo0001'", 10)
    p.shot('v462-recusada')
    check(p.js("[$('chatText').value,$('chatLines').children.length]"), ['perdida', 5])
    fake.mudo = False
    p.js("$('chatText').value='';$('chatMute').click()")
    check(p.js("[$('chat').classList.contains('quiet'),$('chatForm').offsetHeight,JSON.parse(localStorage.getItem('gambito1.cfg')).chat]"), [True, 0, False])
    n = p.js('toques')
    fake.dizer('Rival', 'sem som')
    p.until("room.jogo.conversa.length===6")
    check(p.js('toques'), n)
    check(p.js("$('chatMute').textContent"), 'Mostrar 1 mensagem nova')
    p.js("$('chatMute').click()")
    fake.move('e2e4')
    p.until("path.length===2")
    p.play('e7e5')
    p.until("path.length===3&&!live.sending")
    try:jogar.mesa.revanche()
    except ValueError:pass
    else:raise AssertionError('revanche no meio da partida')
    fake.end('resign', 'white')
    p.until("live?.over&&!locked&&!$('overBar').hidden&&!$('overRematch').hidden")
    check(p.js("[...$('chatQuick').children].map(b=>b.textContent)[0]"), 'Good game')
    # Depois do fim a conversa vem por leitura.
    fake.dizer('Rival', 'gg')
    p.until("$('chatLines').children.length===7", 9)
    p.js("$('chatQuick').querySelector('button').click()")
    p.until("$('chatLines').children.length===8", 5)
    p.shot('v21-fim-lichess')
    # Pedir: um desafio igual, com as cores trocadas. Recusado, desistido e aceito.
    p.click('overRematch')
    p.until("room.revanche?.de==='sua'&&!$('rematchBar').hidden&&$('overRematch').hidden")
    Page.wait(lambda: fake.desafio, 5, 'desafio')
    check(next(a[1] for a in fake.asked if a[0] == 'POST /api/challenge/rival'), {'clock.limit': '600', 'clock.increment': '0', 'color': 'white', 'rated': 'true', 'keepAliveStream': 'true'})
    p.shot('v21-revanche-pedida')
    fake.desafio['resposta'] = 'declined'
    p.until("!room.revanche&&$('overNews').textContent.includes('não quis')&&!$('overRematch').hidden")
    fake.desafio = None
    p.click('overRematch')
    Page.wait(lambda: fake.desafio, 5, 'desafio')
    p.until("room.revanche?.de==='sua'")
    time.sleep(.3)
    p.click('rematchNo')
    p.until("!room.revanche&&!room.busca")
    Page.wait(lambda: any(a[0] == 'POST /api/challenge/%s/cancel' % fake.desafio['id'] for a in fake.asked), 5, 'desafio retirado')
    # O adversário pede. A pessoa já está na análise, e o aviso continua lá. Recusar.
    fake.pedir()
    p.until("room.revanche?.de==='dele'")
    check(p.js("[$('rematchTitle').textContent,$('rematchText').textContent]"), ['Rival quer revanche', '10+0 · valendo rating · você de pretas'])
    p.shot('v21-revanche-recebida')
    cabe = "(()=>{const m=$('moves').getBoundingClientRect(),c=$('controls').getBoundingClientRect(),f=$('chatForm').getBoundingClientRect();return m.bottom<=c.top+1&&m.height>=78&&f.bottom<=m.top+1})()"
    check(p.js(cabe), True, 'nada se sobrepõe')
    p.cdp('Emulation.setDeviceMetricsOverride', width=1100, height=720, deviceScaleFactor=1, mobile=False)
    time.sleep(.3)
    p.shot('v21-revanche-baixa')
    check(p.js(cabe), True, 'nada se sobrepõe em janela baixa')
    p.cdp('Emulation.setDeviceMetricsOverride', width=1360, height=900, deviceScaleFactor=1, mobile=False)
    p.click('overStart')
    p.until("!live&&mode==='analysis'&&at===0")
    # Os dois conversaram: a conversa segue aberta ao lado da análise, sem cobrir a notação.
    check(p.js("[$('rematchBar').hidden,$('chat').hidden,$('overBar').hidden]"), [False, False, True])
    p.until('rows.length>0', 15)
    junto = "(()=>{const b=e=>$(e).getBoundingClientRect(),m=b('moves'),c=b('controls'),f=b('chatForm');return [m.bottom<=c.top+1,Math.round(m.height),f.bottom<=m.top+1]})()"
    for w, h in ((1100, 720), (1360, 900)):
        p.cdp('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=1, mobile=False)
        time.sleep(.3)
        p.shot('v38-conversa-analise-%d' % h)
        x = p.js(junto)
        check([x[0], x[1] >= 60, x[2]], [True, True, True], 'conversa e análise em %d: %s' % (h, x))
    p.click('rematchNo')
    p.until("$('rematchBar').hidden")
    Page.wait(lambda: any(a[0].endswith('revan001/decline') for a in fake.asked), 5, 'recusa enviada')
    # Desistiu de pedir.
    fake.pedir('revan002')
    p.until("!$('rematchBar').hidden")
    fake.tell(type='challengeCanceled', challenge=dict(id='revan002'))
    p.until("$('rematchBar').hidden")
    # Venceu: o Lichess não conhece mais o pedido.
    fake.pedir('revan003')
    p.until("!$('rematchBar').hidden")
    fake.vencido = True
    p.click('rematchYes')
    p.until("$('rematchBar').hidden&&!room.busca")
    fake.vencido = False
    # Aceitar abre a partida nova, com a conversa limpa.
    fake.pedir('revan004')
    p.until("!$('rematchBar').hidden")
    fake.chat = []
    p.click('rematchYes')
    p.until("liveOn()&&live.id==='revan004'&&$('rematchBar').hidden", 10)
    check(p.js("[path.length,$('chatLines').children.length]"), [1, 0])
    fake.move('d2d4')
    p.until('path.length===2')
    p.play('d7d5')
    p.until("path.length===3&&!live.sending")
    fake.end('mate', 'white')
    p.until("live?.over&&!$('overRematch').hidden")
    # Os dois pedem ao mesmo tempo: a partida começa sem mais perguntas.
    p.click('overRematch')
    p.until("room.revanche?.de==='sua'")
    fake.pedir('revan005')
    p.until("liveOn()&&live.id==='revan005'", 10)
    p.click('liveAbort')
    p.until("!live&&!locked&&" + READY, 10)
    # Contra o computador: a revanche começa na hora, de cor trocada, e não há conversa.
    fake.game = None
    p.js("openLobby()")
    p.until("!!$('findGame')")
    p.js("choose('foe',2)")
    p.click('findGame')
    p.until("liveOn()&&human==='w'", 10)
    check(p.js("$('chat').hidden"), True)
    p.play('e2e4')
    p.until("path.length===2&&!live.sending")
    fake.move('e7e5')
    p.until('path.length===3')
    fake.end('resign', 'black')
    p.until("live?.over&&!$('overRematch').hidden")
    n = len(fake.asked)
    p.click('overRematch')
    Page.wait(lambda: any(a[0] == 'POST /api/challenge/ai' and a[1]['color'] == 'black' for a in fake.asked[n:]), 5, 'revanche com o computador')
    p.until("liveOn()&&human==='b'&&flip", 10)
    return p


def fim_lichess():
    """Depois da partida no Lichess: motor, setas e variantes voltam sem botão, a partida entra na base e a presença do adversário aparece."""
    fake = FalsaMesa()
    import jogar, bases
    app, url = serve()
    app.publicar(url[7:-1])
    p = Page(url, (1360, 900))
    p.until(READY)
    p.click('play')
    p.click('toLichess')
    p.until("!!$('allowPlay')")
    p.click('allowPlay')
    p.until("typeof account==='object'&&!!$('findGame')&&room?.ligada", 15)

    def jogar_uma(ident):
        fake.game = None
        p.js("openLobby()")
        p.until("!!$('findGame')")
        p.js("choose('foe',0)")
        n = fake.seeking
        p.click('findGame')
        Page.wait(lambda: fake.seeking > n, 5, 'procura no ar')
        fake.begin(ident, 'black')
        p.until("liveOn()&&live.id===%r&&human==='b'" % ident, 10)
        for a, b in (('e2e4', 'e7e5'), ('g1f3', 'b8c6')):
            n = p.js('path.length')
            fake.move(a)
            p.until('path.length===%d' % (n + 1))
            p.play(b)
            p.until("path.length===%d&&!live.sending" % (n + 2))
        fake.end('resign', 'white')
        p.until("live?.over&&!locked&&!$('overBar').hidden")

    ANALISA = "!live&&mode==='analysis'&&power&&!ended&&rows.length>0&&$('arrows').innerHTML.includes('<')"
    jogar_uma('fim00001')
    p.until("$('overWho').textContent==='Rival está online no Lichess.'")
    p.shot('v37-fim-online')
    # A pessoa só volta um lance: motor e setas chegam, e o aviso da partida continua.
    p.key('ArrowLeft')
    p.until(ANALISA, 15)
    check(p.js("[$('overBar').hidden,$('pastBar').hidden,$('pastRematch').hidden,$('pastWho').dataset.who]"), [True, False, False, 'online'])
    p.shot('v37-analise-depois')
    # Seta desenhada à mão, lance de variante e o último lance, onde a partida foi abandonada.
    p.press(*p.place('d2'), button='right', to=p.place('d4'))
    check(p.js("Object.keys(path[at].drawings||{}).length"), 1, 'seta desenhada')
    p.play('g8f6')
    p.until("path[at].m==='g8f6'&&path[at-1].kids.length===2")
    p.until(ANALISA, 15)
    p.js("chooseBranch(at,path[at-1].kids[0]);nav(path.length-1)")
    p.until(ANALISA, 15)
    # O site demora a publicar. A partida entra sozinha na base, que nem existia.
    fake.publicadas = ['[Event "Rated rapid game"]\n[Site "https://lichess.org/fim00001"]\n[Date "2026.12.20"]\n[White "Rival"]\n[Black "Aluno_X"]\n[Result "1-0"]\n[UTCDate "2026.12.20"]\n[UTCTime "10:00:00"]\n[Variant "Standard"]\n[TimeControl "600+0"]\n\n1. e4 e5 2. Nf3 Nc6 1-0\n\n\n']
    p.until("baseList.some(b=>b.jogador==='Aluno_X'&&b.total===1)", 40)
    check(p.js("!!view"), False, 'nenhuma tela se abre sozinha')
    # Quem estava do outro lado começa outra partida e depois sai.
    fake.rival = dict(online=True, playing=True)
    p.until("$('pastWho').textContent==='Rival já está jogando outra partida.'", 10)
    fake.rival = {}
    p.until("$('pastWho').textContent==='Rival saiu do Lichess.'&&$('pastWho').dataset.who==='fora'", 10)
    p.shot('v37-saiu')
    p.click('pastRematch')
    p.until("room.revanche?.de==='sua'&&$('pastBar').hidden")
    check(p.js("$('rematchText').textContent"), 'Rival saiu do Lichess. Talvez não responda.')
    p.click('rematchNo')
    p.until("!room.revanche&&!$('pastBar').hidden")
    # Ninguém conversou: ela fica recolhida, e volta pelo botão ou quando ele escreve.
    check(p.js("$('chat').hidden"), True)
    p.click('pastChat')
    p.until("!$('chat').hidden&&$('pastChat').hidden")
    # Esconder, depois da partida, vale só para ela.
    p.click('chatMute')
    p.until("$('chat').hidden&&!$('pastChat').hidden&&cfg.chat!==false")
    fake.dizer('Rival', 'gg')
    p.until("!$('chat').hidden&&$('pastChat').hidden&&$('chatLines').children.length===1", 9)
    # Digitar de verdade e enviar com Enter, já na análise. As letras não mexem no tabuleiro.
    p.press(*p.js("(()=>{const r=$('chatText').getBoundingClientRect();return [r.x+20,r.y+r.height/2]})()"))
    antes = p.js('[at,flip]')
    for c in 'foi bom, f x':p.key(c)
    check(p.js("[$('chatText').value,at,flip]"), ['foi bom, f x', *antes])
    p.cdp('Input.dispatchKeyEvent', type='keyDown', key='Enter', code='Enter', windowsVirtualKeyCode=13, text='\r')
    p.until("$('chatLines').children.length===2&&!$('chatText').value")
    # O Lichess recusa a mensagem quase igual à anterior. A tela diz por quê.
    fake.mudo = True
    p.js("$('chatText').value='foi bom, f y';$('chatForm').requestSubmit()")
    n = fake.enviadas
    p.until("$('chatErr').textContent.includes('Quase igual a uma')&&$('chatText').value==='foi bom, f y'", 10)
    check(fake.enviadas, n, 'a mensagem que seria descartada nem sai')
    fake.mudo = False
    # Frase pronta repetida, de outra partida ou não, o Lichess publica.
    for i in (3, 4):
        jogar.mesa.falar('Good game')
        p.until("$('chatLines').children.length===%d" % i, 9)
    # Passado o minuto, a repetida volta a sair.
    jogar.tentou -= 61
    fake.ditas.clear()
    jogar.mesa.falar('foi bom, f y')
    p.until("$('chatLines').children.length===5", 9)
    p.js("$('chatText').value=''")
    # Um aviso atrasado da partida que acabou não trava a análise.
    fake.tell(**fake.start())
    time.sleep(.6)
    check(p.js("locked"), False, 'aviso atrasado')
    # Outra partida, e o botão do motor logo depois do fim.
    fake.chat = []
    jogar_uma('fim00002')
    # Quem estava conversando não perde a conversa ao começar a análise.
    fake.dizer('Rival', 'revanche?')
    p.until("$('chatLines').children.length===1", 9)
    p.click('power')
    check(p.js("[!!past,$('chat').hidden,$('chatLines').children.length]"), [True, False, 1], 'a conversa continua')
    p.until(ANALISA, 15)
    p.click('pastClose')
    p.until("$('pastBar').hidden&&$('chat').hidden")
    # Outra, e uma peça tocada no tabuleiro.
    jogar_uma('fim00003')
    time.sleep(1.4)
    p.play('f1c4')
    p.until("!live&&path[at].m==='f1c4'")
    p.until(ANALISA, 15)
    check(p.errors, [], 'erros')
    return p


def grafico():
    """Gráfico da partida: clique, arrasto, dica, fases, relatório grande, opção de esconder e setas do duelo."""
    app, url = serve()
    p = Page(url, (1360, 900))
    p.until(READY)
    kasparov = ('1. e4 d6 2. d4 Nf6 3. Nc3 g6 4. Be3 Bg7 5. Qd2 c6 6. f3 b5 7. Nge2 Nbd7 8. Bh6 Bxh6 9. Qxh6 Bb7 10. a3 e5 11. O-O-O Qe7 12. Kb1 a6 13. Nc1 O-O-O '
                '14. Nb3 exd4 15. Rxd4 c5 16. Rd1 Nb6 17. g3 Kb8 18. Na5 Ba8 19. Bh3 d5 20. Qf4+ Ka7 21. Rhe1 d4 22. Nd5 Nbxd5 23. exd5 Qd6 24. Rxd4 cxd4 25. Re7+ Kb6 '
                '26. Qxd4+ Kxa5 27. b4+ Ka4 28. Qc3 Qxd5 29. Ra7 Bb7 30. Rxb7 Qc4 31. Qxf6 Kxa3 32. Qxa6+ Kxb4 33. c3+ Kxc3 34. Qa1+ Kd2 35. Qb2+ Kd1 36. Bf1 Rd2 '
                '37. Rd7 Rxd7 38. Bxc4 bxc4 39. Qxh8 Rd3 40. Qa8 c3 41. Qa4+ Ke1 42. f4 f5 43. Kc1 Rd2 44. Qa7 1-0')
    p.js('cfg.ms=400;readGame(%s)' % json.dumps('[White "Kasparov"]\n[Black "Topalov"]\n\n' + kasparov))
    check(p.js("[path.length,$('graph').innerHTML]"), [88, ''], 'sem análise não há gráfico')
    p.click('review')
    p.until("$('chart')?.chart", 10)
    check(p.js("$('chart').classList.contains('still')"), True, 'durante a revisão ele só cresce')
    p.until('!reviewing', 70)
    p.shot('v23-grafico')
    alto = p.js("$('chart').getBoundingClientRect().height")
    check(alto > 150, True, 'gráfico de %s pontos' % alto)
    check(p.js("path.length-1===$('chart').chart.last&&path.every(n=>n.ev!=null)"), True)
    check(p.js("phases().map(f=>f.name)"), ['Abertura', 'Meio-jogo', 'Final'])
    check(p.js("phases().every((f,i,l)=>!i||l[i-1].till===f.from-1)&&phases().at(-1).till===87"), True, 'as fases cobrem a partida')
    onde = lambda i, caixa='chart': p.js("(()=>{const b=$('%s'),r=b.getBoundingClientRect();return [r.left+b.chart.x(%d)*r.width/b.firstChild.viewBox.baseVal.width,r.top+r.height/2]})()" % (caixa, i))
    mover = lambda x, y, b=0: p.cdp('Input.dispatchMouseEvent', type='mouseMoved', x=x, y=y, button='left' if b else 'none', buttons=b)
    # Cada lance da partida é alcançável com um clique exato.
    for i in (1, 2, 47, 48, 86, 87, 0):
        p.press(*onde(i))
        p.until('at===%d' % i)
    # Segurar e arrastar percorre; soltar encerra.
    x, y = onde(20)
    p.cdp('Input.dispatchMouseEvent', type='mousePressed', x=x, y=y, button='left', buttons=1, clickCount=1)
    p.until('at===20')
    for i in range(22, 62, 2):mover(*onde(i), 1)
    p.until('at===60')
    x, y = onde(60)
    p.cdp('Input.dispatchMouseEvent', type='mouseReleased', x=x, y=y, button='left', clickCount=1)
    mover(*onde(47))
    p.until("!$('chartTip').hidden&&$('chartTip').textContent.startsWith('24. Txd4')")
    check(p.js('at'), 60, 'passar o mouse sem apertar não anda')
    p.shot('v23-dica')
    p.js("$('chart').focus()")
    p.key('ArrowRight')
    p.until('at===61')
    check(p.js("$('chart').getAttribute('aria-valuenow')"), '61')
    # Andar pela partida não refaz o desenho.
    check(p.js("(()=>{const s=$('chart').firstChild;nav(30);nav(31);return s===$('chart').firstChild})()"), True)
    # Relatório com o gráfico grande.
    mover(5, 5)
    p.click('chartBig')
    check(p.js("[$('dialogTitle').textContent,!!$('bigChart').chart,document.querySelectorAll('.score .cap~tr').length]"), ['Relatório da partida', True, 3])
    mover(*onde(47, 'bigChart'))
    p.until("$('peekText').textContent.startsWith('24. Txd4')&&$('peekText').textContent.includes('Meio-jogo')")
    check(p.js("(()=>{const d=document.createElement('div');d.innerHTML=miniBoard(boardAt(47),path[47].m);return $('peekBoard').innerHTML===d.innerHTML})()"), True, 'o tabuleiro ao lado mostra a posição apontada')
    p.shot('v23-relatorio')
    check(p.js("$('modal').scrollWidth<=$('modal').clientWidth"), True)
    p.press(*onde(47, 'bigChart'))
    p.until("at===47&&!$('modal').open")
    # Claro, estreito e escondido.
    p.js("cfg.tone=1;theme()")
    p.shot('v23-claro')
    p.js("cfg.tone=0;theme()")
    p.js("menuTree().find(m=>m[0]==='Análise')[1].find(i=>i?.t==='Gráfico da partida').run()")
    check(p.js("$('graph').innerHTML"), '')
    p.js("menuTree().find(m=>m[0]==='Análise')[1].find(i=>i?.t==='Gráfico da partida').run()")
    p.until("$('chart')?.chart")
    # Janela baixa: o desenho acompanha a caixa.
    for w, h in ((1360, 640), (1000, 700), (1360, 900)):
        p.cdp('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=1, mobile=False)
        p.until("(()=>{const c=$('chart'),s=c.firstChild,v=s.viewBox.baseVal;return Math.abs(v.width-c.clientWidth)<2&&Math.abs(v.height-s.getBoundingClientRect().height)<2})()")
    # Setas do duelo: opção própria, sem mexer na da análise.
    p.js("setup(start,['e4','e5']);startDuel({type:'fixed',ms:400,delay:60})")
    p.until("$('arrows').innerHTML.includes('<')&&!$('duelArrows').hidden", 10)
    p.until("$('chart')?.chart", 15)
    p.shot('v23-duelo')
    p.key('a')
    lances = p.js('path.length')
    check(p.js("[$('arrows').innerHTML,cfg.arrows,cfg.duelArrows,!!duel]"), ['', p.js('cfg.arrows'), False, True])
    p.until('path.length>=%d' % (lances + 3), 10)
    check(p.js("[$('arrows').innerHTML,$('duelArrows').textContent]"), ['', 'Sem setas'], 'continuam desligadas nos lances seguintes')
    p.press(*onde(1))
    check(p.js('!!duel'), True, 'clicar no gráfico não interrompe o duelo')
    p.click('duel')
    p.until("!duel&&$('arrows').innerHTML.includes('<')", 10)
    check(p.js("$('duelArrows').hidden"), True)
    check(p.js(COHERENT), 'ok')
    return p


def estudos():
    """Estudos: apagar com desfazer, selecionar vários, e tudo gravado no SQLite, mesmo que o navegador perca os dados."""
    import estudo
    from contextlib import closing
    app, url = serve()
    with closing(estudo.abrir()) as con:con.execute('DELETE FROM tela');con.commit()
    p = Page(url, (1360, 900))
    p.until(READY)
    disco = lambda k: json.loads(estudo.da_tela().get(k, [0, 'null'])[1])
    # Quem já tinha estudos no navegador: eles passam para o disco sozinhos na primeira abertura.
    p.js("""(()=>{const s=n=>({...snapshot(),gameName:'Estudo '+n,currentId:String(n),date:'24/12/2026'});
     localStorage.clear();localStorage.setItem('gambito1.lib',JSON.stringify([1,2,3].map(s)));localStorage.setItem('gambito1.cfg',JSON.stringify({...cfg,n:2,ms:400}))})()""")
    p.cdp('Page.reload')
    p.wait(lambda: [e['gameName'] for e in disco('lib') or []] == ['Estudo 1', 'Estudo 2', 'Estudo 3'] and (disco('cfg') or {}).get('n') == 2, 10, 'passagem para o disco')
    p.until(READY)
    # Apagar os dados do navegador não apaga mais nada.
    p.js('localStorage.clear()')
    p.cdp('Page.reload')
    time.sleep(.5)
    p.until(READY)
    check(p.js("[cfg.n,get('lib').map(s=>s.gameName)]"), [2, ['Estudo 1', 'Estudo 2', 'Estudo 3']])
    # Um a um, com a lixeira à vista e volta para o mesmo lugar.
    p.js("replace(get('lib')[1]);library()")
    check(p.js("getComputedStyle($('del1')).opacity"), '1')
    p.shot('v24-estudos')
    p.click('del1')
    check(p.js("[get('lib').map(s=>s.currentId),currentId,!!$('undoDrop')]"), [['1', '3'], '', True])
    p.shot('v24-apagado')
    p.wait(lambda: len(disco('lib')) == 2, 5, 'apagado também no disco')
    p.click('undoDrop')
    check(p.js("[get('lib').map(s=>s.currentId),currentId,!!$('undoDrop')]"), [['1', '2', '3'], '2', False])
    # O apagado que estava aberto não reaparece em Recentes ao abrir outro.
    p.click('del1')
    p.js("$('open0').onclick()")
    check(p.js("get('recent',[]).length"), 0)
    # Recentes também se apagam, e vários de uma vez.
    p.js("setup(start,['d4','d5']);setup(start,['c4']);setup(start,['Nf3']);library()")
    check(p.js("get('recent',[]).length"), 2)
    p.click('gone0')
    check(p.js("get('recent',[]).length"), 1)
    p.click('pickStart')
    p.click('open0')
    check(p.js("[$('pickDrop').textContent,document.querySelectorAll('.picked').length,view]"), ['Apagar 1', 1, 'estudos'])
    p.click('pickAll')
    p.shot('v24-selecionar')
    check(p.js("$('pickDrop').textContent"), 'Apagar 3')
    p.click('pickDrop')
    check(p.js("[get('lib'),get('recent'),!!$('pickStart')]"), [[], [], False])
    p.click('undoDrop')
    check(p.js("[get('lib').length,get('recent').length]"), [2, 1])
    p.wait(lambda: len(disco('lib')) == 2 and len(disco('recent')) == 1, 5, 'desfazer também no disco')
    # Outra janela gravou enquanto esta estava com a versão antiga: nenhum estudo se perde.
    rev, texto = estudo.da_tela()['lib']
    outro = json.loads(texto) + [dict(json.loads(texto)[0], currentId='99', gameName='De outra janela')]
    check(estudo.guardar_tela('lib', json.dumps(outro), rev), {'versao': rev + 1})
    p.js("put('lib',[{...get('lib')[0],currentId:'100',gameName:'Daqui'},...get('lib')])")
    p.wait(lambda: {e['gameName'] for e in disco('lib')} == {'Daqui', 'Estudo 1', 'Estudo 3', 'De outra janela'}, 5, 'junção das duas janelas')
    # Apagar aqui enquanto outra janela acrescenta: o apagado não volta e o novo não se perde.
    nomes = {'Daqui', 'Estudo 1', 'Estudo 3', 'De outra janela'}
    for numero, novo, some in ((101, 'Passageiro', ''), (102, 'Outra', 'Passageiro')):
        rev, texto = estudo.da_tela()['lib']
        check(estudo.guardar_tela('lib', json.dumps(json.loads(texto) + [dict(json.loads(texto)[0], currentId=str(numero), gameName=novo)]), rev), {'versao': rev + 1})
        p.js("put('lib',get('lib').filter(s=>s.gameName!==%r))" % some)
        p.wait(lambda: {e['gameName'] for e in disco('lib')} == nomes | {novo}, 5, 'exclusão com outra janela gravando')
        p.wait(lambda: p.js("get('lib').length") == 5, 5, 'a tela também recebe')
    p.js("put('lib',get('lib').filter(s=>s.gameName!=='Outra'))")
    p.wait(lambda: {e['gameName'] for e in disco('lib')} == nomes, 5, 'volta ao começo')
    # Disco indisponível: a cópia do navegador segura e é gravada na abertura seguinte.
    guardar, estudo.guardar_tela = estudo.guardar_tela, lambda *a: (_ for _ in ()).throw(OSError('cheio'))
    p.js("put('solved',['teste']);put('lib',get('lib').filter(s=>s.gameName!=='Estudo 1'))")
    p.until("$('toast').textContent.startsWith('Não foi possível gravar no disco')", 5)
    estudo.guardar_tela = guardar
    p.cdp('Page.reload')
    p.wait(lambda: disco('solved') == ['teste'], 8, 'gravação atrasada')
    # O que foi apagado sem conseguir gravar continua apagado.
    p.wait(lambda: {e['gameName'] for e in disco('lib')} == {'Daqui', 'Estudo 3', 'De outra janela'}, 5, 'exclusão atrasada')
    p.until(READY)
    # Texto de estudo com marcação não quebra a página.
    p.js("put('lib',[{...get('lib')[0],gameName:'</script><b>x'}])")
    p.wait(lambda: disco('lib')[0]['gameName'] == '</script><b>x', 5, 'nome estranho')
    p.cdp('Page.reload')
    time.sleep(.5)
    p.until(READY)
    check(p.js("get('lib')[0].gameName"), '</script><b>x')
    check(p.js(COHERENT), 'ok')
    with closing(estudo.abrir()) as con:con.execute('DELETE FROM tela');con.commit()
    return p


def leveza():
    """Andar pela partida analisada, com gráfico, custa uma medição de tela por lance, e a notação acompanha."""
    app, url = serve()
    p = Page(url, (1360, 900))
    p.until(READY)
    p.cdp('Performance.enable')
    p.js("""(()=>{power=false;const b=new Chess(),ms=[];let x=7;while(ms.length<160){const l=b.moves();x=(x*31+11)%997;const m=l[x%l.length];b.move(m);ms.push(m)}
     window.longa=ms;setup(start,ms);path.forEach((n,i)=>{n.ev=Math.round(120*Math.sin(i/9))});render()})()""")
    p.until("!!$('chart')?.size")
    contar = lambda: {m['name']: m['value'] for m in p.cdp('Performance.getMetrics')['metrics']}
    antes = contar()
    p.js("(async()=>{for(let i=100;i>0;i--){go(i);await new Promise(r=>requestAnimationFrame(()=>setTimeout(r,0)))}})()")
    depois = contar()
    for nome in ('LayoutCount', 'RecalcStyleCount'):
        custo = (depois[nome] - antes[nome]) / 100
        check(custo < 1.5, True, '%s por lance: %.2f' % (nome, custo))
    # A peça desliza saindo exatamente do centro da casa de origem, com peças grandes ou pequenas.
    p.js("setup(start,['e4','e5','Nf3']);go(2)")
    for tamanho in (75, 91, 100):
        p.js("cfg.pieceSize=%d;paintLook(document.documentElement,cfg)" % tamanho)
        erro = p.js('''(()=>{go(2);go(3);const meio=r=>[r.x+r.width/2,r.y+r.height/2],casa=s=>$('grid').querySelector('[data-s="'+s+'"]'),svg=casa('f3').querySelector('svg'),a=svg.getAnimations()[0];
         a.pause();a.currentTime=0;const [x,y]=meio(svg.getBoundingClientRect()),[u,v]=meio(casa('g1').getBoundingClientRect());a.finish();return Math.hypot(x-u,y-v)})()''')
        check(erro < 1, True, 'peça de %d%% sai a %.1f px da casa' % (tamanho, erro))
    p.js("setup(start,window.longa);go(100)")
    # O lance atual fica à vista, inclusive indo e voltando depressa.
    visivel = "(()=>{const r=$('moves').querySelector('.active').getBoundingClientRect(),a=$('moves').getBoundingClientRect();return r.top>=a.top-1&&r.bottom<=a.bottom+1})()"
    for n in (150, 3, 80, 160):
        p.js("go(5);go(%d)" % n)
        p.until(visivel, 2)
    p.js('go(0)')
    p.until("$('moves').scrollTop===0", 2)
    time.sleep(.1)
    check(p.js("$('moves').scrollTop"), 0)
    # A janela muda de tamanho e o gráfico acompanha.
    p.js("path.forEach((n,i)=>{n.ev=i%50*9});render()")
    p.until("!!$('chart')?.firstChild")
    p.cdp('Emulation.setDeviceMetricsOverride', width=1000, height=800, deviceScaleFactor=1, mobile=False)
    p.until("Math.abs($('chart').firstChild.viewBox.baseVal.width-$('chart').clientWidth)<=1", 3)
    return p


def memoria():
    """Motores: param de calcular e saem da memória quando ninguém os usa, e voltam sozinhos no próximo uso."""
    import gambito, threading
    app, url = serve()
    threading.Thread(target=gambito.zelar, daemon=True).start()
    p = Page(url, (1360, 900))
    p.until(READY)
    vivos = lambda: [p.pid for p in [e.process for e in [gambito.session, *gambito.outras.values()]] if p and p.poll() is None]
    def gasto(pid):
        a = Path('/proc/%d/stat' % pid).read_text().rsplit(')', 1)[1].split()
        return int(a[11]) + int(a[12])
    check(len(vivos()), 1)
    # Terminado o tempo de análise, o motor aberto não gasta processador.
    p.until('lastDone', 15)
    time.sleep(.4)
    antes = gasto(vivos()[0])
    time.sleep(1.5)
    check(gasto(vivos()[0]) - antes <= 1, True, 'motor parado não calcula')
    # Desligar no meio de uma análise longa interrompe e libera a memória.
    pid = vivos()[0]
    p.js('cfg.ms=120000;go(1)')
    p.until('rows.length>0', 10)
    p.click('power')
    p.wait(lambda: not vivos() and not Path('/proc/%d' % pid).exists(), 9, 'o motor desligado sai da memória')
    p.click('power')
    p.until('rows.length>0', 10)
    p.wait(lambda: len(vivos()) == 1, 5, 'ligar de novo reabre')
    # Partida contra a máquina: o motor fica durante a partida e sai depois dela.
    p.js("cfg.ms=400;setup(start,[],{mode:'play',power:false,human:'w',level:0,timing:{type:'clock',w:300000,b:300000,winc:0,binc:0}})")
    t = time.time()
    p.play('e2e4')
    p.until('at===2', 10)
    check(time.time() - t < 3, True, 'com relógio, o nível Iniciante responde logo')
    time.sleep(6)
    check(len(vivos()), 1, 'durante a partida ele continua pronto')
    p.click('playResign')
    p.click('playResign')
    p.wait(lambda: not vivos(), 9, 'acabou a partida, acabou o motor')
    p.click('overStart')
    p.until(READY, 15)
    # Esquecido aberto: o principal sai depois do prazo, e o próximo lance o traz de volta.
    p.until('lastDone', 15)
    gambito.PARADO = 2
    p.wait(lambda: not vivos(), 8, 'prazo do motor principal')
    gambito.PARADO = 300
    p.js('go(1)')
    p.until(READY, 15)
    check(p.js(COHERENT), 'ok')
    return p


def comandos():
    """Partida contra a máquina: voltar lance, dica, empate recusado e aceito, desistir, resultado no PGN, recarregar e jogar de novo."""
    app, url = serve()
    p = Page(url, (1360, 900))
    p.until(READY)
    novo = "setup(%s,[],{mode:'play',power:false,human:'%s',level:0,flip:%s,timing:%s})"
    relogio = "{type:'clock',w:300000,b:300000,winc:0,binc:0}"
    p.js(novo % ('start', 'w', 'false', relogio))
    check(p.js("['playBack','playHint','playDraw','playResign'].map(i=>$(i).disabled)"), [True, False, True, True])
    p.play('e2e4')
    p.until('at===2', 15)
    p.play('d2d4')
    p.until('at===4', 15)
    check(p.js("[$('playBar').hidden,...['playBack','playHint','playDraw','playResign'].map(i=>$(i).disabled)]"), [False] * 5)
    p.shot('v23-partida')
    # Voltar tira o lance e a resposta, sem deixar rastro no PGN, e o relógio segue.
    p.click('playBack')
    check(p.js("[at,path.length,path[2].kids.length,!!matchClock,ended,g.turn()]"), [2, 3, 0, True, '', 'w'])
    p.play('g1f3')
    p.until('at===4', 15)
    check(p.js("matchClock.left.w<300000&&matchClock.since!=null&&pgn().includes('Nf3')&&!pgn().includes('d4')"), True)
    # Voltar enquanto a máquina ainda pensa tira só o lance da pessoa.
    p.js("level=3;move(g.moves({verbose:true})[0])")
    check(p.js('[at,computer()]'), [5, True])
    p.click('playBack')
    check(p.js("[at,g.turn()]"), [4, 'w'])
    time.sleep(2.6)
    check(p.js('at'), 4, 'a resposta cancelada não chega')
    # Dica em dois tempos.
    p.click('playHint')
    p.until("$('playText').textContent.startsWith('Olhe para esta peça')&&$('arrows').innerHTML.includes('circle')", 10)
    check(p.js("$('arrows').innerHTML.includes('rotate')"), False, 'o primeiro aperto não entrega o lance')
    p.shot('v23-dica-partida')
    p.click('playHint')
    p.until("$('playText').textContent.startsWith('Um bom lance é')&&$('arrows').innerHTML.includes('rotate')", 5)
    # Empate cedo é recusado, com espera para insistir. A nota é fixa: a máquina sorteia a abertura e, se ficar pior, aceita com razão.
    p.js("globalThis.realRequest=request;request=(f,ms,n,done)=>{setTimeout(()=>done({done:true,lines:[{score:20}]}),50);return()=>{}};1")
    p.click('playDraw')
    p.until("$('playText').textContent.startsWith('A máquina recusou')", 10)
    p.js("request=realRequest;1")
    check(p.js("[$('playDraw').disabled,ended]"), [True, ''])
    # Desistir pede confirmação.
    p.click('playResign')
    check(p.js("[ended,$('playResign').textContent]"), ['', 'Confirmar?'])
    p.click('playResign')
    check(p.js("[ended,$('playBar').hidden,$('overBar').hidden,$('overTitle').textContent,matchClock.since]"),
          ['Pretas vencem · desistência', True, False, 'Pretas vencem · desistência', None])
    check(p.js("pgn().includes('[Result \"0-1\"]')&&pgn().includes('[Termination \"normal\"]')"), True)
    p.shot('v23-desistiu')
    p.cdp('Page.reload')
    time.sleep(.6)
    p.until("typeof path!=='undefined'&&path.length===5", 15)
    check(p.js("[ended,mode,computer()]"), ['Pretas vencem · desistência', 'play', False], 'recarregar mantém o fim')
    p.js('level=0')
    p.click('overAgain')
    p.until("human==='b'&&at===1&&!ended", 15)
    check(p.js("$('playBack').disabled"), True, 'não há lance da pessoa para voltar')
    # Sem relógio também, e a análise abre livre depois.
    p.js(novo % ("'4k3/8/8/8/8/8/3QP3/4K3 w - - 0 1'", 'w', 'false', 'null'))
    p.play('e2e4')
    p.until('at===2', 15)
    p.click('playDraw')
    p.until("ended==='Empate de comum acordo'", 10)
    check(p.js("pgn().includes('1/2-1/2')"), True, 'quem está perdido aceita')
    p.cdp('Page.reload')
    time.sleep(.6)
    p.until("typeof path!=='undefined'&&path.length===3&&ended==='Empate de comum acordo'", 15)
    p.click('overStart')
    p.js('go(2)')
    p.until(READY, 15)
    check(p.js("[ended,mode]"), ['', 'analysis'])
    # Assumir uma partida importada: voltar lance não apaga o que já existia.
    p.js("setup(start,['e4','e5','Nf3','Nc6','Bc4','Bc5']);path[6].note='nota';go(2);pausedDuel=true;render();$('takeOver').onclick()")
    check(p.js("[mode,at,$('playBack').disabled]"), ['play', 2, True])
    p.play('g1f3')
    p.until('at===4', 15)
    p.click('playBack')
    check(p.js("[at,path[2].kids[0].san,path[2].kids[0].kids[0].kids[0].kids[0].note]"), [2, 'Nf3', 'nota'])
    p.js("toAnalysis()")
    p.until(READY, 15)
    check(p.js(COHERENT), 'ok')
    return p


def espaco():
    """Barra de espaço: um lance da máquina por aperto, Shift volta, sem mudar a partida, sem acionar botão clicado e nunca numa partida."""
    app, url = serve()
    p = Page(url, (1360, 900))
    p.until(READY)
    def barra(shift=False, repete=False):
        d = dict(key=' ', code='Space', windowsVirtualKeyCode=32, modifiers=8 if shift else 0)
        p.cdp('Input.dispatchKeyEvent', type='keyDown', text=' ', **d)
        if repete:
            for _ in range(5):p.cdp('Input.dispatchKeyEvent', type='keyDown', text=' ', autoRepeat=True, **d)
        p.cdp('Input.dispatchKeyEvent', type='keyUp', **d)
    p.js("cfg.ms=500;setup(start,['e4','e5','Nf3','Nc6','Bc4','Bc5','c3','Nf6']);go(3)")
    # O botão clicado guarda o foco; a barra não pode apertá-lo de novo.
    p.click('next')
    p.until("at===4&&rows[0]?.pv?.length>5&&lastDone", 15)
    antes = p.js("[pgn(),JSON.stringify(path.map(n=>[n.m,n.kids.length])),g.fen()]")
    for n in (1, 2, 3):
        barra()
        p.until("tried?.walk?.n===%d" % n)
    check(p.js('at'), 4, 'o botão não foi acionado')
    check(p.js("document.querySelector('.status').textContent.includes('3 de')"), True)
    barra(repete=True)
    check(p.js('tried.walk.n'), 4, 'segurar a tecla anda um só')
    barra(True)
    check(p.js('tried.walk.n'), 3, 'Shift volta')
    for _ in range(3):barra(True)
    check(p.js("[at,tried]"), [4, None])
    check(p.js("[pgn(),JSON.stringify(path.map(n=>[n.m,n.kids.length])),g.fen()]"), antes, 'a partida não muda')
    # Quem navega por Tab continua acionando botões com a barra.
    p.js("$('power').focus()")
    p.key('Tab')
    p.js("$('next').focus()")
    barra()
    p.until('at===5')
    p.press(*p.place('h5'))
    # Numa partida, nada aparece.
    p.js("setup(start,['e4','e5']);mode='play';human='w';level=0;render()")
    barra()
    check(p.js('tried'), None, 'sem ajuda durante a partida')
    p.js("mode='analysis';render();think()")
    # No campo de texto a barra escreve.
    p.click('import')
    p.until("!!document.querySelector('#dialogBody textarea')")
    p.js("document.querySelector('#dialogBody textarea').focus()")
    barra()
    check(p.js("[document.querySelector('#dialogBody textarea').value,tried]"), [' ', None])
    p.js('closeModal()')
    p.until(READY, 5)
    check(p.js(COHERENT), 'ok')
    return p


def roda():
    """Roda do mouse: lances da partida, linha da máquina sem mudar a partida, Shift, touchpad e o que não pode ser perturbado."""
    app, url = serve()
    p = Page(url, (1360, 900))
    p.until(READY)
    def girar(d, vezes=1, shift=False, pausa=.02):
        x, y = p.place('d5')
        for _ in range(vezes):
            p.cdp('Input.dispatchMouseEvent', type='mouseWheel', x=x, y=y, deltaX=0, deltaY=d, modifiers=8 if shift else 0)
            time.sleep(pausa)
    p.js("setup(start,['e4','e5','Nf3','Nc6','Bc4','Bc5','c3','Nf6','d4','exd4']);go(0)")
    girar(120, 4)
    p.until('at===4')
    girar(-120, 1)
    p.until('at===3')
    girar(120, 30)
    p.until('at===10')
    girar(-120, 30)
    p.until('at===0')
    # Touchpad: toques pequenos somam um passo.
    time.sleep(.3)
    girar(9, 5)
    check(p.js('at'), 0)
    girar(9, 2)
    p.until('at===1')
    # Linha da máquina, escolhida no menu.
    p.js("cfg.ms=400;go(5)")
    p.js("menuTree().find(m=>m[0]==='Análise')[1].find(i=>i?.t==='Roda do mouse: lances da máquina').run()")
    check(p.js("[cfg.wheel,JSON.parse(localStorage.getItem('gambito1.cfg')).wheel]"), [1, 1])
    p.until("rows[0]?.pv?.length>5&&lastDone", 15)
    antes = p.js("[pgn(),JSON.stringify(path.map(n=>[n.m,n.kids.length])),g.fen()]")
    pv = p.js('rows[0].pv.slice(0,3)')
    girar(120)
    p.until("tried?.walk?.n===1")
    girar(120, 2)
    p.until("tried?.walk?.n===3")
    esperado = p.js("(()=>{const b=new Chess(g.fen());for(const u of %s)b.move(obj(u));return b.fen()})()" % json.dumps(pv))
    check(p.js("[at,shownBoard().fen()]"), [5, esperado])
    check(p.js("document.querySelector('.status').textContent.includes('Linha da máquina')&&document.querySelector('.status').textContent.includes('3 de')"), True)
    p.shot('v22-roda')
    check(p.js("[pgn(),JSON.stringify(path.map(n=>[n.m,n.kids.length])),g.fen()]"), antes, 'a partida não muda')
    # Voltar toda a linha para onde ela saiu. Um giro novo recua na partida.
    girar(-120, 8)
    check(p.js('[at,tried]'), [5, None])
    time.sleep(.35)
    girar(-120)
    p.until('at===4')
    # Shift usa o outro modo. Clique, Esc e seta saem da linha.
    girar(120, 1, True)
    p.until('at===5')
    p.until("rows[0]?.pv?.length>2")
    girar(120)
    p.until("tried?.walk?.n===1")
    p.key('Escape')
    p.until('!tried&&at===5')
    girar(120)
    p.until("tried?.walk?.n===1")
    p.press(*p.place('a3'))
    p.until('!tried&&at===5')
    girar(120)
    p.until("tried?.walk?.n===1")
    p.key('ArrowRight')
    p.until('!tried&&at===6')
    girar(120, 60)
    p.until("tried?.walk.n===tried.walk.moves.length")
    p.js('go(6)')
    # Análise desligada: explica em vez de ficar parado.
    p.js("power=false;seen=new WeakMap();think()")
    girar(120)
    p.until("document.body.textContent.includes('Ligue a análise para percorrer')")
    check(p.js('at'), 6)
    # Contra o computador, com relógio, um giro não derruba a partida. Sem relógio, passa os lances, nunca os do motor.
    p.js("setup(start,['e4','e5'],{mode:'play',power:false,human:'w',level:0,timing:{type:'clock',w:60000,b:60000,winc:0,binc:0}})")
    girar(-120, 2)
    girar(120, 2)
    check(p.js("[at,mode,!!matchClock]"), [2, 'play', True])
    p.js("setup(start,['e4','e5'],{mode:'play',power:false,human:'w',level:0})")
    girar(-120)
    p.until('at===1')
    girar(120)
    p.until("at===2&&mode==='play'")
    girar(120)
    check(p.js('[at,tried]'), [2, None])
    # No crazyhouse os bolsos acompanham a linha, e voltam.
    p.js("setup(casaStart,['e2e4','d7d5'],{mode:'analysis',power:true});cfg.wheel=1;rows=[{pv:['e4d5','d8d5','P@e4'],score:20}]")
    bolso = "document.querySelectorAll('.strip .pocket[data-c=w] [data-drop=\"P@\"]:not(:disabled)').length"
    girar(120)
    p.until("tried?.walk?.n===1&&%s===1" % bolso)
    girar(120, 2)
    p.until("tried?.walk?.n===3&&%s===0" % bolso)
    p.shot('v22-roda-casa')
    time.sleep(.3)
    girar(-120, 3)
    p.until("!tried&&at===2&&%s===0" % bolso)
    # Desligada, e janela estreita, em que a roda rola a página.
    p.js("setup(start,['e4','e5'],{mode:'analysis',power:true});go(0);cfg.wheel=2")
    girar(120)
    check(p.js('at'), 0)
    p.js('cfg.wheel=0')
    p.cdp('Emulation.setDeviceMetricsOverride', width=600, height=620, deviceScaleFactor=1, mobile=False)
    time.sleep(.3)
    girar(200)
    time.sleep(.3)
    check(p.js('[at,scrollY>0]'), [0, True])
    p.cdp('Emulation.setDeviceMetricsOverride', width=1360, height=900, deviceScaleFactor=1, mobile=False)
    # Preferências guardam a escolha.
    p.click('settings')
    p.until("!!$('wheelKind')")
    p.shot('v22-preferencias')
    p.js("choose('wheelKind',1)")
    p.click('apply')
    check(p.js('cfg.wheel'), 1)
    check(p.js(COHERENT), 'ok')
    return p


def aovivo_casa():
    """Lichess em crazyhouse: procurar, soltar peça, lance antecipado do bolso, promovida que volta a peão, mate, revanche e desafio."""
    fake = FalsaMesa()
    fake.variante = 'crazyhouse'
    app, url = serve()
    app.publicar(url[7:-1])
    p = Page(url, (1360, 900))
    p.until(READY)
    p.click('play')
    p.click('toLichess')
    p.until("!!$('allowPlay')")
    p.click('allowPlay')
    p.until("typeof account==='object'&&!!$('findGame')&&room?.ligada", 15)
    ritmos = "[...document.querySelectorAll('[data-for=livePace]')].map(b=>b.textContent)"
    check(p.js("$('livePace').value"), '2', 'começa em 10 + 0')
    p.js("choose('liveKind',1)")
    check(p.js(ritmos)[0], '5 + 5')
    p.js("choose('livePace',0)")
    p.shot('v22-sala')
    p.click('findGame')
    p.until("room.busca?.includes('crazyhouse · 5+5')")
    Page.wait(lambda: fake.seeking == 1, 5, 'procura no ar')
    check(next(a[1] for a in fake.asked if a[0] == 'POST /api/board/seek'), dict(rated='false', time='5', increment='5', variant='crazyhouse'))
    fake.begin('casa0001', 'black')
    p.until("liveOn()&&human==='b'&&isCasa(base)&&document.querySelectorAll('.strip .pocket').length===2", 10)
    check(p.js("[path[0].headers.Variant,$('liveTitle').textContent.includes('Crazyhouse'),locked]"), ['Crazyhouse', True, True])
    enviados = lambda: [a[0].rsplit('/', 1)[1] for a in fake.asked if '/move/' in a[0]]
    def eles(m, n):
        fake.move(m)
        p.until('path.length===%d' % n)
    def eu(m, n):
        p.play(m)
        p.until("path.length===%d&&!live.sending" % n)
    eles('e2e4', 2)
    eu('d7d5', 3)
    eles('e4d5', 4)
    eu('d8d5', 5)
    check(p.js("g.pocket('b').p"), 1)
    # Peça do bolso marcada enquanto o adversário pensa.
    solta = lambda peca, casa: p.js("document.querySelector('.strip .pocket[data-c=b] [data-drop=\"%s@\"]').dispatchEvent(new MouseEvent('click',{bubbles:true}))" % peca) or p.place(casa)
    solta('P', 'e4')
    x, y = p.place('e4')
    p.press(x, y)
    p.until("pre?.from==='P@'&&pre.to==='e4'")
    fake.move('b1c3')
    p.until("path.length===7&&!live.sending&&path[6].m==='P@e4'")
    check(enviados()[-1], 'P@e4')
    p.shot('v22-partida')
    # O peão do adversário chega de volta pelo bolso dele, com a grafia do Lichess.
    eles('P@e6', 8)
    check(p.js("[path[7].san,g.pocket('w').p]"), ['P@e6', 0])
    # Lance solto recusado: a posição volta.
    eu('c8e6', 9)
    eles('c3d5', 10)
    fake.refuse = True
    solta('P', 'd6')
    p.press(*p.place('d6'))
    p.until("!live.sending&&path.length===10")
    fake.refuse = False
    check(p.js("[g.pocket('b').p,g.pocket('w').q,g.get('d6')]"), [1, 1, None])
    # Recarregar no meio devolve a partida com os bolsos.
    p.js('location.reload()')
    time.sleep(.4)
    p.until("typeof live==='object'&&!!live&&liveOn()&&path.length===10&&isCasa(base)", 15)
    check(p.js("[g.pocket('b').p,g.pocket('w').q,human,flip]"), [1, 1, 'b', True])
    fake.end('resign', 'black')
    p.until("live?.over&&!locked&&!$('overRematch').hidden")
    p.click('overRematch')
    Page.wait(lambda: fake.desafio, 5, 'desafio')
    check(next(a[1] for a in fake.asked if a[0] == 'POST /api/challenge/rival')['variant'], 'crazyhouse')
    fake.pedir('casa0002')
    p.until("liveOn()&&live.id==='casa0002'&&isCasa(base)&&path.length===1", 10)
    p.click('liveAbort')
    p.until("!live&&!locked", 10)
    # Desafio recebido diz a variante. Outras variantes continuam de fora.
    fake.pedir('casa0003', rematchOf=None)
    fake.pedir('atomic01', rematchOf=None, variant=dict(key='atomic'))
    p.js("openLobby()")
    p.until("!!$('dialogBody').querySelector('[data-accept]')")
    check(p.js("[$('lobbyNews').querySelectorAll('[data-accept]').length,$('lobbyNews').textContent.includes('crazyhouse')]"), [1, True])
    # O computador do Lichess.
    fake.game = None
    p.js("choose('liveKind',1);choose('foe',2)")
    p.click('findGame')
    p.until("liveOn()&&human==='w'&&isCasa(base)", 10)
    check(next(a[1] for a in fake.asked if a[0] == 'POST /api/challenge/ai')['variant'], 'crazyhouse')
    p.play('e2e4')
    p.until("path.length===2&&!live.sending")
    fake.end('mate', 'white')
    p.until("live?.over")
    check(p.js("pgn().includes('[Variant \"Crazyhouse\"]')"), True)
    return p


class Amigo(Page):
    """O navegador do amigo convidado, do tamanho de um celular."""
    def __init__(self, url, size=(390, 844), idioma='pt-BR'):
        self.tamanho, self.idioma = size, idioma
        super().__init__(url)

    def open(self, url):
        w, h = self.tamanho
        self.cdp('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=1, mobile=w < 600)
        self.cdp('Emulation.setLocaleOverride', locale=self.idioma)
        self.cdp('Page.addScriptToEvaluateOnNewDocument', source="Object.defineProperty(navigator,'language',{get:()=>%r})" % self.idioma)
        self.cdp('Page.navigate', url=url)
        self.until("document.readyState==='complete'&&!!document.getElementById('door')", 15)

    def casa(self, s):
        return self.js("(()=>{const r=document.querySelector('[data-s=%s]').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()" % s)

    def joga(self, m, arrasta=False):
        a, b = self.casa(m[:2]), self.casa(m[2:4])
        if arrasta:return self.press(*a, to=b)
        self.press(*a)
        self.press(*b)

    def toca(self, texto):
        """Clique de verdade no botão com este texto."""
        x, y = self.js("(()=>{const b=[...document.querySelectorAll('button')].find(b=>b.textContent===%r&&b.offsetWidth);if(!b||b.disabled)throw Error('sem botão');b.scrollIntoView({block:'nearest'});const r=b.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;if(document.elementFromPoint(x,y)!==b)throw Error('botão coberto');return [x,y]})()" % texto)
        self.press(x, y)

    def diz(self, texto, limite=10):
        self.until("!!document.getElementById('table')&&!!document.getElementById('news')&&(document.getElementById('table').hidden?document.getElementById('door'):document.getElementById('news')).innerText.includes(%r)" % texto, limite)

    def entra(self, nome):
        self.until("!document.getElementById('doorForm').hidden")
        self.js("document.getElementById('name').value=%r" % nome)
        self.js("document.getElementById('enter').click()")


def convidar(p, ritmo=3, cor=1, nome='Diego'):
    p.click('play')
    p.click('toFriend')
    p.until("!!$('makeInvite')")
    p.js("choose('invitePace',%d);choose('inviteSide',%d);$('inviteName').value=%r" % (ritmo, cor, nome))
    p.click('makeInvite')
    p.until("!!$('inviteLink')&&!!room.convite")
    return p.js("$('inviteLink').value")


def amigo():
    """Convite: criar, cancelar, entrar pelo celular, jogar com a análise travada, recarregar os dois lados, empate, conversa, promoção, abandono, revanche e mate."""
    app, url = serve()
    app.publicar(url[7:-1])
    p = Page(url)
    p.until(READY)
    p.click('play')
    p.shot('v34-nova-partida')
    p.click('toFriend')
    p.until("!!$('makeInvite')")
    p.click('makeInvite')
    p.until("$('inviteErr').textContent.includes('seu nome')")
    p.js("$('inviteName').value='Diego'")
    p.shot('v34-convidar')
    p.js("closeModal()")
    link = convidar(p)
    check(link.startswith('http://127.0.0.1:') and '/c/' in link, True, link)
    check(p.js("JSON.stringify(room).includes('chave')||JSON.stringify(room).includes('sdv_')"), False, 'a chave não vai para a tela')
    p.shot('v34-link')
    # Cancelar tira do ar.
    a = Amigo(link)
    a.diz('Diego convidou você')
    p.click('inviteDrop')
    p.until("!room.convite&&!$('modal').open")
    a.entra('Ana')
    a.diz('venceu ou foi cancelado')
    # Fechar a janela mantém o convite. A análise segue livre enquanto ninguém entra.
    link = convidar(p)
    p.click('close')
    p.until("!$('inviteBar').hidden&&!locked")
    p.js("setup(start,['d4','d5'],{gameName:'Meu estudo'})")
    p.until(READY)
    time.sleep(1.2)
    check(p.js("[!!room.convite,power]"), [True, True], 'convite de pé com a janela fechada')
    p.shot('v34-esperando')
    a.open(link)
    a.diz('Diego convidou você')
    a.shot('v34-amigo-porta')
    a.entra('Ana <b>x</b>')
    p.until("liveOn()&&live.friend&&human==='w'&&locked&&$('inviteBar').hidden", 10)
    check(p.js("get('recent',[]).some(s=>s.gameName==='Meu estudo')"), True, 'estudo anterior guardado')
    check(p.js("[path[0].headers.Black,$('liveTitle').textContent,$('opening').textContent.includes('Lichess'),power]"), ['Ana <b>x</b>', 'Com um amigo · 10+0', False, False])
    try:
        app.professor('ver_tabuleiro', {})
        raise AssertionError('professor respondeu durante a partida')
    except ValueError as e:check('proibida' in str(e), True)
    a.diz('Vez do adversário')
    # Lances: clique, arraste, casa proibida.
    p.play('g2g4')
    a.diz('Sua vez')
    a.joga('h7h4')
    a.joga('h7h5', arrasta=True)
    p.until('path.length===3')
    p.play('a2a3')
    a.diz('Sua vez')
    a.joga('h5g4')
    p.until('path.length===5&&!live.sending')
    a.shot('v34-amigo-jogo')
    p.shot('v34-partida')
    # Celular deitado e celular pequeno: o tabuleiro inteiro cabe na tela.
    for nome, w, h in (('deitado', 844, 390), ('pequeno', 360, 640)):
        a.cdp('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=1, mobile=True)
        a.until('innerWidth===%d' % w)
        r = a.js("(()=>{const r=document.getElementById('board').getBoundingClientRect();return [r.width,r.x,r.y,innerWidth-r.right,innerHeight-r.bottom,document.documentElement.scrollWidth-innerWidth]})()")
        check(r[0] >= 270 and min(r[1:5]) >= 0 and r[5] <= 0, True, '%s %r' % (nome, r))
        a.shot('v34-amigo-' + nome)
    a.cdp('Emulation.setDeviceMetricsOverride', width=390, height=844, deviceScaleFactor=1, mobile=True)
    a.until('innerWidth===390')
    # Os relógios dos dois lados concordam.
    perto = abs(p.js("liveTimes().left.w/1000") - a.js("(([m,s])=>m*60+ +s)(document.querySelector('#top .clock').textContent.split(':'))"))
    check(perto < 1.6, True, 'relógios diferem %.1f s' % perto)
    # O amigo recarrega; depois, quem convidou.
    a.cdp('Page.reload')
    a.diz('Vez do adversário')
    p.open(url)
    p.until("liveOn()&&live.friend&&path.length===5&&locked", 15)
    p.play('a3a4')
    a.diz('Sua vez')
    # Com o dedo: arrastar solta a peça um pouco acima do toque, onde ela aparece.
    a.cdp('Emulation.setTouchEmulationEnabled', enabled=True)
    (x, y), (x2, y2) = a.casa('g4'), a.casa('g3')
    dedo = lambda tipo, *pt: a.cdp('Input.dispatchTouchEvent', type=tipo, touchPoints=[dict(x=pt[0], y=pt[1])] if pt else [])
    dedo('touchStart', x, y)
    for k in range(1, 5):dedo('touchMove', x + (x2 - x) * k / 4, y + (y2 - y) * k / 4)
    a.shot('v34-amigo-dedo')
    dedo('touchEnd')
    p.until('path.length===7&&!live.sending')
    # Empate proposto e recusado, nos dois sentidos.
    a.toca('Propor empate')
    p.until("$('liveText').textContent.includes('propõe empate')&&!$('liveNo').hidden")
    p.click('liveNo')
    a.until("document.getElementById('newsText').textContent===''")
    p.play('a4a5')
    a.diz('Sua vez')
    p.until("!$('liveDraw').hidden&&!live.sending")
    p.click('liveDraw')
    a.diz('propõe empate')
    a.shot('v34-amigo-empate')
    a.toca('Recusar')
    p.until("!$('liveDraw').hidden&&!$('liveDraw').disabled")
    # Conversa: o que vem de fora é sempre texto.
    a.js("document.getElementById('text').value='<img src=x onerror=alert(1)> oi';document.getElementById('send').click()")
    p.until("$('chatLines').textContent.includes('onerror')&&!$('chatLines').querySelector('img')")
    p.js("$('chatText').value='<i>olá</i>';$('chatForm').requestSubmit()")
    a.until("document.getElementById('lines').textContent.includes('<i>olá</i>')&&!document.querySelector('#lines i')")
    check(p.js("$('chatQuick').textContent.includes('Boa sorte!')"), True)
    # Promoção escolhida pelo amigo.
    a.joga('g3h2')
    p.until('path.length===9&&!live.sending')
    p.play('a5a6')
    a.diz('Sua vez')
    a.joga('h2g1')
    a.until("!document.getElementById('promote').hidden")
    a.shot('v34-amigo-promocao')
    a.js("document.querySelector('#promote button:nth-child(2)').click()")
    p.until("path.at(-1).san==='hxg1=N'")
    # Quem abre um link usado não entra nem assiste.
    b = Amigo(link, idioma='en-US')
    b.diz('already been used')
    b.shot('v34-amigo-usado')
    # O amigo abandona com dois toques.
    a.toca('Abandonar')
    a.toca('Confirmar abandono')
    p.until("!liveOn()&&ended?.includes('abandono')&&!locked")
    a.diz('Você perdeu')
    check(p.js("[path[0].headers.Result,path[0].headers.Event,$('overRematch').hidden]"), ['1-0', 'Partida com um amigo', False])
    # Revanche pedida pelo amigo, recusada, e pedida de novo com aceite. As cores trocam.
    a.toca('Pedir revanche')
    p.until("!$('rematchBar').hidden&&$('rematchTitle').textContent.includes('quer revanche')")
    p.shot('v34-revanche')
    p.click('rematchNo')
    a.diz('não quis a revanche')
    p.until("$('rematchBar').hidden")
    p.click('overRematch')
    a.diz('quer revanche')
    p.until("$('rematchTitle').textContent.includes('Revanche pedida')")
    a.shot('v34-amigo-revanche')
    a.toca('Jogar revanche')
    p.until("liveOn()&&human==='b'&&path.length===1", 10)
    a.diz('Sua vez')
    for m, n in (('f2f3', 'e7e5'), ('g2g4', 'd8h4')):
        a.joga(m)
        p.until("g.turn()==='b'&&!live.sending")
        p.play(n)
        a.until("true")
        if n == 'e7e5':a.diz('Sua vez')
    p.until("!liveOn()&&ended?.startsWith('Mate')")
    a.diz('Você perdeu')
    a.diz('por xeque-mate')
    a.shot('v34-amigo-fim')
    p.shot('v34-fim')
    check(p.js("path[0].headers.Result"), '0-1')
    # O amigo fecha a página: não há mais com quem falar, e a tela diz.
    a.close()
    time.sleep(6)
    p.click('overRematch')
    p.until("$('say')?.textContent.includes('já saiu')||document.body.innerText.includes('já saiu')")
    p.click('overReview')
    p.until("mode==='analysis'&&!live&&!locked")
    check(b.errors, [], 'erros na página do amigo')
    b.close()
    return p


def abrir_convite(p, dias=2, cor=1):
    p.js("openInvite()")
    p.until("!!$('makeInvite')")
    p.js("choose('inviteKind',1);choose('mailDays',%d);choose('inviteSide',%d);$('inviteName').value='Diego'" % (dias, cor))


def correspondencia():
    """Dias por lance: convite, entrada com o tabuleiro ocupado, guardar e voltar, aviso, trava dos motores, tabuleiro ao lado, link de volta noutro aparelho, prazo e revanche."""
    import correio, jogar
    correio.PASSO_CASA, avisos = .5, []
    correio.avisar = avisos.append
    app, url = serve()
    app.publicar(url[7:-1])
    p = Page(url)
    p.until(READY)
    abrir_convite(p)
    check(p.js("[$('mailBox').hidden,$('invitePace').parentElement.hidden]"), [False, True])
    time.sleep(.5)
    p.shot('v39-convidar')
    p.click('makeInvite')
    p.until("!!$('mailLink')&&room.cartas.length===1")
    link = p.js("$('mailLink').value")
    p.shot('v39-link')
    check(p.js("JSON.stringify(room).includes('chave')||JSON.stringify(room).includes('sdv_')"), False, 'a chave não vai para a tela')
    check(oct((app.bases.pasta() / 'cartas.json').stat().st_mode & 0o777), '0o600')
    p.click('mailSee')
    p.until("$('mailRows').textContent.includes('Convite aberto')")
    p.js("closeModal();setup(start,['d4','d5'],{gameName:'Meu estudo'})")
    p.until(READY)
    a = Amigo(link)
    a.diz('3 dias por lance')
    a.diz('ninguém usa')
    a.shot('v39-amigo-porta')
    a.entra('Ana')
    # Quem convidou está estudando: o tabuleiro dele não muda, e o aviso aparece.
    p.until("!$('mailBar').hidden&&$('mailTitle').textContent==='Sua vez contra Ana'", 10)
    check(p.js("[path.length,gameName,locked,live]"), [3, 'Meu estudo', False, None], 'o estudo continua')
    check([x for x in avisos if x.startswith('Ana aceitou')] != [], True, avisos)
    p.shot('v39-aviso')
    a.diz('Pode fechar a página')
    p.click('mailOpen')
    p.until("liveOn()&&live.mail&&human==='w'&&locked&&path.length===1")
    p.play('e2e4')
    p.until("path.length===2&&!live.sending")
    a.diz('Jogue quando puder')
    p.shot('v39-partida')
    check(p.js("$('clockb').textContent"), '2 d 23 h', 'prazo em dias')
    # O tabuleiro ao lado: a partida não muda e nada vai ao adversário.
    p.click('liveSketch')
    p.js("sketchGo('e7','e5');sketchGo('g1','f3')")
    check(p.js("[sketch.lines,path.length,locked,room.jogo.lances.length]"), [[['e7e5', 'g1f3']], 2, True, 1])
    p.shot('v48-carta')
    p.click('sketchClose')
    a.shot('v39-amigo-jogo')
    # Guardar: o tabuleiro fica livre e a análise volta.
    p.click('liveLater')
    p.until("!live&&!locked&&power&&path.length===1")
    p.until(READY)
    time.sleep(.6)
    check(p.js("[live,room.jogo,room.cartas[0].minha]"), [None, None, False], 'guardada de verdade')
    # O amigo fecha a página e volta em outro aparelho pelo link dele.
    a.js("navigator.clipboard.writeText=t=>{window.copiado=t;return Promise.resolve()}")
    a.toca('Copiar meu link de volta')
    a.until('!!window.copiado')
    volta = a.js('copiado')
    a.diz('quem tiver esse link joga no seu lugar')
    a.close()
    b = Amigo(volta, (1280, 800))
    b.diz('Jogue quando puder')
    check(b.js("location.hash"), '', 'o lugar sai do endereço')
    b.shot('v39-amigo-volta')
    avisos.clear()
    b.joga('e7e5')
    p.until("!$('mailBar').hidden&&$('mailTitle').textContent.startsWith('Sua vez')", 10)
    check(avisos, ['Sua vez na partida contra Ana.'])
    # Fechar o programa e abrir de novo: a lista volta do disco.
    correio.cartas = None
    p.open(url)
    p.until("room?.cartas.length===1&&room.cartas[0].minha")
    p.js("openMail()")
    p.until("!!document.querySelector('[data-mail-open]')")
    time.sleep(.5)
    p.shot('v39-lista')
    p.js("document.querySelector('[data-mail-open]').click()")
    p.until("liveOn()&&path.length===3&&locked")
    for m, n in (('g1f3', 'b8c6'), ('f1b5', 'a7a6'), ('b5a4', 'g8f6')):
        p.play(m);b.diz('Jogue quando puder')
        b.joga(n);p.until("g.turn()==='w'&&!live.sending")
    p.click('liveLater')
    p.until("!live&&!locked")
    time.sleep(1)
    # A posição da partida sem motor não é analisada. As outras são.
    p.js("setup(start,['e4','e5','Nf3','Nc6','Bb5','a6','Ba4','Nf6'],{gameName:'Espiar'})")
    p.until("document.body.innerText.includes('combinada sem motor')")
    check(p.js("rows.length"), 0, 'sem análise da posição guardada')
    p.shot('v39-protegida')
    p.js("setup(start,['c4'],{})")
    p.until(READY)
    # Conversa e empate chegam com a partida fechada.
    b.js("document.getElementById('text').value='oi, tudo bem?';document.getElementById('send').click()")
    p.until("room.cartas[0].novas===1", 10)
    p.js("openLetter(room.cartas[0].id)")
    p.until("liveOn()&&$('chatLines').textContent.includes('tudo bem')")
    p.until("room.cartas[0].novas===0", 10)
    # Abandono, revanche pedida com o outro ausente, aceita depois.
    p.click('liveResign');p.click('liveResign')
    p.until("!liveOn()&&!!ended&&!locked")
    b.diz('Você venceu')
    b.close()
    p.click('overRematch')
    p.until("room.revanche?.de==='sua'")
    p.js("dropLive()")
    p.until("!room.jogo")
    time.sleep(1)
    check(p.js("[!!live,room.cartas.length]"), [False, 1], 'a partida acabada não reabre sozinha')
    c = Amigo(volta)
    c.diz('quer revanche')
    c.toca('Jogar revanche')
    p.until("room.cartas[0].situacao==='started'&&room.cartas[0].cor==='b'", 12)
    c.diz('Jogue quando puder')
    c.joga('d2d4')
    p.until("room.cartas[0].minha", 10)
    # O prazo vence com todos longe.
    import convite
    juiz = convite.local['servidor'].clube
    with juiz.trava if hasattr(juiz, 'trava') else contextlib.nullcontext():
        for q in juiz.partidas.values():
            if q.dias and q.corre:q.prazo = time.time() - 1
    p.until("!['created','started'].includes(room.cartas[0].situacao)", 15)
    p.js("openMail()")
    p.until("!!document.querySelector('[data-mail-drop]')")
    time.sleep(.5)
    p.shot('v39-fim')
    p.js("document.querySelector('[data-mail-drop]').click()")
    p.until("room.cartas.length===0")
    p.js("closeModal()")
    c.close()
    check(b.errors, [], 'erros na página do amigo')
    return p


def amigo_silencio():
    """A linha emudece por 30 segundos sem fechar, como numa internet ruim. Os dois lados percebem, voltam sozinhos e a partida segue."""
    import clube, socket
    app, url = serve()
    dados, chave = tempfile.mkdtemp(prefix='seadevil-convites-'), 'sdv_' + 'x' * 40
    Path(dados, 'chave').write_text(clube.selar(chave))
    s = clube.Servidor(('127.0.0.1', 0), clube.Clube(dados))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    passa, porta = threading.Event(), socket.create_server(('127.0.0.1', 0))
    passa.set()

    def leva(de, para):
        with contextlib.suppress(OSError):
            while b := de.recv(65536):
                passa.wait()
                para.sendall(b)
        for x in (de, para):
            with contextlib.suppress(OSError):x.shutdown(socket.SHUT_RDWR)

    def atende():
        while True:
            c, _ = porta.accept()
            d = socket.create_connection(s.server_address)
            for par in ((c, d), (d, c)):threading.Thread(target=leva, args=par, daemon=True).start()
    threading.Thread(target=atende, daemon=True).start()
    p = Page(url)
    p.until(READY)
    p.js("openInvite()")
    p.until("!!$('makeInvite')")
    p.js("$('judgeBox').open=true;$('judgeSite').value='http://127.0.0.1:%d';$('judgeKey').value=%r" % (porta.getsockname()[1], chave))
    p.click('judgeSave')
    p.until("judge.chave")
    p.js("closeModal()")
    a = Amigo(convidar(p))
    a.diz('Diego convidou você')
    a.entra('Ana')
    p.until("liveOn()&&human==='w'")
    p.play('e2e4')
    a.diz('Sua vez')
    a.joga('e7e5')
    p.until('path.length===3&&!live.sending')
    passa.clear()
    t = time.monotonic()
    a.diz('Sem conexão', 18)
    p.until("$('liveText').textContent.includes('Sem conexão com o servidor de convites')", 25)
    print('avisos na tela depois de %.0f s' % (time.monotonic() - t))
    check(p.js("[locked,liveOn()]"), [True, True], 'a análise continua travada')
    time.sleep(max(0, 30 - (time.monotonic() - t)))
    passa.set()
    t = time.monotonic()
    p.until("room.jogo.conectado", 20)
    a.until("!document.getElementById('news').innerText.includes('Sem conexão')", 20)
    print('de volta em %.0f s' % (time.monotonic() - t))
    p.play('g1f3')
    a.diz('Sua vez')
    a.joga('b8c6')
    p.until('path.length===5&&!live.sending')
    a.close()
    return p


def amigo_queda():
    """O servidor cai e volta no meio da partida; a chave errada é recusada; o programa retoma sozinho."""
    import clube, convite, chaves, jogar
    app, url = serve()
    dados = tempfile.mkdtemp(prefix='seadevil-convites-')
    chave = 'sdv_' + 'x' * 40
    Path(dados, 'chave').write_text(clube.selar(chave))
    liga = lambda porta=0: clube.Servidor(('127.0.0.1', porta), clube.Clube(dados))
    s = liga()
    threading.Thread(target=s.serve_forever, daemon=True).start()
    porta = s.server_port
    p = Page(url)
    p.until(READY)
    p.js("openInvite()")
    p.until("!!$('makeInvite')")
    p.js("$('judgeBox').open=true;$('judgeSite').value='http://exemplo.com';$('judgeKey').value=%r" % chave)
    p.click('judgeSave')
    p.until("$('inviteErr').textContent.includes('https://')", 5)
    p.js("$('judgeSite').value='http://127.0.0.1:%d';$('judgeKey').value='sdv_%s'" % (porta, 'y' * 40))
    p.click('judgeSave')
    p.until("$('inviteErr').textContent.includes('não aceitou a chave')")
    p.shot('v34-servidor')
    p.js("$('judgeKey').value=%r" % chave)
    p.click('judgeSave')
    p.until("judge.servidor.endsWith(':%d')&&judge.chave" % porta)
    check(chave in Path(app.bases.pasta(), 'convites.json').read_text(), False, 'chave fora do arquivo')
    p.js("closeModal()")
    link = convidar(p, cor=2)
    check(link.startswith('http://127.0.0.1:%d/c/' % porta), True)
    a = Amigo(link, (1280, 800), 'en-US')
    a.diz('invited you')
    a.entra('Bob')
    p.until("liveOn()&&human==='b'")
    a.diz('Your turn')
    a.joga('e2e4')
    p.until("path.length===2")
    a.shot('v34-amigo-mesa')
    # Queda.
    def derruba(s):
        s.clube.vivo = False
        s.shutdown()
        s.server_close()
        with s.clube.novidade:s.clube.novidade.notify_all()
    derruba(s)
    p.until("$('liveText').textContent.includes('Sem conexão com o servidor de convites')", 12)
    a.diz('Reconnecting', 12)
    check(p.js("[locked,liveOn()]"), [True, True], 'a análise continua travada na queda')
    p.play('e7e5')
    time.sleep(.5)
    s = liga(porta)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    p.until("room.jogo.conectado&&!live.sending", 20)
    a.until("!document.getElementById('news').innerText.includes('Reconnecting')", 20)
    if p.js('path.length') == 2:p.play('e7e5')
    a.diz('Your turn', 20)
    p.until('path.length===3&&!live.sending')
    # O Seadevil fecha e abre: a partida volta, e a trava também.
    m = jogar.mesa
    m.jogo['fim'], m.amigo = 'x', None
    m.jogo['fluxo'].cortar()
    jogar.mesa = nova = jogar.Mesa()
    guardado = json.loads(jogar.guardada().read_text())
    check(oct(jogar.guardada().stat().st_mode & 0o777), '0o600')
    check(guardado['convite']['site'].endswith(str(porta)), True)
    nova.retomar()
    p.open(url)
    p.until("liveOn()&&path.length===3&&locked", 15)
    a.joga('g1f3')
    p.until('path.length===4')
    a.close()
    # Sumiu: depois do prazo dá para reivindicar.
    clube.REIVINDICA = 3
    p.until("$('liveText').textContent.includes('saiu da partida')", 20)
    check(p.js("$('liveClaim').hidden"), True, 'na própria vez não se reivindica')
    p.play('b8c6')
    p.until('path.length===5&&!live.sending')
    p.until("!$('liveClaim').hidden&&$('liveText').textContent.includes('saiu')", 60)
    p.click('liveClaim')
    p.until("ended?.includes('saída do adversário')&&!locked")
    derruba(s)
    return p


def aovivo():
    """Partida no Lichess: autorizar, procurar, desistir, jogar com a análise travada, recarregar, cair, recusar empate e analisar no fim."""
    fake = FalsaMesa()
    import gambito, jogar
    app, url = serve()
    app.publicar(url[7:-1])
    p = Page(url)
    p.until(READY)
    check(fake.asked, [], 'abrir o programa não acessa a internet')
    p.js("setup(start,['d4','d5'],{gameName:'Meu estudo'})")
    p.click('play')
    p.click('toLichess')
    p.until("!!$('allowPlay')")
    p.shot('lichess-autorizar')
    p.click('allowPlay')
    p.until("typeof account==='object'&&!!$('findGame')&&room?.ligada", 15)
    check([a[1].get('scope') for a in fake.asked if a[0] == '/oauth'], ['board:play'], 'só a permissão de jogar')
    p.shot('lichess-sala')
    # Procurar e desistir. Fechar a janela também desiste.
    for leave in ('stopSearch', 'close'):
        p.click('findGame')
        p.until("!!$('stopSearch')&&room.busca.includes('Procurando')")
        Page.wait(lambda: fake.seeking == 1, 5, 'procura no ar')
        if leave == 'stopSearch':p.shot('lichess-procurando')
        p.click(leave)
        Page.wait(lambda: fake.seeking == 0, 5, 'procura retirada com ' + leave)
        p.until("!room.busca")
    check(next(a[1] for a in fake.asked if a[0] == 'POST /api/board/seek'), dict(rated='false', time='10', increment='0'))
    p.js("openLobby()")
    p.until("!!$('findGame')")
    p.js("choose('foe',1);$('friend').value='ninguem'")
    p.click('findGame')
    p.until("$('lobbyErr').textContent.includes('Não existe jogador')")
    p.js("choose('foe',0)")
    p.click('findGame')
    Page.wait(lambda: fake.seeking == 1, 5, 'procura no ar')
    # Partida de pretas.
    fake.begin('jogo0001', 'black')
    p.until("liveOn()&&human==='b'&&flip&&!$('modal').open", 10)
    check(p.js("get('recent',[]).some(s=>s.gameName==='Meu estudo')"), True, 'estudo anterior guardado')
    # Trava: esta aba, outra aba, consultas e professor.
    sent = "fetch('/analyse',{method:'POST',headers:{'Content-Type':'application/json','X-Gambito':bridge},body:JSON.stringify({fen:start,ms:100,limit:1,skill:-1})}).then(r=>r.json()).then(d=>[d.travado,d.lines.length])"
    check(p.js(sent), [True, 0], 'servidor não analisa')
    check(p.js("ask('posicao',{base:'todas',fen:start}).then(()=>'abriu',e=>e.message.slice(0,18))"), 'Durante a partida ')
    check(gambito.session.process, None, 'motor fechado')
    q = Page(url)
    q.until("locked&&liveOn()")
    q.close()
    try:
        app.professor('ver_tabuleiro', {})
        raise AssertionError('professor respondeu durante a partida')
    except ValueError as e:check('proibida' in str(e), True)
    check(p.js("[power,rows.length,$('power').disabled,$('review').disabled,$('explore').disabled,$('opening').textContent.includes('Lichess')]"), [False, 0, True, True, True, True])
    for b in ('analysis', 'home', 'start', 'training', 'database', 'library', 'import', 'lesson'):p.js("$('%s').click()" % b)
    check(p.js("[liveOn(),$('modal').open,view]"), [True, False, ''], 'não sai da partida sem querer')
    # Lances dos dois lados, com o mouse. O relógio só anda depois do segundo.
    check(p.js("[$('clockw').textContent,liveTimes().turn,$('liveAbort').hidden,$('liveResign').hidden]"), ['10:00', '', False, True])
    fake.move('e2e4')
    p.until("path.length===2&&!computer()")
    p.play('e7e5')
    p.until("path.length===3&&!live.sending")
    check(fake.game['moves'], ['e2e4', 'e7e5'])
    first = p.js("liveTimes().left.w")
    time.sleep(1.1)
    gone = first - p.js("liveTimes().left.w")
    check(900 < gone < 1600, True, 'relógio do adversário anda: %d' % gone)
    p.shot('lichess-partida')
    # Voltar para olhar um lance antigo não cria variante.
    p.click('prev')
    p.until("at===1")
    p.play('d7d5')
    p.until("at===path.length-1")
    check((p.js("path.length"), len(fake.game['moves'])), (3, 2), 'lance antigo não é refeito')
    fake.move('g1f3')
    p.until("path.length===4")
    # O Lichess recusa um lance: a peça volta.
    fake.refuse = True
    p.play('b8c6')
    p.until("path.length===4&&$('toast').textContent.includes('Ainda não é a sua vez')")
    fake.refuse = False
    p.play('b8c6')
    p.until("path.length===5&&!live.sending")
    fake.move('f1c4')
    p.until("path.length===6")
    p.play('g8f6')
    p.until("path.length===7&&!live.sending")
    fake.move('e1h1')
    p.until("path.at(-1).m==='e1g1'&&path.length===8")
    # Recarregar e cair.
    p.js("location.reload()")
    time.sleep(.4)
    p.until("typeof live==='object'&&liveOn()&&path.length===8&&flip", 15)
    streams = fake.streams
    fake.cut += 1
    Page.wait(lambda: fake.streams > streams, 10, 'reconexão')
    p.until("room.jogo.conectado")
    p.play('f8c5')
    p.until("path.length===9&&!live.sending")
    # Empate proposto e recusado. Adversário some e volta.
    fake.game['offer'] = True
    fake.change()
    p.until("!$('liveYes').hidden&&$('liveText').textContent.includes('propõe empate')")
    p.shot('lichess-empate')
    p.click('liveNo')
    p.until("$('liveYes').hidden")
    fake.game['extra'] = dict(type='opponentGone', gone=True, claimWinInSeconds=1)
    fake.change()
    p.until("!$('liveClaim').hidden")
    fake.game['extra'] = dict(type='opponentGone', gone=False)
    fake.change()
    p.until("$('liveClaim').hidden")
    # Fim: a análise volta sozinha e a partida vira estudo.
    fake.end('resign', 'black')
    p.until("live?.over&&!locked&&!$('overBar').hidden&&$('overTitle').textContent.includes('+7')")
    check(p.js("ended"), 'Pretas vencem por abandono')
    p.shot('lichess-fim')
    check(Path(DADOS.name, 'jogando.json').exists(), False)
    p.js("location.reload()")
    time.sleep(.4)
    p.until("typeof live==='object'&&!live&&path.length===9&&mode==='analysis'&&" + READY, 15)
    check(p.js("[path[0].headers.Result,path[0].headers.White,path[0].headers.BlackElo,pgn().includes('[%clk')]"), ['0-1', 'Rival', '1500', True])
    check(p.js(COHERENT), 'ok')
    # Desafio recebido, aceito e cancelado antes de começar.
    fake.game = None
    p.js("openLobby()")
    p.until("!!$('findGame')")
    fake.tell(type='challenge', compat=dict(board=True), challenge=dict(id='desafio1', challenger=dict(id='rival', name='Rival', rating=1523), variant=dict(key='standard'), rated=False, timeControl=dict(type='clock', show='10+0'), color='random'))
    p.until("!!$('dialogBody').querySelector('[data-accept]')")
    p.shot('lichess-desafio')
    p.js("$('dialogBody').querySelector('[data-accept]').click()")
    p.until("liveOn()&&live.id==='desafio1'", 10)
    p.click('liveAbort')
    p.until("!live&&!locked&&" + READY, 10)
    # Contra o computador do Lichess, e o programa que reabre no meio da partida.
    fake.game = None
    p.js("openLobby()")
    p.until("!!$('findGame')")
    p.js("choose('foe',2)")
    p.click('findGame')
    p.until("liveOn()&&human==='w'", 10)
    p.play('e2e4')
    p.until("path.length===2&&!live.sending")
    check(Path(DADOS.name, 'jogando.json').exists(), True)
    novo = jogar.Mesa()
    novo.retomar()
    check(novo.travado(), True, 'trava volta ao reabrir')
    Page.wait(lambda: novo.jogo['pronta'], 5, 'partida volta ao reabrir')
    fake.move('e7e5')
    p.until("path.length===3")
    p.click('liveResign')
    check(p.js("liveOn()"), True, 'abandonar pede confirmação')
    p.click('liveResign')
    p.until("live?.over&&!locked", 10)
    p.click('overReview')
    p.until("!live&&!reviewing&&!!report()", 30)
    check(p.errors, [], 'erros')
    return p


def aovivo_saida():
    """O adversário some: contagem, vitória, empate, volta calada. E o que mais o Lichess aceita: primeiro lance com prazo, voltar o lance, posição repetida e motivo da recusa."""
    fake = FalsaMesa()
    import jogar
    calado, jogar.CALADO = jogar.CALADO, 3
    app, url = serve()
    app.publicar(url[7:-1])
    p = Page(url, (1360, 900))
    p.until(READY)
    p.click('play')
    p.click('toLichess')
    p.until("!!$('allowPlay')")
    p.click('allowPlay')
    p.until("typeof account==='object'&&!!$('findGame')&&room?.ligada", 15)
    vejo = lambda i: p.js("!$('%s').hidden" % i)
    espera = "$('liveWait').textContent"
    def eles(m):
        n = p.js('path.length')
        fake.move(m)
        p.until('path.length===%d' % (n + 1))
    def eu(m):
        n = p.js('path.length')
        p.play(m)
        p.until('path.length===%d&&!live.sending' % (n + 1))
    def comeca(ident):
        p.js("$('modal').open||openLobby()")
        p.until("!!$('findGame')")
        fake.fora = False
        fake.begin(ident, 'white')
        p.until("!!document.querySelector('[data-resume]')", 10)
        p.js("document.querySelector('[data-resume]').click()")
        p.until("liveOn()&&live.id==='%s'&&human==='w'" % ident, 10)
    # Sem o primeiro lance, o Lichess cancela. O prazo aparece.
    comeca('sair0001')
    fake.game['prazo'] = dict(idleMillis=5000, millisToMove=30000)
    fake.change()
    p.until(espera + ".startsWith('Faça o seu primeiro lance em 0:2')")
    p.shot('v45-primeiro')
    eu('e2e4')
    p.until(espera + ".startsWith('Se o adversário não jogar em 0:2')")
    eles('e7e5')
    p.until("$('liveWait').hidden")
    eu('g1f3')
    # Sumiu: a tela conta, e meu lance não apaga o aviso.
    fake.sumir(95)
    p.until(espera + "==='Se não voltar, você poderá reivindicar a vitória em 1:35.'||" + espera + ".includes(' em 1:34')")
    check((vejo('liveClaim'), vejo('liveHalf')), (False, False), 'antes do prazo não se reivindica')
    p.shot('v45-contagem')
    fake.sumir(None)
    p.until("$('liveWait').hidden&&!$('liveText').textContent.includes('saiu')")
    eles('b8c6')
    fake.sumir(0)
    p.until(espera + ".includes('Faça o seu lance')")
    check((vejo('liveClaim'), vejo('liveHalf')), (False, False), 'na própria vez não se reivindica')
    eu('f1c4')
    check(p.js("$('liveText').textContent.includes('saiu')&&!$('liveClaim').hidden&&!$('liveHalf').hidden"), True, 'o próprio lance não apaga o aviso')
    check(p.js("$('toast').textContent.includes('já pode reivindicar')"), True)
    p.shot('v45-reivindicar')
    # Calado por um tempo, o Lichess está dizendo que ele voltou.
    p.until("$('liveClaim').hidden&&!$('liveText').textContent.includes('saiu')", 8)
    fake.sumir(0)
    p.until("!$('liveClaim').hidden")
    p.click('liveClaim')
    p.until("live?.over&&!locked", 10)
    check(p.js("[ended,path[0].headers.Result]"), ['Brancas vencem por saída do adversário', '1-0'])
    # Empate no lugar da vitória.
    comeca('sair0002')
    eu('e2e4');eles('e7e5');eu('g1f3')
    fake.sumir(0)
    p.until("!$('liveHalf').hidden")
    p.click('liveHalf')
    p.until("live?.over&&!locked", 10)
    check(p.js("[ended,path[0].headers.Result]"), ['Empate por saída do adversário', '1/2-1/2'])
    # Pedir para voltar, desistir do pedido, e o Lichess que diz sim e não faz.
    comeca('sair0003')
    eu('g1f3')
    check(vejo('liveBack'), False)
    eles('g8f6')
    p.click('liveBack')
    p.until("$('liveText').textContent==='Você pediu para voltar o lance.'&&$('liveBack').textContent==='Cancelar o pedido'&&!$('liveBack').disabled")
    p.shot('v45-voltar')
    p.click('liveBack')
    p.until("$('liveBack').textContent==='Pedir para voltar'&&!$('liveBack').disabled")
    fake.surdo = True
    p.click('liveBack')
    p.until("$('toast').textContent.includes('desligado a volta de lances')", 6)
    fake.surdo = False
    # Setas feitas à mão durante a partida saem de uma vez, e o aviso traz de volta.
    p.js("setDrawing('e2','e4','R');setDrawing('d2','d4','G')")
    check(p.js("!$('clearBtn').hidden"), True)
    p.click('clearBtn')
    check(p.js("[drawnNodes().length,$('clearBtn').hidden]"), [0, True])
    p.js("$('toast').querySelector('button').click()")
    check(p.js("drawnAt(path[at])"), 2)
    p.click('clearBtn')
    # Proposta de empate: outra, só depois de vinte lances.
    p.click('liveDraw')
    p.until("$('liveText').textContent==='Você propôs empate.'&&$('liveDraw').disabled")
    eu('f3g1');eles('f6g8');eu('g1f3')
    check(p.js("$('liveDraw').disabled&&$('liveDraw').title.includes('dez jogadas')"), True)
    eles('g8f6');eu('f3g1');eles('f6g8')
    # Posição repetida três vezes: o Lichess segue, e o Seadevil também.
    p.until("$('liveDraw').textContent==='Reivindicar empate'&&!$('liveDraw').disabled")
    check(p.js('ended'), '', 'a repetição não encerra a partida do Lichess')
    p.shot('v45-repetida')
    eu('e2e4')
    p.until("$('liveDraw').textContent==='Propor empate'")
    fake.end('resign', 'white')
    p.until("live?.over&&!locked", 10)
    # Desafio recusado com motivo, venha ele antes ou depois da outra conexão.
    p.click('overReview')
    p.js("dropLive()")
    fake.game = None
    for antes in (True, False):
        fake.desafio = None
        p.js("openLobby()")
        p.until("!!$('findGame')")
        p.js("choose('foe',1);$('friend').value='rival'")
        p.click('findGame')
        Page.wait(lambda: fake.desafio, 5, 'desafio enviado')
        p.until("!!room.busca")
        time.sleep(.4)
        d = fake.desafio
        aviso = lambda: fake.tell(type='challengeDeclined', challenge=dict(id=d['id'], declineReasonKey='toofast'))
        if antes:aviso();time.sleep(.3)
        d['resposta'] = 'declined'
        if not antes:time.sleep(.5);aviso()
        p.until("$('lobbyNews').textContent==='O desafio foi recusado. Prefere um ritmo mais lento.'", 6)
        p.js('closeModal()')
    jogar.CALADO = calado
    check(p.errors, [], 'erros')
    return p


def professor():
    """MCP: o programa de IA pergunta por texto, a tela responde, mostra a posição e espera o lance."""
    app, url = serve()
    env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}
    mcp = subprocess.Popen([sys.executable, '-B', str(ROOT / 'professor.py')], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env)
    atexit.register(mcp.kill)
    seq = [0]
    def rpc(method, **params):
        seq[0] += 1
        mcp.stdin.write(json.dumps(dict(jsonrpc='2.0', id=seq[0], method=method, params=params)) + '\n')
        mcp.stdin.flush()
        r = json.loads(mcp.stdout.readline())
        check(r['id'], seq[0])
        return r
    def tool(name, bad=False, **args):
        r = rpc('tools/call', name=name, arguments=args)['result']
        check(r['isError'], bad, name + ': ' + r['content'][0]['text'][:200])
        return r['content'][0]['text'] if bad else json.loads(r['content'][0]['text'])
    r = rpc('initialize', protocolVersion='2025-06-18', capabilities={}, clientInfo=dict(name='teste', version='1'))['result']
    check((r['protocolVersion'], 'tools' in r['capabilities'], 'português' in r['instructions']), ('2025-06-18', True, True))
    mcp.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
    check(len(rpc('tools/list')['result']['tools']), 25)
    check(rpc('nada')['error']['code'], -32601)
    check('não está aberto' in tool('ver_tabuleiro', bad=True), True)
    app.publicar(url[7:-1])
    check(oct(Path(DADOS.name, 'professor.json').stat().st_mode & 0o777), '0o600')
    check('nenhuma aba' in tool('ver_tabuleiro', bad=True), True)
    p = Page(url)
    p.until(READY)
    d = tool('ver_tabuleiro')
    check((d['posicao'], len(d['lances']), d['vez']), (p.js('g.fen()'), 8, 'brancas'))
    check(len(d['sugestoes_na_tela']), 3)
    # Avaliar uma ideia não mexe na tela.
    before = p.js("[path.length,at,power]")
    d = tool('avaliar_posicao', fen='6k1/5ppp/8/8/8/8/5PPP/4R1K1 w - - 0 1', segundos=.4)
    check((d['linhas'][0]['linha'], d['linhas'][0]['avaliacao']), ('1. Te8#', 'brancas dão mate em 1'))
    d = tool('avaliar_posicao', lances=['O-O', 'Cxe4'], segundos=.4, linhas=1)
    check((d['depois_de'], len(d['linhas'])), ('O-O Cxe4', 1), 'notação em português')
    check('pode ser rei ou torre' in tool('avaliar_posicao', bad=True, fen='4k3/8/8/8/8/8/8/3RK3 w - - 0 1'.replace('3RK3', 'R3K3'), lances=['Rd1']), True)
    check('Lance impossível' in tool('avaliar_posicao', bad=True, lances=['Dh8']), True)
    p.until(READY)
    check(p.js("[path.length,at,power]"), before)
    # Mostrar, perguntar e esperar a resposta.
    d = tool('mostrar_no_tabuleiro', meio_lance=2, texto='Olhe o centro.\nQual é o plano?', setas=['d2d4', 'e5'], pergunta=True)
    check((d['meio_lance_atual'], p.js("$('lessonBar').hidden"), p.js("power"), p.js("$('arrows').querySelectorAll('path,circle').length")), (2, False, False, 2))
    p.shot('professor')
    check(tool('esperar_lance', segundos=5)['respondeu'], False)
    got = {}
    t = threading.Thread(target=lambda: got.update(tool('esperar_lance', segundos=20)))
    t.start()
    time.sleep(.5)
    p.play('d2d4')
    t.join(10)
    check((got.get('respondeu'), got.get('lance')), (True, 'd4'))
    check(('classificacao' in got, 'perda_em_peoes' in got, got.get('melhor', '')[:2]), (True, True, '2.'), str(got))
    check(p.js("path[2].kids.length"), 2, 'resposta vira variante')
    p.click('lessonEnd')
    p.until(READY)
    # Variante e posição nova. O estudo anterior continua guardado.
    tool('mostrar_no_tabuleiro', meio_lance=0, texto='Compare.', lances=['c4', 'e5'])
    check(p.js("[at,path[2].m]"), [2, 'e7e5'])
    tool('mostrar_no_tabuleiro', fen='8/8/8/4k3/8/8/4P3/4K3 w - - 0 1', texto='Oposição.')
    check((p.js("base.split(' ')[0]"), p.js("get('recent',[]).length>0")), ('8/8/8/4k3/8/8/4P3/4K3', True))
    # Partida inteira.
    p.js("readGame('[White \"Aluno_X\"]\\n[Black \"Z\"]\\n\\n1. e4 e5 2. Nf3 Nc6 3. Bc4 Nd4 4. Nxe5 Qg5 5. Nxf7 Qxg2 6. Rf1 Qxe4+ 7. Be2 Nf3# 0-1')")
    d = tool('analisar_partida')
    check(any(m['quem'] == 'brancas' and m['melhor'] for m in d['momentos']), True, 'acha o erro')
    p.shot('professor-analise')
    # Aula real, 24/12/2026: a resposta do exercício abria uma variante e o ponto seguinte saía dela, não da partida.
    p.js("readGame(%s)" % json.dumps('[White "legend"]\n[Black "Aluno_X"]\n\n1. g4 d5 2. h3 e5 3. Bg2 Nc6 4. c3 Be6 5. d4 f6 6. e4 exd4 7. cxd4 Nge7 8. Nc3 Qd7 9. Bf4 O-O-O 10. Nge2 Kb8 11. Qa4 g5 12. Bg3 dxe4 13. Bxe4 Nd5 14. Nb5 Bb4+ 15. Kf1 Bd6 16. Nxd6 cxd6 17. Rc1 h5 18. Qb5 Nce7 19. Qa5 hxg4 20. Bxd5 Bxd5 21. Qb4 Bxh1 22. Bxd6+ Qxd6 0-1'))
    real = p.js("[29,35].map(i=>boardAt(i).fen())")
    check(tool('ver_tabuleiro').get('partida_analisada'), False)
    check(tool('mostrar_no_tabuleiro', meio_lance=29, texto='E agora?', pergunta=True)['posicao'], real[0])
    # Joga antes de o professor começar a esperar, e continua a variante.
    p.play('b4a5')
    d = tool('esperar_lance', segundos=10)
    check((d['lance'], d['perda_em_peoes'] < .8, d['classificacao'] in ('melhor lance', 'tão bom quanto o melhor', 'bom lance')), ('Ba5', True, True), str(d))
    check(tool('esperar_lance', segundos=5)['respondeu'], False)
    d = tool('ver_tabuleiro')
    check((d['linha'], d['saiu_da_partida_no_meio_lance'], len(d['lances']), d['variante_na_tela'][0]['lance']), ('variante', 29, 44, '15... Ba5'))
    p.shot('professor-variante')
    d = tool('mostrar_no_tabuleiro', meio_lance=35, texto='Outro momento.', pergunta=True)
    check((d['posicao'], d['linha'], d['meio_lance_atual']), (real[1], 'principal', 35))
    # Resposta ruim não ganha elogio: o cavalo de graça.
    p.play('d5e3')
    d = tool('esperar_lance', segundos=10)
    check(d['perda_em_peoes'] > 1 and d['classificacao'].startswith('erro'), True, str(d))
    p.click('lessonBack')
    check(p.js("[at,path.length,strayed(),power,$('lessonBar').hidden]"), [35, 45, False, True, True])
    # Avaliar pelo número do lance, com a tela em outro lugar.
    d = tool('avaliar_posicao', meio_lance=29, lances=['Bd6'], segundos=.4, linhas=1)
    check((d['depois_de'], d['posicao'].split(' ')[0]), ('Bd6', p.js("boardAt(30).fen().split(' ')[0]")))
    check('vai do meio-lance 0 ao 44' in tool('avaliar_posicao', bad=True, meio_lance=99), True)
    # Ameaça: mate do pastor e uma posição em xeque.
    d = tool('ver_ameaca', fen='r1bqkbnr/pppp1ppp/2n5/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 3 3')
    check((d['quem_ameaca'], 'Dxf7#' in d['ameaca'], d['gravidade']), ('brancas', True, 'ameaça séria'))
    check(tool('ver_ameaca', meio_lance=28)['ameaca'], None, 'em xeque')
    # Posição de aula e volta à partida, com as variantes guardadas.
    tool('mostrar_no_tabuleiro', fen='8/8/8/4k3/8/8/4P3/4K3 w - - 0 1', texto='Oposição.')
    d = tool('ver_tabuleiro')
    check((d['linha'], tool('avaliar_posicao', meio_lance=29, segundos=.3)['posicao']), ('aula', real[0]))
    d = tool('voltar_a_partida', meio_lance=30)
    check((d['linha'], d['meio_lance_atual'], p.js("path[29].kids.length"), p.js("path[0].headers.Black")), ('principal', 30, 2, 'Aluno_X'))
    # Momentos críticos sem analisar de novo, e o lado pelo nome da conta.
    tool('analisar_partida')
    app.lichess.conta = lambda: dict(nome='Aluno_X')
    d = tool('ver_tabuleiro')
    check((27 in [m['meio_lance'] for m in d['momentos_criticos']], d['lado_da_pessoa']), (True, 'pretas'))
    p.until(READY)
    # Bases do usuário.
    import bases, treino
    pgn = '[White "Aluno_X"]\n[Black "Z"]\n[Result "0-1"]\n[Date "2026.12.01"]\n\n1. e4 e5 2. Nf3 Nc6 3. Bc4 Nd4 4. Nxe5 Qg5 0-1\n'
    check('não há partidas' in str(tool('listar_partidas')).lower(), True)
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):bases.criar('lichess-aluno_x', io.BytesIO(pgn.encode()), dict(nome='Partidas de Aluno_X', jogador='Aluno_X'))
    d = tool('listar_partidas')
    check((d['base'], d['partidas'][0]['pretas']), ('lichess-aluno_x', 'Z'))
    check('ainda não examinou' in tool('meus_erros', bad=True), True)
    with contextlib.closing(bases.abrir(bases.caminho('lichess-aluno_x'))) as con:
        con.execute('INSERT INTO erros VALUES(1,6,?,?,?,30,-150,NULL)', (bases.INICIAL, 'e2e4 e7e5 g1f3 b8c6 f1c4 c6d4 f3e5', 'f3d4 e5d4'))
        con.commit()
    d = tool('meus_erros')
    check((d['erros'][0]['jogou'], d['erros'][0]['quem'], d['erros'][0]['meio_lance']), ('f3e5', 'brancas', 7))
    d = tool('abrir_partida', base='lichess-aluno_x', id=1)
    check((len(d['lances']), p.js("path[0].headers.White")), (8, 'Aluno_X'))
    d = tool('aberturas_jogadas', fen=bases.INICIAL)
    check(d['lances'][0]['partidas'], 1)
    # Exercício em andamento: vê, mas não mexe.
    p.js("startEnding('dama')")
    check(tool('ver_tabuleiro')['exercicio_em_andamento'].startswith('final básico'), True)
    check('no meio de um exercício' in tool('mostrar_no_tabuleiro', bad=True, texto='x', meio_lance=0), True)
    p.js("quitEnding()")
    # Sem a chave, ou vindo de uma página, não há resposta.
    for head in ({'X-Gambito': 'x'}, {'X-Gambito': app.CHAVE, 'Origin': 'http://exemplo.com'}, {'X-Gambito': app.TOKEN}):
        try:
            urllib.request.urlopen(urllib.request.Request(url + 'professor', b'{"nome":"ver_tabuleiro"}', head))
            raise AssertionError('professor aceitou pedido sem chave')
        except urllib.error.HTTPError as e:check(e.code, 403)
    check(p.errors, [], 'erros')
    mcp.stdin.close()
    mcp.wait(5)
    return p


FALSO_CLAUDE = """#!%s
import sys, json, time, os
open(os.environ['GAMBITO_DADOS'] + '/claude-args.json', 'a').write(json.dumps(dict(args=sys.argv[1:], chave='ANTHROPIC_API_KEY' in os.environ, pasta=os.getcwd())) + chr(10))
sai = lambda **d: print(json.dumps(d), flush=True)
def texto(t):
    sai(type='stream_event', event=dict(type='content_block_start', content_block=dict(type='text', text='')))
    for i in range(0, len(t), 9):
        sai(type='stream_event', event=dict(type='content_block_delta', delta=dict(type='text_delta', text=t[i:i + 9])))
        time.sleep(.01)
sai(type='system', subtype='init')
for linha in sys.stdin:
    t = json.loads(linha)['message']['content'][0]['text']
    open(os.environ['GAMBITO_DADOS'] + '/claude-ouviu.txt', 'a').write(t + chr(10) + '=====' + chr(10))
    fala = t.split('</tela>')[-1]
    if 'morre' in fala:sys.exit('Invalid API key. Please run /login')
    if 'limite' in fala:
        texto('You have hit your session limit')
        sai(type='result', is_error=True, result='You have hit your session limit')
        continue
    sai(type='stream_event', event=dict(type='content_block_start', content_block=dict(type='tool_use', name='mcp__gambito__avaliar_posicao')))
    time.sleep(4 if 'devagar' in fala else .4)
    sai(type='user', message={})
    texto('As brancas jogam **Bb5** <img src=x onerror=alert(1)>.' + chr(10) + chr(10) + '- controla o centro' + chr(10) + '- prepara o roque' + chr(10) + chr(10) + '1. e4 continua sendo lance.')
    sai(type='result', is_error=False, result='')
"""


def tutor():
    """Professor na coluna: conversa, fila, parar, limite, queda, conta fechada e computador sem o Claude."""
    import stat
    app, url = serve()
    d = Path(DADOS.name)
    falso = d / 'claude'
    falso.write_text(FALSO_CLAUDE % sys.executable)
    falso.chmod(0o755)
    os.environ['GAMBITO_CLAUDE'] = str(falso)
    os.environ['ANTHROPIC_API_KEY'] = 'teste'
    p = Page(url)
    p.until(READY)
    ouviu = lambda: (d / 'claude-ouviu.txt').read_text().split('=====\n')[:-1]
    p.click('lesson')
    p.until("$('tutorLog').textContent.includes('Pergunte sobre')")
    check(p.js("[$('tutor').hidden,getComputedStyle($('moves')).display,$('controls').offsetHeight>0,app=$('tutorLog').querySelectorAll('.tutorAsks button').length]"), [False, 'none', True, 5])
    p.shot('tutor-vazio')
    p.js("$('tutorLog').querySelector('.tutorAsks button').click()")
    p.until("tutor.fazendo==='Conferindo com o motor'")
    p.until("!tutor.pensando&&tutor.mensagens.length===2")
    # O texto do professor não vira código. Negrito e lista aparecem; um lance não vira item.
    check(p.js("[$('tutorLog').querySelectorAll('img').length,$('tutorLog').querySelector('.professor b').textContent,$('tutorLog').querySelectorAll('.professor li').length,$('tutorLog').textContent.includes('1. e4 continua')]"), [0, 'Bb5', 2, True])
    check([p.js('g.fen()') in ouviu()[0], '<tela>' in ouviu()[0], 'sugestoes_na_tela' in ouviu()[0]], [True, True, True])
    a = json.loads((d / 'claude-args.json').read_text().splitlines()[0])
    arg = lambda n: a['args'][a['args'].index(n) + 1]
    check([arg('--tools'), arg('--allowedTools'), arg('--setting-sources'), '--strict-mcp-config' in a['args'], list(json.loads(arg('--mcp-config'))['mcpServers']), a['chave'], arg('--model')], ['', 'mcp__gambito', '', True, ['gambito'], False, 'sonnet'])
    # Escrever durante a resposta: a segunda pergunta espera a vez. O tabuleiro segue livre.
    p.js("$('tutorText').value='devagar';$('tutorText').focus()")
    p.key('Enter')
    p.until('tutor.pensando')
    p.js("$('tutorText').value='segunda';$('tutorForm').requestSubmit()")
    p.until("tutor.mensagens.filter(m=>m.de==='pessoa').length===3")
    p.click('prev')
    check(p.js('at'), 7)
    p.until("!tutor.pensando&&tutor.mensagens.filter(m=>m.de==='professor').length===3", 12)
    check([len(ouviu()), ouviu()[2].strip().endswith('segunda'), len((d / 'claude-args.json').read_text().splitlines())], [3, True, 1])
    check(p.js("(b=>b.scrollHeight-b.scrollTop-b.clientHeight<3)($('tutorLog'))"), True, 'última resposta à vista')
    p.js("$('left').parentElement.querySelector('#lessonBar').hidden=false")
    time.sleep(.3)
    check(p.js("(b=>b.scrollHeight-b.scrollTop-b.clientHeight<3)($('tutorLog'))"), True, 'continua à vista quando o painel encolhe')
    p.shot('tutor-conversa')
    p.js('render()')
    # Parar fecha o programa; a pergunta seguinte reabre e leva o fio da conversa.
    p.js("tutorSend('devagar')")
    p.until('tutor.pensando&&tutor.fazendo!=="Pensando"')
    velho = app.professora.processo
    p.click('tutorStop')
    p.until("!tutor.pensando&&tutor.mensagens.at(-1).de==='aviso'")
    velho.wait(5)
    p.js("$('tutorModel').value='1';$('tutorModel').onchange();tutorSend('limite')")
    p.until("tutor.mensagens.at(-1).texto.startsWith('O limite de uso')")
    check(['Continuação desta conversa' in ouviu()[-1], json.loads((d / 'claude-args.json').read_text().splitlines()[-1])['args'][-1], p.js("tutor.mensagens.some(m=>/session limit/.test(m.texto))")], [True, 'opus', False])
    p.js("tutorSend('morre')")
    p.until("!tutor.pensando&&tutor.mensagens.at(-1).texto.includes('não está com a conta aberta')")
    # Mensagem escrita encerra a espera por um lance no tabuleiro.
    p.js("window.espera=lessons.esperar({segundos:30});setTimeout(()=>tutorSend('não sei'),300)")
    check(p.js("espera.then(r=>[r.respondeu,r.observacao.includes('escreveu na conversa')])"), [False, True])
    p.until('!tutor.pensando', 8)
    # Fechar volta à notação; reabrir mostra a mesma conversa. Conversa nova apaga.
    p.click('tutorClose')
    check(p.js("[$('tutor').hidden,getComputedStyle($('moves')).display!=='none',$('lesson').classList.contains('on')]"), [True, True, False])
    p.click('lesson')
    p.until("$('tutorLog').querySelectorAll('.talkMsg').length>6")
    p.click('tutorNew')
    p.until("$('tutorLog').textContent.includes('Pergunte sobre')")
    # Uma partida no Lichess tira o professor do ar e do computador.
    p.js("tutorSend('devagar')")
    p.until('tutor.pensando')
    velho = app.professora.processo
    app.travar()
    velho.wait(5)
    check(app.professora.processo, None)
    # Sem conversa, ele sai da memória sozinho.
    app.professora.falar('oi')
    p.wait(lambda: not app.professora.pensando, 8, 'resposta')
    app.professora.usada -= 700
    app.professora.descansar()
    check(app.professora.processo, None)
    # Computador sem o Claude.
    os.environ['GAMBITO_CLAUDE'] = os.environ['GAMBITO_CODEX'] = ''
    p.open(url)
    p.until(READY)
    p.click('lesson')
    p.until("!!$('tutorOther')")
    check(p.js("$('tutorForm').hidden"), True)
    p.shot('tutor-sem')
    p.click('tutorOther')
    check(p.js("$('note').value.includes(g.fen())"), True)
    p.key('Escape')
    return p


FALSO_CODEX = """#!%s
import sys, json, time, os
d = os.environ['GAMBITO_DADOS']
open(d + '/codex-args.json', 'a').write(json.dumps(dict(args=sys.argv[1:], chave=os.environ.get('GAMBITO_CHAVE_GPT'), solta='OPENAI_API_KEY' in os.environ)) + chr(10))
sai = lambda **m: print(json.dumps(m), flush=True)
for linha in sys.stdin:
    m = json.loads(linha)
    if m.get('method') == 'thread/start':
        open(d + '/codex-conversa.json', 'w').write(linha)
        time.sleep(.2)
        sai(id=m['id'], result=dict(thread=dict(id='c1')))
        sai(id='licenca', method='item/commandExecution/requestApproval', params={})
    elif m.get('id') == 'licenca':open(d + '/codex-licenca.json', 'w').write(linha)
    elif m.get('method') == 'turn/start':
        t = m['params']['input'][0]['text']
        open(d + '/codex-ouviu.txt', 'a').write(t + chr(10) + '=====' + chr(10))
        sai(id=m['id'], result=dict(turn=dict(id='t')))
        if 'recusa' in t.split('</tela>')[-1].split('Agora a pessoa diz:')[-1]:
            sai(method='error', params=dict(willRetry=True, error=dict(message='Reconnecting... 1/5', codexErrorInfo=dict(responseStreamDisconnected=dict(httpStatusCode=401)))))
            time.sleep(30)
        sai(method='item/started', params=dict(item=dict(type='mcpToolCall', tool='avaliar_posicao')))
        time.sleep(.4)
        sai(method='item/completed', params=dict(item=dict(type='mcpToolCall', tool='avaliar_posicao')))
        sai(method='item/started', params=dict(item=dict(type='agentMessage', text='')))
        for x in ('Aqui e o ', '**GPT**.'):sai(method='item/agentMessage/delta', params=dict(delta=x))
        sai(method='turn/completed', params=dict(turn=dict(status='completed')))
"""


def professores():
    """Trocar entre Claude e GPT na mesma conversa, e guardar, trocar e apagar chaves de API."""
    app, url = serve()
    d = Path(DADOS.name)
    for nome, texto in (('claude', FALSO_CLAUDE), ('codex', FALSO_CODEX)):
        (d / nome).write_text(texto % sys.executable)
        (d / nome).chmod(0o755)
        os.environ['GAMBITO_' + nome.upper()] = str(d / nome)
        for f in d.glob(nome + '-*'):f.unlink()
    os.environ['OPENAI_API_KEY'] = 'do-ambiente'
    p = Page(url)
    p.until(READY)
    p.click('lesson')
    p.until("$('tutorLog').textContent.includes('limite do seu plano do Claude')")
    p.js("tutorSend('oi')")
    p.until("!tutor.pensando&&tutor.mensagens.length===2")
    p.js("$('tutorModel').value='2';$('tutorModel').onchange();tutorSend('e agora?')")
    p.until("tutor.fazendo==='Conferindo com o motor'")
    p.until("!tutor.pensando&&tutor.mensagens.at(-1).texto==='Aqui e o **GPT**.'")
    ouviu = lambda: (d / 'codex-ouviu.txt').read_text().split('=====\n')[:-1]
    args = lambda: json.loads((d / 'codex-args.json').read_text().splitlines()[-1])
    check(['Continuação desta conversa' in ouviu()[0], 'Bb5' in ouviu()[0], '<tela>' in ouviu()[0]], [True, True, True], 'o GPT recebe o fio da conversa')
    c = json.loads((d / 'codex-conversa.json').read_text())['params']
    check([c['sandbox'], c['approvalPolicy'], c['ephemeral'], 'professor particular' in c['baseInstructions']], ['read-only', 'never', True, True])
    a = args()
    desligado = [a['args'][i + 1] for i, x in enumerate(a['args']) if x == '--disable']
    check([{'shell_tool', 'unified_exec', 'view_image', 'apps', 'plugins', 'computer_use'} <= set(desligado), 'web_search="disabled"' in a['args'], a['chave'], a['solta'], any('model_provider' in x for x in a['args'])], [True, True, None, False, False])
    check(any('GAMBITO_DADOS="%s"' % d in x for x in a['args']), True, 'as ferramentas falam com este Gambito, e não com outro aberto')
    check('error' in json.loads((d / 'codex-licenca.json').read_text()), True, 'pedido de licença recusado')
    # A segunda pergunta segue no mesmo programa.
    p.js("tutorSend('mais uma')")
    p.until("!tutor.pensando&&tutor.mensagens.length===6")
    check([len((d / 'codex-args.json').read_text().splitlines()), 'Continuação' in ouviu()[1]], [1, False])
    # Chave de API: conferida, guardada, usada e nunca devolvida à tela.
    chave = 'sk-teste-' + '7' * 40
    p.click('tutorKeys')
    p.until("!!document.querySelector('[data-service=gpt] input')")
    p.shot('chaves')
    campo = lambda id, v: p.js("(b=>{b.querySelector('input').value=%s;b.querySelector('form').requestSubmit()})(document.querySelector('[data-service=%s]'))" % (json.dumps(v), id))
    campo('claude', chave)
    p.until("document.querySelector('[data-service=claude] .bad').textContent.includes('do GPT')")
    campo('gpt', 'minha senha')
    p.until("document.querySelector('[data-service=gpt] .bad').textContent.includes('não parece uma chave')")
    campo('gpt', chave)
    p.until("!!document.querySelector('[data-service=gpt] .undo')")
    check(p.js("[document.documentElement.innerHTML.includes(%r),JSON.stringify(tutor).includes(%r),$('modal').textContent.includes('Usando a sua chave de API'),$('modal').textContent.includes('só até você fechar')]" % (chave, chave)), [False, False, True, True])
    p.shot('chave-guardada')
    p.key('Escape')
    p.js("tutorSend('com chave')")
    p.until("!tutor.pensando&&tutor.mensagens.length===8")
    check([args()['chave'] == chave, 'model_provider="gambito"' in args()['args'], chave in ' '.join(args()['args'])], [True, True, False], 'a chave vai só pela memória do programa')
    p.js("tutorSend('recusa')")
    p.until("tutor.mensagens.at(-1).texto.startsWith('A chave de API do GPT foi recusada')", 5)
    check(app.professora.processo, None)
    check([str(f) for f in d.rglob('*') if f.is_file() and f.name != 'codex-args.json' and chave.encode() in f.read_bytes()], [], 'a chave não fica em arquivo')
    p.click('tutorKeys')
    p.until("!!document.querySelector('[data-service=gpt] .undo')")
    p.js("document.querySelector('[data-service=gpt] .undo').click()")
    p.until("$('modal').textContent.includes('voltou à conta')")
    p.key('Escape')
    p.js("tutorSend('sem chave')")
    p.until("!tutor.pensando&&tutor.mensagens.at(-1).texto.includes('GPT')&&tutor.mensagens.at(-1).de==='professor'")
    check(args()['chave'], None)
    # Só o escolhido precisa estar instalado.
    os.environ['GAMBITO_CODEX'] = ''
    p.js("ask('aula').then(d=>{tutor=d;tutorDraw()})")
    p.until("!!$('tutorOther')&&$('tutorForm').hidden")
    p.js("$('tutorModel').value='0';$('tutorModel').onchange()")
    check(p.js("$('tutorForm').hidden"), False)
    app.professora.fechar()
    return p


def teclas():
    """Quem escreve num campo escreve: nenhuma letra, seta ou tecla vira atalho."""
    app, url = serve()
    os.environ['GAMBITO_CLAUDE'] = sys.executable
    p = Page(url)
    p.until(READY)
    p.js("window.antes=()=>JSON.stringify([at,flip,cfg,!!threat,$('explorer').hidden,$('modal').open,path.length,pane])")
    p.click('lesson')
    p.until("!$('tutorForm').hidden")
    antes = p.js("$('tutorText').focus(),antes()")
    tudo = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 áéíóúâêôãõàçÇ?!.,;:-+=/()[]"@#%&*_'
    for c in tudo:p.key(c)
    check(p.js("$('tutorText').value"), tudo)
    for k in ('ArrowLeft', 'ArrowRight', 'Home', 'End', 'Delete'):p.key(k)
    check([p.js("antes()"), p.js("document.activeElement.id")], [antes, 'tutorText'], 'nada mudou fora do campo')
    # Esc sai do campo e devolve os atalhos.
    p.key('Escape')
    check(p.js("document.activeElement.id"), '')
    p.key('f')
    check(p.js("flip"), True)
    p.key('ArrowLeft')
    check(p.js("at"), json.loads(antes)[0] - 1)
    # Todo campo de texto do tabuleiro, inclusive a conversa do Lichess.
    ids = p.js("[...$('desk').querySelectorAll('textarea,input:not([type=checkbox]):not([type=range]):not([type=hidden])')].map(e=>e.id)")
    check({'tutorText', 'chatText'} <= set(ids), True)
    for i in ids:
        p.js("(e=>{e.closest('[hidden]')&&(window.vi=e.closest('[hidden]'),vi.hidden=false);e.value='';e.focus()})($('%s'))" % i)
        antes = p.js("antes()")
        for c in 'abfhmstx':p.key(c)
        check([p.js("$('%s').value" % i), p.js("antes()")], ['abfhmstx', antes], i)
        p.js("$('%s').blur()" % i)
    # Depois de marcar uma caixa, os atalhos continuam valendo.
    p.js("showPane('wire');$('wireCalc').focus()")
    antes = p.js('flip')
    p.key('f')
    check(p.js('flip'), not antes)
    return p


def som():
    """Volume: botão, régua, mudo pela tecla M, preferências e sinal que nunca estoura."""
    app, url = serve()
    p = Page(url)
    p.until(READY)
    check(p.js("[volume(),soundGain(70),$('soundBox').hidden,/Volume das peças: 70%/.test($('soundBtn').title)]"), [70, 1, True, True])
    p.click('soundBtn')
    check(p.js("(b=>[b.width>150,b.left>=0,b.right<=innerWidth,b.top>0,b.bottom<=$('soundBtn').getBoundingClientRect().top,document.activeElement.id])($('soundBox').getBoundingClientRect())"), [True, True, True, True, True, 'soundLevel'])
    p.shot('volume')
    # Na régua, as setas mudam o volume, e não o lance.
    onde = p.js('at')
    p.key('ArrowRight')
    check(p.js("[at,volume(),get('cfg').loud,$('soundText').textContent]"), [onde, 75, 75, '75%'])
    p.click('soundMute')
    check(p.js("[volume(),loudness(),$('soundText').textContent,$('soundLevel').value]"), [0, 75, 'Mudo', '0'])
    p.key('Escape')
    check(p.js("[$('soundBox').hidden,document.activeElement.id]"), [True, 'soundBtn'])
    p.js("window.tocou=0;window.velho=AudioBufferSourceNode.prototype.start;AudioBufferSourceNode.prototype.start=function(){tocou++;return velho.call(this)}")
    p.click('prev')
    check(p.js('tocou'), 0, 'mudo é mudo')
    p.key('m')
    check(p.js("[volume(),tocou]"), [75, 1])
    p.js("$('soundLevel').value=0;$('soundLevel').oninput()")
    check(p.js("[volume(),loudness()]"), [0, 75])
    p.key('m')
    # O sinal de verdade, em cada volume: mais alto a cada passo e sem passar do limite.
    p.js("""window.mede=async v=>{
      const o=new OfflineAudioContext(1,48000*.3,48000),real=audio;audio=o;rounder=null;buffers={};lastSound={}
      sound('move',v);const b=(await o.startRendering()).getChannelData(0);audio=real;rounder=null;buffers={}
      return [Math.max(...b.map(Math.abs)),Math.sqrt(b.reduce((s,x)=>s+x*x,0)/b.length)]}""")
    m = [p.js("mede(%d)" % v) for v in (5, 35, 70, 75, 100)]
    print('   pico e força por volume:', [[round(x, 3) for x in y] for y in m])
    check([all(a[1] < b[1] for a, b in zip(m, m[1:])), max(x[0] for x in m) <= 1, m[4][1] > m[2][1] * 1.4], [True, True, True])
    # Nas preferências, a mesma régua.
    p.click('settings')
    check(p.js("[$('sounds').value,$('soundsText').textContent]"), ['75', '75%'])
    p.js("$('sounds').value=40;$('sounds').oninput();$('sounds').onchange()")
    p.shot('preferencias-volume')
    p.click('apply')
    check(p.js("[volume(),get('cfg').loud,get('cfg').mute]"), [40, 40, False])
    return p


def duas_barras():
    """Duelo entre motores diferentes: uma barra para cada um. E a conversa com os motores."""
    app, url = serve()
    d = Path(DADOS.name)
    # O segundo motor vê tudo três peões melhor para quem joga.
    f = d / 'otimista'
    f.write_text("#!/bin/sh\n'%s' | sed -u 's/^id name .*/id name Otimista/;s/score cp -*[0-9]*/score cp 300/'\n" % app.ENGINE)
    f.chmod(0o755)
    p = Page(url)
    p.until(READY)
    check(p.js("[$('evalPair').hidden,$('eval').hidden,$('eval').title]"), [True, False, 'Avaliação de ' + p.js("$('engineName').textContent")])
    board = p.js("(({x,y,width})=>[x,y,width])($('board').getBoundingClientRect())")
    p.js("ask('indicar',{caminho:%r}).then(loadMotors)" % str(f))
    outro = p.js("motorList.find(m=>m.nome==='Otimista').id")
    p.js("setup();startDuel({type:'fixed',ms:250,delay:250,engines:{w:'',b:%s}})" % json.dumps(outro))
    p.until("at>=4&&duelView('w')!=null&&duelView('b')!=null", 15)
    v = p.js("[$('evalPair').hidden,$('eval').hidden,duelView('b'),$('barb').style.height===barHeight(-300)+'%'||$('barb').style.height,$('vieww').hidden,$('viewb').textContent,$('barw').parentElement.title]")
    check(v[:3] + v[4:6], [False, True, -300, False, '−3,00'])
    check([v[3] is True or v[3].startswith('25'), 'Stockfish' in v[6], abs(p.js("duelView('w')")) < 150], [True, True, True])
    check(p.js("(({x,y,width})=>[x,y,width])($('board').getBoundingClientRect())"), board, 'o tabuleiro não sai do lugar')
    p.shot('duas-barras')
    p.js("turn()")
    check(p.js("getComputedStyle($('barw').parentElement).flexDirection"), 'column-reverse')
    p.js("turn();pauseDuel()")
    p.until("$('evalPair').hidden&&!$('eval').hidden&&$('vieww').hidden")
    # Notas de motores diferentes não viram erro na notação, nem relatório. A análise da partida põe tudo na mesma régua.
    check(p.js("[path.slice(1,at).every((n,i)=>!verdict(path[i],n,whiteMoved(i+1))),report(),/[?]{2}/.test($('moves').textContent)]"), [True, None, False])
    p.click('review')
    p.until('!reviewing&&!!report()', 25)
    check(p.js("path.some(n=>n.by)"), False)
    p.js("clearClocks();pausedDuel=false")
    # O mesmo motor dos dois lados: uma barra basta.
    p.js("setup();startDuel({type:'fixed',ms:200,delay:200})")
    p.until('at>=2', 8)
    check(p.js("$('evalPair').hidden"), True)
    p.js("pauseDuel()")
    # A conversa mostra os dois lados e filtra.
    p.js("showPane('wire')")
    p.until("wireRows.some(r=>r[2]==='Otimista')&&$('wireLog').children.length>5")
    check(p.js("[wireShown().some(r=>r[4].startsWith('info depth')),wireShown().some(r=>r[3]==='>'&&r[4].startsWith('go movetime')),wireShown().some(r=>r[4].startsWith('bestmove')),$('wireWho').options.length>=3]"), [False, True, True, True])
    p.shot('conversa')
    p.js("$('wireCalc').click()")
    check(p.js("wireShown().some(r=>r[4].startsWith('info depth'))"), True)
    p.js("$('wireWho').value='Otimista';$('wireWho').onchange()")
    check(p.js("[...$('wireLog').children].every(e=>e.querySelector('b').textContent==='Otimista')&&$('wireLog').children.length>3"), True)
    n = p.js('wireLast')
    p.js("setup(start,['d4'])")
    p.until('wireLast>%d' % n)
    p.click('wireClose')
    check(p.js("[$('wire').hidden,pane]"), [True, ''])
    return p


def percorrer():
    """Ao andar pela partida: a barra não volta ao meio, as peças fazem som e os nomes levam ao Lichess."""
    app, url = serve()
    p = Page(url)
    p.until(READY)
    # Uma escuta no lugar do alto-falante: conta o que foi pedido e confere que os sons existem de verdade.
    p.js("window.heard=[];window.realSound=sound;sound=(k,v)=>{heard.push(k);return realSound(k,v)}")
    # De fábrica, uma batida só em qualquer lance.
    p.js("for(const m of ['e4','Nxe5+','O-O','exd8=Q#'])moveSound(m)")
    check(p.js('heard'), ['move'] * 4)
    p.js("heard=[];cfg.knocks=1")
    game = """[Site "https://lichess.org/abcdefgh"]\n[White "GM Fulano-1"]\n[Black "lichess AI level 3"]\n[WhiteElo "1500"]\n\n1. e4 d5 2. exd5 Qxd5 3. Nf3 Qe6+ 4. Be2 Nf6 5. O-O Qxe2 6. Qxe2 *"""
    p.js("cfg.ms=400;readGame(%s);go(0)" % json.dumps(game))
    p.until(READY)
    middle = 0
    for i in range(10):
        p.js("window.H=[];window.O?.disconnect();window.O=new MutationObserver(()=>H.push($('wBar').style.height));O.observe($('wBar'),{attributes:true,attributeFilter:['style']});$('next').click()")
        p.until(READY)
        middle += '50%' in p.js("H")
    check(middle, 0, 'barra volta ao meio')
    time.sleep(.2)
    check(p.js("heard"), ['move', 'move', 'capture', 'capture', 'move', 'move', 'check', 'move', 'move', 'castle', 'capture'])
    p.js("heard=[]")
    p.click('prev')
    p.click('first')
    check(p.js("heard"), ['move', 'move'])
    check(p.js("audio.state"), 'running')
    # Cada som tem corpo, não estoura e acaba em silêncio.
    for kind, length, top in p.js("Object.keys(soundKinds).map(k=>{const d=synth(k,48000);return [k,d.length/48000,Math.max(...d.map(Math.abs)),]})"):
        check(.03 < length < .4 and .2 < top <= .96, True, 'som %s: %.2f s, pico %.2f' % (kind, length, top))
    check(p.js("Math.abs(synth('move',48000).at(-1))<.001"), True)
    # Madeira: nem estalo nem sino. Ainda se ouve aos 12 milésimos e já acabou aos 80.
    check(p.js("woods.map(w=>{const d=synth('move',48000,w).map(Math.abs),top=(a,b)=>Math.max(...d.slice(a*48,b*48));return top(12,20)>.05&&top(80,170)<.03})"), [True] * 3)
    check(p.js("(()=>{const t=performance.now();for(let i=0;i<10;i++)synth('capture',48000,woods[2],i);return (performance.now()-t)/10<25})()"), True, 'som calculado depressa')
    p.click('settings')
    check(p.js("[wood(),$('woodKind').value]"), [2, '2'])
    p.js("choose('woodKind',0)")
    p.click('apply')
    check(p.js("get('cfg').wood"), 0)
    # Volume guardado, e o antigo "desligado" de fábrica não cala a versão nova.
    p.click('settings')
    p.js("$('sounds').value=0;$('sounds').onchange()")
    p.click('apply')
    check(p.js("[get('cfg').mute,volume(),loudness()]"), [True, 0, 70])
    # Ajustes de antes da 0.28: quatro degraus viram a régua.
    check(p.js("[undefined,0,1,2,3].map(v=>{cfg={...cfg,volume:v,mute:undefined,loud:undefined};return volume()})"), [70, 0, 35, 70, 80])
    p.js("cfg={...cfg,volume:undefined}")
    # Nomes: só conta do Lichess vira link.
    link = "[...document.querySelectorAll('.identity a')].map(a=>[a.href,a.target,a.rel])"
    check(p.js(link), [['https://lichess.org/@/Fulano-1', '_blank', 'noopener noreferrer']])
    p.shot('nomes')
    p.js("path[0].headers.Site='Wijk aan Zee';render()")
    check(p.js(link), [])
    # Pergunta do professor na tela: recarregar não deixa o motor desligado.
    p.js("lessons.mostrar({meio_lance:2,texto:'x',pergunta:true})")
    p.js("location.reload()")
    time.sleep(.4)
    p.until("typeof power==='boolean'&&power&&" + READY, 15)
    # Tela de nova partida.
    p.click('play')
    check(p.js("!!$('toLichess').querySelector('svg')"), True)
    time.sleep(.5)
    p.shot('nova-partida')
    p.js("closeModal();cfg.tone=1;theme()")
    p.click('play')
    p.js("choose('kind',3)")
    time.sleep(.5)
    p.shot('nova-partida-claro')
    check(p.errors, [], 'erros')
    return p


def minhas(jogos, jogador='Aluno'):
    """Cria a base de um jogador, como a baixada do Lichess."""
    import bases
    from contextlib import closing
    f = bases.pasta() / 'bases' / 'lichess-aluno.sqlite'
    f.parent.mkdir(exist_ok=True)
    with closing(bases.abrir(f, True)) as con:
        bases.importar(con, ''.join(jogos).encode().splitlines(True))
        con.executemany('INSERT OR REPLACE INTO sobre VALUES(?,?)', [('nome', 'Partidas de ' + jogador), ('jogador', jogador)])
        con.commit()


def jogo(n, corpo, res, brancas='Aluno', pretas='Rival', tc='600+0', fim='Normal'):
    return ('[Event "rated rapid game"]\n[Site "https://lichess.org/pag%05d"]\n[Date "2026.%02d.%02d"]\n[White "%s"]\n[Black "%s"]\n[Result "%s"]\n[UTCTime "10:00:00"]\n[WhiteElo "1500"]\n[BlackElo "1520"]\n[TimeControl "%s"]\n[Termination "%s"]\n\n%s %s\n\n'
        % (n, n // 28 % 12 + 1, n % 28 + 1, brancas, pretas, res, tc, fim, corpo, res))


# Trinta lances sem erro e uma dama entregue no lance 5, com a avaliação do Lichess.
LIMPA = '1. e4 { [%eval 0.2] [%clk 0:09:50] } e5 { [%eval 0.2] [%clk 0:09:50] } 2. Nf3 { [%eval 0.2] [%clk 0:09:40] } Nc6 { [%eval 0.2] [%clk 0:09:40] } 3. Bb5 { [%eval 0.2] [%clk 0:09:30] } a6 { [%eval 0.2] [%clk 0:09:30] } 4. Ba4 { [%eval 0.2] [%clk 0:09:20] } Nf6 { [%eval 0.2] [%clk 0:09:20] } 5. O-O { [%eval 0.2] [%clk 0:09:10] } Be7 { [%eval 0.2] [%clk 0:09:10] }'
DAMA = '1. e4 { [%eval 0.2] } e5 { [%eval 0.2] } 2. Qh5 { [%eval -0.3] } Nc6 { [%eval -0.3] } 3. Bc4 { [%eval -0.3] } g6 { [%eval -0.3] } 4. Qf3 { [%eval -0.3] } Nf6 { [%eval -0.3] } 5. Qxf6 { [%eval -7.5] } Qxf6 { [%eval -7.5] } 6. Nf3 { [%eval -7.5] } d6 { [%eval -7.5] }'


def paginas():
    """Início com o diagnóstico, páginas que guardam o tabuleiro, janelas por cima e telas pequenas."""
    jogos = [jogo(i, LIMPA, '1-0') for i in range(10)] + [jogo(20 + i, DAMA, '0-1', fim='Time forfeit' if i < 9 else 'Normal') for i in range(20)] + [jogo(60 + i, LIMPA, '1/2-1/2', 'Rival', 'Aluno') for i in range(6)]
    minhas(jogos)
    app, url = serve()
    # As contas do Python e as da tela dizem o mesmo sobre abertura, erros e fases.
    import diagnostico
    linhas = diagnostico.linhas('lichess-aluno')['partidas']
    ruim = next(l for l in linhas if l['fim'] == 'tempo')
    check((len(linhas), ruim['graves'], ruim['fases'][0][0], ruim['fim'], ruim['ritmo']), (36, 1, 6, 'tempo', 'rapida'))
    p = Page(url)
    p.until(READY)
    p.js("readGame(%s)" % json.dumps(jogo(1, DAMA, '0-1')))
    tela = p.js("(()=>{const w=c=>path.slice(1).reduce((a,n,i)=>whiteMoved(i+1)===(c==='w')?a+Math.max(0,swing(path[i].ev==null?{ev:15}:path[i],n,c==='w')):a,0);return Math.round(w('w')*10)/10})()")
    check(abs(tela - ruim['fases'][0][1]) < .3, True, 'perda %s na tela, %s no resumo' % (tela, ruim['fases'][0][1]))
    check(p.js('go(path.length-1);opening()[2]'), ruim['abertura'], 'mesma abertura')
    # Uma partida contra o computador espera por trás da página e volta igual.
    p.js("setup(start,['e4','e5'],{mode:'play',human:'w',power:false,level:1,timing:{type:'clock',w:60000,b:60000,winc:0,binc:0}})")
    p.click('start')
    p.until("view==='inicio'&&!!$('toMine')")
    check(p.js("[$('desk').hidden,mode,matchClock.paused,$('start').classList.contains('active')]"), [True, 'play', True, True])
    p.click('toMine')
    p.until("view==='jogo'&&!!$('trend')")
    check(p.js("[...document.querySelectorAll('.tiles b')].map(b=>b.textContent).join('|')"), '36|36%|' + p.js("Math.round(myGames.reduce((a,x)=>a+x.precisao,0)/36)+'%'") + '|45%')
    check(p.js("document.querySelector('.tips').textContent.includes('45% das suas derrotas foram pelo relógio')"), True)
    p.shot('inicio-diagnostico')
    p.click('analysis')
    check(p.js("[view,mode,path.length,$('desk').hidden]"), ['', 'play', 3, False], 'a partida não se perde')
    # O conselho leva às partidas já filtradas, e a abertura também.
    p.click('start')
    p.click('toMine')
    p.until("!!document.querySelector('[data-open]')")
    p.js("document.querySelector('[data-open]').click()")
    p.until("view==='partidas'&&!!$('noOpening')&&$('found').querySelectorAll('[data-game]').length>0")
    n = p.js("+$('foundCount').textContent.split(' ')[0]")
    check(n in (10, 20), True, 'abertura filtrada: %s' % n)
    p.click('noOpening')
    p.until("!$('noOpening')&&$('foundCount')?.textContent.startsWith('36')||$('foundCount')?.textContent.startsWith('30')")
    # Janela sobre a página: os campos dela não se confundem com os da página.
    p.click('settings')
    p.until("$('modal').open")
    p.js("closeModal()")
    p.until("!$('modal').open&&$('dialogBody').innerHTML===''")
    check(p.js("view"), 'partidas')
    p.js("$('find').value='rival';$('find').oninput()")
    p.until("$('foundCount').textContent.startsWith('3')")
    # Colar num campo da página não abre partida.
    p.js("(()=>{const d=new DataTransfer();d.setData('text','1. d4 d5');$('find').dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true}))})()")
    check(p.js("view"), 'partidas')
    # Nada passa da largura em telas menores, e a página volta para o tabuleiro.
    for w, h in ((390, 780), (860, 700), (1024, 640), (1920, 1080)):
        p.cdp('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=1, mobile=False)
        for b, name in (('start', 'inicio'), ('toMine', 'jogo'), ('toStats', 'estatisticas'), ('toDiary', 'diario'), ('training', 'treino'), ('database', 'partidas'), ('library', 'estudos')):
            p.click(b)
            p.until("view==='%s'" % name)
            time.sleep(.25)
            check(p.js("[$('page').scrollWidth<=$('page').clientWidth,document.documentElement.scrollWidth<=innerWidth]"), [True, True], '%s em %d' % (name, w))
            p.shot('pagina-%s-%d' % (name, w))
    p.click('pageClose')
    # Abrir no Início é uma escolha.
    p.js("clearClocks();$('home').click()")
    p.click('settings')
    p.js("choose('opens',1);$('apply').click()")
    p.open(url)
    p.until("view==='inicio'&&!!$('toMine')")
    p.js("$('pageClose').click()")
    p.until(READY)
    return p


def guiada():
    """Revisão com perguntas: esconde o que veio depois, compara a resposta e mostra o balanço."""
    minhas([jogo(1, DAMA, '0-1')])
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.click('database')
    p.until("!!$('found')?.querySelector('[data-guide]')")
    p.js("$('found').querySelector('[data-guide]').click()")
    p.until("reviewing", 5)
    check(p.js("[power,$('graph').innerHTML,document.querySelectorAll('#moves em').length]"), [False, '', 0], 'nada aparece antes das perguntas')
    p.until("!!drill?.guided", 25)
    k = p.js("drill.list.indexOf(9)")
    check((k >= 0, p.js('drill.side')), (True, 'w'), 'a dama entregue está entre os momentos')
    while p.js('drill.k') < k:p.click('drillNext')
    check(p.js("[path[at].san,listed.length,$('moves').textContent.includes('Dxf6'),$('drillText').textContent]"), ['Nf6', 8, False, 'Depois de 4... Cf6, o que você jogaria aqui?'])
    for key in ('ArrowRight', 'End'):p.key(key)
    check(p.js("!!drill&&at"), 8, 'as setas não mostram a resposta')
    p.shot('guiada')
    recusado(p, 'f3f6', 'guiada')
    check(p.js("[drill.state,$('drillText').textContent,listed.length]"), ['find', 'Dxf6 foi o lance da partida, e custou caro. Tente outro ou veja a resposta.', 8])
    # Clicar de novo não espera a peça voltar.
    p.play('f3f6')
    p.play(p.js('path[at].best[0]')[:4])
    check(p.js("[drill.state,$('drillText').textContent.includes('é o melhor lance'),listed.length,$('arrows').querySelectorAll('g').length,drill.right,drill.answers.at(-1).now]"), ['done', True, 12, 2, 0, 'Dxf6'], 'vale a primeira resposta')
    p.shot('guiada-resposta')
    while p.js('drill.k<drill.list.length-1'):
        p.click('drillNext')
        p.js("move(obj(path[at].best[0]))")
        check(p.js('drill.state'), 'done')
    n = p.js('drill.list.length')
    p.click('drillNext')
    p.until("$('modal').open")
    check(p.js("[$('dialogTitle').textContent,$('dialogBody').querySelectorAll('[data-turn]').length>0,power,!!drill]"), ['Como foi a revisão', True, True, False])
    p.click('guideAgain')
    check(p.js('drill.list.length'), n)
    p.click('drillEnd')
    p.until(READY)
    # Cancelar o preparo devolve a análise normal.
    p.js("for(const x of path){delete x.best;x.ev=null}")
    p.js("guide('w')")
    p.until("reviewing&&!power")
    p.click('review')
    check(p.js("[reviewing,power,!!drill]"), [False, True, False])
    p.until(READY)
    # Depois de jogar contra o computador, a revisão fica a um clique.
    p.js("setup(start,['f3','e5','g4'],{mode:'play',human:'w',power:false,level:1});move('Qh4#',true)")
    p.until("!$('overBar').hidden")
    p.click('overGuide')
    p.until("!!drill?.guided||$('modal').open", 25)
    return p


def repertorio():
    """Repertório: montar com as partidas, treinar com o adversário respondendo e repetir em outro dia."""
    minhas([jogo(i, '1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 4. Ba4 Nf6 5. O-O', '1-0') for i in range(6)] + [jogo(20 + i, '1. e4 c5 2. Nf3 d6 3. d4 cxd4 4. Nxd4 Nf6 5. Nc3', '1-0') for i in range(5)] +
           [jogo(40 + i, '1. e4 e6 2. d4 d5 3. Qg4 Nf6 4. Qh4', '0-1') for i in range(5)] + [jogo(60 + i, '1. d4 d5 2. c4 e6 3. Nc3 Nf6', '0-1', 'Rival', 'Aluno') for i in range(2)])
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.js("setup(start,['d4','d5','c4'],{gameName:'Meu estudo'})")
    p.click('training')
    p.until("!!$('rep')?.querySelector('[data-build]')")
    p.js("$('rep').querySelector('[data-build=w]').click()")
    p.until("!!$('keepAll')", 30)
    check(p.js("document.querySelectorAll('.lineList .keep').length"), 3)
    check(p.js("document.querySelector('.lineList .warn')?.textContent.startsWith('No lance 3, Dg4 custava caro')"), True, 'o motor troca o lance ruim')
    p.shot('repertorio-montar')
    p.click('keepAll')
    p.until("!$('modal').open&&!!$('repGo')")
    check(p.js("[study.linhas.length,study.linhas.every(l=>l.cor==='w'),repPositions().length]")[:2], [3, True])
    # Guardar de novo não duplica. O começo de uma linha existente também não entra.
    check(p.js("keepLines([{cor:'w',nome:'x',lances:['e2e4','e7e5','g1f3']},study.linhas[0]]).then(n=>n+'|'+study.linhas.length)"), '0|3')
    due = p.js('repDue().length')
    p.click('repGo')
    p.until("quiz?.state==='find'")
    check(p.js("[at,$('explore').disabled,$('save').disabled,get('session').gameName]"), [0, True, True, 'Meu estudo'])
    p.shot('repertorio-treino')
    recusado(p, 'd2d4', 'repertorio')
    check(p.js("[quiz.state,quiz.missed,at,/^d4 não é o lance do seu repertório, mas é bom: o motor dá .+ Procure o seu\\.$/.test($('quizText').textContent)]"), ['find', True, 0, True])
    p.key('ArrowRight')
    p.play('e2e4')
    p.until("quiz.state==='find'&&at===2")
    check(p.js("Object.values(study.cartoes)[0].reps"), 1)
    for _ in range(80):
        if not p.js('!!quiz'):break
        if p.js("quiz.state==='find'"):p.js("move(obj(quiz.line.lances[at]))")
        elif p.js("quiz.state==='done'"):p.key('Enter')
        time.sleep(.2)
    check(p.js("[!!quiz,gameName,power,path.length]"), [False, 'Meu estudo', True, 4], 'o estudo volta')
    check(p.js("$('toast').textContent"), '%d de %d de primeira.' % (due - 1, due))
    p.js('loadStudy()')
    check(p.js("[Object.keys(study.cartoes).length,repDue().length]"), [due, 0], 'no máximo dez posições novas por dia')
    check(p.js("dueToday(repPositions(),new Date(Date.now()+864e5)).some(x=>x.cartao?.lapses+x.cartao?.reps===1)"), True, 'o errado volta amanhã')
    # Linha do tabuleiro, pelo marcador. A última resposta do adversário não faz parte.
    p.js("setup(start,['d4','d5','c4','e6'],{flip:false})")
    p.click('save')
    p.click('toRep')
    p.click('keepLine')
    p.until("!$('modal').open&&study.linhas.length===4")
    check(p.js("study.linhas.find(l=>l.lances[0]==='d2d4').lances.join(' ')"), 'd2d4 d7d5 c2c4')
    p.click('training')
    p.until("!!$('rep').querySelector('[data-cut]')")
    p.js("confirm=()=>true;$('rep').querySelector('[data-cut]').click()")
    p.until("study.linhas.length===3")
    # Sair no meio, por qualquer caminho, devolve o estudo.
    for leave in ("$('quizEnd').click()", "$('analysis').click()", "$('home').click()", "startEnding('dama');quitEnding()", "setup(start,['e4'])"):
        p.js("startRep('',true)")
        p.until("quiz?.state==='find'")
        p.js(leave)
        time.sleep(.3)
        check(p.js("[!!quiz,power,mode]"), [False, True, 'analysis'], leave)
    p.until(READY)
    return p


def taticas():
    """Tática: baixar um pedaço do arquivo, resolver, errar, rever e filtrar por tema. O site é de mentira."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    duas = ('2k2r2/ppp3pp/1q6/4p2Q/1P2P3/P7/2nP1PPP/R1B1R1K1 w - - 0 17', 'c1b2 b6f2 g1h1 c2e1 h5g4 c8b8', 'defensiveMove kingsideAttack middlegame')
    mate = ('6k1/5ppp/8/8/8/8/1r3PPP/3QR1K1 b - - 0 1', 'b2a2 e1e8', 'backRankMate endgame mateIn1')
    linha = lambda i, f, m, t, nota=1500, pop=95: 'Tst%02d,%s,%s,%d,75,%d,900,%s,https://lichess.org/x,\n' % (i, f, m, nota, pop, t)
    csv = 'PuzzleId,FEN,Moves,Rating,RatingDeviation,Popularity,NbPlays,Themes,GameUrl,OpeningTags\n' + ''.join(linha(i, *(duas if i % 2 else mate), nota=1450 + i * 3) for i in range(40))
    csv += linha(90, *mate, pop=20) + linha(91, 'lixo', 'e2e4 e7e5', 'fork') + 'Tst92,8/8/8/8/8/8/8/8 w - - 0 1,e2'
    pacote, pedidos = subprocess.run(['zstd', '-qc'], input=csv.encode(), capture_output=True, check=True).stdout, []
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):pass
        def do_GET(self):
            pedidos.append(self.headers.get('Range'))
            self.send_response(206)
            self.send_header('Content-Length', str(len(pacote)))
            self.end_headers()
            self.wfile.write(pacote)
    web = ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    os.environ['GAMBITO_TATICAS'] = 'http://127.0.0.1:%d' % web.server_port
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.js("setup(start,['e4','e5','Nf3'],{gameName:'Meu estudo'})")
    p.click('training')
    p.until("!!$('getTactics')")
    p.click('getTactics')
    p.until("!!$('tacticGo')", 15)
    check((pedidos, p.js("$('toast').textContent")), (['bytes=0-21999999'], '40 exercícios de tática prontos.'), 'só o começo, sem os ruins')
    p.shot('taticas')
    p.js("$('tacticTheme').value='mateIn1';$('tacticTheme').onchange()")
    p.until("quiz?.state==='find'")
    check(p.js("[quiz.side,at,quiz.item.temas.includes('mateIn1'),$('quizText').textContent,$('explore').disabled]"), ['w', 1, True, 'Encontre o melhor lance das brancas.', True])
    p.shot('tatica')
    # Outro mate também vale. Aqui a dama dá mate no lugar da torre.
    p.play('d1d8')
    p.until("quiz.state==='done'&&$('quizText').textContent.includes('Sua nota')")
    check(p.js("[quiz.missed,$('quizText').textContent.startsWith('Resolvido! Tema: mate do corredor, mate em 1, no final. Sua nota foi a 15')]"), [False, True])
    p.key('ArrowLeft')
    check(p.js('at'), 1, 'depois de resolver, dá para voltar')
    p.key('Enter')
    # Errar conta uma vez, e o exercício volta em outro dia.
    p.until("quiz.state==='find'")
    first = p.js('quiz.item.id')
    recusado(p, 'g2g3', 'tatica')
    check(p.js("[quiz.state,quiz.missed,quiz.settled]"), ['find', True, True])
    p.play('e1e8')
    p.until("quiz.state==='done'&&$('quizText').textContent.includes('outro dia')&&$('quizText').textContent.includes('(−')")
    p.click('quizEnd')
    check(p.js("[!!quiz,gameName,path.length,$('toast').textContent]"), [False, 'Meu estudo', 4, '1 de 2 de primeira.'])
    # Vários lances, com as respostas do adversário, e a solução mostrada.
    p.js("startTactics('kingsideAttack')")
    p.until("quiz?.state==='find'")
    p.play('b6f2')
    p.until("quiz.state==='find'&&at===3")
    p.click('quizHint')
    check(p.js("[$('quizText').textContent,selected]"), ['Mova um cavalo que está em c2.', 'c2'])
    p.click('quizShow')
    p.until("quiz.state==='done'&&at===6", 8)
    p.click('quizStudy')
    p.until(READY)
    check(p.js("[!!quiz,gameName.startsWith('Tática'),get('recent',[]).some(s=>s.gameName==='Meu estudo')]"), [False, True, True])
    p.js('loadStudy()')
    check(p.js("[tactics.feitas,tactics.rever]"), [3, 0])
    # No dia seguinte, o que foi errado vem primeiro.
    import sqlite3
    con = sqlite3.connect(Path(DADOS.name, 'estudo.sqlite'))
    for i, c in con.execute('SELECT id,cartao FROM feitas WHERE cartao IS NOT NULL').fetchall():
        c = json.loads(c);c['due'] = '2020-01-01T00:00:00.000Z';con.execute('UPDATE feitas SET cartao=? WHERE id=?', (json.dumps(c), i))
    con.commit();con.close()
    p.js("startTactics()")
    p.until("quiz?.state==='find'")
    check(p.js("[quiz.item.revisao,$('quizTitle').textContent.startsWith('Tática para rever')]"), [True, True])
    p.click('quizEnd')
    p.until(READY)
    return p


def atualizacao():
    """Aviso de versão nova com a janela aberta, recusa durante tarefa e despedida ao fechar."""
    import ponte, programa
    from versao import VERSAO
    app, url = serve()
    p = Page(url)
    p.until(READY)
    check(p.js("[versao,$('fresh').hidden]"), [VERSAO, True])
    pedidos, livre, disco = [], app.ocupado, programa.instalada
    app.encerrar = lambda volta=False: pedidos.append(volta)
    programa.instalada = lambda: '99.1'
    ponte.avisar()
    p.until("!$('fresh').hidden")
    check('99.1' in p.js("$('freshText').textContent"), True)
    p.shot('v-atualizar')
    app.ocupado = lambda: True
    p.click('freshNow')
    p.until("$('toast').textContent.includes('em andamento')")
    check([pedidos, p.js("$('fresh').hidden")], [[], False])
    app.ocupado = livre
    p.click('freshNow')
    p.until("$('fresh').hidden")
    check(pedidos, [True])
    programa.instalada = disco
    # O programa reaberto tem outra chave: a página recarrega sozinha e continua de onde parou.
    p.js("for(const m of ['e2e4','c7c5'])move(m);window.velha=1")
    app.TOKEN = 'outra'
    ponte.avisar()
    p.wait(lambda: not any(a['esperas'] for a in ponte.abas.values()), 5, 'aba antiga')
    ponte.abas.clear()
    p.until("!window.velha&&typeof path!=='undefined'&&path.length>2", 15)
    p.until(READY)
    # Trocar de página se despede; a nova chega logo.
    p.js('1')
    check(ponte.despediu(), False)
    p.cdp('Page.navigate', url='about:blank')
    p.wait(ponte.despediu, 6, 'despedida')
    # Sem o Stockfish indicado, vale o mais novo da lista.
    import motores
    motor, app.ENGINE, registro = app.ENGINE, None, motores.registro
    lista = {i: dict(nome=n, caminho=c) for i, n, c in (('a', 'Stockfish 17.1', '/bin/ls'), ('b', 'Stockfish 19', '/bin/cat'), ('c', 'Lynx 9', '/bin/sh'), ('d', 'Stockfish 30', '/nao/existe'))}
    motores.registro = lambda: lista
    check(app.principal(), '/bin/cat')
    motores.registro, app.ENGINE = registro, motor
    p.open(url)
    p.until(READY)
    return p


def torneio():
    """Três motores, tabela, partida ao vivo, interromper, continuar, abrir partida; e motor que falha."""
    import motores, torneio as cup
    app, url = serve()
    d = Path(DADOS.name)
    for n, sufixo in (('Motor Teste', ''), ('Motor Falho', '')):
        f = d / n.replace(' ', '-').lower()
        # O falho responde ao aperto de mão e morre ao ter de pensar.
        f.write_text("#!/bin/sh\n'%s' | sed -u 's/^id name .*/id name %s/'\n" % (app.ENGINE, n) if 'Falho' not in n else
            "#!/bin/sh\nwhile read a b; do case $a in uci) echo id name Motor Falho; echo uciok;; isready) echo readyok;; go) [ -e '%s' ] || exit 1; echo info depth 1 score cp 0 pv e2e4; echo bestmove e2e4;; quit) exit;; esac; done\n" % (d / 'vivo'))
        f.chmod(0o755)
    (d / 'vivo').write_text('')
    p = Page(url, (1360, 900))
    p.until(READY)
    for n in ('motor-teste', 'motor-falho'):p.js("ask('indicar',{caminho:%r})" % str(d / n))
    (d / 'vivo').unlink()
    p.js('openCup()')
    p.until("!!$('cupGo')&&$('cupWho').children.length>=3")
    check(p.js("[$('cupWho').querySelectorAll('[aria-pressed=true]').length,$('cupGo').disabled,railOf.torneio]"), [2, False, 'play'])
    p.shot('v-torneio-novo')
    # Um torneio só entre os bons, curto, por posições calculadas.
    p.js("(()=>{for(const b of $('cupWho').children)if((b.getAttribute('aria-pressed')==='true')===/Falho/.test(b.textContent)&&/Stockfish 19|17|Teste|Falho/.test(b.textContent))b.click()})()")
    certos = p.js("[...$('cupWho').querySelectorAll('[aria-pressed=true]')].map(b=>b.textContent)")
    check('Motor Falho' in certos, False)
    p.js("$('cupPace').value=String(cupPaces.findIndex(x=>x[0]==='nos'));$('cupPace').onchange();choose('cupRounds',0)")
    n = len(certos)
    total = n * (n - 1)
    check(p.js("$('cupPlan').textContent").startswith('%d partidas' % total), True)
    p.click('cupGo')
    p.until("!!$('cupBoard')&&$('cupBoard').children.length===64&&!$('cupLive').hidden", 20)
    p.until("cup.agora?.meios>12||cup.torneio.feito>0", 45)
    p.until("!$('cupPill').hidden", 5)
    p.click('cupStop')
    p.until("!!$('cupStart')")
    feito = p.js('cup.torneio.feito')
    check(app.arena.ativa(), False)
    # Enquanto corre, o resto do programa funciona.
    p.click('cupStart')
    p.until("!!$('cupStop')")
    p.click('pageClose')
    p.until(READY)
    p.until("$('cupPill').textContent.startsWith('Torneio')")
    p.js("$('cupPill').click()")
    p.until("view==='torneio'&&cup.torneio.feito===%d" % total, 90)
    p.until("!$('cupStop')&&!$('cupStart')", 5)
    t = p.js('cup.torneio')
    check([len(t['jogos']), sum(l['jogos'] for l in t['linhas']), sum(l['pontos'] for l in t['linhas']), t['jogos'][0]['n'] >= 0, feito <= total], [total, 2 * total, total, True, True])
    p.shot('v-torneio')
    p.js("$('pageBody').querySelector('[data-n]').click()")
    p.until("!view&&path.length>20")
    check(p.js("[path[0].headers.Event.startsWith('Torneio entre motores'),path.slice(12,20).every(n=>n.evalTag)]"), [True, True])
    # Motor que morre perde as partidas, e o torneio para com o motivo.
    ids = p.js("motorList.filter(m=>/Falho|Teste/.test(m.nome)).map(m=>m.id)")
    p.js("ask('torneio-criar',{config:{motores:%s,voltas:5,ritmo:['nos',2000]}}).then(r=>openCup(r.id))" % json.dumps(ids))
    p.until("cup?.torneio?.aviso.includes('Motor Falho falhou em 3 partidas seguidas')", 30)
    p.until("!!$('cupStart')")
    check(p.js("[cup.torneio.feito,cup.torneio.linhas[1].falhas,cup.torneio.linhas[1].nome,cup.torneio.jogos[0].motivo]"), [3, 3, 'Motor Falho', 'fechou no meio da partida'])
    p.js("window.confirm=()=>true;$('cupDrop').click()")
    p.until("cup.lista.length===1")
    # Pedido fora dos limites não passa.
    for ruim in (dict(motores=ids[:1], voltas=1, ritmo=['nos', 5000]), dict(motores=ids, voltas=0, ritmo=['nos', 5000]), dict(motores=ids, voltas=1, ritmo=['nos', '5; quit']), dict(motores=ids, voltas=1, ritmo=['go', 5])):
        try:cup.conferir(ruim)
        except ValueError:continue
        raise AssertionError(ruim)
    p.click('pageClose')
    p.until(READY)
    return p


def barra():
    """Menus do alto: ponteiro, teclado, marcas, itens indisponíveis e as janelas Atalhos e Sobre."""
    app, url = serve()
    p = Page(url)
    p.until(READY)
    abrir = lambda nome: p.js("[...$('bar').querySelectorAll('[data-menu]')].find(b=>b.textContent===%r).click()" % nome)
    itens = lambda: p.js("[...$('menu').querySelectorAll('button')].map(b=>b.querySelector('span').textContent+(b.disabled?' (não)':'')+(b.getAttribute('aria-checked')==='true'?' (sim)':''))")
    escolher = lambda nome: p.js("[...$('menu').querySelectorAll('button')].find(b=>b.querySelector('span').textContent===%r).click()" % nome)
    for nome in ('Arquivo', 'Editar', 'Jogar', 'Análise', 'Treinar', 'Configurações', 'Ajuda'):
        abrir(nome)
        check([p.js("$('menu').hidden"), len(itens()) >= 2], [False, True])
        check(p.js("(r=>r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight)($('menu').getBoundingClientRect())"), True)
        if nome == 'Configurações':p.shot('v-menu')
    p.key('Escape')
    check(p.js("[$('menu').hidden,document.activeElement.textContent]"), [True, 'Ajuda'])
    # Com as setas: Ajuda, Arquivo, primeiro item, fim da lista. A partida não anda.
    lance = p.js('at')
    p.key('ArrowRight')
    p.key('ArrowDown')
    check(p.js("document.activeElement.textContent.trim()"), 'Tabuleiro novo')
    p.key('ArrowUp')
    p.key('ArrowRight')
    check(p.js("[document.activeElement.textContent.trim(),at]"), ['Anotar…', lance])
    p.key('ArrowRight')
    check(p.js("[document.activeElement.textContent.trim(),at]"), ['Nova partida…', lance])
    p.key('Escape')
    p.js("document.activeElement.blur()")
    p.key('ArrowLeft')
    check(p.js('at'), lance - 1)
    abrir('Análise')
    setas = 'Mostrar setas (sim)' in itens()
    escolher('Mostrar setas')
    abrir('Análise')
    check('Mostrar setas (sim)' in itens(), not setas)
    escolher('Mostrar setas')
    abrir('Configurações')
    escolher('Fundo claro')
    check(p.js("[cfg.tone,document.documentElement.dataset.tone]"), [1, 'light'])
    abrir('Configurações')
    check(['Fundo claro (sim)' in itens(), 'Fundo escuro (sim)' in itens()], [True, False])
    escolher('Fundo escuro')
    # De uma página, a ação do tabuleiro volta a ele.
    p.js('train()')
    abrir('Arquivo')
    escolher('Exportar…')
    p.until("!view&&$('modal').open&&!!$('out')")
    p.js('closeModal()')
    abrir('Ajuda')
    escolher('Atalhos do teclado')
    check(p.js("[$('dialogTitle').textContent,$('dialogBody').querySelectorAll('.keys div').length>8]"), ['Atalhos do teclado', True])
    p.shot('v-atalhos')
    p.js('closeModal()')
    abrir('Ajuda')
    escolher('Sobre o Seadevil Chess')
    check(p.js("[$('dialogBody').textContent.includes('Seadevil Chess '+versao),$('dialogBody').querySelectorAll('.credits li').length]"), [True, 11])
    p.js("$('dialogBody').querySelector('details').open=true")
    p.shot('v-sobre')
    p.js('closeModal()')
    p.js("newGame(3);closeModal();setup(start,['e4']);")
    p.until(READY)
    # Setas desenhadas em várias posições: a lixeira pergunta se é só esta ou a partida toda, e desfazer traz tudo.
    p.js("closeModal();setup(start,['e4','e5','Nf3','Nc6']);power=false;go(2);setDrawing('g1','f3','G');go(4);setDrawing('f1','c4','R');setDrawing('e4','e4','B')")
    p.click('clearBtn')
    p.until("document.querySelectorAll('#menu [role^=menuitem],#pop [role^=menuitem],[role=menu] [role^=menuitem]').length>=2")
    p.shot('v45-setas')
    p.js("[...document.querySelectorAll('[role^=menuitem]')].find(b=>b.textContent.includes('desta posição')).click()")
    check(p.js("[drawnAt(path[4]),drawnAt(path[2]),$('clearBtn').hidden]"), [0, 1, False])
    p.click('clearBtn')
    check(p.js("[drawnNodes().length,$('clearBtn').hidden]"), [0, True], 'as de outra posição saem com um clique')
    p.js("undo();undo()")
    check(p.js("drawnNodes().length"), 2)
    p.click('clearBtn')
    p.js("[...document.querySelectorAll('[role^=menuitem]')].find(b=>b.textContent.includes('toda a partida')).click()")
    check(p.js("drawnNodes().length"), 0)
    return p


def arquivo():
    """PGN aberto pelo gerenciador de arquivos: uma partida, várias, arquivo ilegível, sumido e grande demais."""
    import programa
    from unittest.mock import patch
    from urllib.request import Request, urlopen
    app, url = serve()
    d = Path(DADOS.name)
    um, dois, ruim = d / 'Ana & "Bia" 100%.pgn', d / 'dois.pgn', d / 'foto.pgn'
    um.write_text('[White "<b>Ana</b>"]\n[Black "Bia"]\n[Result "1-0"]\n\n1. e4 e5 2. Nf3 {Bom} 1-0\n')
    dois.write_bytes('[Event "A"]\n[White "José"]\n[Black "Lia"]\n\n1. d4 *\n\n[Event "B"]\n[White "Rui"]\n[Black "Eva"]\n\n1. c4 *\n'.encode('latin-1'))
    ruim.write_bytes(bytes(range(256)) * 4)
    with patch.object(sys, 'argv', ['gambito', '--janela', 'file://' + str(um)]):check(programa.pedido(), str(um))
    with patch.object(sys, 'argv', ['gambito', '--janela']):check(programa.pedido(), '')
    def mandar(f):
        # O mesmo pedido que o ícone faz quando o Gambito já está aberto.
        r = Request(url + 'programa', json.dumps(dict(acao='abrir', arquivo=str(f))).encode(), {'X-Gambito': app.CHAVE})
        with urlopen(r) as resposta:check(json.load(resposta)['versao'], app.VERSAO)
    mandar(um)
    p = Page(url + '?abrir=1')
    p.until("path.length===4")
    p.until(READY)
    check(p.js("[path[0].headers.White,path[3].note,location.search,at]"), ['<b>Ana</b>', 'Bom', '', 3])
    check(p.js("document.querySelectorAll('b b').length"), 0)
    # Recarregar não abre de novo o que já foi aberto.
    p.js("setup(start,['c4'])")
    p.open(url)
    p.until(READY)
    check(p.js("path.map(n=>n.m).filter(Boolean)"), ['c2c4'])
    for f, espera in ((dois, "$('modal').open&&$('found').querySelectorAll('button').length===2&&$('found').textContent.includes('José')"),
                      (ruim, "$('toast').textContent.length>5"), (d / 'sumiu.pgn', "$('toast').textContent.includes('Não foi possível ler sumiu.pgn')")):
        mandar(f)
        p.open(url + '?abrir=1')
        p.until(espera)
        check(p.js("path.map(n=>n.m).filter(Boolean)"), ['c2c4'])
    with open(d / 'grande.pgn', 'wb') as g:g.truncate(9_000_000)
    mandar(d / 'grande.pgn')
    p.open(url + '?abrir=1')
    p.until("$('toast').textContent.includes('grande demais')")
    p.until(READY)
    return p


def editor():
    """Montar posição: arrastar, colocar, apagar, FEN, posição impossível, analisar, jogar; e a imagem do tabuleiro."""
    app, url = serve()
    p = Page(url, (1360, 900))
    p.until(READY)
    p.js("setup(start,['e4','e5']);openEditor()")
    fen = lambda: p.js("$('edFen').value")
    casa = lambda s: p.js("(r=>[r.left+('abcdefgh'.indexOf(%r)+.5)*r.width/8,r.top+(8-%s+.5)*r.height/8])($('edBoard').getBoundingClientRect())" % (s[0], s[1]))
    caixa = lambda t: p.js("(r=>[r.left+r.width/2,r.top+r.height/2])($('pageBody').querySelector('[data-tool=%s]').getBoundingClientRect())" % t)
    def arrastar(a, b):
        p.cdp('Input.dispatchMouseEvent', type='mousePressed', x=a[0], y=a[1], button='left', clickCount=1)
        for i in (.4, 1):p.cdp('Input.dispatchMouseEvent', type='mouseMoved', x=a[0] + (b[0] - a[0]) * i, y=a[1] + (b[1] - a[1]) * i, button='left', buttons=1)
        p.cdp('Input.dispatchMouseEvent', type='mouseReleased', x=b[0], y=b[1], button='left', clickCount=1)
    check(fen(), 'rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 1')
    # Tirar uma torre tira também o direito ao roque daquele lado.
    arrastar(casa('h1'), casa('h3'))
    check(fen(), 'rnbqkbnr/pppp1ppp/8/4p3/4P3/7R/PPPP1PPP/RNBQKBN1 w Qkq - 0 1')
    arrastar(casa('h3'), [casa('h3')[0] + 200, casa('h3')[1]])
    check(fen().split(' ')[0], 'rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBN1')
    arrastar(caixa('wq'), casa('h5'))
    check([fen().split(' ')[0], p.js('ed.tool')], ['rnbqkbnr/pppp1ppp/8/4p2Q/4P3/8/PPPP1PPP/RNBQKBN1', None])
    p.press(*caixa('bn'))
    p.press(*casa('a4'))
    p.press(*casa('b4'))
    p.press(*casa('b4'))
    check(fen().split(' ')[0], 'rnbqkbnr/pppp1ppp/8/4p2Q/n3P3/8/PPPP1PPP/RNBQKBN1')
    p.shot('v-editor')
    # Posições impossíveis explicam o motivo e não abrem.
    for f, motivo in (('8/8/8/8/8/8/8/K7 w - - 0 1', 'Falta o rei das pretas.'), ('kk6/8/8/8/8/8/8/K7 w - - 0 1', 'As pretas têm mais de um rei.'),
                      ('k6P/8/8/8/8/8/8/K7 w - - 0 1', 'Peão não pode'), ('k7/8/8/8/8/8/8/K6r b - - 0 1', 'O rei das brancas está em xeque'),
                      ('k7/8/8/8/QQQQQQQQ/QQQQQQQQ/8/K7 b - - 0 1', 'As brancas têm peças demais.'), ('k7/8/8', 'Esta FEN')):
        p.js("$('edFen').value=%r;$('edFen').oninput()" % f)
        check(p.js("[$('edWhy').textContent.startsWith(%r),$('edGo').disabled]" % motivo), [True, True], f)
    # Virado: a mesma casa na tela é outra no tabuleiro. En passant só aparece quando existe.
    p.js("$('edFen').value='4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1';$('edFen').oninput()")
    check(p.js("[$('edEpBox').hidden,$('edEp').value,$('edGo').disabled]"), [False, 'd6', False])
    p.click('edFlip')
    p.press(*caixa('wr'))
    p.press(*casa('a8'))
    check(fen(), '4k3/8/8/3pP3/8/8/8/4K2R w - d6 0 1')
    p.click('edGo')
    p.until('!view&&' + READY)
    check(p.js("[base,flip,legal.length,g.moves().includes('exd6')]"), ['4k3/8/8/3pP3/8/8/8/4K2R w - d6 0 1', True, 0, True])
    p.js("openEditor()")
    p.js("choose('edTurn',1)")
    p.click('edPlay')
    p.until("$('modal').open&&!!$('begin')")
    check(p.js("[$('pos').value,$('side').value,g.turn()]"), ['1', '1', 'b'])
    p.js('closeModal()')
    # A imagem traz o que está na tela, em todos os conjuntos de peças.
    p.js("setup(start,['e4','e5','Nf3']);flip=false;draw()")
    p.until(READY)
    cores = p.js("""(async()=>{const out=[];for(let i=0;i<pieceSets.length;i++){cfg.pieceStyle=i;draw();
      const b=await createImageBitmap(await boardImage()),c=document.createElement('canvas');c.width=b.width;c.height=b.height;const x=c.getContext('2d');x.drawImage(b,0,0)
      const d=(sx,sy)=>{const v=x.getImageData(sx*150,sy*150,150,150).data,s=new Set();for(let j=0;j<v.length;j+=40)s.add(v[j]+','+v[j+1]+','+v[j+2]);return s.size}
      out.push([b.width,d(4,0)>3,d(0,7)>3,d(7,4)<4])}
      cfg.pieceStyle=0;draw();return out})()""")
    check(cores, [[1200, True, True, True]] * p.js("pieceSets.length"))
    import base64
    img = p.js("boardImage().then(b=>new Promise(r=>{const f=new FileReader();f.onload=()=>r(f.result.split(',')[1]);f.readAsDataURL(b)}))")
    if os.environ.get('GAMBITO_TELAS'):Path(os.environ['GAMBITO_TELAS'], 'v-imagem.png').write_bytes(base64.b64decode(img))
    p.js("newGame()")
    p.js('closeModal()')
    return p


def seguranca():
    """Regras da página, registro de falhas, cópia do dia e cópia completa que vai e volta."""
    import copias, zipfile
    saida = tempfile.mkdtemp(prefix='gambito-copias-')
    os.environ['GAMBITO_COPIAS'] = saida
    app, url = serve()
    d = app.bases.pasta()
    app.bases.guardar('duelos', 'Duelos entre motores', '[Event "Teste"]\n[White "A"]\n[Black "B"]\n[Result "1-0"]\n\n1. e4 e5 2. Nf3 Nc6 1-0')
    (d / 'conta.json').write_text('{"nome":"segredo"}')
    p = Page(url)
    p.until(READY)
    with urllib.request.urlopen(url) as r:regras = r.headers['Content-Security-Policy']
    check("connect-src 'self'" in regras and 'unsafe-eval' not in regras, True, 'regras da página')
    # Um texto malicioso que chegasse à página não viraria código nem falaria com outro endereço.
    check(p.js("(()=>{const s=document.createElement('script');s.textContent='window.furou=1';document.body.append(s);return typeof furou})()"), 'undefined', 'código estranho bloqueado')
    check(p.js("new Promise(ok=>{document.addEventListener('securitypolicyviolation',e=>ok(e.effectiveDirective),{once:true});fetch('https://example.invalid/').catch(()=>{})})"), 'connect-src', 'endereço estranho bloqueado')
    # Falha na tela: vai para o registro local e aparece no diagnóstico.
    velho = sys.stderr
    app.diario.ligar()
    p.js("setTimeout(()=>{throw Error('defeito de propósito')},0)")
    p.wait(lambda: app.diario.arquivo().exists() and 'defeito de propósito' in app.diario.arquivo().read_text(), 5, 'registro da falha')
    sys.stderr = velho
    p.js('1')
    check([e for e in p.errors if 'de propósito' not in e], [])
    p.errors.clear()
    p.js("health()")
    p.until("!!$('healthText')")
    texto = p.js("$('healthText').value")
    check(('Seadevil Chess ' + app.VERSAO in texto, 'defeito de propósito' in texto, 'segredo' in texto, str(Path.home()) in texto), (True, True, False, False), 'diagnóstico')
    p.shot('diagnostico')
    p.js('closeModal()')
    # Cópia completa: sai com os estudos e as bases, sem a conta.
    p.js("$('save').click();$('name').value='Para guardar';$('commit').click();cfg.theme=3;put('cfg',cfg)")
    p.until("!vault.get('lib').busy&&!vault.get('cfg').busy&&vault.get('lib').rev>0")
    p.js('fullCopy()')
    p.shot('copia-completa')
    p.click('copyGo')
    p.until("!$('modal').open&&$('toast').textContent.includes('Cópia completa em')", 20)
    arquivo = next(Path(saida).glob('*.zip'))
    check(sorted(zipfile.ZipFile(arquivo).namelist()), ['bases/duelos.sqlite', 'estudo.sqlite', 'gambito-copia.json'], 'conteúdo da cópia')
    check(oct(arquivo.stat().st_mode & 0o777), '0o600')
    # Em outro computador: nada além do arquivo.
    p.js("put('lib',[]);cfg.theme=0;put('cfg',cfg)")
    p.until("!vault.get('lib').busy&&!vault.get('cfg').busy&&vault.get('lib').rev>1")
    app.bases.excluir('duelos')
    p.js('restoreCopy()')
    raiz = p.cdp('DOM.getDocument')['root']['nodeId']
    p.cdp('DOM.setFileInputFiles', files=[str(arquivo)], nodeId=p.cdp('DOM.querySelector', nodeId=raiz, selector='#copyFile')['nodeId'])
    p.until("typeof get==='function'&&get('lib',[]).length===1&&cfg.theme===3&&$('toast').textContent.includes('de volta')", 25)
    check(p.js("get('lib',[])[0].gameName"), 'Para guardar')
    check([b['id'] for b in app.bases.lista()], ['duelos'])
    check(len(list((d / 'copias').glob('antes-de-restaurar-*'))), 1, 'o que havia antes ficou guardado')
    # Um zip qualquer é recusado sem mexer em nada, e a cópia não entra por engano como base de partidas.
    falso = Path(saida, 'falso.zip')
    with zipfile.ZipFile(falso, 'w') as z:
        z.writestr('gambito-copia.json', '{"app":"gambito-completa"}')
        z.writestr('estudo.sqlite', b'SQLite format 3\0' + b'x' * 5000)
    p.js('restoreCopy()')
    raiz = p.cdp('DOM.getDocument')['root']['nodeId']
    p.cdp('DOM.setFileInputFiles', files=[str(falso)], nodeId=p.cdp('DOM.querySelector', nodeId=raiz, selector='#copyFile')['nodeId'])
    p.until("$('baseErr').textContent.includes('defeito')", 15)
    check(len(app.estudo.da_tela()['lib'][1]) > 10, True, 'nada mudou')
    p.js('closeModal()')
    # A cópia do dia guarda sete dias e não troca cópias boas por uma base estragada.
    dias = d / 'copias/dias'
    dias.mkdir(parents=True, exist_ok=True)
    for k in range(1, 10):(dias / ('estudo-2026-01-%02d.sqlite' % k)).write_bytes(b'')
    copias.diaria()
    check((len(list(dias.iterdir())), copias.sadia(max(dias.iterdir()))), (7, True), 'cópia do dia')
    max(dias.iterdir()).unlink()
    boa = (d / 'estudo.sqlite').read_bytes()
    antes = sorted(f.name for f in dias.iterdir())
    lugar = d / 'estudo.sqlite'
    lugar.write_bytes(boa[:100] + b'\xff' * (len(boa) - 100))
    sys.stderr = open(os.devnull, 'w')
    copias.diaria()
    sys.stderr = velho
    check(sorted(f.name for f in dias.iterdir()), antes, 'base estragada não expulsa as boas')
    lugar.write_bytes(boa)
    shutil.rmtree(saida)
    return p


def variantes():
    """Editar a árvore: promover, apagar, desfazer e refazer; menu do botão direito; notas dos lances com selo e contagem."""
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.js("cfg.ms=400;readGame('1. e4 e5 (1... c5 2. Nf3 d6 (2... Nc6 3. Bb5)) 2. Nf3 Nc6 3. Bb5 a6 *');power=false;render()")
    tudo = p.js('pgn()')
    ctrl = lambda k: p.js("document.dispatchEvent(new KeyboardEvent('keydown',{key:%s,ctrlKey:true,bubbles:true,cancelable:true}))" % json.dumps(k))
    r = p.js("(()=>{const b=[...document.querySelectorAll('#moves button')].find(b=>b.textContent.includes('1… c5')).getBoundingClientRect();return [b.left+6,b.top+6]})()")
    for t in ('mousePressed', 'mouseReleased'):p.cdp('Input.dispatchMouseEvent', type=t, x=r[0], y=r[1], button='right', clickCount=1)
    p.until("!$('menu').hidden&&popped")
    p.shot('variantes-menu')
    p.js("[...$('menu').querySelectorAll('button')].find(b=>b.textContent.includes('Promover')).click()")
    check((p.js("path[1].kids.map(n=>n.san).join()"), p.js('path[at].san')), ('c5,e5', 'c5'), 'promover')
    p.click('toastGo')
    check(p.js('pgn()'), tudo, 'desfazer pelo aviso')
    p.js("jump(path[1].kids[1].kids[0].kids[1].kids[0]);promote(path[at],true)")
    check(p.js("(()=>{const l=[];for(let n=path[0];n;n=n.kids[0])l.push(n.san);return l.join(' ').trim()})()"), 'e4 c5 Nf3 Nc6 Bb5')
    ctrl('z')
    check(p.js('pgn()'), tudo, 'Ctrl+Z')
    ctrl('y')
    check(p.js('path[1].kids[0].san'), 'c5', 'Ctrl+Y')
    ctrl('z')
    # Apagar com a tecla: some o lance e o que vem depois; desfazer traz tudo e o lugar onde a pessoa estava.
    p.js("jump(path[1].kids[0].kids[0])")
    onde = p.js('g.fen()')
    p.js("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Delete',bubbles:true}))")
    check((p.js('path[at].san'), p.js('path[at].kids.length')), ('e5', 0))
    ctrl('z')
    check((p.js('pgn()') == tudo, p.js('g.fen()') == onde), (True, True), 'apagar e desfazer')
    p.js('trimBranches()')
    check(p.js('pgn().includes("(")'), False)
    p.js('undo()')
    check(p.js('pgn()'), tudo)
    # Lance novo jogado por engano: Ctrl+Z tira.
    p.js('go(3)')
    p.play('d2d4')
    p.until("path[at].san==='d4'") if p.js("g.turn()==='w'") else None
    p.js("go(1)")
    n = p.js('path[1].kids.length')
    p.play('g8f6')
    p.until("path[at].san==='Nf6'")
    ctrl('z')
    check((p.js('path[at].san'), p.js('path[1].kids.length')), ('e4', n), 'lance desfeito')
    # Outra partida não herda o que havia para desfazer.
    p.js("readGame('1. d4 d5 *')")
    check((p.js('canUndo()'), p.js("movesUpTo(path[2])")), (False, '1. d4 d5'))
    p.js("openMenu(1)")
    p.shot('menu-editar')
    check(p.js("$('menu').textContent.includes('Desfazer')&&$('menu').textContent.includes('Apagar todas as variantes')"), True)
    p.js('closeMenu()')
    # Contra a máquina, a árvore não muda por edição.
    p.js("setup(start,[],{mode:'play',power:false,human:'w',level:0})")
    check(p.js('editable()'), False)
    # Notas: a partida de Morphy tem sacrifícios, lances de livro e erros do adversário.
    p.js("readGame('1. e4 e5 2. Nf3 d6 3. d4 Bg4 4. dxe5 Bxf3 5. Qxf3 dxe5 6. Bc4 Nf6 7. Qb3 Qe7 8. Nc3 c6 9. Bg5 b5 10. Nxb5 cxb5 11. Bxb5+ Nbd7 12. O-O-O Rd8 13. Rxd7 Rxd7 14. Rd1 Qe6 15. Bxd7+ Nxd7 16. Qb8+ Nxb8 17. Rd8# 1-0');power=true;startReview()")
    p.until('!reviewing', 40)
    notas = p.js("path.map((n,i)=>i?n.san+':'+grade(i):'').slice(1).join(' ')")
    print(notas)
    check(('e4:book' in notas, 'Nf3:book' in notas, p.js("path.slice(1).every((n,i)=>grade(i+1)in grades)")), (True, True, True), 'todo lance tem nota')
    t = p.js('tallies()')
    r = p.js('report()')
    check([t[c].get(k, 0) for c in 'wb' for k in ('mild', 'warn', 'bad')], [r[c]['count'][k] for c in 'wb' for k in (1, 2, 3)], 'as contagens combinam')
    # Os erros de Morphy ficam no limite da nota e mudam com o tempo do motor. Aqui, a dama entregue não deixa dúvida.
    p.js("readGame('1. e4 e5 2. Qh5 Nc6 3. Qxe5+ Nxe5 4. d4 Ng6 5. Nf3 d5 0-1');power=true;startReview()")
    p.until('!reviewing', 40)
    ruim = p.js("path.findIndex((n,i)=>i&&['warn','bad'].includes(grade(i)))")
    check(ruim > 0, True, 'há erro na partida')
    p.js('nav(%d)' % ruim)
    check((p.js("$('seal').hidden"), p.js("$('seal').className===grade(at)"), p.js("$('report').textContent.includes('Erro')")), (False, True, True))
    dentro = "(()=>{const s=$('seal').getBoundingClientRect(),c=document.querySelector('[data-s=\"'+path[at].m.slice(2,4)+'\"]').getBoundingClientRect();return s.left<c.right&&s.right>c.left&&s.top<c.bottom&&s.bottom>c.top})()"
    check(p.js(dentro), True, 'selo na casa certa')
    p.js('turn()')
    check(p.js(dentro), True, 'selo acompanha o tabuleiro virado')
    p.js('turn()')
    p.shot('selo')
    p.click('openReport')
    p.shot('relatorio-notas')
    p.js('closeModal()')
    return p


def corrida():
    """Corrida de táticas, treino de coordenadas e o quadro de constância."""
    import sqlite3
    app, url = serve()
    duas = ('2k2r2/ppp3pp/1q6/4p2Q/1P2P3/P7/2nP1PPP/R1B1R1K1 w - - 0 17', 'c1b2 b6f2 g1h1 c2e1 h5g4 c8b8')
    mate = ('6k1/5ppp/8/8/8/8/1r3PPP/3QR1K1 b - - 0 1', 'b2a2 e1e8')
    with contextlib.closing(sqlite3.connect(app.bases.pasta() / 'taticas.sqlite')) as con:
        con.executescript('CREATE TABLE taticas(id TEXT PRIMARY KEY, fen TEXT, lances TEXT, nota INTEGER, temas TEXT) WITHOUT ROWID;CREATE TABLE temas(tema TEXT, nota INTEGER, id TEXT, PRIMARY KEY(tema, nota, id)) WITHOUT ROWID;')
        for i in range(30):
            con.execute('INSERT INTO taticas VALUES(?,?,?,?,?)', ('T%03d' % i, *(duas if i % 2 else mate), 700 + i * 30, 'fork'))
            con.execute('INSERT INTO temas VALUES("",?,?)', (700 + i * 30, 'T%03d' % i))
        con.commit()
    p = Page(url)
    p.until(READY)
    p.js("setup(start,['e4','e5','Nf3'],{gameName:'Meu estudo'})")
    antes = p.js('g.fen()')
    p.click('training')
    p.until("!!document.querySelector('[data-race]')")
    p.shot('treino-cartoes')
    p.js("document.querySelector('[data-race=\"3\"]').click()")
    p.until("quiz?.kind==='race'&&quiz.state==='find'")
    check(p.js("quiz.queue.length===30&&quiz.queue.every((t,i,a)=>!i||t.nota>=a[i-1].nota)"), True, 'dificuldade crescente')
    def resolver():
        k = p.js('quiz.k')
        while p.js("quiz?.kind==='race'&&quiz.k===%d&&!quiz.over" % k):
            if p.js("quiz.state==='find'"):p.play(p.js('quiz.item.lances[at]')[:4])
            time.sleep(.05)
        p.until("quiz?.state==='find'")
    resolver()
    resolver()
    check((p.js('quiz.right'), p.js("$('raceScore').textContent"), p.js("$('quizBar').hidden")), (2, '2', True))
    p.shot('corrida')
    check(p.js("raceLeft()<180000&&/^2:5/.test($('raceClock').textContent)"), True, 'relógio anda')
    for k in range(3):
        p.until("quiz.state==='find'")
        p.play(p.js("(()=>{const m=g.moves({verbose:true}).find(m=>{const u=coord(m);if(u===quiz.item.lances[at])return false;const b=new Chess(g.fen());b.move(m);return !b.in_checkmate()&&!m.promotion});return m.from+m.to})()"))
        p.until("quiz?.errors===%d||!quiz" % (k + 1))
    p.until("$('modal').open&&$('dialogTitle').textContent.includes('Corrida')", 5)
    p.shot('corrida-fim')
    check((p.js("$('dialogBody').textContent.includes('primeiro recorde')"), p.js("document.querySelectorAll('[data-miss]').length"), p.js('g.fen()') == antes, p.js('quiz')), (True, 3, True, None), 'fim da corrida')
    s = app.estudo.situacao()
    check((s['nota'], app.estudo.dias()['corridas']), (1500, [dict(modo=3, certas=2, vezes=1)]), 'a nota não muda na corrida')
    p.js("document.querySelector('[data-miss]').click()")
    check(p.js("[gameName.startsWith('Tática'),at,path.length>2]"), [True, 1, True])
    # Tempo esgotado também encerra.
    p.js("startRace(5)")
    p.until("quiz?.state==='find'")
    p.js("quiz.since=performance.now()-300001")
    p.until("!quiz&&$('modal').open", 5)
    p.js('closeModal()')
    # Coordenadas: a casa certa conta, a errada não avança, e o recorde fica guardado.
    p.js('openCoords(1)')
    p.click('coordGo')
    toque = "document.querySelector('[data-c=\"%s\"]').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}))"
    for _ in range(3):p.js(toque % p.js('coordRun.want'))
    quer = p.js('coordRun.want')
    p.js(toque % ('a1' if quer != 'a1' else 'b2'))
    check(p.js("[coordRun.right,coordRun.wrong,coordRun.want]"), [3, 1, quer])
    p.shot('coordenadas')
    p.js('coordRun.end=0')
    p.until("!coordRun")
    check(p.js("[cfg.coordBest.b,$('coordText').textContent]"), [3, 'casas certas, 1 erro. Seu primeiro recorde.'])
    p.js('closeModal()')
    # Constância: conta por dia, e hoje vazio não quebra a sequência.
    from datetime import date, timedelta
    p.wait(lambda: 'coordenadas' in next(iter(app.estudo.dias()['dias'].values()), {}), 5, 'atividade gravada')
    with contextlib.closing(app.estudo.abrir()) as con:
        for k, n in ((1, 3), (2, 40), (3, 12), (9, 20), (10, 6), (40, 16)):con.execute('INSERT INTO dias VALUES(?,"tatica",?,?)', ((date.today() - timedelta(k)).isoformat(), n, n // 2))
        con.commit()
    check((app.estudo.dias()['seguidos'], app.estudo.dias(date.today() + timedelta(1))['seguidos'], app.estudo.dias(date.today() + timedelta(2))['seguidos']), (4, 4, 0), 'dias seguidos')
    p.js('openMine()')
    p.until("document.querySelectorAll('#activity .days i').length>170&&$('activity').querySelector('.streak b').textContent==='4'")
    check(p.js("$('activity').querySelector('.streak b').textContent+' '+$('activity').querySelector('.streak span').textContent"), '4 dias seguidos')
    p.shot('constancia')
    p.js("cfg.tone=1;theme()")
    p.shot('constancia-claro')
    return p


def procurar():
    """Busca geral, impressão e partidas contra a máquina guardadas numa base que serve ao treino."""
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.js("setup(start,['d4','d5','c4'],{gameName:'Gambito da Dama do João'});$('save').click();$('commit').click()")
    abrir = "document.dispatchEvent(new KeyboardEvent('keydown',{key:'k',ctrlKey:true,bubbles:true,cancelable:true}))"
    def buscar(t):
        p.js("$('findText').value=%s;$('findText').oninput()" % json.dumps(t))
    p.js(abrir)
    check(p.js("[$('finder').open,document.activeElement.id,finds.length>4]"), [True, 'findText', True])
    p.shot('procurar')
    buscar('gambito joao')
    check(p.js("finds[0].t"), 'Gambito da Dama do João', 'sem acento também acha')
    buscar('virar')
    check(p.js('finds[0].t'), 'Virar o tabuleiro')
    p.key('Enter')
    check((p.js('flip'), p.js("$('finder').open")), (True, False), 'Enter executa')
    p.js('turn()')
    p.js(abrir)
    buscar('zzzz')
    check(p.js("$('findList').textContent"), 'Nada com esse nome.')
    p.js(abrir)
    check(p.js("$('finder').open"), False)
    # Partida contra a máquina: ao acabar, vai para a base própria uma vez só.
    p.js("setup(start,['e4','e5','Nf3','Nc6','Bc4','Bc5','c3','Nf6','d3','d6','O-O','O-O','Re1'],{mode:'play',power:false,human:'w',level:1})")
    p.js("running?.();running=null;finishGame('0-1','resign')")
    p.wait(lambda: any(b['id'] == 'maquina' for b in app.bases.lista()), 5, 'base criada')
    p.js('render();render()')
    b = next(b for b in app.bases.lista() if b['id'] == 'maquina')
    check((b['total'], b['jogador'], b['nome']), (1, 'Você', 'Contra a máquina'))
    d = app.diagnostico.linhas('maquina')['partidas']
    check((len(d), d[0]['cor'], d[0]['ponto'], 'Stockfish' in d[0]['contra']), (1, 'w', 0, True), 'serve ao Início')
    # Uma partida que começou de outra posição ou foi curta não entra.
    p.js("setup(start,['e4','e5'],{mode:'play',power:false,human:'w',level:1});running?.();running=null;finishGame('0-1','resign')")
    time.sleep(.3)
    check(next(b for b in app.bases.lista() if b['id'] == 'maquina')['total'], 1)
    p.js('toAnalysis();openMine()')
    p.until("!!$('mirror')&&$('mirror').textContent.includes('partidas')")
    p.shot('inicio-maquina')
    p.js('closePage()')
    p.js(abrir)
    buscar('stockfish')
    p.until("finds.some(f=>f.i==='Database')", 5)
    p.shot('procurar-partida')
    p.js("takeFind(finds.findIndex(f=>f.i==='Database'))")
    p.until("path.length===14")
    # Folha para imprimir, com comentário e diagrama.
    p.js("path[5].note='A ideia é atacar f7.';window.print=()=>{};render();printGame()")
    check(p.js("[!!$('sheet'),$('sheet').querySelectorAll('figure').length,$('sheet').textContent.includes('atacar f7'),$('sheet').querySelector('h1').textContent.startsWith('Você × Stockfish')]"), [True, 2, True, True])
    p.cdp('Emulation.setEmulatedMedia', media='print')
    p.shot('folha')
    pdf = base64.b64decode(p.cdp('Page.printToPDF', preferCSSPageSize=True)['data'])
    check(pdf[:4], b'%PDF')
    p.cdp('Emulation.setEmulatedMedia', media='')
    p.js("dispatchEvent(new Event('afterprint'))")
    check(p.js("[!!$('sheet'),document.querySelectorAll('#moves [data-n]').length]"), [False, 13], 'a tela volta igual')
    return p


def recusado(p, lance, nome=''):
    """O lance errado aparece, fica marcado, e a peça volta sozinha. A posição guardada não muda."""
    de, ate = lance[:2], lance[2:4]
    peca = "($('grid').querySelector('[data-s=%s]').querySelector('svg')?.outerHTML||'')"
    antes, fen, em = p.js(peca % de), p.js('g.fen()'), p.js('at')
    p.play(lance)
    p.until("$('grid').querySelectorAll('.wrong').length===2", 8)
    check(p.js("[%s,%s,g.fen(),at]" % (peca % de, peca % ate)), ['', antes, fen, em], nome + ' mostra o lance')
    p.shot('tentativa-' + nome)
    p.until("!tried&&!$('grid').querySelector('.wrong')", 3)
    check(p.js("[%s,g.fen(),at]" % (peca % de)), [antes, fen, em], nome + ' volta')


def tentativa():
    """Mate em um: o lance errado aparece e volta. Sair no meio, ou acertar logo depois, não deixa peça perdida."""
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.js('demo()')
    p.js("train();$('p0').click()")
    recusado(p, 'g1f1', 'mate')
    p.play('g1f1')
    p.play('e1e8')
    check(p.js("[!!tried,g.in_checkmate(),!!$('grid').querySelector('.wrong'),path.length]"), [False, True, False, 2], 'certo logo depois do errado')
    p.js("train();$('p0').click()")
    p.play('g1f1')
    p.js("$('analysis').click()")
    check(p.js("[!!tried,!!$('grid').querySelector('.wrong'),path.length>1]"), [False, False, True], 'sair no meio')
    # Pretas jogam, com o tabuleiro virado.
    p.js("train();$('p5').click()")
    recusado(p, 'b2b3', 'mate-pretas')
    return p


def gente():
    """O que gente do nível escolhido jogaria: porcentagens, troca de nível, lance jogado, e nada de dica em partida ou treino."""
    import gambito
    d = Path(DADOS.name)
    # Uma Maia de mentira: responde os mesmos lances com chances conhecidas, conforme o nível.
    for nivel, a, b in ((1100, '61.00', '30.00'), (1900, '12.00', '80.00')):
        f = d / ('maia-%d' % nivel)
        f.write_text("""#!/usr/bin/env python3
import sys
for l in sys.stdin:
    l=l.split()
    if l[0]=='uci':print('id name Lc0\\nuciok',flush=True)
    elif l[0]=='isready':print('readyok',flush=True)
    elif l[0]=='go':
        for m,p in (('e2e4','%s'),('d2d4','%s'),('a2a3','1.00')):print('info string',m,'(1) N: 0 (P:',p+'%%%%) (WL: -.---)')
        print('bestmove e2e4',flush=True)
    elif l[0]=='quit':break
""" % (a, b))
        f.chmod(0o755)
    motores_json = d / 'motores.json'
    guardado = motores_json.read_text() if motores_json.exists() else None
    motores_json.write_text(json.dumps({'maia-%d' % n: dict(nome='Maia %d' % n, caminho=str(d / ('maia-%d' % n)), origem='baixado', grupo='maia') for n in (1100, 1900)}))
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.js("setup()")
    check(p.js("$('crowd').hidden"), True)
    p.key('h')
    lista = "[...$('crowd').querySelectorAll('button')].map(b=>b.textContent)"
    p.until("$('crowd').querySelectorAll('button').length===2")
    check(p.js("cfg.crowd"), 'maia-1900')
    check(p.js(lista), ['d4 80%', 'e4 12%'])
    p.js("(e=>{e.value='maia-1100';e.onchange({target:e})})($('crowd').querySelector('select'))")
    p.until(lista + "[0]==='e4 61%'")
    p.until(READY)
    p.shot('v-gente')
    p.js("$('crowd').querySelector('button').click()")
    p.until("path.length===2&&path[1].m==='e2e4'")
    # Contra a máquina, no treino e com a análise desligada, a linha some.
    p.js("setup(start,[],{mode:'play',power:true,human:'w'})")
    check(p.js("$('crowd').hidden"), True, 'partida')
    p.js("setup();startTrial('w',{type:'none'},1)")
    check(p.js("$('crowd').hidden"), True, 'treino')
    p.js("reviewTrials();$('endTrial').onclick()")
    check(p.js("$('crowd').hidden"), False)
    p.click('power')
    check(p.js("$('crowd').hidden"), True, 'análise desligada')
    p.click('power')
    p.js("remember();location.reload()")
    time.sleep(.5)
    p.until(READY)
    p.until("!$('crowd').hidden&&$('crowd').querySelectorAll('option').length===2")
    p.key('h')
    check(p.js("[$('crowd').hidden,cfg.crowd]"), [True, ''])
    # Sem a Maia, leva ao download.
    motores_json.write_text('{}')
    p.js("loadMotors().then(toggleCrowd)")
    p.until("$('modal').open&&$('toast').textContent.includes('Maia')")
    p.js('closeModal()')
    if guardado is None:motores_json.unlink()
    else:motores_json.write_text(guardado)
    p.until(READY)
    return p


def loja_casa():
    """Uma loja local com os arquivos de GAMBITO_CASA no lugar da internet. Devolve o servidor, ou None sem a pasta."""
    pasta = os.environ.get('GAMBITO_CASA')
    if not pasta:return None
    import motores as m
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
    from functools import partial
    class H(SimpleHTTPRequestHandler):
        def log_message(self, *a):pass
    web = ThreadingHTTPServer(('127.0.0.1', 0), partial(H, directory=pasta))
    threading.Thread(target=web.serve_forever, daemon=True).start()
    local = lambda x: dict(x, url='http://127.0.0.1:%d/%s' % (web.server_port, x['url'].rsplit('/', 1)[1]))
    catalogo = Path(DADOS.name, 'catalogo.json')
    catalogo.write_text(json.dumps([dict(x, partes=[local(y) for y in x['partes']]) for x in m.CATALOGO if x.get('variante')]))
    os.environ['GAMBITO_CATALOGO'] = str(catalogo)
    return web


def bolso():
    """Crazyhouse: motores, bolso, arrastar e clicar para soltar, setas, PGN, relatório, partida contra o motor e volta ao xadrez comum.
    Precisa de GAMBITO_CASA: uma pasta com os quatro arquivos que o catálogo baixa, para não os buscar na internet a cada teste."""
    web = loja_casa()
    if not web:return print('pulado: falta GAMBITO_CASA')
    app, url = serve()
    p = Page(url, (1360, 900))
    p.until(READY)
    comum = p.js('nameOf("")')
    p.js('newCasa()')
    p.until("motorsKnown&&!!$('getCasa')")
    p.shot('zh-sem-motor')
    p.click('getCasa')
    p.until("$('modal').open&&$('dialogBody').querySelectorAll('[data-get]').length===2")
    for i in ('fairy-casa', 'crazyara'):
        p.js("$('dialogBody').querySelector('[data-get=%s]').click()" % i)
        p.until("!task&&motorList.some(m=>m.id==='%s')" % i, 50)
    p.until("$('dialogBody').querySelectorAll('[data-get]').length===0")
    p.shot('zh-motores')
    check(p.js("[casaMotor().id,cfg.engine||'',nameOf('')]"), ['fairy-casa', '', comum], 'o motor comum não mudou')
    p.js('closeModal()')
    p.until(READY)
    check(p.js("[$('engineName').textContent,rows.length,opening()[2]]"), ['Fairy-Stockfish', 3, 'Crazyhouse'])
    # Trocar peças enche os bolsos. Clique e clique, e depois arrastando.
    centro = lambda s: p.js("(r=>[r.left+r.width/2,r.top+r.height/2])($('grid').querySelector('[data-s=%s]').getBoundingClientRect())" % s)
    mao = lambda c, t: p.js("(r=>[r.left+r.width/2,r.top+r.height/2])(document.querySelector('.strip .pocket[data-c=%s] [data-drop=\"%s@\"]').getBoundingClientRect())" % (c, t))
    for a, b in (('e2', 'e4'), ('d7', 'd5'), ('e4', 'd5'), ('d8', 'd5')):
        p.press(*centro(a))
        p.press(*centro(b))
    check(p.js('g.fen()'), 'rnb1kbnr/ppp1pppp/8/3q4/8/8/PPPP1PPP/RNBQKBNR[Pp] w KQkq - 0 3')
    p.until(READY)
    p.press(*mao('w', 'P'))
    check(p.js("[selected,legal.length,document.querySelector('.pocket[data-c=w] [data-drop=\"P@\"]').getAttribute('aria-pressed')]"), ['P@', 33, 'true'])
    p.shot('zh-escolhida')
    p.press(*centro('e4'))
    check(p.js("[path[at].m,path[at].san,local(path[at].san),g.pocket('w').p,g.turn()]"), ['P@e4', 'P@e4', 'P@e4', 0, 'b'])
    # Não é a vez das brancas: o bolso delas não responde. O das pretas arrasta.
    a, b = mao('b', 'P'), centro('e5')
    p.cdp('Input.dispatchMouseEvent', type='mousePressed', x=a[0], y=a[1], button='left', clickCount=1)
    for i in (.4, 1):p.cdp('Input.dispatchMouseEvent', type='mouseMoved', x=a[0] + (b[0] - a[0]) * i, y=a[1] + (b[1] - a[1]) * i, button='left', buttons=1)
    p.shot('zh-arrastando')
    p.cdp('Input.dispatchMouseEvent', type='mouseReleased', x=b[0], y=b[1], button='left', clickCount=1)
    check(p.js("[path[at].m,$('ghost').style.display,g.fen()]"), ['P@e5', 'none', 'rnb1kbnr/ppp1pppp/8/3qp3/4P3/8/PPPP1PPP/RNBQKBNR[] w KQkq - 2 4'])
    # Soltar fora do tabuleiro não faz nada, e voltar devolve a peça ao bolso.
    p.key('ArrowLeft')
    check(p.js("[g.pocket('b').p,at]"), [1, 5])
    p.until(READY)
    # Uma posição em que o melhor lance é soltar uma peça: a seta vira a peça com o anel, e o texto confere.
    p.js("readGame('r1b1kb1r/ppp2ppp/2n5/8/3n4/8/PPP2PPP/RNBQKB1R[QNPPqp] w KQkq - 0 1')")
    p.until(READY + "&&rows.some(l=>l.pv[0][1]==='@')", 20)
    check(p.js("(()=>{const legal=new Set(g.moves({verbose:true}).map(coord));return rows.every(l=>legal.has(l.pv[0]))&&$('arrows').innerHTML.includes('<circle')&&$('lines').querySelectorAll('strong')[0].textContent===local(new Chess(g.fen()).move(obj(rows[0].pv[0])).san)})()"), True)
    p.shot('zh-setas')
    p.js("showPV(rows[0].pv.slice())")
    p.click('pvNext')
    time.sleep(.4)
    p.shot('zh-variante')
    check(p.js("$('dialogBody').querySelectorAll('.pocket.still').length"), 2)
    p.js('closeModal()')
    # Partida inteira: abre pelo PGN, analisa, mostra o relatório, exporta e reabre igual.
    pgn = '[Event "Teste"]\n[Variant "Crazyhouse"]\n[White "A"]\n[Black "B"]\n[Result "1-0"]\n\n1. e4 e5 2. Nf3 Nc6 3. Bc4 Nf6 4. Ng5 d5 5. exd5 Nxd5 6. Bxd5 Qxd5 7. N@c3 Qxg2 8. Nxf7 Qxh1+ 9. Ke2 Kxf7 10. P@g6+ hxg6 1-0'
    p.js('readGame(%s)' % json.dumps(pgn))
    n = p.js('path.length')
    p.click('review')
    p.until("!reviewing&&!!report()&&!$('report').hidden", 60)
    p.click('openReport')
    p.shot('zh-relatorio')
    p.js('closeModal()')
    volta = p.js("(()=>{const a=pgn(),f=g.fen();readGame(a);return [a.includes('Variant \"Crazyhouse\"'),a.includes('N@c3'),a.includes('SetUp'),path.length,g.fen()===f]})()")
    check(volta, [True, True, False, n, True])
    # Guardar, reabrir a página e copiar tudo mantêm a variante.
    p.js("remember();location.reload()")
    time.sleep(.5)
    p.until('typeof base==="string"&&document.readyState==="complete"&&isCasa(base)&&path.length===%d' % n, 15)
    p.until(READY, 20)
    check(p.js("checkStudy(JSON.parse(JSON.stringify(stamp(snapshot())))).root.kids.length"), 1)
    # CrazyAra como analista: responde e volta ao Fairy.
    p.js("go(6);useMotor('crazyara');think()")
    p.until("$('engineName').textContent.startsWith('CrazyAra')&&lastDone===true&&rows.length===3", 25)
    p.shot('zh-crazyara')
    p.js("useMotor('fairy-casa');think()")
    p.until(READY + "&&$('engineName').textContent==='Fairy-Stockfish'")
    # Contra o computador e máquina dos dois lados, começando pela janela de partida nova.
    p.click('play')
    p.js("choose('variant',1);choose('kind',0);choose('side',0);$('tcNone').click()")
    p.shot('zh-nova-partida')
    p.click('begin')
    p.until("mode==='play'&&base===casaStart")
    p.press(*centro('e2'))
    p.press(*centro('e4'))
    p.until("at===2&&g.turn()==='w'", 20)
    check(p.js("$('top').textContent.includes('Fairy-Stockfish')"), True)
    p.js("mode='analysis';setup(casaStart);startDuel({type:'fixed',ms:100,delay:0,engines:{w:'fairy-casa',b:'crazyara'}})")
    p.until('at>=8', 40)
    p.js('pauseDuel()')
    check(p.js("[path[0].headers.White,path[0].headers.Black]"), ['Fairy-Stockfish', 'CrazyAra'])
    # Montar posição com bolso.
    p.js("setup(casaStart);openEditor()")
    p.js("(b=>{b.click();b.click()})($('pageBody').querySelector('[data-hand=wn]'))")
    check(p.js("[$('edFen').value,$('edGo').disabled]"), ['rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR[NN] w KQkq - 0 1', True], 'são mais de 32 peças')
    p.js("$('edFen').value='4k3/8/8/8/8/8/8/4K3/Qn w - - 0 1';$('edFen').oninput()")
    p.shot('zh-editor')
    check(p.js("[edFen(),$('edGo').disabled]"), ['4k3/8/8/8/8/8/8/4K3[Qn] w - - 0 1', False])
    p.click('edGo')
    p.until('!view&&' + READY)
    check(p.js("[g.pocket('w').q,g.pocket('b').n]"), [1, 1])
    p.js("window.im=boardImage().then(createImageBitmap)")
    check(p.js("im.then(b=>[b.width,b.height])"), [1200, 1500])
    # O xadrez comum volta com o motor de sempre, e o servidor não mistura os dois.
    p.click('home')
    p.until(READY + "&&base===start")
    check(p.js("[$('engineName').textContent===nameOf(''),!!$('top').querySelector('.pocket'),$('explore').disabled]"), [True, False, False])
    for fen, motor in (('4k3/8/8/8/8/8/8/4K3[Qn] w - - 0 1', None), ('4k3/8/8/8/8/8/8/4K2R w - - 0 1', 'fairy-casa')):
        try:r = app.analyse(fen, 100, 1, -1, motor=motor)['engine']
        except ValueError as e:r = str(e)
        check(r.split(' ')[0], 'Fairy-Stockfish' if not motor else 'Este')
    # Velocidade: a primeira seta aparece logo e percorrer uma partida longa, com bolsos cheios, cabe em um quadro da tela.
    p.js("readGame(%s);go(4)" % json.dumps(pgn))
    p.until(READY)
    first = p.js("""(async()=>{const out=[];for(const i of [7,9,11,13,8]){const t=performance.now();nav(i)
     while(!rows.length&&performance.now()-t<3000)await new Promise(r=>setTimeout(r,3))
     out.push(Math.round(performance.now()-t));await new Promise(r=>setTimeout(r,500))}return out})()""")
    step = p.js("""(()=>{const b=new Casa(),ms=[];let x=7;while(ms.length<200&&!b.game_over()){const l=b.moves({verbose:true}),c=l.filter(m=>m.captured),q=c.length&&x%2?c:l;x=(x*31+11)%997;const m=q[x%q.length].san;b.move(m);ms.push(m)}
     setup(casaStart,ms);power=false;historyUI();const t=performance.now();for(let i=ms.length-1;i>=0;i--)go(i);return [ms.length,(performance.now()-t)/ms.length]})()""")
    print('crazyhouse: primeira seta (ms)', first, '| passo (ms): %.1f em %d lances' % (step[1], step[0]))
    check(sorted(first)[2] < 350 and step[1] < 30, True, 'velocidade')
    web.shutdown()
    os.environ.pop('GAMBITO_CATALOGO')
    return p


def antecipado():
    """Prémove: marcar, cancelar, descartar, recapturar, promover, rocar, soltar do bolso, trocar de mão no meio do gesto e contra o motor de verdade."""
    app, url = serve()
    p = Page(url)
    p.until(READY)
    # O adversário só responde quando o teste manda.
    p.js("window.pensar=think;think=()=>{};window.novo=(fen,moves=[],h='w')=>{setup(fen,moves.map(obj),{power:false});mode='play';human=h;flip=h==='b';render()};window.responde=m=>move(obj(m),true)")
    estado = "[path.length,path.at(-1).m,pre&&pre.from+pre.to,document.querySelectorAll('.sq.ahead').length]"
    def novo(*a):p.js('novo(%s)' % ','.join(json.dumps(x) for x in a))
    novo(p.js('start'))
    p.play('e2e4')
    p.press(*p.place('g1'))
    check(p.js("[selected,legal.map(m=>m.to).sort().join()]"), ['g1', 'e2,f3,h3'], 'casas que o cavalo alcança')
    p.press(*p.place('f3'))
    check(p.js(estado), [2, 'e2e4', 'g1f3', 2], 'marcado, ainda não jogado')
    p.shot('pre-marcado')
    p.js("responde('e7e5')")
    p.until("path.length===4")
    check(p.js(estado + ".concat(g.turn())"), [4, 'g1f3', None, 0, 'b'], 'jogado na resposta')
    # Três formas de cancelar.
    for cancela in (lambda: p.press(*p.place('h5')), lambda: p.press(*p.place('h5'), button='right'), lambda: p.key('Escape')):
        p.play('f1c4', drag=True)
        check(p.js('pre?.to'), 'c4')
        cancela()
        check(p.js("[pre,document.querySelectorAll('.sq.ahead').length,Object.keys(path[at].drawings||{}).length]"), [None, 0, 0])
    # Trocar por outro: vale o último. E o que deixou de ser possível é descartado.
    p.play('b1c3')
    p.play('f3e5')
    p.js("responde('d8h4')")
    p.until("path.length===6")
    check(p.js('path.at(-1).m'), 'f3e5')
    p.play('f1b5')
    p.js("responde('h4e4')")
    time.sleep(.1)
    check(p.js("[path.length,path.at(-1).m,pre]"), [7, 'h4e4', None], 'em xeque, o lance marcado não serve')
    # Recaptura numa casa ocupada por peça própria.
    novo('4k3/8/8/3p4/4P3/8/8/4K2B w - - 0 1', ['h1g2'])
    p.play('g2e4')
    p.js("responde('d5e4')")
    p.until("path.length===4")
    check(p.js("path.at(-1).san"), 'Bxe4')
    novo('4k3/8/8/3p4/4P3/8/8/4K2B w - - 0 1', ['h1g2'])
    p.play('g2e4')
    p.js("responde('e8e7')")
    time.sleep(.1)
    check(p.js("[path.length,pre,g.turn(),selected]"), [3, None, 'w', ''], 'impossível: descartado')
    # Promoção: a escolha aparece na coluna do peão e a peça fica à vista na casa.
    fim = '7k/P7/8/8/8/8/7p/K7 w - - 0 1'
    novo(fim, ['a1b2'])
    p.play('a7a8')
    check(p.js("[!$('promote').hidden,$('promote').children.length,pre]"), [True, 4, None])
    p.shot('pre-escolha')
    p.click('promn')
    check(p.js("[$('promote').hidden,pre.promotion,!!document.querySelector('.aheadPiece svg')]"), [True, 'n', True])
    p.shot('pre-cavalo')
    p.js("responde('h8g7')")
    p.until("path.length===4")
    check(p.js("path.at(-1).m"), 'a7a8n')
    # Fechar a escolha sem escolher, e responder com ela ainda aberta.
    novo(fim, ['a1b2'])
    p.play('a7a8')
    p.press(*p.place('e4'))
    check(p.js("[$('promote').hidden,pre,path.length]"), [True, None, 2])
    p.play('a7a8')
    p.js("responde('h8g7')")
    check(p.js("[$('promote').hidden,path.length]"), [False, 3])
    p.click('promr')
    check(p.js("path.at(-1).m"), 'a7a8r', 'a escolha aberta vira o lance')
    # Dama automática: só no lance antecipado, sempre, e com Ctrl pergunta mesmo assim.
    p.js("cfg.promo=1")
    novo(fim, ['a1b2'])
    p.play('a7a8')
    check(p.js("[$('promote').hidden,pre.promotion]"), [True, 'q'])
    novo(fim)
    p.play('a7a8')
    check(p.js("[$('promote').hidden,path.length]"), [False, 1], 'no lance comum continua perguntando')
    p.key('Escape')
    p.js("cfg.promo=2")
    p.play('a7a8')
    check(p.js("path.at(-1).m"), 'a7a8q')
    p.js("novo('%s');select('a7');tryMove('a8',true)" % fim)
    check(p.js("$('promote').hidden"), False)
    p.key('Escape')
    p.js("cfg.promo=0;flip=true")
    novo('7K/8/8/8/8/8/p7/7k b - - 0 1', [], 'b')
    p.play('a2a1')
    p.shot('promocao-pretas')
    p.click('promq')
    check(p.js("path.at(-1).m"), 'a2a1q')
    # Roque marcado antes da hora.
    novo('r3k2r/8/8/8/8/8/P7/R3K2R w KQkq - 0 1', ['a2a3'])
    p.play('e1g1')
    p.js("responde('a8a4')")
    p.until("path.length===4")
    check(p.js("path.at(-1).san"), 'O-O')
    # A peça na mão não cai quando a resposta chega no meio do gesto.
    novo(p.js('start'), ['e2e4'])
    a, b = p.place('d2'), p.place('d4')
    send = lambda kind, x, y, **k: p.cdp('Input.dispatchMouseEvent', type=kind, x=x, y=y, button='left', clickCount=1, **k)
    send('mousePressed', *a)
    send('mouseMoved', *b, buttons=1)
    p.js("responde('e7e5')")
    check(p.js("[selected,scene.carry?'grid':$('ghost').style.display,legal.length]"), ['d2', 'grid', 2])
    send('mouseReleased', *b)
    check(p.js("[path.at(-1).m,path.length,$('ghost').style.display]"), ['d2d4', 4, 'none'])
    # Voltar um lance cancela. Desligado nas preferências, nada é marcado.
    p.play('g1f3')
    p.js('go(1)')
    check(p.js('pre'), None)
    p.click('settings')
    p.js("choose('ahead',1)")
    p.shot('pre-preferencias')
    p.click('apply')
    novo(p.js('start'), ['e2e4'])
    p.play('g1f3')
    check(p.js("[pre,selected,cfg.pre]"), [None, '', False])
    p.js("cfg.pre=true")
    # Do bolso, no crazyhouse. E em tática e treino o quadro continua fechado na vez do outro.
    novo('rnbqkbnr/pppp1ppp/8/8/8/8/PPPP1PPP/RNBQKBNR[Nn] w KQkq - 0 1', ['a2a3'])
    mao = p.js("(r=>[r.left+r.width/2,r.top+r.height/2])(document.querySelector('.strip .pocket[data-c=w] [data-drop=\"N@\"]').getBoundingClientRect())")
    p.press(*mao, to=p.place('d5'))
    check(p.js("[pre.from,pre.to,document.querySelectorAll('.aheadPiece').length,document.querySelector('.strip .pocket[data-c=w] [data-drop=\"N@\"] svg').style.opacity]"), ['N@', 'd5', 1, ''])
    p.shot('pre-bolso')
    p.js("responde('a7a6')")
    p.until("path.length===4")
    check(p.js("path.at(-1).san"), 'N@d5')
    # Contra o motor de verdade, com relógio: o lance sai sozinho e o relógio volta a andar para o motor.
    p.js("think=pensar;setup(start,[],{mode:'play',human:'w',level:3,power:false,timing:{type:'clock',w:60000,b:60000,winc:0,binc:0}})")
    p.play('e2e4')
    p.play('d2d3')
    check(p.js('pre?.to'), 'd3')
    p.until("path.length>=4", 20)
    check(p.js("[path[3].m,readBalances().w>58000]"), ['d2d3', True])
    # Pausar com um lance marcado o esquece.
    p.play('g1f3')
    if p.js('!!pre'):
        p.js('pauseClock()')
        check(p.js('pre'), None)
    return p


def antecipado_lichess():
    """Prémove numa partida do Lichess: com o próprio lance ainda viajando, recusado, cancelado, impossível, com lance devolvido e com promoção."""
    fake = FalsaMesa()
    app, url = serve()
    app.publicar(url[7:-1])
    p = Page(url)
    p.until(READY)
    p.js("openLobby()")
    p.until("!!$('allowPlay')")
    p.click('allowPlay')
    p.until("typeof account==='object'&&!!$('findGame')&&room?.ligada", 15)
    p.click('findGame')
    Page.wait(lambda: fake.seeking == 1, 5, 'procura no ar')
    fake.begin('jogo0002', 'black')
    p.until("liveOn()&&human==='b'&&flip&&!$('modal').open", 10)
    jogou = lambda: fake.game['moves']
    # Antes mesmo do primeiro lance do adversário.
    p.play('e7e5')
    check(p.js("[pre?.to,path.length]"), ['e5', 1])
    fake.move('e2e4')
    Page.wait(lambda: jogou() == ['e2e4', 'e7e5'], 5, 'prémove enviado')
    p.until("path.length===3&&!live.sending&&!pre")
    fake.move('g1f3')
    p.until("path.length===4")
    # Dois gestos seguidos: o segundo é o prémove, com o primeiro ainda a caminho.
    p.play('b8c6')
    p.play('g8f6')
    p.shot('lichess-premove')
    fake.move('f1c4')
    Page.wait(lambda: jogou()[-1] == 'g8f6', 5, 'prémove enviado')
    p.until("path.length===7&&!live.sending")
    # Cancelado e impossível não saem.
    p.play('f8c5')
    p.press(*p.place('h5'))
    fake.move('d2d3')
    p.until("path.length===8")
    time.sleep(.3)
    check(len(jogou()), 7)
    p.play('f8c5')
    p.until("!live.sending")
    p.play('c5g1')
    fake.move('c1g5')
    p.until("path.length===10")
    time.sleep(.3)
    check((len(jogou()), p.js('pre')), (9, None))
    # O Lichess recusa: a peça volta e nada fica marcado.
    fake.refuse = True
    p.play('d7d6')
    p.play('a7a6')
    p.until("path.length===10&&!live.sending")
    check(p.js('pre'), None)
    fake.refuse = False
    # Fim da partida com lance marcado.
    p.play('d7d6')
    p.until("path.length===11&&!live.sending")
    p.play('a7a6')
    check(p.js('pre?.to'), 'a6')
    fake.end('resign', 'black')
    p.until("!!live.over")
    check(p.js("[pre,path.length]"), [None, 11])
    check(jogou()[-1], 'd7d6')
    return p


def casa_partidas():
    """Crazyhouse e Chess.com nas minhas partidas: baixar em lotes, continuar, números, busca, explorador, exame, treino e torneio."""
    web = loja_casa()
    if not web:return print('pulado: falta GAMBITO_CASA')
    import bases, sites, torneio as cup
    os.environ['GAMBITO_LOTE'] = sites.LOTE = '5'
    fake = FalsoLichess()
    corpo = '1. e4 e5 2. Nf3 Nc6 3. Bc4 Nf6 4. Ng5 d5 5. exd5 Nxd5 6. Bxd5 Qxd5 7. N@c3 Qxg2 8. Nxf7 Qxh1+ 9. Ke2 Kxf7 10. P@g6+ hxg6'
    def zh(i, res='1-0', eu='White', site='lichess'):
        nomes = ('Aluno_X', 'Rival') if eu == 'White' else ('Rival', 'Aluno_X')
        alvo = '[Site "https://lichess.org/zzzz%04d"]' % i if site == 'lichess' else '[Site "Chess.com"]\n[Link "https://www.chess.com/game/live/%d"]' % (9000 + i)
        fen = '' if site == 'lichess' else '\n[SetUp "1"]\n[FEN "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR/ w KQkq - 0 1"]\n[Termination "%s won on time"]' % nomes[0]
        texto = corpo if site == 'lichess' else corpo.replace('P@', '@').replace('1. e4 ', '1. e4 {[%clk 0:02:58.4]} 1... ')
        return '[Event "x"]\n%s\n[White "%s"]\n[Black "%s"]\n[Result "%s"]\n[Variant "Crazyhouse"]\n[UTCDate "2026.10.%02d"]\n[UTCTime "00:00:00"]\n[TimeControl "%s"]%s\n\n%s %s\n\n' % (alvo, *nomes, res, i, '180+0' if site == 'lichess' else '180', fen, texto, res)
    fake.casa = [(i, zh(i, eu='White' if i % 2 else 'Black')) for i in range(1, 13)]
    comum = '[Event "Live Chess"]\n[Site "Chess.com"]\n[White "aluno_X"]\n[Black "Z"]\n[Result "0-1"]\n[UTCDate "2026.09.02"]\n[UTCTime "10:00:00"]\n[TimeControl "600"]\n[Termination "Z won on time"]\n[Link "https://www.chess.com/game/live/77"]\n\n1. e4 {[%clk 0:09:58.1]} 1... e5 {[%clk 0:09:55]} 2. Nf3 Nc6 0-1'
    jogo960 = comum.replace('/77', '/78').replace('[Event', '[Variant "Chess960"]\n[Event', 1)
    fake.meses = {'2026/09': [dict(rules='chess', pgn=comum), dict(rules='chess960', pgn=jogo960), dict(rules='bughouse')], '2026/10': [dict(rules='crazyhouse', pgn=zh(20, site='chesscom'))]}
    app, url = serve()
    p = Page(url, (1360, 900))
    p.until(READY)
    done = "!task&&!!$('playerForm')"
    def baixar(site, nome, n):
        p.js("$('playerForm').closest('details').open=true;choose('playerSite',%d);$('player').value=%r;choose('howMany',%d);$('playerForm').requestSubmit()" % (site, nome, n))
        p.until("!!task", 5)
        p.until(done, 20)
    p.js('openBases()')
    p.until("!!$('playerForm')")
    p.shot('v21-partidas-vazia')
    baixar(0, 'Aluno_X', 2)
    totais = "Object.fromEntries(baseList.map(b=>[b.id,b.total]))"
    p.until('baseList.length===2', 5)
    check(p.js(totais), {'lichess-aluno_x': 3, 'lichesszh-aluno_x': 12}, 'todas, em lotes de cinco')
    check(p.js("baseList.every(b=>b.completa)"), True)
    pedidos = [a[1] for a in fake.asked if a[1].get('perfType') == 'crazyhouse']
    check([('until' in q, q['max']) for q in pedidos], [(False, '5'), (True, '5'), (True, '5'), (True, '5')][:len(pedidos)])
    # Uma nova: só ela é pedida.
    fake.casa.append((14, zh(14)))
    fake.asked.clear()
    p.until("!!$('pageBody').querySelector('[data-sync]')", 5)
    p.js("$('pageBody').querySelector('[data-sync]').click()")
    p.until("!!task", 5)
    p.until(done, 20)
    # A lista recarrega logo depois que a tarefa termina.
    p.wait(lambda: p.js(totais)['lichesszh-aluno_x'] == 13, 5, 'a partida nova na lista')
    check([('since' in a[1]) for a in fake.asked if a[1].get('perfType') == 'crazyhouse'], [True])
    # Chess.com: cada variante na sua base, o 960 fica de fora, e o mês pronto não é pedido de novo.
    baixar(1, 'Aluno_X', 2)
    p.until("baseList.filter(b=>b.id.startsWith('chesscom')).length===2")
    check({k: v for k, v in p.js(totais).items() if 'chesscom' in k}, {'chesscom-aluno_x': 1, 'chesscomzh-aluno_x': 1})
    p.shot('v21-partidas')
    fake.asked.clear()
    baixar(1, 'Aluno_X', 2)
    check([a[0] for a in fake.asked if '/games/2' in a[0]], [], 'meses prontos')
    # "As últimas 200" conta o que já está guardado: não vai buscar mais 200 das antigas.
    fake.asked.clear()
    baixar(0, 'Aluno_X', 0)
    check([a[1] for a in fake.asked if 'until' in a[1]], [])
    baixar(1, 'ninguem', 2)
    p.wait(lambda: 'Chess.com' in p.js("$('baseErr')?.textContent||''"), 5, 'o motivo aparece na tela')
    # Uma partida de lá abre com bolsos e relógio.
    p.js("searchBase(baseList.find(b=>b.id==='chesscomzh-aluno_x'))")
    p.until("$('found')?.querySelectorAll('[data-game]').length===1")
    p.js("$('found').querySelector('[data-game]').click()")
    p.until("!view&&isCasa(base)&&path.length===21")
    check(p.js("[path[13].m,path.at(-2).san]"), ['N@c3', 'P@g6+'])
    # Explorador no crazyhouse: só as bases da variante, com a peça solta entre os lances.
    p.js("go(12)")
    p.js("cfg.explorer||$('explore').click()")
    p.until("$('exBody').querySelector('[data-play]')?.dataset.play==='N@c3'")
    check(p.js("[...$('exSource').options].map(o=>o.value).sort()"), sorted(['todas', 'lichesszh-aluno_x', 'chesscomzh-aluno_x', 'lichess']))
    p.shot('v21-explorador')
    p.js("$('exBody').querySelector('[data-play]').click()")
    p.until("at===13&&path[13].m==='N@c3'")
    p.js("$('home').click();$('explore').click()")
    # Números: a escolha troca a base, e no crazyhouse as fases são contadas em lances.
    p.js("openMine()")
    p.until("view==='jogo'&&!!$('mirrorBase')")
    check(p.js("[$('mirrorBase').options.length,$('mirrorBase').selectedOptions[0].textContent]"), [4, 'Lichess · Xadrez comum'])
    p.js("$('mirrorBase').value='lichesszh-aluno_x';$('mirrorBase').onchange()")
    p.until("$('mirrorBase')?.value==='lichesszh-aluno_x'&&myGames.length===13")
    p.shot('v21-inicio-crazyhouse')
    # Motor da variante, exame e treino do erro.
    p.js("ask('examinar',{base:'lichesszh-aluno_x',quantas:2}).then(()=>window.semMotor='passou',e=>window.semMotor=e.message)")
    p.until("!!window.semMotor")
    check('crazyhouse' in p.js('semMotor'), True)
    p.js("openMotors()")
    for i in ('fairy-casa', 'crazyara'):
        p.until("!!$('dialogBody').querySelector('[data-get=%s]')" % i)
        p.js("$('dialogBody').querySelector('[data-get=%s]').click()" % i)
        p.until("!task&&motorList.some(m=>m.id==='%s')" % i, 50)
    p.js("closeModal();train('errors')")
    p.until("!!$('errorsFind')")
    p.js("run('examinar',{base:myBase().id,quantas:2})")
    p.until("!task&&errorList.length>0", 60)
    p.shot('v21-treino')
    check(p.js("errorList.every(e=>e.inicial.includes('['))"), True)
    p.js("startDeck(errorList)")
    p.until("!!deck&&isCasa(base)&&!!drill")
    time.sleep(1)
    p.shot('v21-treino-erro')
    alvo = p.js("path[drill.list[0]-1].best[0]")
    p.js("move(obj(%r))" % alvo)
    p.until("drill.graded", 20)
    check(p.js("deck.right"), 1, 'o lance do motor é aceito')
    p.js("endDeck()")
    # A estatística agora tem precisão para as examinadas.
    p.js("openMine()")
    p.until("view==='jogo'&&myGames.some(x=>x.precisao!=null)")
    check(p.js("$('mirror').textContent.includes('26 em diante')"), True)
    p.shot('v21-numeros')
    # Torneio de crazyhouse.
    p.js("cupForm=true;openCup()")
    p.until("!!$('cupKind')")
    p.js("choose('cupKind',1)")
    p.until("$('cupWho').children.length===2&&!$('cupGo').disabled")
    check(p.js("[...$('cupPace').options].some(o=>o.textContent.includes('posições'))"), False)
    p.js("choose('cupRounds',0)")
    p.shot('v21-torneio-novo')
    p.click('cupGo')
    p.until("cup?.agora?.meios>=1||cup?.torneio?.feito>0", 30)
    p.until("$('cupTop')?.querySelectorAll('.pocket').length===1", 20)
    p.shot('v21-torneio')
    p.until("cup.torneio.feito===2&&!cupNow.ativo", 75)
    check(p.js("[cup.torneio.variante,cup.torneio.linhas.every(l=>!l.falhas)]"), ['crazyhouse', True], p.js("JSON.stringify(cup.torneio.jogos)"))
    p.js("$('pageBody').querySelector('[data-n]').click()")
    p.until("!view&&path.length>10")
    check(p.js("[isCasa(base),path[0].headers.Variant]"), [True, 'Crazyhouse'])
    for ruim in (['stockfish', 'fairy-casa'], ['fairy-casa', 'crazyara']):
        try:cup.conferir(dict(motores=ruim, voltas=1, ritmo=['nos', 5000], variante='crazyhouse'))
        except (ValueError, KeyError):continue
        raise AssertionError(ruim)
    web.shutdown()
    os.environ.pop('GAMBITO_CATALOGO')
    return p


def tres():
    """Tabuleiro 3D e peças em imagem: conta de perspectiva, cliques, promoção, lance antecipado, crazyhouse e cópia."""
    import http.client
    app, url = serve()
    host = url.split('/')[2]
    def get(path, head=host):
        c = http.client.HTTPConnection(host, timeout=5)
        c.request('GET', path, headers={'Host': head})
        r = c.getresponse()
        return r.status, r.getheader('Content-Type'), r.getheader('Cache-Control'), len(r.read())
    a = get('/arte/3d/staunton/wK.webp?v=1')
    check((a[0], a[1], 'immutable' in a[2], a[3] > 500), (200, 'image/webp', True, True), 'imagem servida')
    check('no-store' in get('/arte/3d/casas.webp')[2], True, 'sem versão no endereço, não guarda')
    for bad in ('/arte/../gambito.py', '/arte/3d/staunton/../../../gambito.py', '/arte/3d/staunton/xx.webp', '/vendor/pecas.json', '/arte/'):check(get(bad)[0], 404, bad)
    check(get('/arte/3d/casas.webp', 'outro.exemplo')[0], 404, 'outro endereço não lê')
    p = Page(url)
    p.until(READY)
    p.js("power&&$('power').click();cfg.pieceStyle=pieceSets.indexOf('Entalhe');put('cfg',cfg);draw()")
    check(p.js("$('grid').querySelectorAll('svg.foto').length>10&&!$('men').children.length"), True, 'plano com imagens')
    p.until("document.images&&(async()=>{const i=new Image();i.src=photoFile('entalhe','n','w');await i.decode();return i.naturalWidth>100})()")
    n = p.js("(async()=>{const b=await boardImage(),i=await createImageBitmap(b),c=new OffscreenCanvas(1200,1200).getContext('2d');c.drawImage(i,0,0);const d=c.getImageData(4*150+75-60,7*150+15,120,120).data;const s=new Set();for(let k=0;k<d.length;k+=4)s.add(d[k]>>4);return s.size})()")
    check(n > 3, True, 'a imagem copiada leva as peças (%s tons)' % n)
    p.key('d')
    check(p.js("[in3d(),$('board').classList.contains('tres'),$('men').children.length===g.board().flat().filter(Boolean).length,$('grid').querySelectorAll('svg').length].join()"), 'true,true,true,0', 'liga pela tecla D')
    # up: altura em casas, como a pessoa vê a peça.
    def at(s, up=0):return p.js("(()=>{const b=$('board').getBoundingClientRect(),[x,y]=xy('%s'),q=project(x+.5,y+.5,%s);return [b.x+q.x*b.width,b.y+q.y*b.height]})()" % (s, up))
    for side in (0, 1):
        off = p.js("(()=>{const b=$('board').getBoundingClientRect();return Math.max(...[...document.querySelectorAll('#grid .sq')].map(c=>{const r=c.getBoundingClientRect(),[x,y]=xy(c.dataset.s),a=project(x,y),z=project(x+1,y+1);return Math.max(Math.abs(r.top-b.top-a.y*b.height),Math.abs(r.bottom-b.top-z.y*b.height))}))})()")
        check(off < 1, True, 'casas e peças na mesma perspectiva (%s px)' % off)
        check(p.js("(()=>{legal=[];selected='';return [...Array(64).keys()].every(i=>{const s=sq(i%8,i>>3),q=project(i%8+.5,(i>>3)+.5),h=square3(q.x,q.y);return h===s||!!g.get(h)})})()"), True, 'cada casa responde por si')
        p.key('f')
    p.js("readGame('4k3/P7/8/8/8/3p4/4P3/R3K2R w KQ - 0 1')")
    # O clique no corpo de uma peça vale por ela, mesmo quando a altura cobre a casa de trás.
    x, y = at('e2', .62)
    p.press(x, y)
    check(p.js('selected'), 'e1', 'a cruz do rei está na frente')
    p.key('Escape')
    p.press(x + p.js("$('board').offsetWidth*tilt.side/8*.18"), y)
    check(p.js('selected'), 'e2', 'ao lado da cruz, o peão')
    p.press(*at('d3', .62))
    check(p.js('path[at].m'), 'e2d3', 'captura pelo corpo')
    p.press(*at('e8', .8), to=at('d7'))
    check(p.js('path[at].m'), 'e8d7', 'arrasta')
    p.press(*at('a7'));p.press(*at('a8'))
    check(p.js("(()=>{const q=project(...xy('a8').map(v=>v+.5)),b=$('board').getBoundingClientRect(),r=$('promq').getBoundingClientRect();return !$('promote').hidden&&Math.hypot(r.x+r.width/2-b.x-q.x*b.width,r.y+r.height/2-b.y-q.y*b.height)<2})()"), True, 'a dama aparece na casa da promoção')
    p.click('promn')
    check(p.js("[path[at].m,!!manOn('a8'),$('men').children.length].join()"), 'a7a8n,true,6', 'promovida')
    p.shot('tres')
    p.js("readGame('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1')")
    for f in 'abcdefgh':
        p.press(*at(f + '2', .78))
        check(p.js('selected'), f + '2', 'primeiro lance: o peão, e não a peça da frente que não anda')
        p.key('Escape')
    p.js("readGame('4k3/P7/8/8/8/3p4/4P3/R3K2R w KQ - 0 1')")
    p.click('appearance')
    check(p.js("[$('lookView').value,$('flatThemes').hidden,$('lookBoard').querySelectorAll('.man').length].join()"), '1,true,7', 'Aparência mostra o 3D')
    seen = "[...document.querySelectorAll('.setCard')].filter(c=>c.offsetWidth).map(c=>c.lastChild.textContent).join()"
    check(p.js(seen), 'Staunton,Entalhe,Catenária,Nautilus,Áurea,Fibonacci,Vapor,Mármore,Bronze,Vivo,Barroco,Buxo,Ébano,Jacarandá,Brasa,Lápis,Cburnett', 'no 3D, só os conjuntos com corpo, e todos eles')
    p.js("choose('lookView',0)")
    check(p.js("[$('flatThemes').hidden,$('lookBoard').querySelectorAll('.sq svg').length].join()"), 'false,7', 'e volta ao plano')
    check(p.js(seen.replace('.join()', '.length')) == p.js('pieceSets.length'), True, 'no plano, todos')
    p.click('saveLook')
    check(p.js("[in3d(),$('men').children.length,$('grid').querySelectorAll('svg').length].join()"), 'false,0,7', 'plano aplicado')
    p.key('d')
    check(p.js('in3d()'), True, 'liga de novo')
    # O navegador leva um instante para gravar a escolha.
    time.sleep(.5)
    p.open(url);p.until(READY)
    check(p.js("[in3d(),$('board').classList.contains('tres')].join()"), 'true,true', 'a escolha fica guardada')
    # Troca de lance: não pode pesar. Mede só a tela, sem o motor.
    ms = p.js("(()=>{const t=performance.now();for(let i=0;i<200;i++){draw();$('men').offsetWidth}return (performance.now()-t)/200})()")
    print('redesenho em 3D: %.2f ms' % ms)
    check(ms < 12, True, 'redesenho rápido')
    check(p.errors, [], 'erros no console')
    p.close()
    # A página levada sozinha, sem a pasta das imagens, volta às peças desenhadas.
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(ROOT / 'Gambito.html', d)
        p = Page(Path(d, 'Gambito.html').as_uri())
        p.until(READY)
        p.js("cfg.pieceStyle=pieceSets.indexOf('Staunton');set3dOn(true)")
        p.until("cfg.pieceStyle===0&&!in3d()&&$('grid').querySelectorAll('svg').length>10")
        p.close()


def giro():
    """Tabuleiro 3D pela placa de vídeo: girar, aproximar, mover e voar entre vistas, clicar com a vista girada, arrastar, endireitar e guardar o ângulo."""
    os.environ['GAMBITO_CHROME'] = os.environ.get('GAMBITO_CHROME') or '--use-angle=gl'
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.js("power&&$('power').click();cfg.pieceStyle=pieceSets.indexOf('Nautilus');put('cfg',cfg);draw()")
    p.key('d')
    if p.js('scene.off'):
        print('sem placa de vídeo: giro não testado')
        return p
    p.until("scene.sets.nautilus?.ready&&scene.drawn>0")
    p.js("cfg.pieceStyle=6;draw()")
    p.until("set3d()==='cburnett'&&scene.sets.cburnett?.ready")
    time.sleep(.3);p.shot('cburnett')
    p.js("cfg.pieceStyle=pieceSets.indexOf('Nautilus');draw()")
    ink = "(()=>{paint3();const c=new OffscreenCanvas(300,300).getContext('2d');c.drawImage(scene.gl.canvas,0,0,300,300);const d=c.getImageData(0,0,300,300).data;let n=0;for(let i=3;i<d.length;i+=4)n+=d[i]>200;return n})()"
    check(p.js(ink) > 5000, True, 'peças pintadas')
    def corner(x, y, z=0):return p.js("(()=>{const b=$('board').getBoundingClientRect(),q=project(%s,%s,%s);return [b.x+q.x*b.width,b.y+q.y*b.height]})()" % (x, y, z))
    def drag(a, b, button='right'):
        for kind, (x, y), n in (('mouseMoved', a, 0), ('mousePressed', a, 1), *(('mouseMoved', (a[0] + (b[0] - a[0]) * k / 5, a[1] + (b[1] - a[1]) * k / 5), 1) for k in range(1, 6)), ('mouseReleased', b, 0)):
            if kind == 'mouseReleased':time.sleep(.09)
            p.cdp('Input.dispatchMouseEvent', type=kind, x=x, y=y, button=button, buttons=n * {'right': 2, 'left': 1, 'middle': 4}[button], clickCount=1)
    rest = "!$('board').classList.contains('orbiting')&&!flight&&!zoomTo"
    solid = "(()=>{const R=tilt.R,I=mul3(R,flip3(R));return I.every((v,i)=>Math.abs(v-(i%4?0:1))<1e-6)&&Math.abs(R[0]*(R[4]*R[8]-R[5]*R[7])-R[1]*(R[3]*R[8]-R[5]*R[6])+R[2]*(R[3]*R[7]-R[4]*R[6])-1)<1e-6})()"
    # CSS e placa usam a mesma conta: o contorno de cada casa no HTML cai onde project() diz.
    together = "(()=>{const b=$('board').getBoundingClientRect();return Math.max(...[...document.querySelectorAll('#grid .sq')].map(c=>{const r=c.getBoundingClientRect(),[x,y]=xy(c.dataset.s),q=[[0,0],[1,0],[0,1],[1,1]].map(([i,j])=>project(x+i,y+j)),X=q.map(q=>q.x),Y=q.map(q=>q.y);return Math.max(Math.abs(r.left-b.x-Math.min(...X)*b.width),Math.abs(r.top-b.y-Math.min(...Y)*b.height),Math.abs(r.right-b.x-Math.max(...X)*b.width))}))})()"
    def wheel(x, y, d, ctrl=False):p.cdp('Input.dispatchMouseEvent', type='mouseWheel', x=x, y=y, deltaX=0, deltaY=d, modifiers=2 * ctrl)
    x, y = corner(4, 8.35)
    check(p.js('$("front").hidden'), True, 'de frente, sem o botão')
    for button in ('left', 'right'):
        before = p.js('tilt.R.join()')
        drag((x, y), (x + 100, y - 40), button);p.until(rest)
        check(p.js("[tilt.R.join()!==%r,%s,$('front').hidden].join()" % (before, solid)), 'true,true,false', 'gira com o botão ' + button)
        check(p.js("(()=>{const q=project(4,4);return Math.hypot(q.x-.5,q.y-tilt.mid)<.01})()"), True, 'pela moldura, o tabuleiro não sai do lugar')
        check(p.js(together) < 1, True, 'casas e cena juntas no giro livre')
    check(p.js("JSON.stringify(path[at].drawings||{})"), '{}', 'girar não desenha seta')
    # A roda fora das casas aproxima no cursor. Dentro delas, percorre os lances; com Ctrl, também aproxima.
    p.js('turnTo(-40,46);cfg.wheel3=false')
    q = corner(8.3, 4);z = p.js('tilt.zoom');wheel(*q, -200);p.until(rest)
    check(p.js('tilt.zoom') > z * 1.17, True, 'a roda aproxima')
    check(max(abs(u - v) for u, v in zip(q, corner(8.3, 4))) < 1.5, True, 'o ponto sob o cursor fica parado')
    check(p.js(together) < 1.5, True, 'casas e cena juntas com zoom')
    n = p.js('at');wheel(*corner(4.5, 4.5), -100);time.sleep(.2)
    check(p.js('at'), max(0, n - 1), 'nas casas a roda percorre os lances');p.js('nav(%d)' % n)
    z = p.js('tilt.zoom');wheel(*corner(4.5, 4.5), 200, True);p.until(rest)
    check([p.js('tilt.zoom') < z, p.js('at')], [True, n], 'Ctrl + roda afasta em qualquer lugar')
    # Girado, o tabuleiro é um objeto: a roda aproxima em toda parte, e perto da quina o ponto continua parado.
    p.js('delete cfg.wheel3;turnTo(-40,46)');q = corner(7.6, 7.6)
    for _ in range(8):wheel(*q, -100)
    p.until(rest);check([p.js('at'), p.js('tilt.zoom') > 2.4, max(abs(u - v) for u, v in zip(q, corner(7.6, 7.6))) < 2], [n, True, True], 'girado, a roda aproxima dentro das casas e perto da quina')
    p.js('turnTo(-40,46)')
    # Botão do meio move; com o esquerdo junto, gira em torno do ponto clicado.
    a = corner(4.5, 4.5);drag(a, (a[0] + 60, a[1] + 30), 'middle');p.until(rest)
    c = corner(4.5, 4.5)
    check(abs(c[0] - a[0] - 60) < 1.5 and abs(c[1] - a[1] - 30) < 1.5, True, 'o botão do meio move')
    ev = lambda kind, x, y, button, buttons:p.cdp('Input.dispatchMouseEvent', type=kind, x=x, y=y, button=button, buttons=buttons, clickCount=1)
    a = corner(5.5, 5.5);before = p.js('tilt.R.join()')
    ev('mousePressed', *a, 'middle', 4);ev('mousePressed', *a, 'left', 5)
    for k in range(1, 6):ev('mouseMoved', a[0] + 12 * k, a[1] - 6 * k, 'middle', 5)
    time.sleep(.09);ev('mouseReleased', a[0] + 60, a[1] - 30, 'left', 4);ev('mouseReleased', a[0] + 60, a[1] - 30, 'middle', 0);p.until(rest)
    c = corner(5.5, 5.5)
    check([p.js('tilt.R.join()') != before, max(abs(c[0] - a[0]), abs(c[1] - a[1])) < 2], [True, True], 'gira em torno do ponto clicado')
    # Clique do meio centraliza. Meio + toque rápido no esquerdo passa para o zoom, como no FreeCAD.
    p.js('turnTo(0,40)');a = corner(6.5, 6.5);ev('mousePressed', *a, 'middle', 4);ev('mouseReleased', *a, 'middle', 0);p.until(rest)
    check(p.js("(()=>{const q=project(6.5,6.5);return Math.hypot(q.x-.5,q.y-tilt.mid)<.01&&!tilt.auto})()"), True, 'o clique do meio centraliza')
    z = p.js('tilt.zoom');a = corner(4.5, 4.5)
    ev('mousePressed', *a, 'middle', 4);ev('mousePressed', *a, 'left', 5);ev('mouseReleased', *a, 'left', 4)
    for k in range(1, 5):ev('mouseMoved', a[0], a[1] - 8 * k, 'middle', 4)
    ev('mouseReleased', a[0], a[1] - 32, 'middle', 0);p.until(rest)
    check(p.js('tilt.zoom') > z * 1.2, True, 'meio e toque no esquerdo: subir aproxima')
    # O cubo: 6 faces, 12 arestas, 8 quinas, 6 setas, o ponto e o menu.
    p.click('front');p.until(rest + "&&!askew()")
    check(p.js("[...$('cube').querySelectorAll('[data-go]')].length"), 34, 'partes do cubo')
    check(p.js("parts3.every(p=>{const V=p.view,I=mul3(V,flip3(V));return I.every((v,i)=>Math.abs(v-(i%4?0:1))<1e-9)&&V[8]>=0===p.n[2]>=0})"), True, 'cada vista do cubo é um giro válido')
    def cube(go):
        # Clica onde aquela parte aparece de verdade, e não por comando.
        q = p.js("""(()=>{const e=$('cube').querySelector('[data-go="%s"]'),r=e.getBoundingClientRect();for(const f of [.5,.35,.65,.2,.8])for(const g of [.5,.35,.65,.2,.8]){const x=r.x+r.width*f,y=r.y+r.height*g;if(document.elementFromPoint(x,y)?.closest('[data-go]')===e)return [x,y]}return 0})()""" % go)
        check(bool(q), True, 'parte clicável ' + go);x, y = q
        p.press(x, y);time.sleep(.1);p.until(rest)
    cube('1,-1,1')
    check(p.js("near3(tilt.R,parts3.find(p=>p.key==='1,-1,1').view)&&Math.abs(tilt.R[6]*tilt.R[6]*3-1)<.02"), True, 'a quina leva à vista isométrica')
    check(p.js("[...'KQ'].length&&[[0,0],[8,0],[0,8],[8,8]].every(([x,y])=>{const q=project(x,y);return q.x>room3.l&&q.x<room3.r&&q.y>room3.t&&q.y<room3.b})"), True, 'a vista isométrica cabe na janela')
    p.shot('giro-quina')
    cube('0,-1,1');check(p.js("Math.abs(tilt.R[8]-Math.SQRT1_2)<.002&&Math.abs(tilt.R[0]-1)<.002"), True, 'a aresta mostra a mesa a 45 graus')
    cube('E');cube('W');check(p.js("Math.abs(tilt.R[8]-Math.SQRT1_2)<.002&&Math.abs(tilt.R[0]-1)<.002"), True, 'ida e volta pelas setas')
    cube('L');cube('R');check(p.js("Math.abs(tilt.R[0]-1)<.002"), True, 'rodar e desfazer')
    # Três cliques seguidos numa seta somam 135 graus, mesmo com o voo ainda em curso.
    p.js("toFront()");p.until(rest);before = p.js("JSON.stringify(tilt.R)")
    p.js("cubeGo('R');cubeGo('R');cubeGo('R')");time.sleep(.1);p.until(rest)
    check(p.js("Math.abs(axisOf(mul3(tilt.R,flip3(%s)))[1]-Math.PI*.75)<.002" % before), True, 'cliques seguidos se somam')
    p.js("toFront()");p.until(rest);cube('0,0,1')
    check(p.js("near3(tilt.R,pose3(0,0))"), True, 'o cubo leva à vista de cima')
    p.shot('giro-cima')
    cube('back');check(p.js("[tilt.R[8]<-.99,bodiesAt(.5,.5,g).length,square3(.5,.5),getComputedStyle($('grid')).visibility].join()"), 'true,0,,hidden', 'por baixo não se joga')
    p.shot('giro-baixo')
    p.key('2');time.sleep(.1);p.until(rest);check(p.js("Math.abs(tilt.R[8]-1)<1e-4"), True, 'tecla 2: de cima')
    p.key('0');time.sleep(.1);p.until(rest);check(p.js("Math.abs(tilt.R[8]*tilt.R[8]*3-1)<.02"), True, 'tecla 0: isométrica')
    # Quem mexeu no tamanho fica com ele: trocar de vista só gira, em torno do meio da vista.
    p.js("toFront()");p.until(rest);p.js("zoomAt(2,[.5,.5]);tilt.auto=false;moving()");p.until(rest);a = p.js("JSON.stringify(focus3())")
    cube('0,0,1');check(p.js("Math.abs(tilt.zoom-2)<1e-9&&focus3().every((v,i)=>Math.abs(v-%s[i])<1e-6)" % a), True, 'tamanho e ponto focal mantidos')
    # Menu do cubo e perspectiva.
    p.js("toFront()");p.until(rest);x, y = p.js("(()=>{const r=$('cube').querySelector('[data-go=menu]').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
    p.press(x, y);check(p.js("[...$('menu').querySelectorAll('button span')].map(b=>b.textContent).join()"), 'Ortográfica,Perspectiva,Isométrica,Ajustar à janela,Voltar de frente', 'menu do cubo');p.key('Escape')
    p.js("lensTo(true)");p.until(rest);check([p.js('tilt.depth'), p.js(together) < 1], [2.6, True], 'perspectiva: casas e cena juntas');p.js("lensTo(false)");p.until(rest)
    check(p.js(together) < 1, True, 'ortográfica: casas e cena juntas')
    # Mesa: sem giro livre, o tabuleiro nunca tomba.
    p.js("cfg.free3=false;turnTo(20,40)")
    x, y = corner(4, 8.35);drag((x, y), (x + 150, y - 60));p.until(rest)
    check(p.js("Math.abs(tilt.R[2])<1e-6&&%s" % solid), True, 'no modo mesa o horizonte fica reto')
    p.js("cfg.free3=true")
    # Soltar o mouse em movimento para na hora, como no FreeCAD.
    p.js('turnTo(0,40)');x, y = corner(4, 8.35);ev('mousePressed', x, y, 'left', 1)
    for k in range(1, 7):ev('mouseMoved', x + 14 * k, y, 'left', 1)
    check(p.js("$('pivot').hidden"), False, 'o centro de giro aparece durante o arrasto')
    p.until('!zoomTo');ev('mouseReleased', x + 84, y, 'left', 0);before = p.js('tilt.R.join()');p.until(rest)
    check([p.js('tilt.R.join()') == before, p.js("$('pivot').hidden")], [True, True], 'para ao soltar')
    # Gabarito: ângulos medidos no FreeCAD 1.1.4 com os mesmos gestos, numa vista de 934 x 699 (estilo CAD, órbita arcball arredondado).
    gold = p.js('''(()=>{const keep=[{...room3},{...tilt}],w=934,h=699,out=[];Object.assign(room3,{l:0,r:w/h,t:0,b:1});
      for(const [a,b,want] of [[[467,349],[567,349],.424393],[[467,349],[467,449],.58644],[[467,349],[587,269],.7317]]){
       Object.assign(tilt,{side:.7,mid:.5,depth:1e6,zoom:1,px:w/h/2-.5,py:0,pz:0,R:[1,0,0,0,1,0,0,0,1]});let q=null
       for(let i=1;i<=20;i++){const c=[(a[0]+(b[0]-a[0])*i/20)/(w-1)*w/h,(a[1]+(b[1]-a[1])*i/20)/(h-1)];if(q)dragTurn(q,c,{pivot:[4,4,0],hit:true});q=c}
       out.push(Math.abs(axisOf(tilt.R)[1]-want))}
      Object.assign(room3,keep[0]);Object.assign(tilt,keep[1]);return Math.max(...out)})()''')
    check(gold < .002, True, 'mesmo giro que o FreeCAD')
    # Mais tarde, com qualquer giro acumulado, a matriz continua sendo um giro.
    p.js("for(let i=0;i<5000;i++)reorient(mul3(spin3([.6,0,.8],.013),tilt.R),[i%8,3,0]);turnTo(0,40)")
    check(p.js(solid), True, 'sem erro acumulado')
    for turn, lean in ((-40, 46), (75, 20), (180, 60), (-130, 8)):
        p.js('turnTo(%s,%s)' % (turn, lean))
        off = p.js(together)
        check(off < 1, True, 'casas e cena juntas em %s,%s (%s px)' % (turn, lean, off))
        check(p.js("(()=>{for(let i=0;i<64;i++){const q=project(i%8+.5,(i>>3)+.5),u=unproject(q.x,q.y);if(Math.hypot(u.x-i%8-.5,u.y-(i>>3)-.5)>1e-6)return i}return 'ok'})()"), 'ok', 'ida e volta da conta')
        check(p.js("[[-.5,-.5],[8.5,-.5],[-.5,8.5],[8.5,8.5]].every(c=>{const q=project(...c);return q.x>=room3.l&&q.x<=room3.r&&q.y>=room3.t&&q.y<=room3.b})"), True, 'cabe na área')
        p.js("readGame('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1')")
        a, b = p.place('d2'), p.place('d4')
        p.press(*a);p.press(*b)
        check(p.js('path[at].m'), 'd2d4', 'lance com a vista em %s,%s' % (turn, lean))
    p.js("turnTo(-40,46);readGame('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1')")
    a, b = p.place('g1'), corner(5.5, 5.5)
    p.cdp('Input.dispatchMouseEvent', type='mousePressed', x=a[0], y=a[1], button='left', buttons=1, clickCount=1)
    for k in (.3, .7, 1):p.cdp('Input.dispatchMouseEvent', type='mouseMoved', x=a[0] + (b[0] - a[0]) * k, y=a[1] + (b[1] - a[1]) * k, button='left', buttons=1)
    check(p.js("[!!scene.carry,getComputedStyle($('ghost')).display,Math.abs(scene.carry.x-5.5)<.1].join()"), 'true,none,true', 'a própria peça acompanha o cursor')
    p.shot('giro-arrasta')
    p.cdp('Input.dispatchMouseEvent', type='mouseReleased', x=b[0], y=b[1], button='left', buttons=0, clickCount=1)
    check(p.js("[path[at].m,!!scene.carry].join()"), 'g1f3,false', 'solta e joga')
    # Seta continua no botão direito dentro das casas.
    drag(corner(4.5, 4.5), corner(4.5, 3.5))
    check(p.js("Object.keys(path[at].drawings||{}).length"), 1, 'seta com a vista girada')
    # Parado não desenha: é o que deixa o processador livre para o motor.
    time.sleep(.5);n = p.js('scene.drawn');time.sleep(1)
    check(p.js('scene.drawn'), n, 'tabuleiro parado não redesenha')
    p.js("turnTo(-40,46);restView()")
    p.open(url);p.until(READY)
    check(p.js("in3d()&&near3(tilt.R,pose3(-40,46),1e-4)"), True, 'o ângulo fica guardado')
    p.click('front')
    p.until("near3(tilt.R,front3.R,1e-6)&&tilt.zoom===front3.zoom&&$('front').hidden&&!$('board').classList.contains('orbiting')")
    for name in ('Catenária', 'Staunton', 'Entalhe'):
        p.js("cfg.pieceStyle=pieceSets.indexOf('%s');draw()" % name)
        p.until("scene.sets[set3d()]?.ready")
        check(p.js(ink) > 5000, True, name)
    p.click('appearance')
    p.until("(()=>{const o=$('lookBoard').querySelector('canvas'),d=o.getContext('2d').getImageData(0,0,o.width,o.height).data;let n=0;for(let i=3;i<d.length;i+=40)n+=d[i]>200;return n>300})()")
    p.shot('giro-aparencia')
    # Na prévia, as casas (da página) e as peças (da placa de vídeo) usam o mesmo centro, nas duas lentes.
    encaixe = '''(()=>{const b=$('lookBoard').getBoundingClientRect(),f=$('lookBoard').querySelector('.floor').getBoundingClientRect(),q=[[0,0],[8,0],[0,8],[8,8]].map(([x,y])=>project(x,y,0,{...front3,zoom:1})),
        X=q.map(p=>p.x*b.width),Y=q.map(p=>p.y*b.width);return Math.max(Math.abs(f.left-b.left-Math.min(...X)),Math.abs(f.right-b.left-Math.max(...X)),Math.abs(f.top-b.top-Math.min(...Y)),Math.abs(f.bottom-b.top-Math.max(...Y)))})()'''
    check(p.js(encaixe) < .6, True, 'peças no centro das casas da prévia')
    p.key('Escape')
    p.js("lensTo(true)")
    p.click('appearance')
    check(p.js(encaixe) < .6, True, 'e também em perspectiva')
    p.key('Escape')
    p.js("lensTo(false)")
    # Placa que cai no meio: as fotos assumem, sem perder a partida.
    p.js("scene.gl.getExtension('WEBGL_lose_context').loseContext()")
    p.until("scene.off&&!$('scene')&&$('men').querySelectorAll('svg.foto').length===$('men').children.length&&$('men').children.length>10")
    return p


def idiomas():
    """Português de saída, inglês por escolha, ida e volta sem perder a partida, e tudo cabendo na tela."""
    import idioma
    idioma.escolha().unlink(missing_ok=True)
    app, url = serve()
    p = Page(url)
    p.until(READY)
    pagina = "[document.documentElement.lang,ingles,$('start').textContent.trim()]"
    check(p.js(pagina), ['pt-BR', False, 'Início'], 'o português é o oficial')
    check(p.js("$('toast').textContent.includes('English')"), False, 'quem usa o computador em português não recebe convite')
    p.js("setup(start,['e4','c5','Nf3','d6'],{gameName:'Minha partida'})")
    p.click('settings')
    p.until("$('modal').open&&!!$('lang')")
    p.shot('v43-preferencias')
    p.js("choose('lang',1);$('apply').click()")
    p.wait(lambda: idioma.atual() == 'en', 10, 'escolha guardada')
    p.until("typeof ingles==='boolean'&&ingles&&document.readyState==='complete'")
    check(p.js(pagina), ['en', True, 'Home'])
    check(p.js("[path.length,path.at(-1).san?local(path.at(-1).san):'d6',opening()[2]]"), [5, 'd6', 'Sicilian Defense · Modern Variations'], 'a mesma partida, com a abertura em inglês')
    p.until(READY)
    check(p.js("local('Nf3')+' '+comma('0.25')"), 'Nf3 0.25')
    # Um aviso do servidor chega traduzido, e o que vai para a base continua com o nome de sempre.
    check(p.js("ask('idioma',{para:'fr'}).then(()=>'',e=>e.message)"), idioma.ingles('Pedido inválido.'))
    p.js("ask('guardar-minha',{pgn:%s})" % json.dumps('[White "You"]\n[Black "Stockfish"]\n[Result "1-0"]\n\n1. e4 e5 2. Qh5 Nc6 3. Bc4 Nf6 4. Qxf7# 1-0'))
    import bases
    check(bases.procurar('maquina', '')['partidas'][0]['brancas'], 'Você')
    # As palavras têm outro tamanho: páginas e janelas cabem do mesmo jeito.
    for w, h in ((390, 780), (860, 700), (1360, 900)):
        p.cdp('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=1, mobile=False)
        for b, nome in (('start', 'inicio'), ('toMine', 'jogo'), ('toStats', 'estatisticas'), ('toDiary', 'diario'), ('training', 'treino'), ('database', 'partidas'), ('library', 'estudos')):
            p.click(b)
            p.until("view==='%s'" % nome)
            time.sleep(.2)
            check(p.js("[$('page').scrollWidth<=$('page').clientWidth,document.documentElement.scrollWidth<=innerWidth]"), [True, True], '%s em %d' % (nome, w))
            p.shot('v43-en-%s-%d' % (nome, w))
        p.click('pageClose')
        for b in ('play', 'appearance', 'settings', 'import', 'export'):
            p.js("$('%s').click()" % b)
            p.until("$('modal').open")
            time.sleep(.2)
            check(p.js("(()=>{const d=$('modal');if(!d.open)return [];return [...d.querySelectorAll('button,label,h3,span')].filter(e=>e.offsetWidth&&e.scrollWidth>e.clientWidth+2&&getComputedStyle(e).display!=='inline'&&getComputedStyle(e).textOverflow!=='ellipsis').map(e=>e.textContent.trim().slice(0,50))})()"), [], 'texto cortado em %s, %d' % (b, w))
            p.shot('v43-en-janela-%s-%d' % (b, w))
            p.js("closeModal()")
            p.until("!$('modal').open")
    # De volta pelo menu, com o nome da língua escrito nela mesma.
    p.js("menuTree().find(m=>m[0]==='Settings')[1].find(i=>i?.t==='Português (Brasil)').run()")
    p.wait(lambda: idioma.atual() == 'pt', 10, 'volta ao português')
    p.until("typeof ingles==='boolean'&&!ingles&&document.readyState==='complete'")
    check(p.js("[path.length,opening()[2]]"), [5, 'Defesa Siciliana · Variantes Modernas'])
    # Navegador em outra língua: um convite, uma vez só.
    p.js("localStorage.removeItem('gambito1.langAsked')")
    p.cdp('Emulation.setUserAgentOverride', userAgent=p.js('navigator.userAgent'), acceptLanguage='en-US')
    p.open(url)
    p.until("$('toast').textContent.includes('Seadevil also speaks English')", 6)
    p.shot('v43-convite')
    p.open(url)
    time.sleep(2)
    check(p.js("$('toast').textContent.includes('English')"), False, 'uma vez só')
    return p


def roque_torre():
    """Roque pelo rei e pela torre, nas duas ordens, pelos dois lados, em cada tabuleiro; desligado; e no prémove."""
    app, url = serve()
    p = Page(url)
    p.until(READY)
    fen = 'r3k2r/pppppppp/8/8/8/8/PPPPPPPP/R3K2R %s KQkq - 0 1'
    def nova(vez='w', flip=False):p.js("setup(%s,[],{flip:%s});power=false" % (json.dumps(fen % vez), str(flip).lower()))
    for vez, casa in (('w', '1'), ('b', '8')):
        for torre, destino in (('h', 'g'), ('a', 'c')):
            for a, b in (('e', torre), (torre, 'e')):
                nova(vez, vez == 'b')
                p.press(*p.place(a + casa));p.press(*p.place(b + casa))
                check(p.js("[path.length,path.at(-1).m]"), [2, 'e%s%s%s' % (casa, destino, casa)], (vez, a, b))
    nova()
    p.play('h1e1', drag=True)
    check(p.js("path.at(-1).m"), 'e1g1', 'arrastando a torre até o rei')
    nova()
    p.press(*p.place('e1'))
    check(p.js("[...document.querySelectorAll('.sq.take')].map(x=>x.dataset.s).sort().join()"), 'a1,h1', 'as torres aparecem como destino')
    p.shot('v48-roque')
    # Sem direito a rocar, o clique só troca de peça.
    p.js("setup('r3k2r/8/8/8/8/8/8/R3K2R w - - 0 1',[]);power=false")
    p.press(*p.place('e1'));p.press(*p.place('h1'))
    check(p.js("[path.length,selected]"), [1, 'h1'])
    # Desligado nas Preferências.
    p.click('settings');p.js("choose('rock',1);$('apply').click()")
    nova()
    p.press(*p.place('e1'));p.press(*p.place('h1'))
    check(p.js("[cfg.rock,path.length,selected]"), [False, 1, 'h1'])
    p.play('e1g1')
    check(p.js("path.at(-1).m"), 'e1g1', 'o jeito de sempre continua')
    p.js("cfg.rock=true;put('cfg',cfg)")
    # Prémove.
    p.js("window.pensar=think;think=()=>{};setup(%s,[],{power:false});mode='play';human='w';render();move(obj('a2a3'))" % json.dumps(fen % 'w'))
    p.press(*p.place('h1'));p.press(*p.place('e1'))
    check(p.js("pre&&pre.from+pre.to"), 'e1g1', 'marcado')
    p.js("move(obj('h7h6'),true)")
    p.until("path.length===4")
    check(p.js("path.at(-1).m"), 'e1g1')
    p.js("think=pensar")
    return p


def forca():
    """A régua de força, os níveis antigos, a força no pedido ao motor e as setas do duelo, com o aviso."""
    app, url = serve()
    p = Page(url)
    p.until(READY)
    check(p.js("[0,1,2,3,400,1500,3200].map(strength).join()"), '1320,1950,2850,4000,400,1500,4000', 'os quatro níveis antigos')
    p.click('play')
    p.until("!!$('skill')")
    check(p.js("[$('skill').type,$('skill').min,$('skill').max,$('skill').step]"), ['range', '400', '3800', '50'])
    p.js("$('skill').value=850;$('skill').dispatchEvent(new Event('input',{bubbles:true}))")
    check(p.js("$('skillText').textContent"), '850 · Iniciante')
    p.shot('v48-forca')
    p.js("choose('side',0)")
    p.js("window.pedidos=[];window.buscar=fetch;window.fetch=(u,o)=>{if(u==='/analyse')pedidos.push(JSON.parse(o.body));return buscar(u,o)}")
    p.click('begin')
    p.until("mode==='play'")
    p.play('e2e4')
    p.until("path.length===3", 15)
    check(p.js("[level,pedidos.at(-1).skill]"), [850, 850])
    p.js("setup(start,[],{mode:'play',human:'w',power:false,level:2});move(obj('e2e4'))")
    p.until("path.length===3", 15)
    check(p.js("pedidos.at(-1).skill"), 2, 'partida guardada antes da régua')
    # Setas do duelo.
    p.js("setup(start,['e4','e5']);cfg.duelKind=undefined;cfg.sequence=false;startDuel({type:'fixed',ms:500,delay:60})")
    p.until("$('arrows').querySelectorAll('g').length===1")
    p.click('duelArrows')
    check(p.js("[$('dWarn').hidden,$('dCount').hidden]"), [True, True])
    p.js("choose('dKind',2)")
    check(p.js("[$('dWarn').hidden,$('dCount').hidden]"), [True, False], 'raciocínio não custa nada')
    p.js("choose('dKind',3);choose('dN',1)")
    check(p.js("[$('dWarn').hidden,$('dWarn').textContent.includes('enfraquece')]"), [False, True], 'o aviso')
    p.shot('v48-aviso')
    p.js("pedidos=[]")
    p.click('dSave')
    p.until("pedidos.some(q=>q.limit===3)", 10)
    p.until("rows.length===3&&$('arrows').querySelectorAll('g').length===3", 10)
    p.shot('v48-alternativas')
    p.js("cfg.duelKind=1;cfg.duelN=4;pedidos=[]")
    p.until("pedidos.length>1&&pedidos.at(-1).limit===1&&$('arrows').querySelectorAll('text').length===4", 10)
    p.shot('v48-raciocinio')
    p.click('duel')
    p.until('!duel')
    return p


def ao_lado():
    """O tabuleiro ao lado contra o computador: linhas, ramos, roque, promoção, volta, e o acompanhamento da partida. Ao vivo contra outra pessoa, não abre."""
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.js("openSketch()")
    check(p.js("pane"), '', 'fora de partida não abre')
    p.js("window.pensar=think;think=()=>{};setup(start,['e4','e5'],{mode:'play',human:'w',power:false});window.casa=s=>{const r=$('sketchGrid').querySelector('[data-s=\"'+s+'\"]').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}")
    p.click('playSketch')
    check(p.js("[pane,$('sketch').hidden]"), ['sketch', False])
    onde = lambda s: p.js("casa('%s')" % s)
    def joga(m, arrasta=False):
        if arrasta:return p.press(*onde(m[:2]), to=onde(m[2:4]))
        p.press(*onde(m[:2]));p.press(*onde(m[2:4]))
    antes = p.js("[path.length,g.fen()]")
    joga('g1f3');joga('b8c6', True);joga('f1c4')
    check(p.js("sketch.lines"), [['g1f3', 'b8c6', 'f1c4']])
    p.click('sketchBack');p.click('sketchBack')
    joga('g8f6')
    check(p.js("[sketch.lines,sketch.cur,sketch.n]"), [[['g1f3', 'b8c6', 'f1c4'], ['g1f3', 'g8f6']], 1, 2], 'outro ramo vira outra linha')
    p.click('sketchHome')
    joga('d2d4')
    p.js("$('sketchLines').querySelector('[data-l=\"0\"][data-n=\"3\"]').click()")
    joga('f8c5');joga('h1e1')
    check(p.js("sketch.lines[0]"), ['g1f3', 'b8c6', 'f1c4', 'f8c5', 'e1g1'], 'roque pela torre')
    p.shot('v48-ao-lado')
    check(p.js("[path.length,g.fen()]"), antes, 'a partida não mudou')
    # A partida anda: ficam as linhas que acertaram, já sem os lances jogados.
    p.js("move(obj('g1f3'))")
    check(p.js("[sketch.lines,sketch.cur,sketch.n]"), [[['b8c6', 'f1c4', 'f8c5', 'e1g1'], ['g8f6']], 0, 4])
    p.js("move(obj('b8c6'),true)")
    check(p.js("[sketch.lines,sketch.ply]"), [[['f1c4', 'f8c5', 'e1g1']], 4])
    # Fechar e abrir guarda; as setas do teclado andam aqui.
    p.click('sketchClose');p.click('playSketch')
    p.js("$('sketchGrid').focus()");p.key('ArrowLeft')
    check(p.js("[sketch.n,at]"), [2, 4])
    p.js("setup('8/P6k/8/8/8/8/8/K7 w - - 0 1',[],{mode:'play',human:'w',power:false})")
    p.click('playSketch') if p.js("pane") != 'sketch' else None
    joga('a7a8')
    p.js("$('sketchPromo').querySelector('[data-t=n]').click()")
    check(p.js("sketch.lines"), [['a7a8n']])
    p.js("think=pensar;mode='analysis';render()")
    check(p.js("pane"), '', 'acabou a partida, fecha')
    p.js("live={id:'x',mail:false,over:''};openSketch()")
    check(p.js("[pane,canSketch()]"), ['', False], 'ao vivo contra outra pessoa')
    p.js("live.mail=true")
    check(p.js("canSketch()"), True)
    p.js("live=null")
    return p


def apresentacao():
    """O professor apresenta a partida: roteiro conferido, cenas, pausa, volta, pergunta, conversa no meio, guardar e fechar."""
    app, url = serve()
    p = Page(url)
    p.until(READY)
    app.publicar(url[7:-1])
    import professor
    def tool(nome, bad=False, **d):
        t, erro = professor.chamar(nome, d)
        check(erro, bad, nome + ': ' + t[:300])
        return t if bad else json.loads(t)
    p.js("readGame('[White \"A\"]\\n[Black \"Z\"]\\n\\n1. e4 e5 2. Nf3 Nc6 3. Bc4 Nd4 4. Nxe5 Qg5 5. Nxf7 Qxg2 6. Rf1 Qxe4+ 7. Be2 Nf3# 0-1')")
    check('ainda não foi analisada' in tool('roteiro_da_partida', bad=True), True)
    tool('analisar_partida')
    r = tool('roteiro_da_partida')
    check((len(r['lances']), len(r['retratos']), 'melhor: ' in '\n'.join(r['lances'])), (14, 2, True), str(r)[:600])
    f = tool('examinar_posicao', fen='4k3/pp3p1p/8/3p4/8/2P5/PP3P1P/4K3 w - - 0 1')
    check((f['pretas']['peoes_isolados'], f['pretas'].get('peoes_passados'), f['brancas'].get('peoes_passados'), f['colunas_abertas']), (['d5', 'f7', 'h7'], None, None, ['e', 'g']), str(f))
    f = tool('examinar_posicao', fen='4k3/8/8/3n4/4P3/8/8/4K3 w - - 0 1')
    check((f['pretas']['pecas_atacadas_sem_defesa_suficiente'], f['brancas']['peoes_passados']), (['Cd5'], ['e4']))
    t = tool('apresentar_partida', bad=True, titulo='x', cenas=[dict(texto='ok', meio_lance=0), dict(texto='ruim', lances=['Dh8'])])
    check(('Cena 2' in t, p.js('!!film')), (True, False), t)
    arvore = "(function c(n){return n.m+'('+n.kids.map(c).join()+')'})(path[0])"
    antes = p.js(arvore)
    p.js("cfg.showPace=2")
    cenas = [dict(texto='As brancas ocupam o centro.', meio_lance=1, setas=['e2e4'], casas_fortes=['d5', 'f5']),
             dict(texto='O cavalo em d4 é uma isca. Melhor seria tomar.', meio_lance=6, lances=['Nxd4', 'exd4', 'O-O'], casas_fracas=['f7']),
             dict(texto='O que você jogaria no lugar das brancas?', pergunta=True),
             dict(texto='Mate sufocado.', meio_lance=14, setas=['d4f3', 'e1'])]
    r = tool('apresentar_partida', titulo='A isca', cenas=cenas)
    check((r['cenas'], r['perguntas']), (4, 1))
    p.until("at===1&&$('arrows').querySelectorAll('rect').length===2")
    check(p.js("[$('showBar').hidden,$('lessonTitle').textContent,$('showCount').textContent,$('lessonEnd').hidden]"), [False, 'A isca', '1 de 4', True])
    p.shot('v48-apresentacao')
    p.click('showPlay')
    time.sleep(2.6)
    check((p.js("film.i"), tool('controlar_apresentacao')['apresentacao']['estado']), (0, 'pausada pela pessoa'))
    p.click('showPlay')
    p.until("film.i===1&&path[at].m==='e1g1'", 12)
    p.shot('v48-variante')
    p.until("film.waiting", 12)
    check(p.js("[power,film.i,at]"), [False, 2, 6], 'a pergunta esconde o motor')
    check(p.js(arvore), antes, 'a variante saiu da notação')
    p.play('f3d4')
    p.until("film.answers.length===1", 15)
    a = tool('controlar_apresentacao')['apresentacao']
    check((a['respostas'][0]['lance'], 'classificacao' in a['respostas'][0], a['cena']), ('Cxd4', True, 3), str(a))
    p.shot('v48-resposta')
    p.click('showPlay')
    p.until("film.over", 15)
    check(p.js("[at,$('showKeep').hidden,$('showPlay').textContent]"), [14, False, 'Rever'])
    tool('controlar_apresentacao', acao='ir', cena=2)
    p.until("film.i===1")
    p.key('ArrowLeft')
    check(p.js("film.playing"), False, 'mexer na partida pausa')
    p.click('showBack')
    check(p.js("[film.i,at]"), [0, 1])
    p.js("film.over=true;showUI()")
    p.click('showKeep')
    check(p.js("[!!film,path[1].note,lineFrom(path[0]).length,path[0].kids[0].kids[0].kids[0].kids[0].kids[0].kids[0].kids.map(n=>n.m).join()]"), [False, 'As brancas ocupam o centro.', 15, 'f3e5,f3d4'], 'virou anotação e variante')
    tool('apresentar_partida', titulo='De novo', cenas=cenas[:2])
    p.js("setup(start,['d4'])")
    check((p.js("[showOn(),$('showBar').hidden]"), tool('controlar_apresentacao')['apresentacao']), ([False, True], None), 'outra partida encerra')
    p.js("mode='play';render()")
    check('no meio de um exercício' in tool('apresentar_partida', bad=True, titulo='x', cenas=cenas[:1]), True)
    p.js("mode='analysis';render()")
    return p


def parecer():
    """Parecer do jogador, exame de muitas partidas, raio-x de uma abertura, linhas fundas e a opinião do motor no treino."""
    gambito_do_rei = ' '.join('%s%s { [%%eval %s] }' % ('' if i % 2 else '%d. ' % (i // 2 + 1), l, .2 if i < 2 else -.2 if i < 7 else 1.6) for i, l in enumerate('e4 e5 f4 exf4 Nf3 g5 Bc4 f6 d4 d6 O-O Be7 c3 h6 g3 Bh3 Re1 Nc6 b4 a6 a4 Qd7'.split()))
    minhas([jogo(i, LIMPA, '1-0') for i in range(20)] + [jogo(30 + i, gambito_do_rei, '1-0', 'Rival', 'Aluno') for i in range(14)] + [jogo(60 + i, '1. e4 e5 2. Qh5 Nc6 3. Qxf7+ Kxf7 4. d3 Nf6 5. Nf3 d6 6. Be2 Be7', '0-1') for i in range(3)])
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.click('start')
    p.js("openMine()")
    p.until("!!$('toVerdict')")
    p.click('toVerdict')
    p.until("view==='parecer'&&!!$('verdictBox')")
    p.shot('parecer')
    check(p.js("Math.max(...[...$('verdictBox').querySelectorAll('.costBars i')].map(i=>i.offsetWidth))>150"), True, 'barras com largura de verdade')
    check('Gambito do Rei Aceito' in p.js("$('verdictBox').textContent"), True)
    # Exame de poucas partidas, no nível rápido, com o tempo previsto antes.
    p.js("$('verdictBox').querySelector('[data-exam]').click()")
    p.until("/3 partidas/.test($('examTime')?.textContent||'')")
    p.shot('exame')
    p.click('examGo')
    p.until("!task&&!$('stopTask')&&view==='parecer'&&/3 no Rápido/.test($('verdictBox').textContent)", 40)
    # Raio-x: diz em que lance a posição desanda e o que o motor jogaria.
    p.js("openXray('b','Gambito do Rei Aceito')")
    p.until("view==='abertura'&&/motor joga/.test($('best0')?.textContent||'')", 20)
    check(p.js("[xray.total,xray.saida<46,xray.momentos[0].caminho.length,xray.momentos[0].lances[0].uci]"), [14, True, 7, 'f7f6'])
    p.shot('raio-x')
    p.js("$('pageBody').querySelector('[data-what=play]').click()")
    p.until("$('modal').open&&at===7&&g.turn()==='b'")
    p.js("closeModal()")
    # Linhas até o lance 14, com o lance ruim trocado e o resto completado pelo motor.
    p.js("buildRep('b','Gambito do Rei Aceito')")
    p.until("!!$('keepAll')", 60)
    check(p.js("document.querySelectorAll('.lineList .keep').length>0&&/custava caro/.test($('dialogBody').textContent)"), True)
    p.click('keepAll')
    p.until("!$('modal').open&&study.linhas.length>0")
    check(p.js("study.linhas.every(l=>l.lances.length>=20&&l.lances.slice(0,7).join()==='e2e4,e7e5,f2f4,e5f4,g1f3,g7g5,f1c4'&&l.lances[7]!=='f7f6')"), True)
    # No treino, o lance de fora do repertório recebe um julgamento, e o fim da linha traz a avaliação.
    p.js("startRep('b',true,'Gambito do Rei Aceito')")
    p.until("quiz?.state==='find'&&at===1")
    p.js("move(obj('g7g5'))")
    p.until("/custa caro|um pouco pior|mas é bom/.test($('quizText').textContent)", 10)
    p.shot('repertorio-julgado')
    for _ in range(200):
        if p.js("quiz.state==='done'"):break
        if p.js("quiz.state==='find'"):p.js("move(obj(quiz.line.lances[at]))")
        time.sleep(.1)
    p.until("!!$('coachPlay')", 20)
    p.shot('repertorio-fim')
    # Trocar um lance muda todas as linhas que passam por ali e o começo fica igual.
    check(p.js("""(async()=>{confirm=()=>true;const l=quiz.line,b=new Chess();for(const u of l.lances.slice(0,3))b.move(obj(u));const n=study.linhas.length,best=['d7d5','e4d5','d8d5','b1c3'];
      await swapMove({fen:b.fen(),u:l.lances[3],p:{best}});return [study.linhas.length<=n,study.linhas.some(x=>x.lances[3]==='d7d5'&&x.lances[2]==='f2f4'),study.linhas.some(x=>x.lances[3]===l.lances[3])]})()"""), [True, True, False])
    p.click('coachPlay') if p.js("!!$('coachPlay')") else p.js("playFrom(quiz.line.lances.slice(0,4),'b','x')")
    p.until("!quiz&&$('modal').open")
    p.js("closeModal()")
    return p


def com_avaliacoes():
    """Partidas do aluno já avaliadas, boas e ruins, para as contas terem o que dizer."""
    gambito_do_rei = ' '.join('%s%s { [%%eval %s] }' % ('' if i % 2 else '%d. ' % (i // 2 + 1), l, .2 if i < 2 else -.2 if i < 7 else 4.6) for i, l in enumerate('e4 e5 f4 exf4 Nf3 g5 Bc4 f6 d4 d6 O-O Be7 c3 h6 g3 Bh3 Re1 Nc6 b4 a6 a4 Qd7'.split()))
    minhas([jogo(i, LIMPA, '1-0') for i in range(20)] + [jogo(30 + i, gambito_do_rei, '1-0', 'Rival', 'Aluno') for i in range(14)])


def numeros():
    """Estatísticas: as cinco abas desenham todos os quadros, nos dois idiomas, e o álbum abre o minitabuleiro com os lances."""
    com_avaliacoes()
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.js("openStats()")
    p.until("view==='estatisticas'&&!!$('statBody')")
    for tab in ('resumo', 'raiox', 'lances', 'aberturas', 'habitos'):
        p.js("$('statTabs').querySelector('[data-v=%s]').click()" % tab)
        p.until("$('statBody').children.length>0&&!$('statBody').querySelector('[role=status]')", 20)
        check(p.js("[...$('statBody').querySelectorAll('.panel')].filter(x=>!x.innerHTML&&!x.hidden).map(x=>x.id)"), [], tab)
        check(p.js("/undefined|NaN|null/.test($('statBody').innerText)"), False, tab)
        p.shot('numeros-' + tab)
    # Toda abertura do álbum tem lances, e cada linha é possível do começo ao fim.
    p.js("$('statTabs').querySelector('[data-v=aberturas]').click()")
    p.until("!!document.querySelector('#statAlbum [data-have]')")
    check(p.js("[...document.querySelectorAll('#statAlbum [data-have]')].map(x=>x.dataset.have).filter(f=>!linesOf(f).length)"), [])
    check(p.js("openingLines().filter(x=>{const b=new Chess();return !x.moves.length||!x.moves.every(u=>b.move(obj(u)))}).length"), 0)
    p.js("document.querySelector('#statAlbum details').open=true;[...document.querySelectorAll('#statAlbum [data-have]')].find(x=>x.dataset.have==='Gambito do Rei').click();[...document.querySelectorAll('[data-line]')].find(x=>openShow.list[+x.dataset.line].name==='Gambito do Rei Aceito').click()")
    p.until("$('modal').open&&openShow.i===openShow.line.moves.length&&!openShow.play", 20)
    check(p.js("[openShow.line.moves.join(' '),openShow.flip,$('openMoves').textContent]"), ['e2e4 e7e5 f2f4 e5f4', True, '1. e4 e5 2. f4 exf4'])
    p.key('ArrowLeft')
    check(p.js("openShow.i"), 3)
    p.shot('minitabuleiro')
    p.click('openStudy')
    p.until("!$('modal').open&&!view&&path.length===5&&at===3")
    check(p.js("gameName"), 'Gambito do Rei Aceito')
    return p


def diario():
    """Diário: escrever com a posição, achar, mudar, deixar particular e apagar. No Início, a casa marcada continua do tamanho das outras."""
    com_avaliacoes()
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.js("setup(start,['e4','e5','Nf3']);0")
    p.js("ask('diario-guardar',{titulo:'Lição da torre',texto:'Torres atrás dos peões.',humor:'',...diaryContext()}).then(()=>openDiary())")
    p.until("view==='diario'&&/Torres atrás/.test($('diaryDays').textContent)")
    check(p.js("document.querySelectorAll('#diaryDays .mini').length>0"), True)
    p.shot('diario')
    p.js("$('diaryFind').value='torre';$('diaryFind').dispatchEvent(new Event('input',{bubbles:true}))")
    p.until("/1 anotação encontrada/.test($('diaryDays').textContent)")
    check(p.js("ask('diario-guardar',{titulo:'',texto:''}).then(()=>'guardou',e=>e.message)"), 'Escreva alguma coisa antes de guardar.')
    import anotacoes
    check('Torres' in json.dumps(anotacoes.ler(), ensure_ascii=False) if anotacoes.pagina()['ajustes']['le'] else True, True)
    n = p.js("ask('diario',{}).then(d=>d.dias.flatMap(x=>x.notas)[0])")
    p.js("ask('diario-apagar',{id:%d})" % n['id'])
    check(p.js("ask('diario',{}).then(d=>d.total)"), 0)
    p.js("meet={e:{fen:start,cor:'w',marca:'x',voce:[],linhas:[{uci:'e2e4',v:30,pv:['e2e4']}],custo:{e2e4:0},tipo:'partida'},note:null,played:'',cost:null,shown:'',n:0,saved:false};openStart()")
    p.until("view==='inicio'&&!!document.querySelector('#meetGrid [data-s=e2]')")
    p.press(*p.js("(()=>{const r=document.querySelector('#meetGrid [data-s=e2]').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()"))
    p.until("document.querySelectorAll('#meetGrid .dot').length===2")
    check(p.js("new Set([...document.querySelectorAll('#meetGrid .sq')].map(x=>Math.round(x.getBoundingClientRect().width))).size"), 1, 'casas do mesmo tamanho')
    check(p.js("['2026.03.07','1983'].map(monthOf)"), ['03/2026', '1983'], 'data só com o ano')
    return p


def escola():
    """O professor lê as estatísticas, mostra um quadro, abre uma abertura, propõe treinos e joga uma partida-aula."""
    com_avaliacoes()
    app, url = serve()
    p = Page(url)
    p.until(READY)
    import gambito
    pede = lambda qual, **d: gambito.professor(qual, d)
    for assunto in ('resumo', 'raio_x', 'lances', 'relogio', 'habitos', 'aberturas', 'pecas'):
        r = pede('estatisticas_do_jogador', assunto=assunto)
        check((r['assunto'], r['base']), (assunto, 'lichess-aluno'))
    check(pede('estatisticas_do_jogador', assunto='raio_x')['partidas_avaliadas'], 34)
    r = pede('raio_x_da_abertura', abertura='Gambito do Rei Aceito', cor='pretas')
    check((r['total'], r['momentos'][0]['lances'][0]['uci']), (14, 'f7f6'))
    r = pede('mostrar_estatistica', painel='qualidade_dos_lances', texto='Olhe a **segunda linha**.')
    check('segunda linha' in r['o_que_a_pessoa_ve'] and p.js("view==='estatisticas'&&!!document.querySelector('#statMoves .teacherNote b')"), True)
    r = pede('abrir_abertura', nome='Siciliana Najdorf', cor='pretas')
    check((r['familia'], r['meio_lances'], p.js("[view,path.length,flip]")), ('Defesa Siciliana', 10, ['', 11, True]))
    pede('propor_treinos', titulo='Plano', treinos=[dict(tipo='jogar', abertura='Defesa Siciliana', lado='pretas', forca=1400, motivo='Praticar.'), dict(tipo='coordenadas', motivo='Ver as casas.')])
    p.until("view==='treino'&&document.querySelectorAll('[data-plan]').length===2")
    try:pede('propor_treinos', treinos=[dict(tipo='tatica', tema='nada', motivo='x')])
    except ValueError as e:check('tema desconhecido' in str(e), True)
    else:raise AssertionError('tema inventado passou')
    p.js("document.querySelector('[data-plan=\"0\"]').click()")
    p.until("!view&&mode==='play'&&human==='b'&&level===1400")
    check(pede('propor_treinos')['plano']['treinos'][0]['ja_abriu'], True)
    # No meio de uma partida contra a máquina o professor espera.
    try:pede('montar_partida', adversario='professor', lado='brancas')
    except ValueError as e:check('partida contra o computador' in str(e), True)
    else:raise AssertionError('o professor interrompeu a partida')
    p.js('toAnalysis()')
    pede('montar_partida', adversario='professor', lado='brancas')
    p.js("setTimeout(()=>move(obj('e2e4')),900)")
    r = pede('jogar_lance', segundos=15)
    check((r['pessoa_jogou'], p.js("[mode,power]")), ('e4', ['analysis', False]))
    check(pede('jogar_lance', lance='g5', segundos=5)['jogado'], False, 'lance que perde muito é recusado')
    r = pede('jogar_lance', segundos=5)
    check((r['jogado'], r['pessoa_jogou'], p.js("path.length")), (True, None, 3))
    p.shot('partida-aula')
    return p


def reflexao():
    """Duelo: só um motor calcula por vez. Com a reflexão ligada, cada lado tem o seu, e pausar cala os dois."""
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.js("configureDuel()")
    p.until("!!$('ponder')&&$('engW').options.length>0")
    check(p.js("[$('ponder').checked,$('ponderWarn').hidden]"), [False, True], 'desligada por padrão')
    p.click('ponder')
    check(p.js("$('ponderWarn').hidden"), False)
    p.shot('duelo-reflexao')
    p.js("closeModal();setup(start,[])")
    for liga in (False, True):
        p.js("startDuel({type:'clock',w:60000,b:60000,winc:0,binc:0,delay:0,engines:{w:'',b:''},ponder:%s})" % str(liga).lower())
        p.until('path.length>8', 60)
        refletindo = sum(bool(e.reflexao) for _, e in app.duelistas.values())
        check((len(app.duelistas), refletindo >= 1), (2, True) if liga else (0, False))
        p.js('pauseDuel()')
        p.wait(lambda: not any(e.reflexao for _, e in app.duelistas.values()), 5, 'os dois param')
        p.js("pausedDuel=false;clearClocks();setup(start,[])")
    check(any('ponderhit' == l[4] for l in __import__('uci').CONVERSA.copy()), True, 'acertou ao menos um lance do outro')
    return p


def mestres():
    """Grandes mestres e aberturas: procurar, baixar, pular o que já existe e explorar."""
    from test_mestres import PAGINA, LINHA, jogo as deles, zipado
    from test_maquinas import Sites
    sites = Sites()
    os.environ['GAMBITO_MESTRES'] = sites.url + '/m/'
    sites.arquivos['/m/files.html'] = PAGINA.encode('latin-1')
    a, b = deles('Fischer, Robert James', 'Larsen, Bent', '1971.??.??', LINHA[:30]), deles('Fischer, Robert James', 'Tal, Mikhail', '1960.??.??', LINHA)
    sites.arquivos['/m/players/Fischer.zip'], sites.arquivos['/m/openings/KingsGambit.zip'] = zipado(a, b), zipado(a, deles('Morphy, Paul', 'Anderssen, Adolf', '1858.??.??', ['e4', 'e5', 'f4', 'exf4', 'Nf3', 'g5']))
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.js("setup(start,['e4','e5','f4'],{gameName:'x'})")
    p.click('database')
    p.until("!!$('showMasters')")
    check(sites.pedidos, [], 'a lista só é lida quando a pessoa pede')
    p.js("$('masterBox').open=true;$('showMasters').click()")
    p.until("!!$('masterRows')?.querySelector('[data-pack]')")
    check(p.js("[...$('masterRows').querySelectorAll('h4,b')].map(x=>x.textContent)"), ['Abertura no tabuleiro', 'Gambito do Rei', 'Clássicos', 'Robert James Fischer', 'Mikhail Tal'])
    p.js("$('masterBox').scrollIntoView()")
    p.shot('mestres')
    p.js("$('masterFind').value='bispo';$('masterFind').oninput()")
    check(p.js("[...$('masterRows').querySelectorAll('b,small')].map(x=>x.textContent)"), ['Abertura do Bispo', '1.e4 e5 2.Bc4 · 20.629 partidas'])
    p.js("$('masterFind').value='fischer';$('masterFind').oninput();$('masterRows').querySelector('[data-pack]').click()")
    done = "!task&&!$('stopTask')"
    p.until("baseList.find(b=>b.id==='mestres-pgnmentor')?.total===2&&" + done, 30)
    p.until("/2 novas para você/.test($('masterRows')?.textContent)")
    p.js("$('masterFind').value='gambito do rei';$('masterFind').oninput();$('masterRows').querySelector('[data-pack]').click()")
    p.until("baseList.find(b=>b.id==='mestres-pgnmentor')?.total===3&&" + done, 30)
    check(p.js("$('toast').textContent"), '1 partida nova. 1 repetida ficou de fora.')
    p.until("$('masterRows')?.querySelectorAll('[data-job=done]').length===2")
    p.shot('mestres-baixados')
    p.js("hidePage();$('explore').click()")
    p.until("!!$('exBody').querySelector('[data-play]')", 5)
    return p


def maquinas():
    """Partidas entre motores: baixar o padrão, escolher outro limite, explorar à parte das de gente e descartar."""
    if not shutil.which('7z'):return print('pulado: falta o 7z')
    from test_maquinas import Sites
    sites = Sites()
    os.environ['GAMBITO_MAQUINAS'] = sites.url
    minhas([jogo(i, LIMPA, '1-0') for i in range(5)])
    app, url = serve()
    p = Page(url)
    p.until(READY)
    p.click('database')
    p.until("$('machines')?.querySelectorAll('[data-fetch]').length===5")
    check(sites.pedidos, [], 'a lista não usa a internet')
    p.js("$('machineBox').open=true;$('machineBox').scrollIntoView()")
    p.shot('maquinas')
    done = "!task&&!$('stopTask')"
    p.until("$('machines')?.querySelectorAll('[data-fetch]').length===5")
    p.js("$('machines').querySelectorAll('[data-fetch]')[3].click()")
    p.until("baseList.some(b=>b.id==='maquinas-tcec')&&" + done, 30)
    p.until("$('machines')?.querySelectorAll('[data-fetch]').length===5")
    p.js("$('machines').querySelectorAll('[data-choose]')[0].click()")
    p.until("!!$('mGo')")
    p.js("$('mKind').value='3';$('mKind').onchange()")
    p.until("/1\\.200 partidas/.test($('mPlan').textContent)")
    p.js("$('mKind').value='0';$('mKind').onchange();$('mCount').value='600';$('mCount').oninput()")
    p.shot('maquinas-escolher')
    p.click('mGo')
    p.until("baseList.find(b=>b.id==='maquinas-ccrl40')?.total===600&&" + done, 30)
    p.until("$('machines')?.querySelectorAll('[data-fetch]').length===5")
    p.js("$('machines').querySelectorAll('[data-fetch]')[4].click()")
    p.until("baseList.some(b=>b.id==='maquinas-fishtest')&&" + done, 30)
    p.shot('maquinas-baixadas')
    p.js("hidePage();setup(start,[]);$('explore').click()")
    p.until("!!$('exBody').querySelector('[data-play]')",5)
    check(p.js("[...$('exSource').options].map(o=>o.value).slice(0,2)"), ['todas', 'maquinas'])
    total = "[...$('exBody').querySelectorAll('.exMoves small')].reduce((a,x)=>a+ +x.textContent.replace(/\\D/g,''),0)"
    check(p.js(total), 5, 'as de gente')
    p.js("$('exSource').value='maquinas';$('exSource').onchange()")
    p.until(total + '===690')
    check(p.js("/impostos por quem organiza/.test($('exBody').textContent)"), True)
    p.shot('explorador-maquinas')
    # Descartar uma não mexe nas outras, e ela volta a aparecer como disponível.
    p.js("window.pergunta='';confirm=t=>{pergunta=t;return true};openBases()")
    p.until("view==='partidas'&&!!document.querySelector('[data-drop]')")
    p.js("document.querySelector('[data-drop=\"'+baseList.findIndex(b=>b.id==='maquinas-tcec')+'\"]').click()")
    p.until("baseList.length===3&&!baseList.some(b=>b.id==='maquinas-tcec')")
    check(p.js("/Libera \\d+ MB/.test(pergunta)"), True)
    p.until("/Baixar todas/.test($('machines').textContent)")
    return p


SCENES = dict(numeros=numeros, diario=diario, escola=escola, parecer=parecer, reflexao=reflexao, mestres=mestres, maquinas=maquinas, roque_torre=roque_torre, forca=forca, ao_lado=ao_lado, apresentacao=apresentacao, prontas=prontas, avisos_lichess=avisos_lichess, idiomas=idiomas, fim_lichess=fim_lichess, amigo=amigo, amigo_queda=amigo_queda, amigo_silencio=amigo_silencio, correspondencia=correspondencia, giro=giro, tres=tres, seguranca=seguranca, variantes=variantes, corrida=corrida, procurar=procurar, leveza=leveza, estudos=estudos, memoria=memoria, comandos=comandos, espaco=espaco, grafico=grafico, roda=roda, aovivo_casa=aovivo_casa, revanche=revanche, antecipado=antecipado, antecipado_lichess=antecipado_lichess, casa_partidas=casa_partidas, bolso=bolso, tentativa=tentativa, gente=gente, editor=editor, arquivo=arquivo, torneio=torneio, barra=barra, atualizacao=atualizacao, analise=analise, rapidez=rapidez, relogio=relogio, maquina=maquina, aparencia=aparencia, treino=treino, relatorio=relatorio, fim=fim, partidas=partidas, motores=motores, erros=erros, finais=finais, ajustes=ajustes, maia=maia, aovivo=aovivo, aovivo_saida=aovivo_saida, professor=professor, percorrer=percorrer, tutor=tutor, professores=professores, teclas=teclas, som=som, duas_barras=duas_barras, paginas=paginas, guiada=guiada, repertorio=repertorio, taticas=taticas, encerrar=encerrar)


def main():
    names = sys.argv[1:]
    if len(names) == 1:
        page = SCENES[names[0]]()
        if page:
            page.js('1')
            errors = page.errors
            page.close()
            check(errors, [], 'erros no console')
        import gambito
        gambito.fechar()
        return 0
    def run(name):
        t = time.monotonic()
        r = subprocess.run([sys.executable, '-B', __file__, name], capture_output=True, text=True, timeout=150)
        return name, r.returncode, time.monotonic() - t, r.stderr, r.stdout
    bad = 0
    with ThreadPoolExecutor(int(os.environ.get('GAMBITO_JUNTOS', 3))) as pool:
        for name, code, took, err, out in pool.map(run, names or SCENES):
            print('%-10s %s %5.1f s' % (name, 'FALHOU' if code else 'OK    ', took), flush=True)
            if out:print('   ' + out.strip().replace('\n', '\n   '))
            if code:
                bad += 1
                print('   ' + '\n   '.join(err.strip().split('\n')[-4:]))
    return bad


if __name__ == '__main__':sys.exit(main())
