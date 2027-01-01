#!/usr/bin/env python3
"""Bases de partidas do Seadevil: importa PGN e responde o que foi jogado em cada posição.

Cada base é um arquivo SQLite. A importação roda em outro processo (python3 bases.py ...),
para não disputar tempo com a análise. Só usa a biblioteca padrão do Python.
"""
import hashlib, http.client, json, os, random, re, shutil, sqlite3, subprocess, sys, tempfile, time, unicodedata, urllib.request, zipfile, zlib
from contextlib import closing
from pathlib import Path
from versao import VERSAO

AGENTE = 'Seadevil-Chess/' + VERSAO + ' (estudo pessoal de xadrez)'
OFICIAL = os.environ.get('GAMBITO_BASES') or 'https://database.lichess.org/broadcast/'
MEIOS_LANCES = 40
INICIAL = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'


def pasta():
    d = Path(os.environ.get('GAMBITO_DADOS') or Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local/share') / 'gambito')
    d.mkdir(parents=True, exist_ok=True, mode=0o700)
    return d


# --- Reprodução rápida dos lances. Casas em 0x88: coluna + 16 * fileira. ---
P, N, B, R, Q, K, PRETA = 1, 2, 3, 4, 5, 6, 8
TIPO = dict(N=N, B=B, R=R, Q=Q, K=K)
CASA = {'abcdefgh'[c] + str(f + 1): c + 16 * f for c in range(8) for f in range(8)}
NOME = {v: k for k, v in CASA.items()}
DIAGONAIS, RETAS = (15, 17, -15, -17), (1, -1, 16, -16)


def _raios(casa, direcoes):
    saida = []
    for d in direcoes:
        r, x = [], casa + d
        while not x & 0x88:
            r.append(x)
            x += d
        if r:saida.append(tuple(r))
    return tuple(saida)


RAIOS = {}
for _c in CASA.values():
    RAIOS[B, _c], RAIOS[R, _c] = _raios(_c, DIAGONAIS), _raios(_c, RETAS)
    RAIOS[Q, _c] = RAIOS[B, _c] + RAIOS[R, _c]
SALTOS = {(t, c): tuple(c + d for d in ds if not (c + d) & 0x88) for c in CASA.values()
          for t, ds in ((N, (14, 18, 31, 33, -14, -18, -31, -33)), (K, DIAGONAIS + RETAS))}
_sorte = random.Random(20261223)
Z = [[_sorte.getrandbits(62) for _ in range(128)] for _ in range(16)]
VEZ_PRETA = _sorte.getrandbits(62)


def montar(fen):
    """Tabuleiro, lado da vez, reis e chave. A chave ignora roque e en passant."""
    campos = fen.split()
    b, reis, chave = [0] * 128, [None, None], 0
    for i, fileira in enumerate(campos[0].split('/')):
        x = 16 * (7 - i)
        for s in fileira:
            if s.isdigit():x += int(s)
            else:
                p = (P if s in 'pP' else TIPO[s.upper()]) | (PRETA if s.islower() else 0)
                if x & 0x88:raise ValueError('FEN')
                b[x] = p
                chave ^= Z[p][x]
                if p & 7 == K:reis[p >> 3] = x
                x += 1
    vez = int(campos[1] == 'b')
    if None in reis:raise ValueError('FEN')
    return b, vez, reis, chave ^ (VEZ_PRETA if vez else 0)


def atacada(b, casa, por):
    cor = por * PRETA
    for x in SALTOS[N, casa]:
        if b[x] == N | cor:return True
    for x in SALTOS[K, casa]:
        if b[x] == K | cor:return True
    for x in ((casa - 15, casa - 17) if not por else (casa + 15, casa + 17)):
        if not x & 0x88 and b[x] == P | cor:return True
    for tipo in (B, R):
        for raio in RAIOS[tipo, casa]:
            for x in raio:
                if b[x]:
                    if b[x] in (tipo | cor, Q | cor):return True
                    break
    return False


def seguir(lances, fen=INICIAL, limite=MEIOS_LANCES):
    """Lista de (chave antes do lance, lance em número). Lance impossível levanta ValueError."""
    b, vez, reis, chave = montar(fen)
    saida = []
    for san in lances[:limite]:
        cor, s = vez * PRETA, san.rstrip('+#')
        antes = chave
        if s[0] == 'O':
            de = reis[vez]
            fundo = 112 * vez
            if de != fundo + 4:raise ValueError(san)
            torre, para, pouso = (fundo + 7, fundo + 6, fundo + 5) if s == 'O-O' else (fundo, fundo + 2, fundo + 3)
            if b[torre] != R | cor:raise ValueError(san)
            b[de] = b[torre] = 0
            b[para], b[pouso] = K | cor, R | cor
            reis[vez] = para
            chave ^= Z[K | cor][de] ^ Z[K | cor][para] ^ Z[R | cor][torre] ^ Z[R | cor][pouso]
            promo = 0
        else:
            promo = 0
            if s[-1] in 'QRBN':
                promo = TIPO[s[-1]]
                s = s[:-1].rstrip('=')
            para = CASA[s[-2:]]
            if s[0] in TIPO:
                tipo = TIPO[s[0]]
                peca, resto = tipo | cor, s[1:-2].replace('x', '')
                if tipo in (N, K):achadas = [x for x in SALTOS[tipo, para] if b[x] == peca]
                else:
                    achadas = []
                    for raio in RAIOS[tipo, para]:
                        for x in raio:
                            if b[x]:
                                if b[x] == peca:achadas.append(x)
                                break
                for r in resto:
                    achadas = [x for x in achadas if (x >> 4 == int(r) - 1 if r.isdigit() else x & 7 == ord(r) - 97)]
                if len(achadas) > 1:
                    # A peça cravada não conta, por isso o PGN não a distingue.
                    livres = []
                    for x in achadas:
                        tomada = b[para]
                        b[x], b[para] = 0, peca
                        if not atacada(b, reis[vez], 1 - vez):livres.append(x)
                        b[x], b[para] = peca, tomada
                    achadas = livres
                if len(achadas) != 1:raise ValueError(san)
                de = achadas[0]
            else:
                peca, passo = P | cor, -16 if vez else 16
                if 'x' in s or len(s) > 2:
                    de = (para - passo & 0x70) + ord(s[0]) - 97
                    if not b[para]:
                        # En passant.
                        vitima = para - passo
                        if b[vitima] != P | (PRETA - cor):raise ValueError(san)
                        chave ^= Z[b[vitima]][vitima]
                        b[vitima] = 0
                else:de = para - passo if b[para - passo] else para - 2 * passo
                if de & 0x88 or b[de] != peca:raise ValueError(san)
            if b[para]:
                if b[para] >> 3 == vez:raise ValueError(san)
                chave ^= Z[b[para]][para]
            nova = promo | cor if promo else peca
            b[de], b[para] = 0, nova
            if peca & 7 == K:reis[vez] = para
            chave ^= Z[peca][de] ^ Z[nova][para]
        chave ^= VEZ_PRETA
        vez = 1 - vez
        saida.append((antes, de | para << 7 | promo << 14))
    return saida


# Marca, no número do lance, a peça que sai do bolso no crazyhouse.
SOLTA = 1 << 17


def uci(n):
    if n & SOLTA:return '.PNBRQ'[n >> 14 & 7] + '@' + NOME[n >> 7 & 127]
    return NOME[n & 127] + NOME[n >> 7 & 127] + ('..nbrq'[n >> 14] if n >> 14 else '')


# --- Leitura de PGN ---
ETIQUETA = re.compile(rb'^\[(\w+)\s+"(.*)"\]\s*$')
SAN = re.compile(r'O-O-O|O-O|[KQRBN][a-h]?[1-8]?x?[a-h][1-8]|[a-h](?:x[a-h])?[1-8](?:=?[QRBN])?')
SAN_CASA = re.compile(r'[PNBRQ]?@[a-h][1-8]|' + SAN.pattern)
CRAZY = 'crazyhouse'
RESULTADO = {'1-0': 0, '1/2-1/2': 1, '0-1': 2}


def partidas(arquivo):
    """Separa as partidas sem carregar o arquivo inteiro. Devolve (etiquetas, texto dos lances)."""
    etiquetas, corpo = {}, []
    for linha in arquivo:
        m = linha[:1] == b'[' and ETIQUETA.match(linha)
        if m:
            if corpo:
                yield etiquetas, texto(b''.join(corpo))
                etiquetas, corpo = {}, []
            etiquetas[m[1].decode()] = texto(m[2]).replace('\\"', '"').replace('\\\\', '\\')
        elif corpo or linha.strip():corpo.append(linha)
    if corpo:yield etiquetas, texto(b''.join(corpo))


def texto(b):
    b = b.removeprefix(b'\xef\xbb\xbf')
    try:return b.decode()
    except UnicodeDecodeError:return b.decode('latin-1')


def variante(etiquetas):
    """'' para o xadrez comum, 'crazyhouse', ou None para o que o Seadevil não guarda."""
    v = etiquetas.get('Variant', 'Standard')
    return '' if v in ('Standard', 'From Position', 'Chess') else CRAZY if v.lower() == CRAZY else None


def lances(corpo, busca=SAN):
    if '{' in corpo:corpo = re.sub(r'\{[^}]*\}', ' ', corpo)
    if ';' in corpo:corpo = re.sub(r';[^\n]*', ' ', corpo)
    while '(' in corpo:
        menor = re.sub(r'\([^()]*\)', ' ', corpo)
        if menor == corpo:break
        corpo = menor
    if '0-0' in corpo:corpo = corpo.replace('0-0-0', 'O-O-O').replace('0-0', 'O-O')
    return busca.findall(corpo)


def simples(s):
    """Minúsculas, sem acento, para a busca."""
    return ''.join(c for c in unicodedata.normalize('NFKD', s.lower()) if not unicodedata.combining(c))


def inteira(tags, corpo):
    return ''.join('[%s "%s"]\n' % (k, v.replace('\\', '\\\\').replace('"', '\\"')) for k, v in tags.items()) + '\n' + corpo.strip()


# --- Base ---
ESQUEMA = '''
CREATE TABLE IF NOT EXISTS sobre(chave TEXT PRIMARY KEY, valor TEXT);
CREATE TABLE IF NOT EXISTS partidas(id INTEGER PRIMARY KEY, brancas TEXT, pretas TEXT, elo INTEGER, info TEXT, data TEXT,
  res INTEGER, busca TEXT, origem TEXT UNIQUE, pgn BLOB);
CREATE TABLE IF NOT EXISTS posicoes(chave INTEGER, lance INTEGER, partida INTEGER, res INTEGER,
  PRIMARY KEY(chave, lance, partida)) WITHOUT ROWID;
'''
CONTAGENS = 'CREATE TABLE IF NOT EXISTS contagens(chave INTEGER, lance INTEGER, res INTEGER, n INTEGER, PRIMARY KEY(chave, lance, res)) WITHOUT ROWID'


def abrir(caminho, novo=False):
    if not novo and not Path(caminho).is_file():raise ValueError('Base não encontrada.')
    con = sqlite3.connect(caminho, timeout=10)
    con.execute('PRAGMA cache_size=-20000')
    if novo:
        # O arquivo é provisório: se a luz cair no meio, ele é descartado.
        con.execute('PRAGMA synchronous=OFF')
        con.executescript(ESQUEMA)
    return con


def endereco(tags):
    """O que identifica a partida no site de onde veio, para a mesma não entrar duas vezes."""
    if tags.get('GameId'):return tags['GameId']
    m = re.match(r'https://www\.chess\.com/(?:live/|daily/)?game/(?:live/|daily/)?([\w-]+)', tags.get('Link', ''))
    if m:return 'chesscom-' + m[1]
    site = tags.get('GameURL') or tags.get('Site') or ''
    return site.rsplit('/', 1)[-1] if re.match(r'https://lichess\.org/.*\w{8}$', site) else None


def juntar(con):
    """Soma as posições soltas de uma base que só guarda a contagem. O que apareceu uma vez só não ajuda ninguém a escolher um lance."""
    con.execute(CONTAGENS)
    con.execute('INSERT INTO contagens SELECT chave,lance,res,count(*) FROM soltas GROUP BY chave,lance,res HAVING count(*)>1')
    con.execute('DROP TABLE soltas')
    con.commit()
    con.execute('VACUUM')


def importar(con, arquivo, avisar=lambda n: None, outras=None, identidade=None, contar=False, repetida=None):
    """Grava as partidas do arquivo que são da variante da base. Devolve (novas, ignoradas).
    repetida diz se a partida já está em outra base e deve ficar de fora.
    outras recebe o texto das que são da outra variante que o Seadevil guarda. Com contar, ficam só as posições, para juntar no fim."""
    minha = (con.execute('SELECT valor FROM sobre WHERE chave="variante"').fetchone() or [''])[0]
    if minha:import casa
    cur = con.cursor()
    if contar:cur.execute('CREATE TABLE IF NOT EXISTS soltas(chave INTEGER, lance INTEGER, res INTEGER)')
    cur.execute('CREATE TEMP TABLE novas(chave INTEGER, lance INTEGER, partida INTEGER, res INTEGER)')
    novas = ignoradas = 0
    ultimo = ''
    lote = []
    for tags, corpo in partidas(arquivo):
        dela = variante(tags)
        if dela is not None and dela != minha and outras:
            outras(inteira(tags, corpo) + '\n\n')
            continue
        lista = lances(corpo, SAN_CASA if minha else SAN) if dela == minha else None
        fen = tags.get('FEN')
        if not lista:
            ignoradas += 1
            continue
        try:passos = casa.seguir(lista, fen or casa.INICIAL) if minha else seguir(lista, fen or INICIAL)
        except (ValueError, KeyError, IndexError):
            ignoradas += 1
            continue
        if repetida and not fen and repetida(con, tags, lista, passos):continue
        res = RESULTADO.get(tags.get('Result'), 3)
        if contar:
            lote += [(c, l, res) for c, l in passos]
            novas += 1
            if not novas % 500:
                cur.executemany('INSERT INTO soltas VALUES(?,?,?)', lote)
                lote.clear()
                avisar(novas)
            continue
        elo = max((int(tags[k]) for k in ('WhiteElo', 'BlackElo') if tags.get(k, '').isdigit()), default=0)
        data = (tags.get('UTCDate') or tags.get('Date') or '').replace('.??', '').replace('????', '')
        brancas, pretas = tags.get('White', '?'), tags.get('Black', '?')
        info = ' · '.join(x for x in (tags.get('Event', ''), tags.get('ECO', '')) if x and x != '?')
        origem, pgn = identidade(tags, corpo) if identidade else endereco(tags), inteira(tags, corpo)
        cur.execute('INSERT OR IGNORE INTO partidas(brancas,pretas,elo,info,data,res,busca,origem,pgn) VALUES(?,?,?,?,?,?,?,?,?)',
                    (brancas, pretas, elo, info, data, res, simples(' '.join((brancas, pretas, info, data, tags.get('Opening', '')))),
                     origem, zlib.compress(pgn.encode(), 6)))
        if not cur.rowcount:continue
        ultimo = max(ultimo, data + ' ' + tags.get('UTCTime', ''))
        lote += [(c, l, cur.lastrowid, res) for c, l in passos]
        novas += 1
        if not novas % 500:
            cur.executemany('INSERT INTO novas VALUES(?,?,?,?)', lote)
            lote.clear()
            avisar(novas)
    cur.executemany('INSERT INTO soltas VALUES(?,?,?)' if contar else 'INSERT INTO novas VALUES(?,?,?,?)', lote)
    avisar(novas)
    # Em ordem de chave a gravação é bem mais rápida e o arquivo fica menor.
    cur.execute('INSERT OR IGNORE INTO posicoes SELECT * FROM novas ORDER BY chave, lance, partida')
    cur.execute('DROP TABLE novas')
    total = cur.execute('SELECT count(*) FROM partidas').fetchone()[0]
    cur.execute('INSERT OR REPLACE INTO sobre VALUES("total",?)', (str(total),))
    if ultimo.strip():
        antigo = cur.execute('SELECT valor FROM sobre WHERE chave="ultima"').fetchone()
        cur.execute('INSERT OR REPLACE INTO sobre VALUES("ultima",?)', (max(ultimo, antigo[0] if antigo else ''),))
    con.commit()
    return novas, ignoradas


def caminho(ident):
    if not re.fullmatch(r'[a-z0-9_-]{1,80}', ident or ''):raise ValueError('Base inválida.')
    return pasta() / 'bases' / (ident + '.sqlite')


def lista(estrita=False):
    d = pasta() / 'bases'
    saida = []
    for f in sorted(d.glob('*.sqlite')) if d.is_dir() else []:
        try:
            with closing(abrir(f)) as con:s = dict(con.execute('SELECT * FROM sobre'))
        except sqlite3.Error as e:
            # Ocupada é passageiro: quem faz a cópia de segurança tenta de novo depois. Estragada, fica de fora.
            if estrita and getattr(e, 'sqlite_errorcode', 0) & 255 in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):raise
            continue
        saida.append(dict(id=f.stem, nome=s.get('nome', f.stem), total=int(s.get('total', 0)), tamanho=f.stat().st_size,
                          jogador=s.get('jogador', ''), licenca=s.get('licenca', ''), variante=s.get('variante', ''), site=s.get('site', 'Lichess' if f.stem.startswith('lichess-') else ''),
                          completa=bool(s.get('completa')), grupo=s.get('grupo', ''), fonte=s.get('fonte', ''), limite=json.loads(s.get('limite') or 'null'), baixada=s.get('baixada', ''), contagem=bool(s.get('contagem'))))
    return saida


