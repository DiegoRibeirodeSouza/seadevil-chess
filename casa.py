"""Regras do crazyhouse para o que roda fora da página: importar partidas, examinar erros e arbitrar torneios.

Parte do tabuleiro de regras.py. Muda o que a variante muda: a peça tomada vai para o bolso de quem tomou, o peão promovido
volta a valer peão, e soltar uma peça é um lance. Uma peça solta sai da casa -tipo, que não existe no tabuleiro.
"""
import random, re
from bases import CASA, K, MEIOS_LANCES, NOME, P, PRETA, SOLTA, TIPO, VEZ_PRETA, Z
from regras import LETRA, PERDE, Tabuleiro

INICIAL = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR[] w KQkq - 0 1'
_sorte = random.Random(20261224)
# Uma chave para cada quantidade de cada peça em cada bolso.
ZB = [[[_sorte.getrandbits(62) for _ in range(33)] for _ in range(6)] for _ in range(2)]
LANCE = re.compile(r'([KQRBN]?)([a-h]?)([1-8]?)x?([a-h][1-8])([QRBN]?)')
TIPOS = {**TIPO, 'P': P, '': P}


def normal(fen):
    """FEN com o bolso entre colchetes. O Lichess e o Chess.com o escrevem como nona fileira, que pode estar vazia."""
    mesa, *resto = fen.split()
    if '[' not in mesa:
        fileiras = mesa.split('/')
        mesa = '/'.join(fileiras[:8]) + '[' + (fileiras[8].replace('-', '') if len(fileiras) > 8 else '') + ']'
    return ' '.join([mesa, *resto])


