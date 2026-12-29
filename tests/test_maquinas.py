"""Bases de partidas entre motores, com um servidor local no lugar dos sites."""
import gzip, hashlib, io, json, os, subprocess, sys, tempfile, threading, unittest, zipfile, shutil
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
LINHAS = ['1. e4 e5 2. Nf3 Nc6 3. Bb5 a6', '1. d4 d5 2. c4 e6 3. Nc3 Nf6', '1. e4 c5 2. Nf3 d6 3. d4 cxd4', '1. e4 e5 2. f4 exf4 3. Nf3 g5']


def pgn(n, dia, extra=''):
    return ''.join('[Event "T"]\n[Site "?"]\n[Date "%s"]\n[Round "%d"]\n[White "A %d"]\n[Black "B"]\n[Result "%s"]\n%s\n%s %s\n\n' % (
        dia(i).replace('-', '.'), i, i, ('1-0', '1/2-1/2', '0-1')[i % 3], extra, LINHAS[i % 4], ('1-0', '1/2-1/2', '0-1')[i % 3]) for i in range(n)).encode()


def sete(nome, dados):
    with tempfile.TemporaryDirectory() as d:
        Path(d, nome).write_bytes(dados)
        subprocess.run(['7z', 'a', '-bd', 'x.7z', nome], cwd=d, stdout=subprocess.DEVNULL, check=True)
        return Path(d, 'x.7z').read_bytes()


class Sites:
    def __init__(self):
        me = self
        self.pedidos, self.arquivos = [], {}
        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):pass
            def do_GET(self):
                me.pedidos.append(self.path)
                b = me.arquivos.get(self.path)
                self.send_response(200 if b is not None else 404)
                self.send_header('Content-Length', str(len(b or b'')))
                self.end_headers()
                try:self.wfile.write(b or b'')
                except OSError:pass
        self.s = ThreadingHTTPServer(('127.0.0.1', 0), H)
        self.url = 'http://127.0.0.1:%d' % self.s.server_port
        threading.Thread(target=self.s.serve_forever, daemon=True).start()
        a = self.arquivos
        linha = '<tr><td class="name">%s</td><td class="gamenum">%d</td><td class="link"><a href="games-by-month/%s.bare.[%d].pgn.7z">%.2f MB</a></td><td class="link"><a href="games-by-month-commented/%s.commented.[%d].pgn.7z">9.99 MB</a></td></tr>'
        meses = [('2026-10', 300), ('2026-11', 400), ('2026-12', 500)]
        a['/ccrl/4040/games.html'] = ('<a href="CCRL-4040.[1200].pgn.7z">487.00 MB</a>' + ''.join(linha % (m, n, m, n, .1, m, n) for m, n in meses)).encode()
        for m, n in meses:a['/ccrl/4040/games-by-month/%s.bare.%%5B%d%%5D.pgn.7z' % (m, n)] = sete('x.pgn', pgn(n, lambda i, m=m: m + '-%02d' % (i % 28 + 1)))
        a['/cegt/downloads.htm'] = b"""<tr><td><b>update</b></td><td><center>PGN</center></td><td><center>2025/05/16</center></td><td>0.01 MB</td><td><b>200</b></td>
<td><center><a href="http://www.cegt.net/downloads/40_4/update16052025.rar"><img src="x"></a></center></td></tr><tr><td>PGN</td><td><center>2025/06/06</center></td><td>0.02 MB</td><td><b>150</b></td><td><center><a href="http://www.cegt.net/downloads/40_4/update06062025.rar"></a></td></tr>"""
        # Não há como criar um rar aqui: o conteúdo é 7z. Quem manda é o conteúdo, não o nome.
        for nome, n in (('16052025', 200), ('06062025', 150)):a['/cegt/update%s.rar' % nome] = sete('u.pgn', pgn(n, lambda i, k=nome: '2025-0%s-0%d' % (k[3], i % 6 + 1)))
        z = io.BytesIO()
        with zipfile.ZipFile(z, 'w') as f:
            f.writestr('leia.txt', 'nada')
            f.writestr('a.pgn', pgn(40, lambda i: '2020-01-01').rstrip())
            f.writestr('frc.pgn', pgn(9, lambda i: '2021-01-01', '[Variant "fischerandom"]\n'))
            f.writestr('b.pgn', pgn(50, lambda i: '2022-01-01'))
        z = z.getvalue()
        a['/tcec.zip'] = z
        a['/tcec/'] = json.dumps(dict(published_at='2026-06-07T17:30:01Z', assets=[dict(name='TCEC-everything-compact.zip', size=len(z), digest='sha256:' + hashlib.sha256(z).hexdigest(), browser_download_url=self.url + '/tcec.zip')])).encode()
        fen = '[SetUp "1"]\n[FEN "rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2"]\n'
        for k in (0, 2):
            dia = (date.today() - timedelta(k)).strftime('%y-%m-%d')
            testes = ['%s/t%d%d/t%d%d.pgn.gz' % (dia, k, j, k, j) for j in range(3)]
            a['/fishtest/api/datasets/official-stockfish/fishtest_pgns/tree/main/%s?recursive=true' % dia] = json.dumps([dict(type='directory', path=dia + '/t')] + [dict(type='file', size=999999, path=t) for t in testes] + [dict(type='file', size=9, path=dia + '/t/t.json')]).encode()
            for t in testes:
                texto = pgn(1000, lambda i: '2026-12-01', fen).replace(b'1. e4 e5 2. Nf3 Nc6 3. Bb5 a6', b'2. Nf3 Nc6 3. Bb5 a6').replace(b'1. e4 e5 2. f4', b'2. f4').replace(b'1. d4 d5 2. c4 e6 3. Nc3 Nf6', b'2. d4 exd4').replace(b'1. e4 c5 2. Nf3', b'2. Nf3')
                a['/fishtest/datasets/official-stockfish/fishtest_pgns/resolve/main/' + t] = gzip.compress(texto.replace(b'd6 3. d4 cxd4', b'd6 3. d4 exd4').replace(b'"A ', b'"' + t[-9:-7].encode() + b' '))