def sobre(ident):
    with closing(abrir(caminho(ident))) as con:return dict(con.execute('SELECT * FROM sobre'))


def escolhidas(ident, qual=''):
    """As bases a consultar. Uma posição de crazyhouse só faz sentido nas bases da variante, e vice-versa."""
    # 'todas' são as de gente. As de máquinas ficam à parte, e o Fishtest, que testa aberturas tortas de propósito, só entra se for pedido.
    grupo = dict(todas=lambda b: not b['grupo'], minhas=lambda b: b['jogador'], maquinas=lambda b: b['grupo'] and b['fonte'] != 'fishtest').get(ident, lambda b: b['id'] == ident)
    return [b['id'] for b in lista() if b['variante'] == qual and grupo(b)]


def chave_da(fen):
    if '[' not in fen:return montar(fen)[3]
    import casa
    return casa.chave(fen)


def posicao(ident, fen):
    """Lances jogados nesta posição, com resultados, e as partidas de maior rating."""
    chave = chave_da(fen)
    soma, melhores = {}, []
    for b in escolhidas(ident, CRAZY if '[' in fen else ''):
        with closing(abrir(caminho(b))) as con:
            for lance, res, n in con.execute('SELECT lance, res, count(*) FROM posicoes WHERE chave=? GROUP BY lance, res', (chave,)):
                soma.setdefault(lance, [0, 0, 0, 0])[res] += n
            if con.execute('SELECT 1 FROM sobre WHERE chave="contagem"').fetchone():
                for lance, res, n in con.execute('SELECT lance, res, n FROM contagens WHERE chave=?', (chave,)):soma.setdefault(lance, [0, 0, 0, 0])[res] += n
            melhores += [resumo(b, r) for r in con.execute(
                'SELECT id,brancas,pretas,elo,info,data,res FROM partidas WHERE id IN (SELECT partida FROM posicoes WHERE chave=?) ORDER BY elo DESC LIMIT 12', (chave,))]
    melhores.sort(key=lambda x: -x['elo'])
    return dict(lances=[dict(uci=uci(l), b=v[0], e=v[1], p=v[2], n=sum(v)) for l, v in sorted(soma.items(), key=lambda x: -sum(x[1]))],
                partidas=melhores[:12])


