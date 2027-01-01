#!/usr/bin/env python3
"""Repertório de aberturas e exercícios de tática.

O que a pessoa faz fica em estudo.sqlite. Os exercícios baixados ficam em taticas.sqlite e podem ser baixados de novo.
"""
import hashlib, json, os, re, shutil, sqlite3, subprocess, tempfile, time
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from bases import MEIOS_LANCES, avisar, executar, pasta, pedir

ORIGEM = os.environ.get('GAMBITO_TATICAS') or 'https://database.lichess.org/lichess_db_puzzle.csv.zst'
# O arquivo inteiro tem 300 MB e seis milhões de exercícios em ordem aleatória. O começo dele já dá para anos.
PEDACO, QUANTOS = 22_000_000, 100_000
LANCE = re.compile(r'[a-h][1-8][a-h][1-8][qrbn]?')
FEN = re.compile(r'[kqrnbpKQRNBP1-8/]+ [wb] (?:-|[KQkq]{1,4}) (?:-|[a-h][36]) \d{1,3} \d{1,4}')
ESTUDO = '''
CREATE TABLE IF NOT EXISTS sobre(chave TEXT PRIMARY KEY, valor TEXT);
CREATE TABLE IF NOT EXISTS linhas(id INTEGER PRIMARY KEY, cor TEXT, nome TEXT, lances TEXT, UNIQUE(cor, lances));
CREATE TABLE IF NOT EXISTS cartoes(chave TEXT PRIMARY KEY, cartao TEXT);
CREATE TABLE IF NOT EXISTS feitas(id TEXT PRIMARY KEY, temas TEXT, vezes INTEGER, certo INTEGER, cartao TEXT, quando TEXT);
CREATE TABLE IF NOT EXISTS dias(dia TEXT, tipo TEXT, n INTEGER, certos INTEGER, PRIMARY KEY(dia, tipo));
CREATE TABLE IF NOT EXISTS corridas(id INTEGER PRIMARY KEY, quando TEXT, modo INTEGER, certas INTEGER, erros INTEGER, maior INTEGER, seguidas INTEGER);
CREATE TABLE IF NOT EXISTS tela(chave TEXT PRIMARY KEY, valor TEXT, versao INTEGER);
CREATE TABLE IF NOT EXISTS analises(chave TEXT PRIMARY KEY, dados TEXT, funda INTEGER, quando TEXT) WITHOUT ROWID;
'''


def abrir():
    con = sqlite3.connect(pasta() / 'estudo.sqlite', timeout=10)
    con.executescript(ESTUDO)
    # O histórico começa com as táticas feitas antes de ele existir. Das outras atividades não havia data guardada.
    if not con.execute('SELECT 1 FROM sobre WHERE chave="dias"').fetchone():
        con.execute('INSERT OR IGNORE INTO dias SELECT quando,"tatica",count(*),sum(certo) FROM feitas WHERE quando GLOB "????-??-??" GROUP BY quando')
        con.execute('INSERT OR IGNORE INTO sobre VALUES("dias","1")')
        con.commit()
    return con


# --- A análise de cada partida, para não refazer a conta toda vez que ela é aberta ---
JOGADA = re.compile(r'[a-h][1-8][a-h][1-8][qrbn]?|[PNBRQ]@[a-h][1-8]')


def da_partida(inicial, lances):
    """A mesma sequência de lances é a mesma partida, venha ela da base, de um arquivo ou do tabuleiro."""
    if not isinstance(inicial, str) or len(inicial) > 120 or not isinstance(lances, list) or not 2 <= len(lances) <= 1200 or not all(isinstance(u, str) and JOGADA.fullmatch(u) for u in lances):raise ValueError('Pedido inválido.')
    return hashlib.sha256((inicial + '|' + ' '.join(lances)).encode()).hexdigest()[:32]


def analise(inicial, lances):
    with closing(abrir()) as con:r = con.execute('SELECT dados,funda,quando FROM analises WHERE chave=?', (da_partida(inicial, lances),)).fetchone()
    return dict(json.loads(r[0]), funda=bool(r[1]), quando=r[2]) if r else {}


