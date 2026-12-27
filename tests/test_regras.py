"""Confere o árbitro com contagens conhecidas de lances (perft) e com casos de fim de partida."""
import sys, unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bases, casa
from regras import INICIAL, Tabuleiro, lance_uci

# Posições e totais publicados em https://www.chessprogramming.org/Perft_Results
CONTAS = [(INICIAL, 4, 197281), ('r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1', 3, 97862),
          ('8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1', 4, 43238), ('r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1', 3, 9467),
          ('rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8', 3, 62379), ('r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10', 3, 89890)]


def contar(t, n):
    if n == 1:return len(t.legais())
    total = 0
    for l in t.legais():
        guardado = t.b[:], t.vez, t.reis[:], t.roque, t.passagem, t.meio, t.numero, t.vistas
        t._mover(l)
        de, para, _ = l
        from regras import P, PERDE
        for x in (de, para):t.roque = ''.join(c for c in t.roque if c not in PERDE.get(x, ''))
        t.passagem = (de + para) // 2 if guardado[0][de] & 7 == P and abs(para - de) == 32 else None
        t.vez = 1 - t.vez
        total += contar(t, n - 1)
        t.b, t.vez, t.reis, t.roque, t.passagem, t.meio, t.numero, t.vistas = guardado
    return total


def conta(caso):return contar(Tabuleiro(caso[0]), caso[1])


def seguir(sans, fen=INICIAL):
    t = Tabuleiro(fen)
    for s in sans.split():
        l = t.ler_san(s)
        assert l, s
        assert t.san(l) == s, (t.san(l), s)
        t.jogar(l)
    return t


class Regras(unittest.TestCase):
    def test_contas(self):
        with ProcessPoolExecutor(3) as p:self.assertEqual(list(p.map(conta, CONTAS)), [c[2] for c in CONTAS])

    def test_fins(self):
        self.assertEqual(seguir('f3 e5 g4 Qh4#').fim(), ('0-1', 'mate'))
        self.assertEqual(seguir('Nf3 Nf6 Ng1 Ng8 Nf3 Nf6 Ng1').fim(), None)
        self.assertEqual(seguir('Nf3 Nf6 Ng1 Ng8 Nf3 Nf6 Ng1 Ng8').fim(), ('1/2-1/2', 'repetição'))
        self.assertEqual(Tabuleiro('7k/5Q2/6K1/8/8/8/8/8 b - - 0 1').fim(), ('1/2-1/2', 'afogamento'))
        self.assertEqual(Tabuleiro('7k/8/6K1/8/8/8/8/6N1 b - - 0 1').fim(), ('1/2-1/2', 'material insuficiente'))
        self.assertEqual(Tabuleiro('7k/8/6K1/8/8/8/8/R7 b - - 100 90').fim(), ('1/2-1/2', '50 lances'))
        # O mate vale mesmo no centésimo meio-lance.
        self.assertEqual(Tabuleiro('R6k/8/6K1/8/8/8/8/8 b - - 100 90').fim(), ('1-0', 'mate'))
        # A primeira posição permitia tomar de passagem; as outras não. São posições diferentes.
        t = seguir('d5 Kg7 Kg1 Kh7 Kh1 Kg7 Kg1 Kh7 Kh1', '8/7k/8/8/3p4/8/4P3/7K w - - 0 1') if False else seguir('e4 Kg7 Kg1 Kh7 Kh1 Kg7 Kg1 Kh7 Kh1', '8/7k/8/8/3p4/8/4P3/7K w - - 0 1')
        self.assertIsNone(t.fim())

    def test_notacao(self):
        seguir('e4 e5 Nf3 Nc6 Bb5 a6 Bxc6 dxc6 O-O f6 d4 exd4 Nxd4 c5 Ne2 Qxd1 Rxd1 Bd7 Nbc3 O-O-O')
        t = Tabuleiro('8/1P5k/8/8/8/N7/8/N3K2N w - - 0 1')
        nomes = {lance_uci(l): t.san(l) for l in t.legais()}
        self.assertEqual([nomes[x] for x in ('b7b8q', 'b7b8n', 'a1c2', 'a3c2')], ['b8=Q', 'b8=N', 'N1c2', 'N3c2'])
        self.assertIsNone(t.ler('e1e3'))
        self.assertIsNone(t.ler('b7b8'))
        seguir('e4 a6 e5 d5 exd6')
        for f in (INICIAL, 'r3k2r/8/8/3pP3/8/8/8/R3K2R w Kq d6 3 20'):self.assertEqual(Tabuleiro(f).fen(), f)