def resumo(base, r):
    return dict(base=base, id=r[0], brancas=r[1], pretas=r[2], elo=r[3], info=r[4], data=r[5], res=r[6])


FILTROS = {'brancas': 'r.cor="w"', 'pretas': 'r.cor="b"', 'vitorias': 'r.ponto=1', 'empates': 'r.ponto=0.5', 'derrotas': 'r.ponto=0', 'graves': 'r.graves>0', 'tempo': 'r.fim="tempo" AND r.ponto=0',
           **{k: 'r.ritmo="%s"' % k for k in ('bullet', 'blitz', 'rapida', 'classica', 'correspondencia')}}


def procurar(ident, busca='', fen=None, pular=0, filtros=(), abertura=''):
    filtro, valores = [], []
    for palavra in simples(busca).split()[:8]:
        filtro.append("busca LIKE ? ESCAPE '\\'")
        valores.append('%' + re.sub(r'([%_\\])', r'\\\1', palavra) + '%')
    if fen:
        filtro.append('id IN (SELECT partida FROM posicoes WHERE chave=?)')
        valores.append(chave_da(fen))
    with closing(abrir(caminho(ident))) as con:
        if con.execute('SELECT 1 FROM sobre WHERE chave="jogador" AND valor<>""').fetchone():
            # Partidas de uma pessoa: vêm da mais nova à mais antiga, com cor, ritmo e precisão.
            import diagnostico
            diagnostico.preparar(con)
            filtro += [FILTROS[f] for f in filtros]
            if abertura:
                # O álbum junta numa abertura as que só mudam no complemento (Aceito, Recusado): vêm separadas por |.
                nomes = abertura.split('|')
                filtro.append('(' + ' OR '.join(['r.abertura=? OR substr(r.abertura,1,?)=?'] * len(nomes)) + ')')
                for nome in nomes:valores += [nome, len(nome) + 3, nome + ' · ']
            onde = ' FROM partidas p LEFT JOIN resumos r ON r.partida=p.id' + (' WHERE ' + ' AND '.join(filtro) if filtro else '')
            total = con.execute('SELECT count(*)' + onde, valores).fetchone()[0]
            linhas = con.execute('SELECT id,brancas,pretas,p.elo,info,data,res,r.cor,r.ponto,r.ritmo,r.tempo,r.abertura,r.precisao,r.fim,r.rival' + onde + ' ORDER BY data DESC,r.hora DESC,id LIMIT 60 OFFSET ?', valores + [int(pular)])
            extras = ('cor', 'ponto', 'ritmo', 'tempo', 'abertura', 'precisao', 'fim', 'rival')
            return dict(total=total, partidas=[{**resumo(ident, r), **dict(zip(extras, r[7:]))} for r in linhas])
        onde = ' WHERE ' + ' AND '.join(filtro) if filtro else ''
        total = con.execute('SELECT count(*) FROM partidas' + onde, valores).fetchone()[0]
        linhas = con.execute('SELECT id,brancas,pretas,elo,info,data,res FROM partidas' + onde + ' ORDER BY elo DESC, id LIMIT 60 OFFSET ?', valores + [int(pular)])
        return dict(total=total, partidas=[resumo(ident, r) for r in linhas])