def guardar_analise(inicial, lances, valores, melhores, funda=False, tres=None):
    chave, n = da_partida(inicial, lances), len(lances) + 1
    if len(valores) != n or not all(isinstance(v, int) and abs(v) <= 30000 for v in valores) or len(melhores) != n or not all(isinstance(m, list) and len(m) <= 8 and all(isinstance(u, str) and JOGADA.fullmatch(u) for u in m) for m in melhores):raise ValueError('Pedido inválido.')
    quando = time.strftime('%Y-%m-%d')
    with closing(abrir()) as con:
        con.execute('INSERT OR REPLACE INTO analises VALUES(?,?,?,?)', (chave, json.dumps(dict(valores=valores, melhores=melhores, **(dict(tres=tres) if tres else {})), separators=(',', ':')), int(bool(funda)), quando))
        con.commit()
    return dict(quando=quando)


# --- O que foi feito em cada dia ---
TIPOS = {'tatica', 'corrida', 'repertorio', 'erros', 'final', 'partida', 'analise', 'coordenadas', 'encontro'}


def contar(tipo, n=1, certos=0, con=None):
    if tipo not in TIPOS or not 0 < int(n) <= 500 or not 0 <= int(certos) <= int(n):raise ValueError('Pedido inválido.')
    if con is None:
        with closing(abrir()) as con:
            contar(tipo, n, certos, con)
            con.commit()
        return
    con.execute('INSERT INTO dias VALUES(?,?,?,?) ON CONFLICT(dia,tipo) DO UPDATE SET n=n+excluded.n, certos=certos+excluded.certos', (time.strftime('%Y-%m-%d'), tipo, int(n), int(certos)))


def dias(hoje=None):
    """Os últimos seis meses e quantos dias seguidos a pessoa treinou. Hoje ainda não feito não quebra a sequência."""
    hoje = hoje or date.today()
    with closing(abrir()) as con:
        todos = [date.fromisoformat(d) for d, in con.execute('SELECT DISTINCT dia FROM dias ORDER BY dia')]
        saida = {}
        for d, tipo, n, certos in con.execute('SELECT * FROM dias WHERE dia>?', ((hoje - timedelta(190)).isoformat(),)):saida.setdefault(d, {})[tipo] = [n, certos]
        recordes = [dict(modo=r[0], certas=r[1], vezes=r[2]) for r in con.execute('SELECT modo,max(certas),count(*) FROM corridas GROUP BY modo')]
    maior = corrente = 0
    antes = None
    for d in todos:
        corrente = corrente + 1 if antes and (d - antes).days == 1 else 1
        maior, antes = max(maior, corrente), d
    return dict(dias=saida, seguidos=corrente if antes and (hoje - antes).days <= 1 else 0, maior=maior, hoje=hoje.isoformat(), corridas=recordes)


# --- Corrida: táticas cada vez mais difíceis, contra o relógio ---
def corrida():
    if not baixadas().is_file():raise ValueError('Baixe os exercícios de tática primeiro.')
    escolhidas, usadas = [], set()
    with closing(sqlite3.connect(baixadas(), timeout=10)) as t:
        # A mesma subida para todo mundo: é o que torna um recorde comparável com o outro.
        for k in range(110):
            alvo = 700 + k * 21
            for folga in (25, 120, 4000):
                r = next((i for i, in t.execute('SELECT id FROM temas WHERE tema="" AND nota BETWEEN ? AND ? ORDER BY random() LIMIT 40', (alvo - folga, alvo + folga)) if i not in usadas), None)
                if r:break
            if not r:break
            usadas.add(r)
            i, fen, lances, nota = t.execute('SELECT id,fen,lances,nota FROM taticas WHERE id=?', (r,)).fetchone()
            escolhidas.append(dict(id=i, fen=fen, lances=lances.split(), nota=nota))
    return dict(taticas=sorted(escolhidas, key=lambda x: x['nota']))


def corrida_fim(modo, certas, erros, maior, seguidas):
    valores = [int(v) for v in (modo, certas, erros, maior, seguidas)]
    if valores[0] not in (0, 3, 5) or not all(0 <= v <= 4000 for v in valores):raise ValueError('Pedido inválido.')
    with closing(abrir()) as con:
        antes = con.execute('SELECT max(certas) FROM corridas WHERE modo=?', (valores[0],)).fetchone()[0]
        con.execute('INSERT INTO corridas(quando,modo,certas,erros,maior,seguidas) VALUES(?,?,?,?,?,?)', (time.strftime('%Y-%m-%d %H:%M'), *valores))
        if valores[1] + valores[2]:contar('corrida', valores[1] + valores[2], valores[1], con)
        con.commit()
        ultimas = [dict(quando=q, certas=c) for q, c in con.execute('SELECT quando,certas FROM corridas WHERE modo=? ORDER BY id DESC LIMIT 12', (valores[0],))]
    return dict(recorde=antes or 0, novo=valores[1] > (antes or 0), ultimas=ultimas[::-1])


