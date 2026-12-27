"""Parte de tests/instalacao.sh. Só roda dentro da cópia descartável do sistema."""
import json, os, sqlite3, subprocess, sys, time, urllib.request
from pathlib import Path

if os.environ.get('HOME') != '/tmp/casa':sys.exit('Use bash tests/instalacao.sh')
D, BIN = Path('/tmp/casa/.local/share/gambito'), Path('/tmp/bin')
A, B, C = '9001', '9002', '9003'
ANTIGO = '0.28'  # a última com o nome Gambito
inicio = time.monotonic()


def nota(*a):print('  %5.1f s' % (time.monotonic() - inicio), *a, flush=True)
def rodar(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout.strip()
def pacote(v):return '/tmp/deb/%s_%s_all.deb' % ('gambito' if v == ANTIGO else 'seadevil-chess', v)
def espere(teste, limite, nome):
    fim = time.monotonic() + limite
    while time.monotonic() < fim:
        try:
            r = teste()
            if r:return r
        except (OSError, KeyError):pass
        time.sleep(.1)
    raise SystemExit('Prazo esgotado: ' + nome)
def pids(texto):
    saida = []
    for p in Path('/proc').iterdir():
        try:
            if p.name.isdigit() and texto in (p / 'cmdline').read_bytes().decode(errors='replace').replace('\0', ' '):saida.append(int(p.name))
        except OSError:pass
    return saida
def programas():return pids('gambito.py --janela')
def icone(*arquivo):return subprocess.Popen(['seadevil-chess' if Path('/usr/bin/seadevil-chess').exists() else 'gambito', *arquivo], stdout=open('/tmp/log', 'a'), stderr=subprocess.STDOUT)
def janelas():return [t for t in json.load(urllib.request.urlopen('http://127.0.0.1:9333/json')) if t['type'] == 'page' and '17864' in t['url']]
def pedidos():return Path('/tmp/chrome.log').read_text().count('--app=http://127.0.0.1:17864/')
def derrubar():
    for p in pids('chrome'):
        try:os.kill(p, 9)
        except OSError:pass
    time.sleep(.5)
    for f in Path('/tmp/perfil').glob('Singleton*'):f.unlink()


def abriu(lance, limite, nome):
    """Espera uma janela com a partida do arquivo."""
    return espere(lambda: any(Janela(t).js("typeof path==='object'&&path[1]?.m") == lance for t in janelas()), limite, nome)


class Janela:
    def __init__(self, t):
        from websockets.sync.client import connect
        self.id, self.ws, self.n = t['id'], connect(t['webSocketDebuggerUrl'], max_size=None), 0
    def cdp(self, metodo, **p):
        self.n += 1
        self.ws.send(json.dumps(dict(id=self.n, method=metodo, params=p)))
        while True:
            r = json.loads(self.ws.recv(timeout=20))
            if r.get('id') == self.n:return r['result']
    def js(self, codigo):return self.cdp('Runtime.evaluate', expression=codigo, awaitPromise=True, returnByValue=True)['result'].get('value')
    def versao(self):return self.js("typeof versao!=='undefined'&&document.readyState==='complete'&&versao")


def ciclo():
    """Pelo apt, como a pessoa faz: instala, atualiza, volta uma versão e remove."""
    apt = ('apt-get', '-y', '-o', 'APT::Sandbox::User=root')
    for v, extra in ((A, ()), (B, ()), (A, ('--allow-downgrades',))):
        rodar(*apt, 'install', *extra, pacote(v))
        assert rodar('seadevil-chess', '--versao') == 'Seadevil Chess ' + v
        assert list(Path('/usr/share/gambito/__pycache__').glob('*.pyc')), 'sem arquivos pré-compilados'
        rodar('dpkg', '-V', 'seadevil-chess')
        nota('apt deixou a', v)
    rodar(*apt, 'remove', 'seadevil-chess')
    assert not Path('/usr/share/gambito').exists() and not Path('/usr/bin/seadevil-chess').exists()


def preparar(v=A):
    BIN.mkdir()
    (D / 'bases').mkdir(parents=True)
    (BIN / 'xdg-settings').write_text('#!/bin/sh\necho google-chrome.desktop\n')
    (BIN / 'google-chrome').write_text('#!/bin/sh\necho "$@" >>/tmp/chrome.log\nexec /usr/bin/google-chrome-stable --headless=new --no-sandbox --remote-debugging-port=9333 --no-first-run --mute-audio --user-data-dir=/tmp/perfil "$@"\n')
    for f in BIN.iterdir():f.chmod(0o755)
    con = sqlite3.connect(D / 'estudo.sqlite')
    con.execute('CREATE TABLE guardado(x)');con.execute('INSERT INTO guardado VALUES(7)');con.commit();con.close()
    rodar('dpkg', '-i', pacote(v))
    icone()
    j = Janela(espere(janelas, 20, 'janela')[0])
    espere(lambda: j.versao() == v, 15, 'página')
    espere(lambda: 'Stockfish' in j.js('document.body.innerText'), 15, 'motor')
    assert len(programas()) == 1
    nota('janela aberta')
    return j


def atualizar():
    j = preparar()
    antes, quem = j.js("for(const m of ['e2e4','c7c5','g1f3'])move(m);remember();path.length"), programas()
    rodar('dpkg', '-i', pacote(B))
    j.cdp('Page.reload')
    time.sleep(1.5)
    assert j.versao() == A, 'a página nova se misturou ao programa antigo'
    espere(lambda: j.js("!$('fresh').hidden"), 32, 'aviso de versão nova')
    j.js("$('freshNow').click()")
    espere(lambda: j.versao() == B, 20, 'reabrir na nova')
    assert programas() == quem and j.js('path.length') == antes
    nota('atualizou com a janela aberta e manteve a partida')
    n = pedidos()
    assert icone().wait(8) == 0 and len(programas()) == 1
    espere(lambda: pedidos() == n + 1, 5, 'segunda janela')
    rodar('dpkg', '-i', pacote(C))
    assert icone().wait(15) == 0
    espere(lambda: j.versao() == C, 15, 'atualizar pelo ícone')
    assert len(programas()) == 1
    assert sorted(p.name for p in (D / 'copias').iterdir()) == ['antes-da-' + v for v in (A, B, C)] + ['dias']
    assert len(list((D / 'copias' / 'dias').iterdir())) == 1, 'uma cópia por dia, mesmo abrindo várias vezes'
    nota('o ícone abriu a versão instalada')
    f = Path('/tmp/Minha partida & outra.pgn')
    f.write_text('[White "Ana"]\n\n1. b3 e5 *\n')
    assert icone(str(f)).wait(10) == 0
    # O Chrome sem janela não abre a segunda: o endereço que o programa pediu é aberto aqui.
    pedido = espere(lambda: [l for l in Path('/tmp/chrome.log').read_text().splitlines() if 'abrir=' in l], 5, 'pedido da janela')[-1]
    urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:9333/json/new?' + pedido.split('--app=')[1], method='PUT')).read()
    abriu('b2b3', 15, 'arquivo com o programa aberto')
    assert len(programas()) == 1
    nota('abriu um PGN com o programa já aberto')


def pacotes():return sorted(l.split()[1] for l in rodar('dpkg', '-l').splitlines() if l.startswith('ii') and l.split()[1] in ('gambito', 'seadevil-chess'))


def renomear():
    """Do Gambito 0.28 de verdade para o Seadevil Chess, com a janela aberta, e a volta."""
    apt = ('apt-get', '-y', '-o', 'APT::Sandbox::User=root', 'install')
    j = preparar(ANTIGO)
    atalho = Path('/usr/share/applications/gambito.desktop')
    assert 'Name=Gambito\n' in atalho.read_text()
    antes, quem = j.js("for(const m of ['e2e4','c7c5','g1f3'])move(m);cfg.loud=37;put('cfg',cfg);remember();path.length"), programas()
    time.sleep(1.5)
    rodar(*apt, pacote(B))
    assert pacotes() == ['seadevil-chess'], pacotes()
    assert 'Name=Seadevil Chess\n' in atalho.read_text(), 'o ícone fixado na barra perdeu o atalho'
    assert rodar('seadevil-chess', '--versao') == rodar('gambito', '--versao') == 'Seadevil Chess ' + B
    rodar('dpkg', '-V', 'seadevil-chess')
    nota('o apt trocou o Gambito pelo Seadevil Chess')
    espere(lambda: j.js("!$('fresh').hidden"), 32, 'aviso de versão nova')
    j.js("$('freshNow').click()")
    espere(lambda: j.versao() == B, 20, 'reabrir na nova')
    assert programas() == quem and j.js('[path.length,cfg.loud,document.title].join()') == '%s,37,Seadevil Chess' % antes, j.js('[path.length,cfg.loud,document.title].join()')
    nota('a janela aberta virou Seadevil Chess, com a partida e os ajustes')
    rodar(*apt, '--allow-downgrades', pacote(ANTIGO))
    assert pacotes() == ['gambito'] and 'Name=Gambito\n' in atalho.read_text() and not Path('/usr/bin/seadevil-chess').exists()
    nota('voltou ao Gambito 0.28')
    rodar('dpkg', '-i', pacote(C))
    assert pacotes() == ['seadevil-chess'] and atalho.exists() and rodar('seadevil-chess', '--versao').endswith(C)
    nota('a troca também funciona pelo dpkg')


def encerrar():
    j = preparar()
    time.sleep(3)
    urllib.request.urlopen('http://127.0.0.1:9333/json/close/' + j.id).read()
    t = time.monotonic()
    espere(lambda: not programas(), 40, 'encerrar com a janela')
    assert time.monotonic() - t > 10 and not pids('stockfish') and not (D / 'professor.json').exists()
    nota('encerrou %.0f s depois da janela' % (time.monotonic() - t))
    derrubar()
    atalho = Path('/usr/share/applications/gambito.desktop').read_text()
    assert 'Exec=seadevil-chess %f\n' in atalho and 'application/vnd.chess-pgn;' in atalho
    f = Path('/tmp/Minha partida & outra.pgn')
    f.write_text('[White "Ana"]\n\n1. g3 e5 *\n')
    icone(str(f))
    abriu('g2g3', 20, 'arquivo com o programa fechado')
    nota('abriu um PGN com o programa fechado')


def queda():
    preparar()
    quem = programas()
    time.sleep(3)
    derrubar()
    time.sleep(27)
    assert programas() == quem, 'encerrou sem a página se despedir'
    assert icone().wait(8) == 0
    espere(janelas, 15, 'janela depois da queda')
    nota('o navegador caiu e o ícone abriu de novo')


parte = sys.argv[1]
if parte == 'pacote':ciclo()
else:
    globals()[parte]()
    for p in programas():os.kill(p, 15)
    time.sleep(1)
    rodar('dpkg', '-r', 'seadevil-chess')
    con = sqlite3.connect(D / 'estudo.sqlite')
    assert con.execute('SELECT x FROM guardado').fetchone() == (7,), 'dados perdidos'
    assert not Path('/usr/share/gambito').exists()
    nota('removido, com os dados no lugar')
