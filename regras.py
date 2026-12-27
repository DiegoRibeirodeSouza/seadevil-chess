"""Regras do xadrez para o árbitro dos torneios: lances legais, notação, fim de partida.

Usa o tabuleiro 0x88 de bases.py. A página tem as próprias regras (chess.js); aqui não há navegador.
"""
from bases import B, CASA, INICIAL, K, N, NOME, P, PRETA, Q, R, RAIOS, SALTOS, atacada, montar

LETRA = '.PNBRQK'
# Casa de origem ou destino que tira o direito de roque.
PERDE = {CASA['e1']: 'KQ', CASA['h1']: 'K', CASA['a1']: 'Q', CASA['e8']: 'kq', CASA['h8']: 'k', CASA['a8']: 'q'}


class Tabuleiro:
    def __init__(self, fen=INICIAL):
        campos = (fen.split() + ['-', '-', '0', '1'][len(fen.split()) - 2:])[:6]
        self.b, self.vez, self.reis, _ = montar(fen)
        self.roque = ''.join(c for c in campos[2] if c in 'KQkq')
        self.passagem = CASA.get(campos[3])
        self.meio, self.numero = int(campos[4]), int(campos[5])
        self.vistas = [self.chave()]

    def xeque(self):return atacada(self.b, self.reis[self.vez], 1 - self.vez)

    def _pseudo(self):
        b, vez = self.b, self.vez
        cor = vez * PRETA
        passo, casa_dupla, ultima = (-16, 6, 0) if vez else (16, 1, 7)
        for de in CASA.values():
            p = b[de]
            if not p or p >> 3 != vez:continue
            tipo = p & 7
            if tipo == P:
                para = de + passo
                destinos = []
                if not b[para]:
                    destinos.append(para)
                    if de >> 4 == casa_dupla and not b[para + passo]:destinos.append(para + passo)
                for x in (para - 1, para + 1):
                    if not x & 0x88 and (b[x] and b[x] >> 3 != vez or x == self.passagem and not b[x]):destinos.append(x)
                for x in destinos:
                    if x >> 4 == ultima:
                        for promo in (Q, R, B, N):yield de, x, promo
                    else:yield de, x, 0
            elif tipo in (N, K):
                for x in SALTOS[tipo, de]:
                    if not b[x] or b[x] >> 3 != vez:yield de, x, 0
                if tipo == K and de == CASA['e8' if vez else 'e1'] and not atacada(b, de, 1 - vez):
                    for lado, torre, vazias, por in (('kK'[not vez], de + 3, (de + 1, de + 2), de + 1), ('qQ'[not vez], de - 4, (de - 1, de - 2, de - 3), de - 1)):
                        if lado in self.roque and b[torre] == R | cor and not any(b[x] for x in vazias) and not atacada(b, por, 1 - vez):yield de, de + 2 * (por - de), 0
            else:
                for raio in RAIOS[tipo, de]:
                    for x in raio:
                        if not b[x]:yield de, x, 0
                        else:
                            if b[x] >> 3 != vez:yield de, x, 0
                            break

    def _mover(self, lance):
        """Move as peças e devolve o que é preciso para desfazer."""
        b, (de, para, promo) = self.b, lance
        antes = [(de, b[de]), (para, b[para])]
        p = b[de]
        if p & 7 == P and para == self.passagem and not b[para]:
            v = para + (16 if self.vez else -16)
            antes.append((v, b[v]))
            b[v] = 0
        if p & 7 == K:
            self.reis[self.vez] = para
            if abs(para - de) == 2:
                torre, pouso = (de + 3, de + 1) if para > de else (de - 4, de - 1)
                antes += [(torre, b[torre]), (pouso, b[pouso])]
                b[pouso], b[torre] = b[torre], 0
        b[para], b[de] = promo | p & PRETA if promo else p, 0
        return antes

    def _voltar(self, lance, antes):
        for x, p in antes:self.b[x] = p
        if self.b[lance[0]] & 7 == K:self.reis[self.vez] = lance[0]

    def legais(self):
        saida = []
        for lance in self._pseudo():
            antes = self._mover(lance)
            if not self.xeque():saida.append(lance)
            self._voltar(lance, antes)
        return saida

    def jogar(self, lance):
        de, para, _ = lance
        p, tomou = self.b[de], bool(self.b[para])
        self._mover(lance)
        for x in (de, para):self.roque = ''.join(c for c in self.roque if c not in PERDE.get(x, ''))
        self.passagem = (de + para) // 2 if p & 7 == P and abs(para - de) == 32 else None
        self.meio = 0 if tomou or p & 7 == P else self.meio + 1
        self.numero += self.vez
        self.vez = 1 - self.vez
        self.vistas.append(self.chave())

    def chave(self):
        """O que precisa ser igual para a posição contar como repetida. A tomada de passagem só conta se for possível."""
        passagem = None
        if self.passagem is not None:
            if any(self.b[de] & 7 == P and para == self.passagem and self._vale((de, para, promo)) for de, para, promo in self._pseudo()):passagem = self.passagem
        return bytes(self.b), self.vez, self.roque, passagem

    def _vale(self, lance):
        antes = self._mover(lance)
        bom = not self.xeque()
        self._voltar(lance, antes)
        return bom

    def ler(self, uci):
        """Lance em casas (e2e4, e7e8q). Devolve None se não for legal."""
        if len(uci) not in (4, 5) or uci[:2] not in CASA or uci[2:4] not in CASA:return None
        promo = {'q': Q, 'r': R, 'b': B, 'n': N}.get(uci[4:], 0 if len(uci) == 4 else None)
        lance = CASA[uci[:2]], CASA[uci[2:4]], promo
        return lance if lance in self.legais() else None

    def san(self, lance, legais=None):
        """Notação usual. Chame antes de jogar."""
        de, para, promo = lance
        tipo = self.b[de] & 7
        toma = bool(self.b[para]) or tipo == P and para == self.passagem
        if tipo == K and abs(para - de) == 2:s = 'O-O' if para > de else 'O-O-O'
        elif tipo == P:s = (NOME[de][0] + 'x' if toma else '') + NOME[para] + ('=' + LETRA[promo] if promo else '')
        else:
            outras = [x for x, y, _ in legais or self.legais() if y == para and x != de and self.b[x] == self.b[de]]
            qual = ''
            if outras:
                if all(x & 7 != de & 7 for x in outras):qual = NOME[de][0]
                elif all(x >> 4 != de >> 4 for x in outras):qual = NOME[de][1]
                else:qual = NOME[de]
            s = LETRA[tipo] + qual + ('x' if toma else '') + NOME[para]
        antes = self._mover(lance)
        self.vez = 1 - self.vez
        passagem, self.passagem = self.passagem, (de + para) // 2 if tipo == P and abs(para - de) == 32 else None
        if self.xeque():s += '+' if self.legais() else '#'
        self.vez, self.passagem = 1 - self.vez, passagem
        self._voltar(lance, antes)
        return s

    def ler_san(self, texto):
        limpo = texto.rstrip('+#!?').replace('=', '')
        legais = self.legais()
        return next((l for l in legais if self.san(l, legais).rstrip('+#').replace('=', '') == limpo), None)

    def pouco_material(self):
        resto = [(p & 7, (x + (x >> 4)) & 1) for x in CASA.values() if (p := self.b[x]) and p & 7 != K]
        return not resto or len(resto) == 1 and resto[0][0] in (N, B) or all(t == B for t, _ in resto) and len({c for _, c in resto}) == 1

    def sem_mate(self, lado):
        pecas = lambda cor: [p & 7 for p in self.b if p and p >> 3 == cor and p & 7 != K]
        minhas, outras = pecas(lado), pecas(1 - lado)
        # A dama sempre consegue desfazer o cerco de uma peça menor sozinha.
        # A torre também pode fazê-lo contra bispo, mas pode prender o próprio rei contra cavalo.
        return not minhas or minhas == [B] and outras in ([], [R], [Q]) or minhas == [N] and outras in ([], [Q])

    def fim(self):
        """(resultado, motivo) quando a partida acabou pela regra. Senão, None."""
        if not self.legais():return (('1-0' if self.vez else '0-1'), 'mate') if self.xeque() else ('1/2-1/2', 'afogamento')
        if self.pouco_material():return '1/2-1/2', 'material insuficiente'
        if self.meio >= 100:return '1/2-1/2', '50 lances'
        if self.vistas.count(self.vistas[-1]) >= 3:return '1/2-1/2', 'repetição'

    def fen(self):
        fileiras = []
        for f in range(7, -1, -1):
            s, vazio = '', 0
            for c in range(8):
                p = self.b[f * 16 + c]
                if not p:vazio += 1
                else:
                    s += (str(vazio) if vazio else '') + (LETRA[p & 7].lower() if p & PRETA else LETRA[p & 7])
                    vazio = 0
            fileiras.append(s + (str(vazio) if vazio else ''))
        return '%s %s %s %s %d %d' % ('/'.join(fileiras), 'wb'[self.vez], self.roque or '-', NOME[self.passagem] if self.passagem is not None else '-', self.meio, self.numero)


def lance_uci(lance):
    # Peça solta do crazyhouse (casa.py).
    if lance[0] < 0:return LETRA[-lance[0]] + '@' + NOME[lance[1]]
    return NOME[lance[0]] + NOME[lance[1]] + (LETRA[lance[2]].lower() if lance[2] else '')