class TabuleiroCasa(Tabuleiro):
    def __init__(self, fen=INICIAL):
        m = re.fullmatch(r'([^\[]+)\[([pnbrqPNBRQ]{0,62})\](.*)', normal(fen))
        if not m:raise ValueError('FEN')
        self.bolso, self.feitas = [[0] * 6, [0] * 6], set()
        for c in m[2]:self.bolso[c.islower()][TIPOS[c.upper()]] += 1
        for y, fileira in enumerate(m[1].split('/')):
            x = 16 * (7 - y)
            for s in fileira:
                if s == '~':self.feitas.add(x - 1)
                else:x += int(s) if s.isdigit() else 1
        super().__init__(m[1].replace('~', '') + m[3])

    def _pseudo(self):
        yield from super()._pseudo()
        yield from self._soltas(range(P, K))

    def _soltas(self, tipos):
        for tipo in tipos:
            if self.bolso[self.vez][tipo]:
                for x in CASA.values():
                    if not self.b[x] and (tipo != P or 0 < x >> 4 < 7):yield -tipo, x, 0

    def _mover(self, lance):
        de, para, _ = lance
        if de > -1:return super()._mover(lance)
        self.b[para] = -de | self.vez * PRETA
        return [(para, 0)]

    def _voltar(self, lance, antes):
        if lance[0] > -1:return super()._voltar(lance, antes)
        self.b[lance[1]] = 0

    def jogar(self, lance, contar=True):
        """Com contar=False não guarda a posição para a regra da repetição: serve para só percorrer uma partida."""
        de, para, promo = lance
        meu = self.bolso[self.vez]
        solta = de < 0
        if solta:
            meu[-de] -= 1
            self._mover(lance)
            self.passagem = None
            self.meio += 1
        else:
            p, casa = self.b[de], para
            if p & 7 == P and para == self.passagem and not self.b[para]:casa = para + (16 if self.vez else -16)
            tomada = self.b[casa]
            if tomada:meu[P if casa in self.feitas else tomada & 7] += 1
            self.feitas.discard(casa)
            if de in self.feitas or promo:self.feitas.add(para)
            self.feitas.discard(de)
            self._mover(lance)
            for x in (de, para):self.roque = ''.join(c for c in self.roque if c not in PERDE.get(x, ''))
            self.passagem = (de + para) // 2 if p & 7 == P and abs(para - de) == 32 else None
            self.meio = 0 if tomada or p & 7 == P else self.meio + 1
        self.numero += self.vez
        self.vez = 1 - self.vez
        if contar:self.vistas.append(self.chave())

    def chave(self):return super().chave(), *map(tuple, self.bolso), frozenset(self.feitas)

    def achar(self, san):
        """O lance escrito em notação comum, sem montar a lista inteira de lances legais. None se não houver."""
        s = san.rstrip('+#!?').replace('=', '')
        if '@' in s:
            tipo, para = TIPOS.get(s[:s.index('@')]), CASA.get(s[s.index('@') + 1:])
            lista = [(-tipo, para, 0)] if tipo and tipo != K and para is not None and self.bolso[self.vez][tipo] and not self.b[para] and (tipo != P or 0 < para >> 4 < 7) else []
        elif s in ('O-O', 'O-O-O'):
            rei = self.reis[self.vez]
            lista = [l for l in super()._pseudo() if l[0] == rei and l[1] == rei + (2 if s == 'O-O' else -2)]
        else:
            m = LANCE.fullmatch(s)
            if not m:return None
            peca, para, promo = TIPOS[m[1]] | self.vez * PRETA, CASA[m[4]], TIPO.get(m[5], 0)
            lista = [l for l in super()._pseudo() if l[1] == para and l[2] == promo and self.b[l[0]] == peca
                     and (not m[2] or l[0] & 7 == ord(m[2]) - 97) and (not m[3] or l[0] >> 4 == int(m[3]) - 1)]
        lista = [l for l in lista if self._vale(l)]
        return lista[0] if len(lista) == 1 else None

    def ler(self, uci):
        if uci[1:2] != '@':return super().ler(uci)
        lance = -TIPOS.get(uci[0], 0), CASA.get(uci[2:]), 0
        return lance if lance in self.legais() else None

    def ler_san(self, texto):return self.achar(texto)

    def san(self, lance, legais=None):
        if lance[0] > -1:return super().san(lance, legais)
        s = LETRA[-lance[0]] + '@' + NOME[lance[1]]
        antes = self._mover(lance)
        self.vez = 1 - self.vez
        passagem, self.passagem = self.passagem, None
        if self.xeque():s += '+' if self.legais() else '#'
        self.vez, self.passagem = 1 - self.vez, passagem
        self._voltar(lance, antes)
        return s

    def sem_mate(self, lado):return False

    def fim(self):
        """Como no Lichess: sem regra dos 50 lances e sem empate por falta de material."""
        if not self.legais():return (('1-0' if self.vez else '0-1'), 'mate') if self.xeque() else ('1/2-1/2', 'afogamento')
        if self.vistas.count(self.vistas[-1]) >= 3:return '1/2-1/2', 'repetição'

    def fen(self):
        mesa, resto = super().fen().split(' ', 1)
        if self.feitas:
            fileiras = []
            for y, fileira in enumerate(mesa.split('/')):
                x, s = 16 * (7 - y), ''
                for c in fileira:
                    s += c + ('~' if not c.isdigit() and x in self.feitas else '')
                    x += int(c) if c.isdigit() else 1
                fileiras.append(s)
            mesa = '/'.join(fileiras)
        guarda = lambda lado: ''.join(LETRA[t] * self.bolso[lado][t] for t in (5, 4, 3, 2, 1))
        return mesa + '[' + guarda(0) + guarda(1).lower() + '] ' + resto

    def numero_da_posicao(self):
        """Para a tabela de posições: peças, bolsos e a vez. Como no xadrez comum, ignora roque e tomada de passagem."""
        n = VEZ_PRETA if self.vez else 0
        for x in CASA.values():
            if self.b[x]:n ^= Z[self.b[x]][x]
        for lado in (0, 1):
            for tipo in range(P, K):n ^= ZB[lado][tipo][self.bolso[lado][tipo]]
        return n


def chave(fen):return TabuleiroCasa(fen).numero_da_posicao()


def passos(lances, fen=INICIAL):
    """Percorre a partida: entrega o tabuleiro antes de cada lance e o lance. Lance impossível levanta ValueError."""
    t = TabuleiroCasa(fen)
    for san in lances:
        l = t.achar(san)
        if not l:raise ValueError(san)
        yield t, l
        t.jogar(l, False)


def seguir(lances, fen=INICIAL, limite=MEIOS_LANCES):
    """O mesmo que bases.seguir: lista de (chave antes do lance, lance em número)."""
    return [(t.numero_da_posicao(), (SOLTA | -de << 14 if de < 0 else de | promo << 14) | para << 7) for t, (de, para, promo) in passos(lances[:limite], fen)]