def partida(ident, numero):
    with closing(abrir(caminho(ident))) as con:
        r = con.execute('SELECT pgn FROM partidas WHERE id=?', (int(numero),)).fetchone()
        s = dict(con.execute('SELECT * FROM sobre'))
    if not r:raise ValueError('Partida não encontrada.')
    return dict(pgn=zlib.decompress(r[0]).decode(), jogador=s.get('jogador', ''))


def excluir(ident):
    caminho(ident).unlink()
    # As duas bases de um jogador do Chess.com vêm dos mesmos meses. Sem uma delas, os meses precisam ser lidos de novo.
    irma = ident.replace('chesscomzh-', 'chesscom-', 1) if ident.startswith('chesscomzh-') else ident.replace('chesscom-', 'chesscomzh-', 1)
    if irma != ident and caminho(irma).exists():
        with closing(abrir(caminho(irma))) as con, con:con.execute('DELETE FROM sobre WHERE chave IN ("meses","completa")')


# --- Internet ---
def pedir(url, cabecalhos=None, dados=None, metodo=None, prazo=20):
    return urllib.request.urlopen(urllib.request.Request(url, dados, {'User-Agent': AGENTE, **(cabecalhos or {})}, method=metodo), timeout=prazo)


def catalogo():
    """Meses das transmissões oficiais do Lichess, do mais novo ao mais antigo."""
    with pedir(OFICIAL + 'counts.txt') as r:contagem = dict(l.split() for l in r.read().decode().splitlines() if l.strip())
    tenho = {b['id'] for b in lista()}
    saida = []
    for nome, n in sorted(contagem.items(), reverse=True):
        m = re.fullmatch(r'lichess_db_broadcast_(\d{4}-\d\d)\.pgn\.zst', nome)
        if m:saida.append(dict(mes=m[1], total=int(n), tenho='torneios-' + m[1] in tenho))
    return saida


