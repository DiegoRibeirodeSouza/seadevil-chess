#!/usr/bin/env python3
"""Partida de verdade contra o servidor de convites já instalado. Uso: python3 -B tests/internet.py [endereço] [segundos parada]

Sem endereço, usa o que está configurado no Seadevil. A chave vem do chaveiro e nunca é mostrada. A partida é de teste e acaba em abandono.
"""
import http.client, json, statistics, sys, threading, time, urllib.parse
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
import chaves, convite

LANCES = 'e2e4 e7e5 g1f3 b8c6 f1b5 a7a6 b5a4 g8f6 e1g1 f8e7 f1e1 b7b5 a4b3 d7d6'.split()
falhas = []


def conferir(rotulo, certo, nota=''):
    print('ok   ' if certo else 'FALHA', rotulo, nota, flush=True)
    if not certo:falhas.append(rotulo)


def ligar(site, prazo=20):
    u = urllib.parse.urlsplit(site)
    return (http.client.HTTPSConnection if u.scheme == 'https' else http.client.HTTPConnection)(u.netloc, timeout=prazo)


def pedir(site, metodo, caminho, chave='', dados=None, **cab):
    c = ligar(site)
    c.request(metodo, caminho, urllib.parse.urlencode(dados or {}) if metodo == 'POST' else None,
        {'User-Agent': 'Seadevil-teste', **({'Authorization': 'Bearer ' + chave} if chave else {}), **({'Content-Type': 'application/x-www-form-urlencoded'} if metodo == 'POST' else {}), **cab})
    r = c.getresponse()
    t = r.read()
    c.close()
    return r.status, t, r.headers


class Fluxo(threading.Thread):
    """Lê a partida como o Seadevil e o navegador leem, e anota a hora de cada linha."""
    def __init__(self, site, ident, chave):
        super().__init__(daemon=True)
        self.linhas, self.sinais, self.caiu, self.chegou = [], [], '', threading.Condition()
        self.c = ligar(site, 30)
        self.c.request('GET', '/api/board/game/stream/' + ident, headers={'Authorization': 'Bearer ' + chave, 'User-Agent': 'Seadevil-teste'})
        self.r = self.c.getresponse()
        self.start()

    def run(self):
        try:
            while linha := self.r.readline():
                with self.chegou:
                    self.sinais.append(time.monotonic())
                    if linha.strip():self.linhas.append((time.monotonic(), json.loads(linha)))
                    self.chegou.notify_all()
            self.caiu = 'fechado pelo outro lado'
        except Exception as e:self.caiu = type(e).__name__

    def espera(self, f, prazo=15):
        ate = time.monotonic() + prazo
        with self.chegou:
            while True:
                for h, x in self.linhas:
                    if f(x):return h
                falta = ate - time.monotonic()
                if falta <= 0:return None
                self.chegou.wait(falta)


def lances(x):return (x.get('state') or x).get('moves', '').split()


def main():
    site = convite.limpo(sys.argv[1]) if len(sys.argv) > 1 else convite.ajuste()['servidor']
    parada = int(sys.argv[2]) if len(sys.argv) > 2 else 130
    chave = chaves.ler('convites')
    if not site or not chave:sys.exit('Falta o endereço ou a chave.')
    n, t, _ = pedir(site, 'GET', '/api/account', chave)
    conferir('o servidor aceita a chave', n == 200, n)
    if n != 200:return
    n, t, _ = pedir(site, 'POST', '/api/challenge/open', chave, {'clock.limit': 1800, 'clock.increment': 0, 'color': 'white', 'name': 'Teste'})
    d = json.loads(t)
    a = Fluxo(site, d['id'], d['token'])
    with a.chegou:a.chegou.wait_for(lambda: a.sinais, 12)
    conferir('a espera de quem convidou recebe sinais de vida', a.r.status == 200 and bool(a.sinais), a.r.status)
    n, t, cab = pedir(site, 'GET', '/c/' + d['code'])
    conferir('a página do amigo chega sem alteração no caminho', n == 200 and t == (RAIZ / 'amigo.html').read_bytes(), '%d bytes, HTTP %d' % (len(t), n))
    conferir('as proteções da página chegam', "default-src 'none'" in (cab['Content-Security-Policy'] or '') and cab['X-Robots-Tag'] == 'noindex')
    conferir('a página não fica guardada no caminho', cab.get('CF-Cache-Status', 'DYNAMIC') in ('DYNAMIC', 'BYPASS'), cab.get('CF-Cache-Status', ''))
    n, t, _ = pedir(site, 'POST', '/api/invite/%s/join' % d['code'], dados={'name': 'Amigo'})
    conferir('o amigo entra pelo link', n == 200, n)
    e = json.loads(t)
    b = Fluxo(site, e['id'], e['token'])
    b.espera(lambda x: True)
    atrasos, jogados = [], []

    def jogar(uci):
        quem, outro = ((d, b), (e, a))[len(jogados) % 2]
        jogados.append(uci)
        k, antes = len(jogados), time.monotonic()
        n, t, _ = pedir(site, 'POST', '/api/board/game/%s/move/%s' % (d['id'], uci), quem['token'])
        h = outro.espera(lambda x: len(lances(x)) >= k)
        if n != 200 or not h:return conferir('lance ' + uci, False, '%d %s' % (n, t[:80]))
        atrasos.append((h - antes) * 1000)
    for uci in LANCES[:-2]:jogar(uci)
    conferir('os lances chegam ao outro lado sem demora', len(atrasos) == len(LANCES) - 2 and statistics.median(atrasos) < 1500, 'mediana %d ms, pior %d ms' % (statistics.median(atrasos), max(atrasos)))
    if parada:
        print('     partida parada por %d s...' % parada, flush=True)
        antes = time.monotonic()
        time.sleep(parada)
        for nome, f in (('de quem convidou', a), ('do amigo', b)):
            s = [antes] + [h for h in f.sinais if h > antes] + [time.monotonic()]
            silencio, quando = max((y - x, x) for x, y in zip(s, s[1:]))
            conferir('a linha %s continua viva' % nome, not f.caiu and f.is_alive() and silencio < 12, f.caiu + ' maior silêncio %.1f s, às %s' % (silencio, time.strftime('%H:%M:%S', time.localtime(time.time() - time.monotonic() + quando))))
    for uci in LANCES[-2:]:jogar(uci)
    conferir('depois da pausa a partida segue', len(atrasos) == len(LANCES), 'últimos: %s ms' % ', '.join('%d' % x for x in atrasos[-2:]))
    pedir(site, 'POST', '/api/board/game/%s/resign' % d['id'], d['token'])
    conferir('o fim chega aos dois', all(f.espera(lambda x: (x.get('state') or x).get('status') == 'resign') for f in (a, b)))
    # Quem inventa um X-Forwarded-For a cada pedido não pode escapar do freio de tentativas. Por último: trava esta casa por um minuto.
    codigos = [pedir(site, 'GET', '/api/account', 'sdv_errada', **{'X-Forwarded-For': '203.0.113.%d' % i})[0] for i in range(24)]
    conferir('o freio contra adivinhação vale por pessoa', codigos[0] == 401 and codigos[-1] == 429, '%s ... %s' % (codigos[0], codigos[-1]))


if __name__ == '__main__':
    main()
    print('TUDO CERTO' if not falhas else 'FALHAS: ' + '; '.join(falhas))
    sys.exit(bool(falhas))
