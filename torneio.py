#!/usr/bin/env python3
"""Torneio entre motores, em segundo plano. Este processo é o árbitro: confere cada lance, marca o tempo e dá o resultado.

Cada dupla joga cada abertura duas vezes, com as cores trocadas. Cada partida fica guardada ao terminar:
interromper não perde nada, e continuar refaz só a partida que estava no meio.
"""
from contextlib import closing
from pathlib import Path
import json, math, os, random, signal, sqlite3, sys, time
import bases, casa, motores, uci
from bases import INICIAL, avisar, pasta
from regras import Tabuleiro, lance_uci

ESQUEMA = '''
CREATE TABLE IF NOT EXISTS torneios(id INTEGER PRIMARY KEY AUTOINCREMENT, criado TEXT, config TEXT, aviso TEXT);
CREATE TABLE IF NOT EXISTS jogos(torneio INTEGER, n INTEGER, brancas INTEGER, pretas INTEGER, res REAL, motivo TEXT, falhou INTEGER, meios INTEGER, pgn TEXT,
  PRIMARY KEY(torneio, n)) WITHOUT ROWID;
'''
# Um núcleo e memória igual para todos: a comparação fica justa e sobra computador para a análise.
MEMORIA = 64
FOLGA = .1
FALHAS = 3


def abrir():
    con = sqlite3.connect(pasta() / 'torneios.sqlite', timeout=10)
    con.executescript(ESQUEMA)
    return con


def conferir(c):
    """Só passa adiante o que a tela pode pedir."""
    ids = [str(i) for i in c['motores']]
    if not 2 <= len(ids) <= 8 or len(set(ids)) != len(ids):raise ValueError('Escolha de dois a oito motores diferentes.')
    registro = motores.registro()
    for i in ids:motores.caminho(i)
    variante = 'crazyhouse' if c.get('variante') == 'crazyhouse' else ''
    if any(registro[i].get('variante', '') != variante for i in ids):raise ValueError('Todos os motores precisam jogar a mesma variante.')
    voltas, tipo = int(c['voltas']), c['ritmo'][0]
    if not 1 <= voltas <= 200:raise ValueError('Número de partidas inválido.')
    limites = dict(lance=[(50, 60000)], relogio=[(1000, 5400000), (0, 60000)], nos=[(100, 50000000)])
    if tipo not in limites or len(c['ritmo']) != len(limites[tipo]) + 1:raise ValueError('Ritmo inválido.')
    ritmo = [tipo]
    for v, (lo, hi) in zip(c['ritmo'][1:], limites[tipo]):
        if type(v) is not int or not lo <= v <= hi:raise ValueError('Ritmo inválido.')
        ritmo.append(v)
    # O CrazyAra pesa cada posição com calma e o Fairy-Stockfish vê milhões: contar posições não compara os dois.
    if variante and tipo == 'nos':raise ValueError('No crazyhouse, escolha um ritmo por tempo.')
    c = dict(motores=ids, nomes=[registro[i]['nome'] for i in ids], desafio=c.get('desafio') is True, voltas=voltas, ritmo=ritmo, encurtar=c.get('encurtar') is not False, refletir=c.get('refletir') is True,
             semente=random.randrange(1000), **(dict(variante=variante) if variante else {}))
    if len(tabela(c)) > 3000:raise ValueError('São partidas demais. Diminua os motores ou as partidas por dupla.')
    return c


def tabela(c):
    """Ordem das partidas: (brancas, pretas, abertura). Uma volta inteira antes da seguinte, para a classificação andar por igual."""
    n = len(c['motores'])
    duplas = [(0, j) for j in range(1, n)] if c['desafio'] else [(i, j) for i in range(n) for j in range(i + 1, n)]
    return [(a, b, c['semente'] + v) if ida else (b, a, c['semente'] + v) for v in range(c['voltas']) for a, b in duplas for ida in (True, False)]