class SemPartidas(ValueError):pass


# --- Tarefas longas, em processo próprio. Uma linha JSON por aviso. ---
def avisar(**k):
    print(json.dumps(k), flush=True)


def descompactar(f):
    """Abre .pgn, .pgn.zst, .pgn.gz, .zip, .7z ou .rar pelo conteúdo, não pelo nome. Devolve (arquivo, conferência)."""
    with open(f, 'rb') as a:inicio = a.read(4)
    # O zstd pode começar por um bloco de aviso, sem dados: é assim que o Lichess grava os torneios desde que passou ao pzstd.
    if inicio == b'\x28\xb5\x2f\xfd' or inicio[1:] == b'\x2a\x4d\x18' and inicio[0] >> 4 == 5:
        try:
            from compression import zstd
            return zstd.open(f, 'rb'), lambda: None
        except ImportError:pass
        exe = shutil.which('zstd')
        if not exe:raise ValueError('Falta o programa zstd. Instale com: sudo apt install zstd')
        proc = subprocess.Popen([exe, '-dcq', str(f)], stdout=subprocess.PIPE)
        def conferir():
            if proc.wait():raise ValueError('Arquivo compactado com defeito.')
        return proc.stdout, conferir
    if inicio[:2] == b'\x1f\x8b':
        import gzip
        return gzip.open(f, 'rb'), lambda: None
    if inicio in (b'7z\xbc\xaf', b'Rar!'):
        import pacotes
        return pacotes.linhas(f), lambda: None
    if inicio == b'PK\x03\x04':
        z = zipfile.ZipFile(f)
        nome = next((n for n in z.namelist() if n.lower().endswith('.pgn')), None)
        if not nome:raise ValueError('O arquivo compactado não tem PGN.')
        return z.open(nome), lambda: None
    return open(f, 'rb'), lambda: None