# --- Estudos salvos, preferências e progresso, que a tela lê ao abrir ---
DA_TELA = {'caderno', 'cfg', 'lib', 'recent', 'solved', 'finais'}


def da_tela():
    with closing(abrir()) as con:
        return {k: [v, t] for k, t, v in con.execute('SELECT chave,valor,versao FROM tela') if k in DA_TELA}


def guardar_tela(chave, texto, versao):
    """Grava se ninguém mudou o valor desde a leitura. Senão devolve o que está no disco, para a tela juntar os dois."""
    if chave not in DA_TELA:raise ValueError('Pedido inválido.')
    json.loads(texto)
    with closing(abrir()) as con:
        con.isolation_level = None
        con.execute('BEGIN IMMEDIATE')
        try:
            atual = con.execute('SELECT versao,valor FROM tela WHERE chave=?', (chave,)).fetchone() or (0, None)
            if atual[0] != versao:return {'versao': atual[0], 'valor': atual[1]}
            con.execute('INSERT INTO tela VALUES(?,?,?) ON CONFLICT(chave) DO UPDATE SET valor=excluded.valor, versao=excluded.versao', (chave, texto, versao + 1))
            return {'versao': versao + 1}
        finally:con.execute('COMMIT')


# --- Repertório ---
def repertorio():
    with closing(abrir()) as con:
        return dict(linhas=[dict(id=r[0], cor=r[1], nome=r[2], lances=r[3].split()) for r in con.execute('SELECT * FROM linhas ORDER BY cor DESC, id')],
                    cartoes={k: json.loads(v) for k, v in con.execute('SELECT * FROM cartoes')})


def trocar(tirar, linhas):
    """Põe as linhas novas no lugar das antigas, de uma vez. Os cartões das posições que continuam iguais ficam como estavam."""
    if not isinstance(tirar, list) or not 0 < len(tirar) <= 200:raise ValueError('Pedido inválido.')
    return guardar(linhas, [int(i) for i in tirar])


def guardar(linhas, tirar=()):
    if not isinstance(linhas, list) or not 0 < len(linhas) <= 200:raise ValueError('Pedido inválido.')
    with closing(abrir()) as con:
        antes = con.total_changes
        con.executemany('DELETE FROM linhas WHERE id=?', [(i,) for i in tirar])
        for l in linhas:
            lances = l['lances']
            if l['cor'] not in ('w', 'b') or not 0 < len(lances) <= MEIOS_LANCES or not all(LANCE.fullmatch(m) for m in lances):raise ValueError('Linha inválida.')
            texto = ' '.join(lances)
            # Quem já tem a linha mais longa não precisa do começo dela, e a linha mais longa substitui a curta.
            if con.execute('SELECT 1 FROM linhas WHERE cor=? AND (lances=? OR substr(lances,1,?)=?)', (l['cor'], texto, len(texto) + 1, texto + ' ')).fetchone():continue
            for numero, curta in con.execute('SELECT id,lances FROM linhas WHERE cor=?', (l['cor'],)).fetchall():
                if texto.startswith(curta + ' '):con.execute('DELETE FROM linhas WHERE id=?', (numero,))
            con.execute('INSERT INTO linhas(cor,nome,lances) VALUES(?,?,?)', (l['cor'], str(l.get('nome') or 'Linha')[:120], texto))
        con.commit()
        return con.total_changes - antes


def tirar(numero):
    with closing(abrir()) as con:
        con.execute('DELETE FROM linhas WHERE id=?', (int(numero),))
        con.commit()


def conferir_cartao(cartao):
    if not isinstance(cartao, dict) or len(texto := json.dumps(cartao)) > 1000:raise ValueError('Pedido inválido.')
    return texto


def marcar(chave, cartao, certo=False):
    if not re.fullmatch(r'[wb]\|[0-9a-z]{1,16}', str(chave)):raise ValueError('Pedido inválido.')
    with closing(abrir()) as con:
        con.execute('INSERT OR REPLACE INTO cartoes VALUES(?,?)', (chave, conferir_cartao(cartao)))
        contar('repertorio', 1, bool(certo), con)
        con.commit()


# --- Tática ---
def baixadas():
    return pasta() / 'taticas.sqlite'