@unittest.skipUnless(shutil.which('7z'), 'sem o 7z para montar os arquivos de teste')
class Maquinas(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.s = Sites()
        os.environ.update(GAMBITO_DADOS=self.d.name, GAMBITO_MAQUINAS=self.s.url)

    def tearDown(self):
        self.s.s.shutdown()
        self.s.s.server_close()
        self.d.cleanup()
        for k in ('GAMBITO_DADOS', 'GAMBITO_MAQUINAS'):os.environ.pop(k, None)

    def rodar(self, fonte, limite=None):
        r = subprocess.run([sys.executable, '-B', str(RAIZ / 'maquinas.py'), 'baixar', fonte, json.dumps(limite)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.stderr, '')
        sobra = [f.name for f in Path(self.d.name).rglob('*') if 'baixando' in f.name or 'parcial' in f.name]
        self.assertEqual(sobra, [])
        return json.loads(r.stdout.splitlines()[-1])

    def ler(self, fonte):
        import bases
        from contextlib import closing
        with closing(bases.abrir(bases.caminho('maquinas-' + fonte))) as con:
            return con.execute('SELECT count(*),min(data),max(data) FROM partidas').fetchone(), bases.sobre('maquinas-' + fonte)

    def test_ccrl_por_quantidade_data_e_espaco(self):
        self.assertEqual(self.rodar('ccrl40', dict(tipo='partidas', valor=600))['novas'], 600)
        (n, menor, maior), s = self.ler('ccrl40')
        # As 500 de dezembro e as 100 mais novas de novembro. Outubro nem é baixado.
        self.assertEqual((n, menor[:7], maior), (600, '2026.11', '2026.12.28'))
        self.assertGreaterEqual(menor, '2026.11.21')
        self.assertFalse(any('2026-10' in p for p in self.s.pedidos))
        self.assertEqual((s['grupo'], s['total'], json.loads(s['limite'])), ('maquinas', '600', dict(tipo='partidas', valor=600)))
        # Refazer com outro limite troca a base, não soma.
        self.rodar('ccrl40', dict(tipo='desde', valor='2026-12-10'))
        (n, menor, _), _ = self.ler('ccrl40')
        self.assertEqual(menor, '2026.12.10')
        self.assertLess(n, 500)
        self.rodar('ccrl40', dict(tipo='mb', valor=1))
        self.assertEqual(self.ler('ccrl40')[0][0], 454)

    def test_cegt_tcec_e_fishtest(self):
        import bases
        self.assertEqual(self.rodar('cegt', dict(tipo='partidas', valor=200))['novas'], 200)
        self.assertEqual(self.ler('cegt')[0][0], 200)
        r = self.rodar('tcec')
        self.assertEqual((r['novas'], r['ignoradas']), (90, 9), 'os dois arquivos do zip entram, sem o xadrez 960')
        self.assertEqual(self.rodar('fishtest', dict(tipo='partidas', valor=1000))['novas'], 1000)
        testes = sorted({p for p in self.s.pedidos if 'resolve' in p})
        self.assertEqual(len(testes), 4, 'um punhado de cada teste')
        # Cada grupo do explorador vê só o que é dele.
        fen = 'rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2'
        soma = lambda b: sum(l['n'] for l in bases.posicao(b, fen)['lances'])
        self.assertEqual((soma('todas'), soma('minhas')), (0, 0))
        self.assertEqual(soma('maquinas'), soma('maquinas-cegt') + soma('maquinas-tcec'))
        self.assertGreater(soma('maquinas-fishtest'), 0)

    def test_so_a_contagem(self):
        import bases, maquinas
        from unittest.mock import patch
        self.rodar('ccrl40', dict(tipo='partidas', valor=600))
        completa = bases.posicao('maquinas', bases.INICIAL)['lances']
        with patch.object(maquinas, 'TETO', 500), patch.object(maquinas, 'avisar'), patch.object(bases, 'avisar'):maquinas.tarefa_baixar('ccrl40', json.dumps(dict(tipo='partidas', valor=600)))
        r = bases.posicao('maquinas', bases.INICIAL)
        self.assertEqual((r['lances'], r['partidas']), (completa, []))
        b = bases.lista()[0]
        self.assertEqual((b['contagem'], b['total']), (True, 600))

    def test_o_que_da_errado_nao_estraga_a_base(self):
        self.rodar('tcec')
        antes = self.ler('tcec')
        self.s.arquivos['/tcec.zip'] = b'PK\x03\x04estragado'
        self.assertIn('incompleto', self.rodar('tcec')['erro'])
        self.s.arquivos['/tcec/'] = b'{"published_at":"2026-01-01","assets":[]}'
        self.assertIn('mudou', self.rodar('tcec')['erro'])
        self.assertEqual(self.ler('tcec'), antes)
        for ruim in (dict(tipo='partidas', valor=5), dict(tipo='mb', valor='9'), dict(tipo='desde', valor='2026-13-40'), dict(tipo='outro')):self.assertIn('erro', self.rodar('ccrl40', ruim))
        self.assertIn('erro', self.rodar('fishtest', dict(tipo='tudo')))

    def test_arquivo_7z_da_pessoa(self):
        import bases
        f = Path(self.d.name, 'minha.7z')
        f.write_bytes(sete('m.pgn', pgn(30, lambda i: '2026-01-01')))
        a, _ = bases.descompactar(f)
        with a:self.assertEqual(sum(1 for _ in bases.partidas(a)), 30)


if __name__ == '__main__':unittest.main()