def criar(ident, arquivo, sobre, conferir=lambda: None, **mais):
    novas, ignoradas = gravar(ident, arquivo, sobre, conferir, **mais)
    avisar(fim=True, base=ident, novas=novas, ignoradas=ignoradas)


def gravar(ident, arquivo, sobre, conferir=lambda: None, outras=None, ja=0, **mais):
    """Publica uma base nova por inteiro ou atualiza a existente em uma transação. Devolve (novas, ignoradas)."""
    destino = caminho(ident)
    destino.parent.mkdir(exist_ok=True)
    provisorio = destino.with_suffix('.parcial')
    provisorio.unlink(missing_ok=True)
    progresso = lambda n: avisar(fase='Preparando partidas', feito=ja + n, total=0)
    if destino.exists():
        # Receba tudo antes de escrever. Trocar o arquivo inteiro perderia os cartões revistos durante o download.
        with tempfile.TemporaryFile(dir=destino.parent) as lote:
            lote.writelines(arquivo)
            conferir()
            lote.seek(0)
            with closing(abrir(destino)) as con:
                con.executemany('INSERT OR REPLACE INTO sobre VALUES(?,?)', sobre.items())
                novas, ignoradas = importar(con, lote, progresso, outras, **mais)
        return novas, ignoradas
    try:
        with closing(abrir(provisorio, True)) as con:
            con.executemany('INSERT OR REPLACE INTO sobre VALUES(?,?)', sobre.items())
            novas, ignoradas = importar(con, arquivo, progresso, outras, **mais)
            conferir()
            total = con.execute('SELECT count(*) FROM partidas').fetchone()[0]
        if not total:raise SemPartidas('Nenhuma partida válida encontrada.')
        os.replace(provisorio, destino)
    finally:
        for f in (provisorio, Path(str(provisorio) + '-journal')):f.unlink(missing_ok=True)
    return novas, ignoradas