def venceu(cartao, agora=None):
    """Vale o dia do computador, como em dueToday, na tela. A data gravada é universal: 22h30 no Brasil já é o dia seguinte nela."""
    agora = agora or datetime.now().astimezone()
    try:quando = datetime.fromisoformat(cartao.get('due', '').replace('Z', '+00:00'))
    except ValueError:return True
    if quando.tzinfo is None:quando = quando.replace(tzinfo=timezone.utc)
    return quando.astimezone(agora.tzinfo).date() <= agora.date()


def situacao(con=None):
    if con is None:
        with closing(abrir()) as con:return situacao(con)
    s = dict(con.execute('SELECT * FROM sobre'))
    vencidas = [r[0] for r in con.execute('SELECT id,cartao FROM feitas WHERE cartao IS NOT NULL') if venceu(json.loads(r[1]))]
    temas = {}
    for lista, certo in con.execute('SELECT temas,certo FROM feitas'):
        for t in lista.split():
            v = temas.setdefault(t, [0, 0])
            v[0] += 1
            v[1] += certo
    return dict(prontas=baixadas().is_file(), nota=round(float(s.get('nota', 1500))), feitas=con.execute('SELECT count(*) FROM feitas').fetchone()[0], rever=len(vencidas), temas=temas, vencidas=vencidas)


def proxima(tema=''):
    """Primeiro o que venceu na revisão. Depois, um exercício novo perto da nota da pessoa."""
    if not baixadas().is_file():raise ValueError('Baixe os exercícios de tática primeiro.')
    with closing(abrir()) as con, closing(sqlite3.connect(baixadas(), timeout=10)) as t:
        s = situacao(con)
        colunas = 'SELECT id,fen,lances,nota,temas FROM taticas WHERE id=?'
        achada, revisao = None, False
        if tema == 'rever' or not tema:
            for i in s['vencidas']:
                achada = t.execute(colunas, (i,)).fetchone()
                if achada:revisao = True;break
        if tema == 'rever' and not achada:raise ValueError('Nada para rever hoje.')
        if not achada:
            if tema == 'fracos':
                conhecidos = {k: v for k, v in s['temas'].items() if v[0] >= 5 and k in TEMAS}
                tema = min(conhecidos, key=lambda k: conhecidos[k][1] / conhecidos[k][0]) if conhecidos else ''
            if tema and tema not in TEMAS:raise ValueError('Tema desconhecido.')
            feitas = {r[0] for r in con.execute('SELECT id FROM feitas')}
            for folga in (60, 150, 400, 4000):
                lista = t.execute('SELECT id FROM temas WHERE tema=? AND nota BETWEEN ? AND ? ORDER BY random() LIMIT 40', (tema, s['nota'] - folga, s['nota'] + folga)).fetchall()
                livre = next((i for i, in lista if i not in feitas), None)
                if livre:
                    achada = t.execute(colunas, (livre,)).fetchone()
                    break
        if not achada:raise ValueError('Você já fez todos os exercícios deste tema.')
        r = con.execute('SELECT cartao FROM feitas WHERE id=?', (achada[0],)).fetchone()
    return dict(id=achada[0], fen=achada[1], lances=achada[2].split(), nota=achada[3], temas=achada[4].split(), revisao=revisao, tema=tema if not revisao else '',
                cartao=json.loads(r[0]) if r and r[0] else None, minha=s['nota'])


def concluir(ident, certo, cartao, corrida=False):
    """Guarda o resultado. A nota só muda na primeira vez que o exercício aparece, e nunca numa corrida."""
    certo = bool(certo)
    with closing(abrir()) as con, closing(sqlite3.connect(baixadas(), timeout=10)) as t:
        r = t.execute('SELECT nota,temas FROM taticas WHERE id=?', (str(ident),)).fetchone()
        if not r:raise ValueError('Exercício não encontrado.')
        antes = situacao(con)
        nota = float(dict(con.execute('SELECT * FROM sobre')).get('nota', 1500))
        nova = not con.execute('SELECT 1 FROM feitas WHERE id=?', (ident,)).fetchone()
        texto = conferir_cartao(cartao) if cartao else None
        hoje = time.strftime('%Y-%m-%d')
        if nova:
            esperado = 1 / (1 + 10 ** ((r[0] - nota) / 400))
            if not corrida:nota = max(400, min(3200, nota + (60 if antes['feitas'] < 10 else 32 if antes['feitas'] < 40 else 16) * (certo - esperado)))
            con.execute('INSERT OR REPLACE INTO sobre VALUES("nota",?)', (str(nota),))
            con.execute('INSERT INTO feitas VALUES(?,?,1,?,?,?)', (ident, r[1], certo, texto, hoje))
        else:con.execute('UPDATE feitas SET vezes=vezes+1,cartao=?,quando=? WHERE id=?', (texto, hoje, ident))
        if not corrida:contar('tatica', 1, certo, con)
        con.commit()
    return dict(nota=round(nota), mudou=round(nota) - antes['nota'])


