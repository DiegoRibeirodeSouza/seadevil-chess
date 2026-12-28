"""Conta e consultas do Lichess. A senha fica no site deles. Aqui só chega uma autorização, com permissão de jogar se o usuário pedir."""
import base64, hashlib, json, os, re, secrets, time, urllib.error, urllib.parse
from bases import pasta, pedir

SITE = os.environ.get('GAMBITO_LICHESS') or 'https://lichess.org'
MESTRES = os.environ.get('GAMBITO_EXPLORADOR') or 'https://explorer.lichess.org'
TABELA = os.environ.get('GAMBITO_FINAIS') or 'https://tablebase.lichess.org'
CLIENTE = 'gambito-xadrez'
COMUNS = 'ultraBullet bullet blitz rapid classical correspondence'.split()
espera = {}


def arquivo():
    return pasta() / 'conta.json'


def conta():
    try:return json.loads(arquivo().read_text())
    except (OSError, ValueError):return {}


def cabecalho():
    c = conta()
    return {'Authorization': 'Bearer ' + c['token']} if c.get('token') else {}


def entrar(volta, jogar=False):
    """Endereço da página de autorização. O segredo da troca fica só na memória deste programa."""
    verificador, estado = secrets.token_urlsafe(64), secrets.token_urlsafe(24)
    espera.clear()
    espera.update(verificador=verificador, estado=estado, volta=volta, jogar=jogar, ate=time.monotonic() + 900)
    desafio = base64.urlsafe_b64encode(hashlib.sha256(verificador.encode()).digest()).rstrip(b'=').decode()
    return SITE + '/oauth?' + urllib.parse.urlencode(dict(response_type='code', client_id=CLIENTE, redirect_uri=volta,
        code_challenge_method='S256', code_challenge=desafio, state=estado, **(dict(scope='board:play') if jogar else {})))