def tarefa_baixar(mes):
    if not re.fullmatch(r'\d{4}-\d\d', mes):raise ValueError('Mês inválido.')
    nome = 'lichess_db_broadcast_%s.pgn.zst' % mes
    with pedir(OFICIAL + 'sha256sums.txt') as r:somas = {l.split()[1]: l.split()[0] for l in r.read().decode().splitlines() if l.strip()}
    if nome not in somas:raise ValueError('Este mês não está na lista do Lichess.')
    with tempfile.TemporaryDirectory(dir=pasta(), prefix='baixando-') as d:
        f, conta, feito, avisado = Path(d, 'base'), hashlib.sha256(), 0, 0
        with pedir(OFICIAL + nome, prazo=60) as r, open(f, 'wb') as saida:
            total = int(r.headers.get('Content-Length') or 0)
            while parte := r.read(1 << 17):
                saida.write(parte)
                conta.update(parte)
                feito += len(parte)
                if time.monotonic() - avisado > .3:
                    avisado = time.monotonic()
                    avisar(fase='Baixando', feito=feito, total=total)
        if conta.hexdigest() != somas[nome]:raise ValueError('O arquivo chegou incompleto. Tente de novo.')
        meses = 'jan fev mar abr mai jun jul ago set out nov dez'.split()
        arquivo, conferir = descompactar(f)
        with arquivo:criar('torneios-' + mes, arquivo, dict(nome='Torneios · %s %s' % (meses[int(mes[5:]) - 1], mes[:4]), licenca='Transmissões do Lichess, CC BY-SA 4.0'), conferir)


def tarefa_arquivo(f, nome):
    try:
        nome = re.sub(r'(\.pgn)?(\.(zst|gz|zip|7z|rar|pgn))?$', '', Path(nome).name, flags=re.I)[:60] or 'Minha base'
        base = re.sub(r'[^a-z0-9]+', '-', simples(nome)).strip('-') or 'base'
        ident, n = base, 2
        while caminho(ident).exists() or caminho(ident + '-crazyhouse').exists():ident, n = '%s-%d' % (base, n), n + 1
        from copias import ficha
        if ficha(f):raise ValueError('Este arquivo é uma cópia completa do Seadevil. Use o menu Arquivo, Restaurar cópia completa.')
        arquivo, conferir = descompactar(f)
        # Um arquivo pode misturar xadrez comum e crazyhouse. Cada um vai para a sua base.
        with tempfile.TemporaryFile(dir=pasta()) as outras:
            novas = ignoradas = 0
            with arquivo:
                try:novas, ignoradas = gravar(ident, arquivo, dict(nome=nome), conferir, lambda t: outras.write(t.encode()))
                except SemPartidas:
                    if not outras.tell():raise
            if outras.tell():
                outras.seek(0)
                dela = ident + '-crazyhouse' if novas else ident
                try:n, i = gravar(dela, outras, dict(nome=nome + ' · Crazyhouse' if novas else nome, variante=CRAZY), ja=novas)
                except SemPartidas:
                    if not novas:raise
                    n = i = 0
                novas, ignoradas, ident = novas + n, ignoradas + i, ident if novas else dela
        avisar(fim=True, base=ident, novas=novas, ignoradas=ignoradas)
    finally:Path(f).unlink(missing_ok=True)


