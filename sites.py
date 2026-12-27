"""Partidas de um jogador no Lichess e no Chess.com, aos lotes. As duas buscas são públicas: não pedem conta nem senha.

lotes() entrega (é crazyhouse?, arquivo com PGN, marcas). As marcas dizem até onde já se foi, para a próxima busca trazer
só o que falta. Sem arquivo, só há marcas a guardar; com None no lugar da variante, elas valem para as duas bases. Um pedido por vez, como os dois sites recomendam.
"""
import calendar, json, os, re, tempfile, time, urllib.error, urllib.parse
from contextlib import closing
from bases import abrir, avisar, base_de, caminho, pasta, pedir

CHESSCOM = os.environ.get('GAMBITO_CHESSCOM') or 'https://api.chess.com/pub'
LOTE = int(os.environ.get('GAMBITO_LOTE') or 1000)


def lotes(site, nome, quanto):
    return (do_lichess if site == 'Lichess' else do_chesscom)(nome, quanto)


def anotado(site, nome, casa):
    """O que a base já sabe sobre si. None se ela não existe."""
    f = caminho(base_de(site, nome, casa))
    if not f.exists():return None
    with closing(abrir(f)) as con:
        s = dict(con.execute('SELECT * FROM sobre'))
        s['primeira'] = (con.execute('SELECT min(data) FROM partidas WHERE data LIKE "____.__.__"').fetchone() or [''])[0] or ''
    return s


# --- Lichess ---
MARCO = re.compile(rb'^\[(UTCDate|UTCTime) "([\d.:]+)"\]', re.M)


def instante(data, hora='00:00:00'):
    return calendar.timegm(time.strptime(data + ' ' + hora, '%Y.%m.%d %H:%M:%S')) * 1000


def do_lichess(nome, quanto):
    import lichess
    feito = alvo = 0
    if quanto != 'novas':
        for casa, n in enumerate(lichess.quantas(nome)):
            s = anotado('Lichess', nome, casa)
            alvo += max(0, (n if quanto == 'todas' else min(int(quanto), n)) - int(s.get('total', 0) if s else 0))
    for casa in (False, True):
        s = anotado('Lichess', nome, casa)
        cota = None if quanto in ('novas', 'todas') else int(quanto)
        def baixar(maximo, **janela):
            """Guarda a resposta em disco e diz quantas partidas vieram e a hora da mais antiga."""
            nonlocal feito
            f, n, avisado, data, antiga = tempfile.TemporaryFile(dir=pasta()), 0, 0, b'', None
            try:
                with lichess.partidas(nome, maximo, casa, **janela) as r:
                    for linha in r:
                        f.write(linha)
                        m = linha[:4] == b'[UTC' and MARCO.match(linha)
                        if not m:continue
                        if m[1] == b'UTCDate':data = m[2]
                        else:
                            n, feito = n + 1, feito + 1
                            quando = instante(data.decode(), m[2].decode())
                            antiga = min(antiga or quando, quando)
                            if time.monotonic() - avisado > .3:
                                avisado = time.monotonic()
                                avisar(fase='Baixando crazyhouse' if casa else 'Baixando partidas', feito=feito, total=max(feito, alvo) if alvo else 0, unidade='partidas' if alvo else '')
            except BaseException:
                f.close()
                raise
            f.seek(0)
            return f, n, antiga
        if s and s.get('ultima', '').strip():
            # Primeiro as novas, da última guardada para cá.
            ultima = s['ultima'].split()
            f, n, _ = baixar(None, desde=instante(ultima[0], ultima[1] if len(ultima) > 1 else '00:00:00') + 1000)
            if n:yield casa, f, {}
            else:f.close()
            if cota is not None:cota = max(0, cota - int(s.get('total', 0)) - n)
            if quanto == 'novas' or s.get('completa') or cota == 0:continue
            # Depois as antigas, a partir da mais velha que a base tem. Na mesma data, as repetidas são descartadas ao gravar.
            ate = int(s['desde']) if s.get('desde') else instante(s['primeira']) + 86400000 if s['primeira'] else None
        else:ate = None
        while True:
            pedidas = min(LOTE, cota) if cota else LOTE
            f, n, antiga = baixar(pedidas, ate=ate)
            fim = n < pedidas
            if not n:
                f.close()
                yield casa, None, {'completa': '1'}
                break
            # Se um lote inteiro coube no mesmo segundo, anda um segundo: não pode pedir a mesma coisa para sempre.
            ate = antiga + 999 if ate is None or antiga + 999 < ate else antiga - 1
            yield casa, f, {'desde': str(ate), **({'completa': '1'} if fim else {})}
            if cota:
                cota -= n
                if cota <= 0:break
            if fim:break


# --- Chess.com ---
def do_chesscom(nome, quanto):
    """O site entrega um arquivo por mês, com tudo misturado: xadrez comum, crazyhouse e o que o Seadevil não guarda."""
    with pedir('%s/player/%s/games/archives' % (CHESSCOM, urllib.parse.quote(nome.lower()))) as r:meses = [u.split('/games/')[-1] for u in json.load(r)['archives']]
    meses = sorted((m for m in meses if re.fullmatch(r'\d{4}/\d\d', m)), reverse=True)
    prontos = set()
    velhas = [s for s in (anotado('Chess.com', nome, casa) for casa in (False, True)) if s]
    for s in velhas:prontos |= set(s.get('meses', '').split())
    cota = None if quanto in ('novas', 'todas') else int(quanto)
    # O que já está guardado conta. O último mês é sempre conferido.
    if cota:cota = max(1, cota - sum(int(s.get('total', 0)) for s in velhas))
    # As novas estão do último mês pronto em diante. Um mês que já acabou não muda mais.
    if quanto == 'novas' and velhas:
        piso = max(prontos) if prontos else min((s['primeira'][:7].replace('.', '/') for s in velhas if s['primeira']), default='')
        meses = [m for m in meses if m >= piso]
    faltam = [m for m in meses if m not in prontos]
    hoje = time.strftime('%Y/%m', time.gmtime())
    for i, mes in enumerate(faltam):
        avisar(fase='Baixando do Chess.com', feito=i, total=len(faltam), unidade='meses')
        for tentativa in range(3):
            try:
                with pedir('%s/player/%s/games/%s' % (CHESSCOM, urllib.parse.quote(nome.lower()), mes), prazo=60) as r:jogos = json.load(r)['games']
                break
            except urllib.error.HTTPError as e:
                # Pedidos demais: o site pede uma pausa.
                if e.code != 429 or tentativa == 2:raise
                time.sleep(20)
        for casa in (False, True):
            f = tempfile.TemporaryFile(dir=pasta())
            for j in jogos:
                if j.get('pgn') and (j.get('rules') == 'crazyhouse' if casa else j.get('rules') == 'chess'):
                    f.write(j['pgn'].strip().encode() + b'\n\n')
                    if cota:cota -= 1
            if f.tell():
                f.seek(0)
                yield casa, f, {}
            else:f.close()
        # Só depois de gravadas as duas variantes o mês está pronto.
        if mes < hoje:
            prontos.add(mes)
            yield None, None, {'meses': ' '.join(sorted(prontos))}
        if cota is not None and cota <= 0:return
    if quanto != 'novas':yield None, None, {'completa': '1'}
