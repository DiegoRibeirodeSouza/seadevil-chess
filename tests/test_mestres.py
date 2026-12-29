"""Partidas de mestres: a lista da página, a importação e o que conta como repetida."""
import io, os, sys, tempfile, unittest, zipfile
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ));sys.path.insert(0, str(RAIZ / 'tests'))
from test_maquinas import Sites

PAGINA = '''<table><tr><td><a href="players/Fischer.zip">Fischer.pgn</a><br /><a href="players/Fischer.zip" class="view">Download</a></td><td>Robert James Fischer, 1,827 games</td></tr>
<tr><td><a href="players/Tal.zip">Tal.pgn</a></td><td>Mikhail Tal, 2 games</td></tr></table>
<table><tr><td style="x">
<a href="openings/KingsGambit.zip">KingsGambit.pgn</a><br /></td><td style="x">
King's Gambit<br />15757 games
</td><td style="x">
1.e4 e5 2.f4
</td></tr><tr><td><a href="openings/Bishops.zip">Bishops.pgn</a></td><td>
Bishop's<br />Opening<br />20629 games
</td><td>
1.e4 e5 2.<img border="0" src="sbt.gif" alt="Bishop" />c4
</td></tr></table>'''
LINHA = 'e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Be7 Re1 b5 Bb3 d6 c3 O-O h3 Nb8 d4 Nbd7 c4 c6 Nc3 Qc7 Be3 Bb7 Rc1 Rfe8 a3 Rac8 cxb5 axb5 Ba2 h6 Qd2 Bf8 Qe2 Qb8 Red1 d5 dxe5 Nxe5'.split()


def jogo(brancas, pretas, data, lances, res='1-0'):
    return '[Event "T"]\n[Date "%s"]\n[White "%s"]\n[Black "%s"]\n[Result "%s"]\n\n%s %s\n\n' % (data, brancas, pretas, res, ' '.join(('%d. ' % (i // 2 + 1) if not i % 2 else '') + l for i, l in enumerate(lances)), res)


def zipado(*jogos):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:z.writestr('x.pgn', ''.join(jogos))
    return b.getvalue()


class Mestres(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory();self.s = Sites()
        os.environ.update(GAMBITO_DADOS=self.d.name, GAMBITO_MESTRES=self.s.url + '/m/')
        import bases, mestres
        self.b, self.m, self.avisos = bases, mestres, []
        self.antigo = mestres.avisar
        mestres.avisar = lambda **k: self.avisos.append(k)
        self.s.arquivos['/m/files.html'] = PAGINA.encode('latin-1')

    def tearDown(self):
        self.m.avisar = self.antigo
        for k in ('GAMBITO_DADOS', 'GAMBITO_MESTRES'):os.environ.pop(k)
        self.s.s.shutdown();self.s.s.server_close();self.d.cleanup()

    def baixar(self, ident, *jogos):
        self.s.arquivos['/m/%s.zip' % ident] = zipado(*jogos)
        self.m.tarefa_baixar(ident)
        fim = self.avisos[-1]
        return fim['novas'], fim['repetidas']

    def test_catalogo(self):
        c = self.m.catalogo()
        self.assertEqual([(x['id'], x['nome'], x['n'], x.get('lances')) for x in c], [
            ('players/Fischer', 'Robert James Fischer', 1827, None), ('players/Tal', 'Mikhail Tal', 2, None),
            ('openings/KingsGambit', "King's Gambit", 15757, '1.e4 e5 2.f4'), ('openings/Bishops', "Bishop's Opening", 20629, '1.e4 e5 2.Bc4')])
        self.s.arquivos['/m/files.html'] = b'<html>mudou</html>'
        with self.assertRaisesRegex(ValueError, 'mudou'):self.m.catalogo()
        del self.s.arquivos['/m/files.html']
        with self.assertRaisesRegex(ValueError, 'pgnmentor.com respondeu com erro 404'):self.m.catalogo()

    def test_repetidas(self):
        """O que já está em outra base de gente fica de fora, mesmo com o nome escrito de outro jeito."""
        self.b.gravar('minha-colecao', io.BytesIO(''.join([
            jogo('Fischer, Robert J', 'Spassky, Boris V', '1972.07.11', LINHA), jogo('Tal, M', 'Botvinnik, M', '1960.??.??', LINHA[:12], '1/2-1/2')]).encode()), dict(nome='Coleção'))
        self.assertEqual(self.baixar('players/Fischer',
            jogo('Fischer, Robert James', 'Spassky, Boris Vasilievich', '1972.??.??', LINHA),        # a mesma
            jogo('Fischer, Robert James', 'Spassky, Boris Vasilievich', '1972.??.??', LINHA[:-1]),   # sem o último lance
            jogo('Fischer, Robert James', 'Larsen, Bent', '1971.??.??', LINHA[:30]),                 # nova
            jogo('Tal, Mihail', 'Smyslov, Vassily', '1964.??.??', LINHA[:12], '1/2-1/2'),            # empate curto igual, de outro ano
            jogo('Tahl, Mikhail', 'Botvinnik, Mikhail', '1960.??.??', LINHA[:12], '1/2-1/2')), (2, 3))
        self.assertEqual(self.b.sobre('mestres-pgnmentor')['total'], '2')
        # O arquivo do outro jogador traz a mesma partida: não entra duas vezes.
        self.assertEqual(self.baixar('openings/KingsGambit', jogo('Fischer, Robert James', 'Larsen, Bent', '1971.??.??', LINHA[:30]), jogo('Morphy, Paul', 'Anderssen, Adolf', '1858.??.??', LINHA[:20])), (1, 1))
        # Abandono no segundo lance: nem entra, nem conta como repetida.
        self.assertEqual(self.baixar('players/Tal', jogo('Tal, Mihail', 'X, Y', '1970.??.??', LINHA[:3]), jogo('Tal, Mihail', 'Z, W', '1970.??.??', LINHA[:25])), (1, 0))
        tenho = {x['id']: x['tenho'] and x['tenho']['novas'] for x in self.m.catalogo()}
        self.assertEqual(tenho, {'players/Fischer': 2, 'players/Tal': 1, 'openings/KingsGambit': 1, 'openings/Bishops': None})
        self.assertIn('mestres-pgnmentor', self.b.escolhidas('todas'))
        self.assertFalse([f for f in Path(self.d.name).iterdir() if f.name.startswith('baixando-')])

    def test_tudo_repetido(self):
        self.b.gravar('minha-colecao', io.BytesIO(jogo('A, B', 'C, D', '2001.01.01', LINHA).encode()), dict(nome='Coleção'))
        self.assertEqual(self.baixar('players/Tal', jogo('A, B', 'C, D', '2001.01.01', LINHA)), (0, 1))
        self.assertFalse(self.b.caminho('mestres-pgnmentor').exists())

    def test_pedido_estranho(self):
        for x in ('../x', 'players/../../x', 'events/x', 'players/'):
            with self.assertRaises(ValueError):self.m.tarefa_baixar(x)


if __name__ == '__main__':unittest.main()