def base_de(site, nome, casa):
    return {'Lichess': 'lichess', 'Chess.com': 'chesscom'}[site] + ('zh-' if casa else '-') + nome.lower()


def tarefa_jogador(site, nome, quanto):
    """quanto: 'novas', 'todas' ou um número. Grava aos lotes: interromper guarda o que chegou, e pedir de novo continua dali."""
    if site not in ('Lichess', 'Chess.com') or not re.fullmatch(r'[\w-]{2,30}', nome) or not re.fullmatch(r'novas|todas|\d{1,5}', quanto):raise ValueError('Nome de usuário inválido.')
    import diagnostico, sites
    novas, falta, achou = 0, None, False
    for casa, lote, marcas in sites.lotes(site, nome, quanto):
        if lote is None:
            for f in (caminho(base_de(site, nome, c)) for c in ((False, True) if casa is None else (casa,))):
                if f.exists():
                    with closing(abrir(f)) as con, con:con.executemany('INSERT OR REPLACE INTO sobre VALUES(?,?)', marcas.items())
            continue
        ident = base_de(site, nome, casa)
        with lote:
            try:n, _ = gravar(ident, lote, dict(jogador=nome, site=site, **(dict(nome='%s · Crazyhouse' % nome, variante=CRAZY) if casa else dict(nome='Partidas de ' + nome))), ja=novas)
            except SemPartidas:continue
        novas, achou = novas + n, True
        with closing(abrir(caminho(ident))) as con:
            con.executemany('INSERT OR REPLACE INTO sobre VALUES(?,?)', marcas.items())
            # O resumo de cada partida já fica pronto. Senão, o Início demoraria a abrir com milhares delas.
            diagnostico.preparar(con)
    if not achou and not any(caminho(base_de(site, nome, casa)).exists() for casa in (False, True)):raise ValueError('Nenhuma partida encontrada para %s no %s.' % (nome, site))
    avisar(fim=True, base=base_de(site, nome, False), novas=novas)


def guardar(ident, nome, pgn, jogador=''):
    """Acrescenta uma partida curta, como as dos duelos entre motores. Com jogador, a base serve também ao treino e ao Início."""
    casa = variante(dict(re.findall(r'^\[(\w+) "([^"]*)"\]', pgn, re.M)))
    if casa:ident, nome = ident + '-' + casa, nome + ' · Crazyhouse'
    f = caminho(ident)
    f.parent.mkdir(exist_ok=True)
    with closing(abrir(f, True)) as con:
        # 'Gambito', o nome antigo do programa, é a marca das bases já gravadas. A tela não a mostra.
        con.executemany('INSERT OR IGNORE INTO sobre VALUES(?,?)', [('nome', nome), *([('variante', casa)] if casa else []), *([('jogador', jogador), ('site', 'Gambito')] if jogador else [])])
        return importar(con, pgn.encode().splitlines(True))[0]


def executar(tarefas, site):
    """Roda uma tarefa da linha de comando e transforma as falhas em aviso legível."""
    os.nice(10)
    if 'Chess.com' in sys.argv:site = 'Chess.com'
    try:tarefas[sys.argv[1]](*sys.argv[2:])
    except urllib.error.HTTPError as e:
        avisar(erro={404: 'Não encontrado no %s. Confira o nome.' % site, 429: 'O %s pediu uma pausa. Tente de novo em um minuto.' % site}.get(e.code, 'O %s respondeu com erro %d.' % (site, e.code)))
    except (ValueError, zipfile.BadZipFile) as e:avisar(erro=str(e) or 'Arquivo inválido.')
    except http.client.HTTPException:avisar(erro='A conexão com o %s caiu. O que já chegou está guardado: peça de novo para continuar.' % site)
    except sqlite3.OperationalError as e:avisar(erro='O disco está cheio.' if 'full' in str(e) else 'Falha ao gravar a base: %s' % e)
    except OSError as e:avisar(erro='O disco está cheio.' if e.errno == 28 else 'Sem conexão com o %s.' % site if isinstance(e, urllib.error.URLError) or 'timed out' in str(e) else 'Falha ao ler ou gravar: %s' % e)


if __name__ == '__main__':executar(dict(baixar=tarefa_baixar, arquivo=tarefa_arquivo, jogador=tarefa_jogador), 'Lichess')