def voltar(consulta):
    """Recebe a volta do Lichess. Devolve ok, recusado ou falhou."""
    q = {k: v[0] for k, v in urllib.parse.parse_qs(consulta).items()}
    if not espera or time.monotonic() > espera['ate'] or not secrets.compare_digest(q.get('state', ''), espera['estado']):return 'falhou'
    pedido = dict(espera)
    espera.clear()
    if q.get('error') == 'access_denied':return 'recusado'
    if 'code' not in q:return 'falhou'
    try:
        with pedir(SITE + '/api/token', dados=urllib.parse.urlencode(dict(grant_type='authorization_code', code=q['code'],
                code_verifier=pedido['verificador'], redirect_uri=pedido['volta'], client_id=CLIENTE)).encode()) as r:
            token = json.load(r)['access_token']
        with pedir(SITE + '/api/account', {'Authorization': 'Bearer ' + token}) as r:dados = json.load(r)
    except (OSError, ValueError, KeyError):return 'falhou'
    antiga = cabecalho()
    provisorio = arquivo().with_suffix('.novo')
    with open(os.open(provisorio, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as f:
        json.dump(dict(token=token, nome=dados['username'], ratings=ratings(dados), jogar=pedido['jogar']), f)
    os.replace(provisorio, arquivo())
    # A autorização anterior não serve mais para nada.
    if antiga:
        try:pedir(SITE + '/api/token', antiga, metodo='DELETE').close()
        except OSError:pass
    return 'ok'


def ratings(dados):
    nomes = dict(bullet='Bullet', blitz='Blitz', rapid='Rápida', classical='Clássica')
    return [[nome, dados['perfs'][k]['rating']] for k, nome in nomes.items() if dados.get('perfs', {}).get(k, {}).get('games')]


def sair():
    """Cancela a autorização no Lichess e apaga a cópia local."""
    try:
        if cabecalho():pedir(SITE + '/api/token', cabecalho(), metodo='DELETE').close()
        return True
    except OSError:return False
    finally:arquivo().unlink(missing_ok=True)


def quantas(nome):
    """Quantas partidas o site conta para a pessoa: [xadrez comum, crazyhouse]. Serve só para o andamento: as amistosas ficam de fora."""
    with pedir(SITE + '/api/user/' + urllib.parse.quote(nome), cabecalho()) as r:perfs = json.load(r).get('perfs', {})
    conta = lambda nomes: sum(perfs.get(p, {}).get('games') or 0 for p in nomes)
    return conta(COMUNS), conta(['crazyhouse'])


def partidas(nome, maximo=None, casa=False, desde=None, ate=None):
    """Da mais nova à mais antiga. desde e ate em milissegundos."""
    q = dict(evals='true', clocks='true', opening='true', perfType='crazyhouse' if casa else ','.join(COMUNS))
    for k, v in (('max', maximo), ('since', desde), ('until', ate)):
        if v is not None:q[k] = v
    return pedir(SITE + '/api/games/user/' + urllib.parse.quote(nome) + '?' + urllib.parse.urlencode(q),
                 {'Accept': 'application/x-chess-pgn', **cabecalho()}, prazo=60)


NIVEIS = (0, 1000, 1200, 1400, 1600, 1800, 2000, 2200, 2500)
descanso = 0


def nuvem(fen, n):
    """A análise que o Lichess já tem pronta desta posição, se tiver. Vai sem a conta: é uma consulta pública."""
    global descanso
    if time.monotonic() < descanso:return dict(linhas=[], pausa=True)
    try:
        with pedir(SITE + '/api/cloud-eval?' + urllib.parse.urlencode(dict(fen=fen, multiPv=n)), prazo=6) as r:d = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:return dict(linhas=[])
        # São 3 mil consultas por dia. Passou disso, o motor daqui segue sozinho.
        descanso = time.monotonic() + (600 if e.code == 429 else 60)
        return dict(linhas=[], pausa=True)
    except (OSError, ValueError):
        descanso = time.monotonic() + 30
        return dict(linhas=[], pausa=True)
    # O Lichess conta sempre do lado das brancas. A tela espera do lado de quem joga.
    vez = 1 if fen.split()[1] == 'w' else -1
    nota = lambda v: v['cp'] if 'cp' in v else (30000 - 2 * abs(v['mate'])) * (1 if v['mate'] > 0 else -1)
    return dict(prof=int(d['depth']), linhas=[dict(pv=[m for m in v['moves'].split() if re.fullmatch(r'[a-h][1-8][a-h][1-8][qrbn]?', m)], score=nota(v) * vez) for v in d['pvs'] if v.get('moves') and ('cp' in v or v.get('mate'))])


def explorar(fonte, fen, niveis=()):
    if fonte not in ('masters', 'lichess'):raise ValueError('Fonte inválida.')
    if '[' in fen and fonte == 'masters':raise ValueError('Não há partidas de mestres de crazyhouse.')
    q = dict(fen=fen, moves=12, topGames=8, **(dict(variant='crazyhouse') if '[' in fen else {}))
    if fonte == 'lichess':
        q.update(recentGames=0, speeds='blitz,rapid,classical')
        niveis = [int(n) for n in niveis if int(n) in NIVEIS]
        if niveis:q['ratings'] = ','.join(map(str, niveis))
    with pedir(MESTRES + '/' + fonte + '?' + urllib.parse.urlencode(q), cabecalho()) as r:d = json.load(r)
    soma = lambda m: dict(b=m['white'], e=m['draws'], p=m['black'], n=m['white'] + m['draws'] + m['black'])
    return dict(lances=[dict(uci=m['uci'], **soma(m)) for m in d['moves']],
        partidas=[dict(base=fonte, id=j['id'], brancas=j['white']['name'], pretas=j['black']['name'],
            elo=max(j['white']['rating'], j['black']['rating']), info='', data=str(j.get('year', '')),
            res={'white': 0, 'black': 2}.get(j.get('winner'), 1)) for j in d.get('topGames', [])])


def finais(fen):
    """Tabela de finais do Lichess, exata até sete peças. A categoria de cada lance é a de quem responde."""
    if sum(c.isalpha() for c in fen.split()[0]) > 7:raise ValueError('A tabela de finais vai até sete peças.')
    with pedir(TABELA + '/standard?' + urllib.parse.urlencode(dict(fen=fen))) as r:d = json.load(r)
    return dict(categoria=d['category'], mate=d.get('dtm'), lances=[dict(uci=m['uci'], categoria=m['category'], mate=m.get('dtm')) for m in d['moves']])


def partida(fonte, ident):
    if not re.fullmatch(r'\w{8}', ident):raise ValueError('Partida inválida.')
    url = MESTRES + '/masters/pgn/' + ident if fonte == 'masters' else SITE + '/game/export/' + ident + '?evals=true&clocks=true'
    with pedir(url, {'Accept': 'application/x-chess-pgn', **cabecalho()}) as r:return dict(pgn=r.read().decode(), jogador='')