def livro(variante=''):
    return json.loads((Path(__file__).resolve().parent / 'vendor' / ('livro-crazyhouse.json' if variante else 'livro.json')).read_text())


def criar(c):
    c = conferir(c)
    with closing(abrir()) as con, con:
        return con.execute('INSERT INTO torneios(criado,config) VALUES(?,?)', (time.strftime('%Y-%m-%d %H:%M'), json.dumps(c))).lastrowid


def excluir(i):
    with closing(abrir()) as con, con:
        con.execute('DELETE FROM jogos WHERE torneio=?', (int(i),))
        con.execute('DELETE FROM torneios WHERE id=?', (int(i),))


# --- Números ---
def elo(p):return -400 * math.log10(1 / p - 1)


def forca(v, e, d):
    """Diferença de força para os adversários e margem de 95%. Sem derrota ou sem vitória não há conta possível."""
    n = v + e + d
    if n < 2 or not (v or e) or not (d or e):return None, None
    p = (v + e / 2) / n
    if not 0 < p < 1:return None, None
    desvio = math.sqrt((v * (1 - p) ** 2 + e * (.5 - p) ** 2 + d * p ** 2) / n / n)
    # Só empates: a conta diria que não há margem nenhuma, o que seria falso.
    if not desvio:return round(elo(p)), None
    lo, hi = p - 1.96 * desvio, p + 1.96 * desvio
    if lo <= 0 or hi >= 1:return None, None
    # A transformação em Elo é assimétrica. O ± da tela precisa cobrir as duas pontas.
    centro = round(elo(p))
    return centro, math.ceil(max(centro - elo(lo), elo(hi) - centro))


def certeza(v, d):
    """Chance de o primeiro ser mesmo o melhor. Empates não ajudam a decidir."""
    return .5 if v + d == 0 else .5 * (1 + math.erf((v - d) / math.sqrt(2 * (v + d))))


def resumo(c, jogos):
    n = len(c['motores'])
    placar = [[[0, 0, 0] for _ in range(n)] for _ in range(n)]
    falhas = [0] * n
    for b, p, res, falhou in jogos:
        placar[b][p][0 if res == 1 else 1 if res == .5 else 2] += 1
        placar[p][b][2 if res == 1 else 1 if res == .5 else 0] += 1
        if falhou is not None:falhas[falhou] += 1
    linhas = []
    for i in range(n):
        v, e, d = (sum(placar[i][j][k] for j in range(n)) for k in range(3))
        f, margem = forca(v, e, d)
        linhas.append(dict(motor=i, nome=c['nomes'][i], v=v, e=e, d=d, pontos=v + e / 2, jogos=v + e + d, elo=f, margem=margem, falhas=falhas[i], contra=placar[i]))
    linhas.sort(key=lambda l: (-(l['pontos'] / l['jogos'] if l['jogos'] else 0), -l['v'], l['motor']))
    return linhas


