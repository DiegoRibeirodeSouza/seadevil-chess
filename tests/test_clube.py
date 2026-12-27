#!/usr/bin/env python3
"""Servidor de convites, falado por HTTP como o Seadevil e o navegador falam. Uso: python3 -B tests/test_clube.py"""
import base64, contextlib, hashlib, http.client, io, json, re, sys, tempfile, threading, time, unittest, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clube

CHAVE = 'sdv_teste-sem-valor'


class Caso(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        Path(self.dir.name, 'chave').write_text(clube.selar(CHAVE))
        self.antes = {k: getattr(clube, k, None) for k in ('SUMIU', 'REIVINDICA', 'SEM_DONO', 'SEM_LANCE', 'DEPOIS', 'GUARDA', 'MAX_PARTIDAS', 'MAX_FLUXOS', 'SINAL', 'FOLGA', 'VALE_CARTA', 'DEPOIS_CARTA', 'GUARDA_CARTA')}
        self.fios = []
        self.abrir()

    def abrir(self):
        self.clube = clube.Clube(self.dir.name)
        self.s = clube.Servidor(('127.0.0.1', 0), self.clube)
        threading.Thread(target=self.s.serve_forever, daemon=True).start()

    def fechar(self):
        self.clube.vivo = False
        with self.clube.novidade:self.clube.novidade.notify_all()
        self.s.shutdown()
        self.s.server_close()

    def tearDown(self):
        for f in self.fios:f.sair()
        self.fechar()
        self.dir.cleanup()
        for k, v in self.antes.items():setattr(clube, k, v)

    def pedir(self, metodo, caminho, chave='', dados=None, **cab):
        c = http.client.HTTPConnection('127.0.0.1', self.s.server_port, timeout=10)
        corpo = urllib.parse.urlencode(dados or {}) if metodo == 'POST' and not isinstance(dados, bytes) else dados
        c.request(metodo, caminho, corpo, {**({'Authorization': 'Bearer ' + chave} if chave else {}), **cab})
        r = c.getresponse()
        t = r.read()
        c.close()
        return r.status, json.loads(t) if 'json' in r.headers['Content-Type'] else t.decode(), r.headers

    def convite(self, cor='white', limite=600, inc=0, nome='Diego'):
        n, d, _ = self.pedir('POST', '/api/challenge/open', CHAVE, {'clock.limit': limite, 'clock.increment': inc, 'color': cor, 'name': nome})
        self.assertEqual(n, 201, d)
        return d

    def fluxo(self, ident, chave):
        f = Fluxo(self.s.server_port, ident, chave)
        self.fios.append(f)
        return f

    def partida(self, **k):
        """Devolve (id, chave das brancas, chave das pretas, fluxo das brancas, fluxo das pretas)."""
        d = self.convite(**k)
        a = self.fluxo(d['id'], d['token'])
        a.pronto()
        n, e, _ = self.pedir('POST', '/api/invite/%s/join' % d['code'], dados={'name': 'Amigo'})
        self.assertEqual(n, 200, e)
        b = self.fluxo(e['id'], e['token'])
        a.espera('gameFull')
        b.espera('gameFull')
        return d['id'], d['token'], e['token'], a, b

    def faz(self, ident, chave, o_que, **dados):
        n, d, _ = self.pedir('POST', '/api/board/game/%s/%s' % (ident, o_que), chave, dados)
        return n if n == 200 else (n, d['error'])

    def jogar(self, ident, a, b, lances):
        for i, m in enumerate(lances.split()):self.assertEqual(self.faz(ident, b if i % 2 else a, 'move/' + m), 200, m)


class Fluxo:
    def __init__(self, porta, ident, chave):
        self.c = http.client.HTTPConnection('127.0.0.1', porta, timeout=20)
        self.c.request('GET', '/api/board/game/stream/' + ident, headers={'Authorization': 'Bearer ' + chave})
        self.r, self.linhas, self.fim, self.vivo, self.horas = self.c.getresponse(), [], False, threading.Event(), []
        self.cond = threading.Condition()
        if self.r.status == 200:threading.Thread(target=self.ler, daemon=True).start()

    def ler(self):
        try:
            for l in self.r:
                self.vivo.set()
                self.horas.append(time.monotonic())
                if l.strip():
                    with self.cond:
                        self.linhas.append(json.loads(l))
                        self.cond.notify_all()
        except (OSError, ValueError, AttributeError):pass
        with self.cond:
            self.fim = True
            self.cond.notify_all()

    def pronto(self):assert self.vivo.wait(5)
    def espera(self, tipo, teste=lambda e: True, prazo=6):
        with self.cond:
            ok = self.cond.wait_for(lambda: any(e['type'] == tipo and teste(e) for e in self.linhas), prazo)
            if not ok:raise AssertionError('não chegou %s: %s' % (tipo, self.linhas[-3:]))
            i = next(i for i, e in enumerate(self.linhas) if e['type'] == tipo and teste(e))
            e = self.linhas[i]
            del self.linhas[:i + 1]
            return e

    def sair(self):
        import socket
        try:self.r.fp.raw._sock.shutdown(socket.SHUT_RDWR)
        except (OSError, AttributeError):pass


class Correspondencia(Caso):
    def carta(self, dias=3, ajuda='false', cor='white'):
        n, d, _ = self.pedir('POST', '/api/challenge/open', CHAVE, {'days': dias, 'assist': ajuda, 'color': cor, 'name': 'Diego'})
        self.assertEqual(n, 201, d)
        n, e, _ = self.pedir('POST', '/api/invite/%s/join' % d['code'], dados={'name': 'Amigo'})
        self.assertEqual(n, 200, e)
        return d, d['id'], d['token'], e['token']

    def resumo(self, ident, chave):
        n, d, _ = self.pedir('GET', '/api/board/game/' + ident, chave)
        self.assertEqual(n, 200, d)
        return d

    def test_pedidos_estranhos(self):
        for q in ({'days': 0}, {'days': 4}, {'days': 1000}, {'days': '-1'}, {'days': '\u00b2'}, {'days': ''}):
            self.assertEqual(self.pedir('POST', '/api/challenge/open', CHAVE, {**q, 'name': 'X'})[0], 400, q)

    def test_entra_e_joga_sem_ninguem_conectado(self):
        d = self.pedir('POST', '/api/challenge/open', CHAVE, {'days': 3, 'assist': 'true', 'color': 'white', 'name': 'Diego'})[1]
        self.assertEqual(self.pedir('GET', '/api/invite/' + d['code'])[1], dict(host='Diego', daysPerTurn=3, assist=True, color='black', open=True, hostOnline=False))
        self.assertEqual(self.resumo(d['id'], d['token'])['status'], 'created')
        e = self.pedir('POST', '/api/invite/%s/join' % d['code'], dados={'name': 'Ana'})[1]
        i, a, b = d['id'], d['token'], e['token']
        r = self.resumo(i, a)
        self.assertEqual((r['status'], r['isMyTurn'], r['opponent'], r['daysPerTurn'], r['assist'], r['moves']), ('started', True, 'Ana', 3, True, 0))
        self.assertAlmostEqual(r['millisLeft'], 3 * 86400000, delta=5000)
        self.jogar(i, a, b, 'e2e4 e7e5 g1f3')
        r = self.resumo(i, b)
        self.assertEqual((r['isMyTurn'], r['lastMove'], r['moves'], r['color']), (True, 'g1f3', 3, 'black'))
        self.assertAlmostEqual(r['millisLeft'], 3 * 86400000, delta=5000)
        self.assertEqual(self.faz(i, b, 'chat', room='player', text='Oi'), 200)
        self.assertEqual((self.resumo(i, a)['chat'], self.resumo(i, b)['chat']), (1, 0))
        self.assertEqual(self.pedir('GET', '/api/board/game/' + i, 'errada')[0], 404)
        f = self.fluxo(i, a).espera('gameFull')
        self.assertEqual((f['clock'], f['daysPerTurn'], f['assist'], f['state']['wtime']), (None, 3, True, 3 * 86400000))

    def test_so_o_prazo_do_lance_decide(self):
        clube.SUMIU, clube.REIVINDICA, clube.SEM_LANCE, clube.SEM_DONO, clube.DEPOIS, clube.GUARDA = 0, 0, 0, 0, 0, 0
        d, i, a, b = self.carta()
        self.jogar(i, a, b, 'e2e4 e7e5')
        f = self.fluxo(i, b)
        f.espera('gameFull')
        time.sleep(.5)
        self.assertEqual(self.resumo(i, b)['status'], 'started')
        self.assertFalse(any(e['type'] == 'opponentGone' for e in f.linhas))
        self.assertEqual(self.faz(i, b, 'claim-victory')[0], 400)
        with self.clube.novidade:
            self.clube.partidas[i].prazo = time.time() + .3
            self.clube.novidade.notify_all()
        s = f.espera('gameState', lambda e: e['status'] != 'started')
        self.assertEqual((s['status'], s['winner'], s['wtime']), ('outoftime', 'black', 0))
        # Terminada, fica guardada por semanas, mesmo sem ninguém por perto.
        time.sleep(.2)
        self.assertEqual(self.resumo(i, a)['status'], 'outoftime')

    def test_prazo_sem_os_primeiros_lances_so_cancela(self):
        d, i, a, b = self.carta()
        self.jogar(i, a, b, 'e2e4')
        with self.clube.novidade:self.clube.partidas[i].prazo = time.time() - 1
        self.assertEqual(self.faz(i, b, 'move/e7e5')[0], 400)
        r = self.resumo(i, a)
        self.assertEqual((r['status'], r['winner']), ('aborted', ''))

    def test_servidor_parado_nao_tira_o_prazo(self):
        d, i, a, b = self.carta(dias=1)
        self.jogar(i, a, b, 'e2e4 e7e5')
        with self.clube.novidade:
            p = self.clube.partidas[i]
            p.prazo = time.time() + 2
            self.clube.mudou(p)
        self.fechar()
        time.sleep(2.1)
        self.abrir()
        r = self.resumo(i, a)
        self.assertEqual(r['status'], 'started')
        self.assertAlmostEqual(r['millisLeft'], clube.FOLGA * 1000, delta=5000)
        # Quem tinha mais do que a folga continua com o que tinha.
        self.jogar(i, a, b, 'g1f3')
        self.fechar()
        self.abrir()
        self.assertAlmostEqual(self.resumo(i, a)['millisLeft'], 86400000, delta=5000)

    def test_revanche_espera_pelo_outro_dia(self):
        d, i, a, b = self.carta(cor='white', ajuda='true')
        self.jogar(i, a, b, 'f2f3 e7e5 g2g4 d8h4')
        self.assertEqual(self.resumo(i, a)['status'], 'mate')
        self.assertEqual(self.faz(i, a, 'rematch/yes'), 200)
        self.assertEqual(self.resumo(i, b)['rematch'], 'white')
        self.assertEqual(self.faz(i, b, 'rematch/yes'), 200)
        n = self.resumo(i, a)['next']
        r = self.resumo(n, a)
        self.assertEqual((r['color'], r['daysPerTurn'], r['assist'], r['status']), ('black', 3, True, 'started'))
        self.assertEqual(self.faz(i, a, 'rematch/yes')[0], 400)
        # Quem volta pelo link antigo, até depois de um reinício, é levado à partida nova.
        for _ in range(2):
            f = self.fluxo(i, a)
            f.espera('gameFull')
            self.assertEqual(f.espera('next')['id'], n)
            f.espera('closed')
            self.fechar()
            self.abrir()

    def test_convite_vence_em_duas_semanas(self):
        d = self.pedir('POST', '/api/challenge/open', CHAVE, {'days': 2, 'color': 'white', 'name': 'Diego'})[1]
        p = self.clube.partidas[d['id']]
        p.criada -= clube.VALE_CONVITE + 60
        self.assertEqual(self.pedir('GET', '/api/invite/' + d['code'])[0], 200)
        p.criada -= clube.VALE_CARTA
        self.assertEqual(self.pedir('GET', '/api/invite/' + d['code'])[0], 404)


class Convites(Caso):
    def test_so_quem_tem_a_chave_convida(self):
        for chave in ('', 'errada', clube.selar(CHAVE)):
            self.assertEqual(self.pedir('POST', '/api/challenge/open', chave, {'clock.limit': 600, 'clock.increment': 0, 'name': 'X'})[0], 401)
        self.assertEqual(self.pedir('GET', '/api/account', 'errada')[0], 401)
        self.assertEqual(self.pedir('GET', '/api/account', CHAVE)[0], 200)
        for q in ({'clock.limit': 5}, {'clock.limit': 'x'}, {'clock.limit': 600, 'clock.increment': -1}, {'clock.limit': 600, 'clock.increment': 0, 'color': 'azul', 'name': 'X'}, {'clock.limit': 600, 'clock.increment': 0, 'name': ' \u200b\n'}):
            self.assertEqual(self.pedir('POST', '/api/challenge/open', CHAVE, q)[0], 400, q)

    def test_convite_vale_uma_vez_e_com_o_dono_presente(self):
        d = self.convite()
        info = self.pedir('GET', '/api/invite/' + d['code'])[1]
        self.assertEqual(info, dict(host='Diego', clock=dict(limit=600, increment=0), color='black', open=True, hostOnline=False))
        entra = lambda nome='Ana': self.pedir('POST', '/api/invite/%s/join' % d['code'], dados={'name': nome})[:2]
        self.assertEqual(entra(), (409, dict(error='Host is away')))
        self.fluxo(d['id'], d['token']).pronto()
        self.assertEqual(entra('')[0], 400)
        # Dois ao mesmo tempo: só um entra.
        saida = []
        fios = [threading.Thread(target=lambda: saida.append(entra()[0])) for _ in range(6)]
        for f in fios:f.start()
        for f in fios:f.join()
        self.assertEqual(sorted(saida), [200] + [409] * 5)
        self.assertFalse(self.pedir('GET', '/api/invite/' + d['code'])[1]['open'])
        self.assertEqual(self.pedir('GET', '/api/invite/' + 'a' * 12)[0], 404)
        self.assertEqual(self.pedir('POST', '/api/challenge/%s/cancel' % d['id'], d['token'])[0], 400)

    def test_cancelar_e_sorteio(self):
        d = self.convite('random')
        self.assertEqual(self.pedir('GET', '/api/invite/' + d['code'])[1]['color'], 'random')
        self.assertEqual(self.pedir('POST', '/api/challenge/%s/cancel' % d['id'], 'errada')[0], 404)
        a = self.fluxo(d['id'], d['token'])
        self.assertEqual(self.pedir('POST', '/api/challenge/%s/cancel' % d['id'], d['token'])[0], 200)
        a.espera('closed')
        self.assertEqual(self.pedir('GET', '/api/invite/' + d['code'])[0], 404)
        self.assertEqual(list(Path(self.dir.name, 'partidas').iterdir()), [])

    def test_convite_abandonado_sai_do_ar(self):
        clube.SEM_DONO = .2
        d = self.convite()
        time.sleep(.4)
        with self.clube.novidade:self.clube.novidade.notify_all()
        time.sleep(.2)
        self.assertEqual(self.pedir('GET', '/api/invite/' + d['code'])[0], 404)

    def test_nomes_e_limites(self):
        d = self.convite(nome='<b>Di\u202eego</b>\n\x00' + 'x' * 50)
        self.assertEqual(self.pedir('GET', '/api/invite/' + d['code'])[1]['host'], ('<b>Diego</b> ' + 'x' * 50)[:24])
        self.assertEqual(self.pedir('POST', '/api/challenge/open', CHAVE, b'x' * 3000)[0], 413)
        for ruim in ('/c/../clube.py', '/chave', '/amigo.html', '/api/board/game/abc/chat', '/c/' + 'é' * 6):self.assertEqual(self.pedir('GET', urllib.parse.quote(ruim))[0], 404, ruim)
        clube.MAX_PARTIDAS = 1
        self.assertEqual(self.pedir('POST', '/api/challenge/open', CHAVE, {'clock.limit': 600, 'clock.increment': 0, 'name': 'X'})[0], 503)
        # Quem tenta adivinhar convites é freado.
        self.assertEqual([self.pedir('GET', '/api/invite/' + 'b' * 12)[0] for _ in range(70)][-1], 429)

    def test_pagina_so_roda_o_que_e_dela(self):
        n, t, cab = self.pedir('GET', '/c/' + 'a' * 12)
        self.assertEqual(n, 200)
        politica = cab['Content-Security-Policy']
        roteiro = re.search(r'<script>(.*?)</script>', t, re.S)[1]
        self.assertIn(base64.b64encode(hashlib.sha256(roteiro.encode()).digest()).decode(), politica)
        self.assertNotIn('unsafe-inline', politica.split('script-src')[1].split(';')[0])
        self.assertEqual((cab['Cache-Control'], cab['Referrer-Policy'], cab['X-Frame-Options']), ('no-store', 'no-referrer', 'DENY'))
        self.assertNotIn('Python', cab['Server'])


class Partidas(Caso):
    def test_o_juiz_nao_aceita_trapaca(self):
        i, a, b, fa, fb = self.partida()
        self.assertEqual(self.faz(i, b, 'move/e7e5')[0], 400, 'fora da vez')
        self.assertEqual(self.faz(i, a, 'move/e2e5'), (400, 'Illegal move'))
        self.assertEqual(self.faz(i, a, 'move/e7e5'), (400, 'Illegal move'), 'peça do outro')
        self.assertEqual(self.faz(i, 'errada', 'move/e2e4')[0], 404)
        self.assertEqual(self.faz(i, CHAVE, 'move/e2e4')[0], 404, 'a chave de convidar não joga')
        self.assertEqual(self.faz(i, a, 'claim-victory')[0], 400, 'o outro está aqui')
        self.assertEqual(self.faz(i, a, 'resign')[0], 400, 'antes de começar se cancela')
        self.assertEqual(self.faz(i, a, 'rematch/yes')[0], 400)
        self.jogar(i, a, b, 'e2e4 e7e5')
        self.assertEqual(self.faz(i, a, 'abort')[0], 400, 'depois de começar não se cancela')
        e = fb.espera('gameState', lambda e: e['moves'] == 'e2e4 e7e5')
        self.assertEqual((e['status'], e['wtime'] > 599000), ('started', True))
        # Uma partida não abre a outra.
        j, c, *_ = self.partida()
        self.assertEqual(self.faz(i, c, 'resign')[0], 404)

    def test_mate_afogamento_e_empate(self):
        i, a, b, fa, fb = self.partida()
        self.jogar(i, a, b, 'f2f3 e7e5 g2g4 d8h4')
        e = fa.espera('gameState', lambda e: e['status'] != 'started')
        self.assertEqual((e['status'], e['winner']), ('mate', 'black'))
        self.assertEqual(self.faz(i, a, 'move/e2e4')[0], 400)
        i, a, b, fa, fb = self.partida()
        self.jogar(i, a, b, 'e2e3 a7a5 d1h5 a8a6 h5a5 h7h5 a5c7 a6h6 h2h4 f7f6 c7d7 e8f7 d7b7 d8d3 b7b8 d3h7 b8c8 f7g6 c8e6')
        self.assertEqual(fa.espera('gameState', lambda e: e['status'] != 'started')['status'], 'stalemate')
        i, a, b, fa, fb = self.partida()
        self.jogar(i, a, b, 'g1f3 g8f6 f3g1 f6g8 g1f3 g8f6 f3g1 f6g8')
        self.assertEqual(fa.espera('gameState', lambda e: e['status'] != 'started')['status'], 'draw', 'repetição')

    def test_proposta_de_empate(self):
        i, a, b, fa, fb = self.partida()
        self.assertEqual(self.faz(i, a, 'draw/yes')[0], 400, 'antes de começar')
        self.jogar(i, a, b, 'e2e4 e7e5')
        self.assertEqual(self.faz(i, a, 'draw/yes'), 200)
        self.assertTrue(fb.espera('gameState', lambda e: e.get('wdraw')))
        self.assertEqual(self.faz(i, b, 'draw/no'), 200)
        self.assertEqual(self.faz(i, a, 'draw/yes')[0], 400, 'uma proposta por lance')
        self.jogar(i, a, b, 'g1f3')
        self.assertEqual(self.faz(i, b, 'draw/yes'), 200)
        # Jogar sem responder também recusa. Quem propõe não aceita a própria proposta.
        self.assertEqual(self.faz(i, b, 'draw/yes')[0], 400)
        self.assertEqual(self.faz(i, b, 'move/b8c6'), 200)
        self.assertTrue(fa.espera('gameState', lambda e: e.get('bdraw') and e['moves'].endswith('b8c6')), 'continua de pé após o próprio lance')
        self.assertEqual(self.faz(i, a, 'draw/yes'), 200)
        e = fa.espera('gameState', lambda e: e['status'] != 'started')
        self.assertEqual((e['status'], 'winner' in e), ('draw', False))

    def test_relogio(self):
        i, a, b, fa, fb = self.partida(limite=60, inc=2)
        time.sleep(.3)
        self.jogar(i, a, b, 'e2e4 e7e5')
        e = fa.espera('gameState', lambda e: e['moves'] == 'e2e4 e7e5')
        self.assertEqual(e['btime'], 60000, 'os dois primeiros lances não gastam tempo')
        time.sleep(.5)
        self.jogar(i, a, b, 'g1f3')
        e = fa.espera('gameState', lambda e: e['moves'].endswith('g1f3'))
        self.assertAlmostEqual(e['wtime'], 61500, delta=150, msg='desconta e soma o acréscimo')
        with self.clube.novidade:
            self.clube.partidas[i].tempo['black'] = 300
            self.clube.novidade.notify_all()
        t = time.monotonic()
        e = fa.espera('gameState', lambda e: e['status'] != 'started')
        self.assertEqual((e['status'], e['winner'], e['btime']), ('outoftime', 'white', 0))
        self.assertLess(time.monotonic() - t, .8)

    def test_tempo_sem_pecas_para_mate(self):
        i, a, b, fa, fb = self.partida()
        self.jogar(i, a, b, 'e2e4 e7e5')
        from regras import Tabuleiro
        with self.clube.novidade:
            p = self.clube.partidas[i]
            p.mesa, p.tempo['white'] = Tabuleiro('4k3/8/8/8/8/8/4P3/4K3 w - - 0 1'), 50
            self.clube.novidade.notify_all()
        e = fa.espera('gameState', lambda e: e['status'] != 'started')
        self.assertEqual((e['status'], 'winner' in e), ('outoftime', False))

    def test_quem_some_perde_se_o_outro_reivindicar(self):
        clube.SUMIU, clube.REIVINDICA = .2, 1.5
        i, a, b, fa, fb = self.partida()
        self.jogar(i, a, b, 'e2e4 e7e5')
        fb.sair()
        e = fa.espera('opponentGone', prazo=9)
        self.assertTrue(e['gone'])
        fb = self.fluxo(i, b)
        self.assertEqual(fb.espera('gameFull')['state']['moves'], 'e2e4 e7e5', 'volta de onde parou')
        self.assertFalse(fa.espera('opponentGone')['gone'])
        self.assertEqual(self.faz(i, a, 'claim-victory')[0], 400)
        fb.sair()
        fa.espera('opponentGone', lambda e: e['gone'], prazo=9)
        time.sleep(1.5)
        self.assertEqual(self.faz(i, a, 'claim-victory')[0], 400, 'na própria vez, não')
        self.assertEqual(self.faz(i, a, 'move/g1f3'), 200)
        self.assertEqual(self.faz(i, a, 'claim-victory'), 200)
        e = fa.espera('gameState', lambda e: e['status'] != 'started')
        self.assertEqual((e['status'], e['winner']), ('timeout', 'white'))

    def test_conversa(self):
        i, a, b, fa, fb = self.partida()
        self.assertEqual(self.faz(i, a, 'chat', text='<script>alert(1)</script>\u202e'), 200)
        self.assertEqual(fb.espera('chatLine')['text'], '<script>alert(1)</script>')
        self.assertEqual(self.faz(i, a, 'chat', text='  ')[0], 400)
        self.assertEqual([self.faz(i, b, 'chat', text='oi %d' % k) for k in range(12)][-1][0], 429)
        self.assertEqual(self.pedir('GET', '/api/board/game/%s/chat' % i, 'errada')[0], 404)
        self.assertEqual(len(self.pedir('GET', '/api/board/game/%s/chat' % i, a)[1]), 11)
        self.assertEqual(self.fluxo(i, b).espera('gameFull')['chat'][0]['color'], 'white')

    def test_revanche(self):
        i, a, b, fa, fb = self.partida()
        self.jogar(i, a, b, 'e2e4 e7e5')
        self.assertEqual(self.faz(i, a, 'resign'), 200)
        self.assertEqual(self.faz(i, a, 'rematch/yes'), 200)
        self.assertEqual(self.faz(i, a, 'rematch/yes'), 200, 'pedir duas vezes não aceita por si')
        self.assertEqual(fb.espera('rematch')['color'], 'white')
        self.assertEqual(self.faz(i, b, 'rematch/no'), 200)
        self.assertFalse(fa.espera('rematch', lambda e: not e['offer'])['offer'])
        self.assertEqual(self.faz(i, b, 'rematch/yes'), 200)
        self.assertEqual(self.faz(i, a, 'rematch/yes'), 200)
        novo = fa.espera('next')['id']
        self.assertEqual(fb.espera('next')['id'], novo)
        e = self.fluxo(novo, a).espera('gameFull')
        self.assertEqual((e['youAre'], e['black']['name'], e['white']['name']), ('black', 'Diego', 'Amigo'), 'cores trocadas')
        self.assertEqual(self.faz(novo, b, 'move/d2d4'), 200)
        self.assertEqual(self.faz(i, a, 'rematch/yes')[0], 400, 'uma revanche por partida')

    def test_reinicio_do_servidor(self):
        i, a, b, fa, fb = self.partida()
        self.jogar(i, a, b, 'e2e4 e7e5 g1f3')
        self.faz(i, a, 'chat', text='oi')
        with self.clube.novidade:self.clube.partidas[i].tempo['black'] = 123000
        self.faz(i, a, 'draw/yes')
        disco = ''.join(f.read_text() for f in Path(self.dir.name, 'partidas').iterdir())
        self.assertFalse(a in disco or b in disco, 'no disco só há impressões das chaves')
        self.assertEqual({oct(f.stat().st_mode & 0o777) for f in Path(self.dir.name, 'partidas').iterdir()}, {'0o600'})
        self.fechar()
        self.abrir()
        e = self.fluxo(i, b).espera('gameFull')
        self.assertEqual((e['state']['moves'], e['state'].get('wdraw'), e['chat'][0]['text'], e['youAre']), ('e2e4 e7e5 g1f3', True, 'oi', 'black'))
        self.assertAlmostEqual(e['state']['btime'], 123000, delta=600)
        self.assertEqual(self.faz(i, b, 'move/b8c6'), 200)
        Path(self.dir.name, 'partidas', 'ruim.json').write_text('{')
        self.fechar()
        with contextlib.redirect_stderr(io.StringIO()):self.abrir()
        self.assertEqual(self.pedir('GET', '/api/board/game/%s/chat' % i, a)[0], 200, 'arquivo estragado não derruba o resto')

    def test_limite_de_ligacoes_por_endereco(self):
        clube.MAX_FLUXOS = 2
        i, a, b, fa, fb = self.partida()
        self.assertEqual(self.fluxo(i, a).r.status, 429)
        fb.sair()
        for _ in range(80):
            time.sleep(.1)
            if self.s.fluxos['127.0.0.1'] < 2:break
        self.assertEqual(self.fluxo(i, b).r.status, 200, 'quem sai devolve o lugar')

    def test_sinal_de_vida_com_outras_partidas_movimentadas(self):
        """O movimento das outras partidas não pode calar a que está parada: sem sinal, os dois lados acham que a internet caiu."""
        clube.SINAL = 1
        *_, a, b = self.partida()
        ident, w, p, *_ = self.partida(nome='Outra')
        inicio = time.monotonic()
        lances = [c + de + c + ate for c in 'abcdefgh' for de, ate in ('23', '76')] + [c + de + c + ate for c in 'aceg' for de, ate in ('34', '65')]
        for i, m in enumerate(lances):
            self.assertEqual(self.faz(ident, (w, p)[i % 2], 'move/' + m), 200)
            time.sleep(.2)
        for f in (a, b):
            h = [inicio] + [x for x in f.horas if x > inicio] + [time.monotonic()]
            self.assertLess(max(y - x for x, y in zip(h, h[1:])), 1.6)
            self.assertLess(len(h), 9, 'sinal demais')

    def test_partida_que_ninguem_joga(self):
        clube.SEM_LANCE = .3
        i, a, b, fa, fb = self.partida()
        with self.clube.novidade:self.clube.novidade.notify_all()
        time.sleep(.4)
        with self.clube.novidade:self.clube.novidade.notify_all()
        self.assertEqual(fa.espera('gameState', lambda e: e['status'] != 'started')['status'], 'aborted')

    def test_muitas_partidas_juntas(self):
        """20 partidas, 40 pessoas: cada lance chega ao outro lado depressa e nada se mistura."""
        # Aqui todos saem do mesmo endereço; na vida real, cada um tem o seu.
        self.clube.frear, clube.MAX_FLUXOS = lambda *a: None, 100
        import random
        from regras import Tabuleiro, lance_uci
        mesas, demora, erros = [self.partida() for _ in range(20)], [], []
        def corre(n, m):
            try:
                i, a, b, fa, fb = m
                t, sorte, lances = Tabuleiro(), random.Random(n), []
                for k in range(30):
                    if t.fim():break
                    l = sorte.choice(t.legais())
                    lances.append(lance_uci(l))
                    t.jogar(l)
                    t0 = time.monotonic()
                    assert self.faz(i, b if k % 2 else a, 'move/' + lances[-1]) == 200
                    (fa if k % 2 else fb).espera('gameState', lambda e: e['moves'] == ' '.join(lances))
                    demora.append(time.monotonic() - t0)
            except BaseException as e:erros.append(repr(e))
        fios = [threading.Thread(target=corre, args=x) for x in enumerate(mesas)]
        for f in fios:f.start()
        for f in fios:f.join()
        self.assertEqual(erros, [])
        demora.sort()
        print('\n20 partidas ao mesmo tempo: lance no outro lado em %.0f ms (mediana), %.0f ms (pior)' % (demora[len(demora) // 2] * 1000, demora[-1] * 1000))


if __name__ == '__main__':unittest.main()