TEMAS = set('''mateIn1 mateIn2 mateIn3 backRankMate fork pin skewer discoveredAttack doubleCheck hangingPiece trappedPiece capturingDefender deflection attraction
 sacrifice intermezzo quietMove defensiveMove advancedPawn promotion zugzwang kingsideAttack exposedKing opening middlegame endgame rookEndgame pawnEndgame'''.split())


def tarefa_taticas():
    exe = shutil.which('zstd')
    if not exe:raise ValueError('Falta o programa zstd. Instale com: sudo apt install zstd')
    destino, provisorio = baixadas(), pasta() / 'bases' / 'taticas.parcial'
    provisorio.parent.mkdir(exist_ok=True)
    provisorio.unlink(missing_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=pasta(), prefix='baixando-') as d:
            f, feito, avisado = Path(d, 'taticas.zst'), 0, 0
            with pedir(ORIGEM, {'Range': 'bytes=0-%d' % (PEDACO - 1)}, prazo=60) as r, open(f, 'wb') as saida:
                total = min(PEDACO, int(r.headers.get('Content-Length') or PEDACO))
                while feito < PEDACO and (parte := r.read(1 << 17)):
                    saida.write(parte)
                    feito += len(parte)
                    if time.monotonic() - avisado > .3:
                        avisado = time.monotonic()
                        avisar(fase='Baixando exercícios', feito=min(feito, total), total=total)
            if feito < total:raise ValueError('O arquivo chegou incompleto. Tente de novo.')
            # O pedaço termina no meio: o zstd avisa do corte depois de entregar tudo o que veio inteiro.
            proc = subprocess.Popen([exe, '-dcq', str(f)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            n = 0
            with closing(sqlite3.connect(provisorio)) as con:
                con.executescript('PRAGMA synchronous=OFF;CREATE TABLE taticas(id TEXT PRIMARY KEY, fen TEXT, lances TEXT, nota INTEGER, temas TEXT) WITHOUT ROWID;'
                                  'CREATE TABLE temas(tema TEXT, nota INTEGER, id TEXT, PRIMARY KEY(tema, nota, id)) WITHOUT ROWID;')
                a, b = [], []
                for linha in proc.stdout:
                    c = linha.rstrip('\n').split(',')
                    # Só os bem avaliados por quem resolveu, com nota já firme.
                    if len(c) < 9 or not linha.endswith('\n') or not c[3].isdigit() or not c[4].isdigit() or int(c[4]) > 90 or not re.fullmatch(r'\d+', c[5]) or int(c[5]) < 85 or not c[6].isdigit() or int(c[6]) < 200:continue
                    lances = c[2].split()
                    if not re.fullmatch(r'\w{4,8}', c[0]) or not FEN.fullmatch(c[1]) or len(lances) < 2 or len(lances) % 2 or not all(LANCE.fullmatch(m) for m in lances):continue
                    temas = [t for t in c[7].split() if t in TEMAS]
                    a.append((c[0], c[1], c[2], int(c[3]), ' '.join(temas)))
                    b += [(t, int(c[3]), c[0]) for t in ['', *temas]]
                    n += 1
                    if not n % 5000:
                        con.executemany('INSERT OR IGNORE INTO taticas VALUES(?,?,?,?,?)', a)
                        a.clear()
                        avisar(fase='Preparando exercícios', feito=n, total=QUANTOS, unidade='exercícios')
                    if n >= QUANTOS:break
                proc.stdout.close()
                proc.terminate()
                proc.wait()
                con.executemany('INSERT OR IGNORE INTO taticas VALUES(?,?,?,?,?)', a)
                con.executemany('INSERT OR IGNORE INTO temas VALUES(?,?,?)', sorted(b))
                con.commit()
            if n < 20:raise ValueError('O arquivo de exercícios veio com defeito. Tente de novo.')
            os.replace(provisorio, destino)
    finally:
        for f in (provisorio, Path(str(provisorio) + '-journal')):f.unlink(missing_ok=True)
    avisar(fim=True, aviso='%s exercícios de tática prontos.' % format(n, ',').replace(',', '.'))


if __name__ == '__main__':executar(dict(taticas=tarefa_taticas), 'Lichess')