def ver(i=None):
    """O torneio pedido, ou o mais recente, e a lista dos outros."""
    with closing(abrir()) as con:
        # O árbitro pode terminar outra partida entre a contagem e a leitura do placar.
        con.execute('BEGIN')
        lista = []
        for t, criado, cfg, aviso in con.execute('SELECT id,criado,config,aviso FROM torneios ORDER BY id DESC').fetchall():
            c = json.loads(cfg)
            lista.append(dict(id=t, criado=criado, nomes=c['nomes'], feito=con.execute('SELECT count(*) FROM jogos WHERE torneio=?', (t,)).fetchone()[0], total=len(tabela(c)), aviso=aviso or '', c=c))
        este = next((t for t in lista if t['id'] == i), None) if i else lista[0] if lista else None
        if este:
            jogos = con.execute('SELECT brancas,pretas,res,falhou,n,motivo,meios FROM jogos WHERE torneio=? ORDER BY n', (este['id'],)).fetchall()
            c = este['c']
            linhas = resumo(c, [j[:4] for j in jogos])
            a, b = linhas[0], linhas[1]
            direto = a['contra'][b['motor']]
            este = dict({k: v for k, v in este.items() if k != 'c'}, desafio=c['desafio'], variante=c.get('variante', ''), voltas=c['voltas'], ritmo=c['ritmo'], motores=c['motores'], linhas=linhas,
                        certeza=round(certeza(direto[0], direto[2]) * 100) if sum(direto) else None,
                        jogos=[dict(n=n, b=x, p=y, res=r, motivo=m, falhou=f, lances=(k + 1) // 2) for x, y, r, f, n, m, k in jogos])
    return dict(torneio=este, lista=[{k: v for k, v in t.items() if k != 'c'} for t in lista])


def partida(i, n):
    with closing(abrir()) as con:r = con.execute('SELECT pgn FROM jogos WHERE torneio=? AND n=?', (int(i), int(n))).fetchone()
    if not r:raise ValueError('Partida não encontrada.')
    return dict(pgn=r[0], jogador='')


def todas(i):
    with closing(abrir()) as con:return dict(pgn='\n\n'.join(p for p, in con.execute('SELECT pgn FROM jogos WHERE torneio=? ORDER BY n', (int(i),))))


# --- Arbitragem ---
class Mesa:
    def __init__(self, c):
        self.c, self.abertos, self.caminhos = c, {}, [motores.caminho(i) for i in c['motores']]
        self.regras, self.inicial = (casa.TabuleiroCasa, casa.INICIAL) if c.get('variante') else (Tabuleiro, INICIAL)

    def fechar(self):
        for m in self.abertos.values():m.close()
        self.abertos = {}

    def motor(self, i):
        if i not in self.abertos:self.abertos[i] = uci.Engine()
        return self.abertos[i]

    def calar(self, *quem):
        for i in quem:
            if i in self.abertos:self.abertos[i].parar_reflexao()

    def jogar(self, a, b, sans, mostrar):
        """Uma partida inteira. Devolve resultado para as brancas, motivo, quem falhou e a notação."""
        for i in [i for i in self.abertos if i not in (a, b)]:self.abertos.pop(i).close()
        t, lances, texto, notas = self.regras(), [], [], []
        for s in sans.split():
            l = t.ler_san(s)
            texto.append((s, None, None))
            lances.append(lance_uci(l))
            notas.append(None)
            t.jogar(l)
        for i in (a, b):self.motor(i).last = None
        tipo, *v = self.c['ritmo']
        relogio = [v[0] / 1000] * 2 if tipo == 'relogio' else None
        while True:
            acabou = t.fim() or self.encurtar(notas)
            if acabou:
                self.calar(a, b)
                return dict({'1-0': 1, '0-1': 0}, **{'1/2-1/2': .5})[acabou[0]], acabou[1], None, texto
            vez, quem = t.vez, (a, b)[t.vez]
            def perde(motivo):
                self.calar(a, b)
                return vez, motivo, quem, texto
            nome, pedido = self.c['nomes'][quem], {}
            if tipo == 'lance':ms = v[0]
            elif tipo == 'nos':ms, pedido = 120000, dict(limite='nodes %d' % v[0])
            else:
                ms = 100
                pedido = dict(clocks=dict(wtime=max(1, round(relogio[0] * 1000)), btime=max(1, round(relogio[1] * 1000)), winc=v[1], binc=v[1]))
            preparo = motores.preparo(self.caminhos[quem])
            preparo['ajustes'] = {**preparo['ajustes'], 'Threads': 1, 'Hash': MEMORIA}
            motor = self.motor(quem)
            # O motor abre antes do relógio: a demora de carregar a rede não é tempo de pensar.
            try:motor.pronto(self.caminhos[quem], preparo['ajustes'])
            except (OSError, RuntimeError, TimeoutError):return perde('não abriu')
            inicio = time.monotonic()
            try:r = motor.search(self.caminhos[quem], t.fen(), ms, 1, 3, self.inicial, lances, pedido.get('clocks'), lambda: False, None, limite=pedido.get('limite'), refletir=bool(self.c.get('refletir')), **preparo)
            except TimeoutError:falha = 'não respondeu a tempo'
            except (OSError, RuntimeError):falha = 'fechou no meio da partida'
            except (ValueError, IndexError):falha = 'resposta incompreensível'
            else:falha = None
            gasto = time.monotonic() - inicio
            # O prazo da busca pode vencer depois de o tempo do motor acabar.
            if relogio and gasto > relogio[vez] + FOLGA:
                self.calar(a, b)
                if t.sem_mate(1 - vez):return .5, 'tempo, sem material para dar mate', None, texto
                # Motor preso não é só lento: conta como falha, para o torneio não seguir à toa.
                return perde(falha) if falha else (vez, 'tempo', None, texto)
            if falha:return perde(falha)
            escolha = r.get('best') or ''
            l = t.ler(escolha)
            if not l:return perde('lance ilegal' + (': ' + escolha if escolha else ''))
            if relogio:
                relogio[vez] = max(0, relogio[vez] - gasto) + v[1] / 1000
            nota = r['lines'][0].get('score') if r['lines'] else None
            if nota is None:nota = r.get('nota')
            notas.append(None if nota is None else nota * (-1 if vez else 1))
            texto.append((t.san(l), notas[-1], relogio and relogio[vez]))
            lances.append(lance_uci(l))
            t.jogar(l)
            # A última nota de cada lado: cada motor vê a posição à sua maneira.
            deles = [next((n for n in reversed(notas[c::2]) if n is not None), None) for c in (0, 1)]
            mostrar(t, lances[-1], len(lances), deles, relogio)

    def encurtar(self, notas):
        """Partida decidida, segundo os dois motores, em lances seguidos."""
        if len(notas) >= 500:return '1/2-1/2', 'partida longa demais'
        if not self.c['encurtar']:return None
        seis, muitos = notas[-6:], notas[-16:]
        # No crazyhouse a vantagem muda de mãos com facilidade: só encerra quando os dois veem a partida perdida de vez.
        decide = 2000 if self.c.get('variante') else 1000
        if len(seis) == 6 and None not in seis:
            if min(seis) >= decide:return '1-0', 'vantagem decisiva'
            if max(seis) <= -decide:return '0-1', 'vantagem decisiva'
        if len(notas) >= 80 and None not in muitos and max(map(abs, muitos)) <= 8:return '1/2-1/2', 'empate combinado'


def escrever(c, numero, rodada, a, b, res, motivo, texto):
    resultado = {1: '1-0', 0: '0-1', .5: '1/2-1/2'}[res]
    tipo, *v = c['ritmo']
    ritmo = '%d/move' % v[0] if tipo == 'lance' else '%g+%g' % (v[0] / 1000, v[1] / 1000) if tipo == 'relogio' else '%d nodes' % v[0]
    cabeca = [('Event', 'Torneio entre motores %d' % numero), ('Site', 'Seadevil Chess'), ('Date', time.strftime('%Y.%m.%d')), ('Round', str(rodada)), ('White', c['nomes'][a]), ('Black', c['nomes'][b]),
              ('Result', resultado), *([('Variant', 'Crazyhouse')] if c.get('variante') else []), *([('TimeControl', '%g+%g' % (v[0] / 1000, v[1] / 1000))] if tipo == 'relogio' else []), ('Termination', motivo + ('' if tipo == 'relogio' else ' · ' + ritmo))]
    def nota(n, k):
        partes = []
        if n is not None:partes.append('[%%eval %s]' % ('#%d' % ((30001 - abs(n)) // 2 * (1 if n > 0 else -1)) if abs(n) >= 29000 else '%.2f' % (n / 100)))
        if k is not None:partes.append('[%%clk %d:%02d:%02d]' % (k // 3600, k // 60 % 60, k % 60))
        return ' { ' + ' '.join(partes) + ' }' if partes else ''
    corpo = ' '.join(('%d. ' % (i // 2 + 1) if i % 2 == 0 else '%d... ' % (i // 2 + 1) if texto[i - 1][1] is not None else '') + s + nota(n, k) for i, (s, n, k) in enumerate(texto))
    return '\n'.join('[%s "%s"]' % (k, str(x).replace('\\', '\\\\').replace('"', '\\"')) for k, x in cabeca) + '\n\n' + corpo + ' ' + resultado


def tarefa_rodar(i):
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    i = int(i)
    with closing(abrir()) as con:
        r = con.execute('SELECT config FROM torneios WHERE id=?', (i,)).fetchone()
        if not r:raise ValueError('Torneio não encontrado.')
        c = json.loads(r[0])
        # A lista instalada pode mudar entre a ida e a volta da mesma dupla.
        if 'livro' not in c:
            c['livro'] = livro(c.get('variante', ''))
            if not c['livro']:raise ValueError('Não há aberturas para o torneio.')
            con.execute('UPDATE torneios SET config=? WHERE id=?', (json.dumps(c), i))
        jogos, linhas = tabela(c), c['livro']
        feitas = {n for n, in con.execute('SELECT n FROM jogos WHERE torneio=?', (i,))}
        con.execute('UPDATE torneios SET aviso=NULL WHERE id=?', (i,))
        con.commit()
        mesa, seguidas, ultima = Mesa(c), [0] * len(c['motores']), [0]
        falada = [0]
        def contar(a, b, falhou):
            for m in (a, b):seguidas[m] = seguidas[m] + 1 if m == falhou else 0
            return max(seguidas) >= FALHAS
        # Interromper não apaga a sequência. Só a parada automática abre outra tentativa.
        for partida in con.execute('SELECT brancas,pretas,falhou FROM jogos WHERE torneio=? ORDER BY n', (i,)):
            if contar(*partida):seguidas = [0] * len(seguidas)
        try:
            for n, (a, b, k) in enumerate(jogos):
                if n in feitas:continue
                def mostrar(t, lance, meios, notas, relogio):
                    # A tela não precisa de mais do que quatro notícias por segundo.
                    if time.monotonic() - ultima[0] < .25:return
                    ultima[0] = time.monotonic()
                    falada[0], falas = uci.resumir(falada[0])
                    avisar(fase='jogando', id=i, feito=len(feitas), total=len(jogos), n=n, b=a, p=b, fen=t.fen(), lance=lance, meios=meios, notas=notas, relogio=relogio, conversa=falas)
                avisar(fase='jogando', id=i, feito=len(feitas), total=len(jogos), n=n, b=a, p=b, fen=mesa.inicial, lance='', meios=0, notas=[None, None], relogio=None)
                res, motivo, falhou, texto = mesa.jogar(a, b, linhas[k % len(linhas)], mostrar)
                pgn = escrever(c, i, n + 1, a, b, res, motivo, texto)
                con.execute('INSERT OR REPLACE INTO jogos VALUES(?,?,?,?,?,?,?,?,?)', (i, n, a, b, res, motivo, falhou, len(texto), pgn))
                con.commit()
                feitas.add(n)
                if contar(a, b, falhou):
                    aviso = '%s falhou em %d partidas seguidas (%s). O torneio parou.' % (c['nomes'][seguidas.index(max(seguidas))], FALHAS, motivo)
                    con.execute('UPDATE torneios SET aviso=? WHERE id=?', (aviso, i))
                    con.commit()
                    return avisar(erro=aviso, id=i)
        finally:mesa.fechar()
    avisar(fim=True, id=i, feito=len(jogos), total=len(jogos), aviso='Torneio encerrado.')


if __name__ == '__main__':bases.executar(dict(rodar=tarefa_rodar), 'Lichess')