class RegrasCasa(unittest.TestCase):
    """Crazyhouse. As contagens foram conferidas com o Fairy-Stockfish, e as mesmas valem para src/casa.js em tests/casa.cjs."""
    def contar(self, fen, n):
        t = casa.TabuleiroCasa(fen)
        if n == 1:return len(t.legais())
        total = 0
        for l in t.legais():
            t = casa.TabuleiroCasa(fen)
            t.jogar(l)
            total += self.contar(t.fen(), n - 1)
        return total

    def test_contas(self):
        self.assertEqual(self.contar(casa.INICIAL, 3), 8902)
        self.assertEqual(self.contar('2k5/8/8/8/8/8/8/4K3[QRBNPqrbnp] w - - 0 1', 1), 301)

    def jogar(self, sans, fen=casa.INICIAL):
        t = casa.TabuleiroCasa(fen)
        for s in sans.split():
            l = t.achar(s)
            self.assertTrue(l, s)
            t.jogar(l)
        return t

    def test_bolso(self):
        t = self.jogar('e4 d5 exd5 Qxd5 P@e4 @e5')
        self.assertEqual(t.fen(), 'rnb1kbnr/ppp1pppp/8/3qp3/4P3/8/PPPP1PPP/RNBQKBNR[] w KQkq - 2 4')
        # Peão promovido e tomado volta a ser peão. Tomada de passagem também enche o bolso.
        t = self.jogar('b8=Q Rxb8', 'r6k/1P6/8/8/8/8/8/6K1/ w - - 0 1')
        self.assertEqual(t.fen(), '1r5k/8/8/8/8/8/8/6K1[p] w - - 0 2')
        self.assertIn('Q~', self.jogar('b8=Q', '7k/1P6/8/8/8/8/8/K7[] w - - 0 1').fen())
        self.assertEqual(self.jogar('exd6', '7k/8/8/3pP3/8/8/8/K7[] w - d6 0 1').bolso[0][1], 1)
        self.assertIsNone(casa.TabuleiroCasa('7k/8/8/8/8/8/8/K7[P] w - - 0 1').achar('P@e8'))

    def test_fins(self):
        self.assertIsNone(casa.TabuleiroCasa('7k/8/6K1/8/8/8/8/6N1[] b - - 100 90').fim())
        self.assertEqual(self.jogar('Q@g7#', '7k/8/6K1/8/8/8/8/8[Q] w - - 0 1').fim(), ('1-0', 'mate'))
        # Xeque de longe que uma peça do bolso pode tapar não é mate.
        self.assertIsNone(casa.TabuleiroCasa('6k1/5ppp/8/8/8/8/8/4R1K1[n] w - - 0 1').fim())
        self.assertIsNone(self.jogar('Re8+', '6k1/5ppp/8/8/8/8/8/4R1K1[n] w - - 0 1').fim())
        self.assertEqual(self.jogar('Re8#', '6k1/5ppp/8/8/8/8/8/4R1K1[] w - - 0 1').fim(), ('1-0', 'mate'))

    def test_importar(self):
        import diagnostico
        self.assertEqual([diagnostico.ritmo(x) for x in ('180', '180+0', '600', '1/86400')], [diagnostico.ritmo('180+0')] * 2 + [diagnostico.ritmo('600+0'), 'correspondencia'])
        self.assertEqual(bases.endereco({'Site': 'Chess.com', 'Link': 'https://www.chess.com/game/live/ab-12'}), 'chesscom-ab-12')
        self.assertEqual([bases.variante({'Variant': v}) for v in ('Standard', 'Crazyhouse', 'Chess960')], ['', 'crazyhouse', None])
        for f in ('rnb1kbnr/ppp1pppp/8/3q4/8/8/PPPP1PPP/RNBQKBNR/Pp w KQkq - 0 3', 'rnb1kbnr/ppp1pppp/8/3q4/8/8/PPPP1PPP/RNBQKBNR[Pp] w KQkq - 0 3'):
            self.assertEqual(casa.TabuleiroCasa(f).bolso, [[0, 1, 0, 0, 0, 0], [0, 1, 0, 0, 0, 0]])


if __name__ == '__main__':unittest.main()
