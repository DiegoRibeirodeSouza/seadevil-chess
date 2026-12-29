#!/usr/bin/env python3
"""Partidas entre motores, dos sites que testam motores: CCRL, CEGT, TCEC e Fishtest.

Cada fonte devolve fatias (data, partidas, bytes, endereço), lidas da página na hora, porque nomes e totais mudam.
O resto só conhece fatias. Grava apenas as partidas mais novas que cabem no limite, apaga o que baixou e
troca a base antiga de uma vez: atualizar é refazer com as fatias de hoje.
"""
import hashlib, json, os, re, shutil, sqlite3, sys, tempfile, time, zlib
from contextlib import closing
from datetime import date, timedelta
from itertools import islice
from pathlib import Path
from urllib.parse import quote, urljoin
import bases
from bases import avisar, caminho, pasta

PORTAS = dict(ccrl='https://computerchess.org.uk/', cegt='http://www.cegt.net/downloads/40_4/', tcec='https://api.github.com/repos/TCEC-Chess/tcecgames/releases/latest', fishtest='https://huggingface.co/')
FONTES = {
    'ccrl40': dict(nome='CCRL 40/15', site='computerchess.org.uk', padrao=50000, nota='Centenas de motores, em ritmo longo. A melhor para estudar aberturas.'),
    'ccrlblitz': dict(nome='CCRL Blitz', site='computerchess.org.uk', padrao=10000, nota='Os mesmos testadores, em ritmo rápido.'),
    'cegt': dict(nome='CEGT Blitz', site='cegt.net', padrao=10000, nota='Outro grupo de testadores. A última atualização publicada é de 2025.'),
    'tcec': dict(nome='TCEC', site='tcec-chess.com', padrao=0, nota='O campeonato dos motores mais fortes, em máquinas grandes. Todas as temporadas.'),
    'fishtest': dict(nome='Fishtest', site='tests.stockfishchess.org', padrao=10000, nota='Testes do Stockfish contra ele mesmo. As aberturas são desequilibradas de propósito: no explorador, fica separada das outras.'),
}
# Espaço medido por partida guardada inteira, com as posições dos 20 primeiros lances. Acima do teto, só a contagem.
POR_PARTIDA, POR_CONTAGEM, TETO = 2200, 100, 500000
POR_TESTE = 300


def endereco(porta):
    """Nos testes, um servidor local ocupa o lugar dos sites."""
    falso = os.environ.get('GAMBITO_MAQUINAS')
    return falso + '/' + porta + '/' if falso else PORTAS[porta]


def pagina(url):
    with bases.pedir(url, prazo=40) as r:return r.read(20 << 20).decode('latin-1')


# --- Fontes ---
def ccrl(lista, tudo):
    raiz = urljoin(endereco('ccrl'), lista + '/')
    html = pagina(raiz + 'games.html')
    def megas(resto):
        m = re.search(r'([\d.]+) MB', resto)
        return int(float(m[1]) * 1e6) if m else 0
    if tudo:
        m = re.search(r'href="(CCRL-\d+\.\[(\d+)\]\.pgn\.7z)">([^<]*</a>[^<]*)', html)
        if m:return [dict(data=date.today().isoformat(), n=int(m[2]), bytes=megas(m[3]), url=raiz + quote(m[1]))]
    achados = re.findall(r'href="(games-by-month/(\d{4}-\d\d)\.bare\.\[(\d+)\]\.pgn\.7z)">([^<]*)', html)
    return [dict(data=mes + '-31', n=int(n), bytes=megas(resto), url=raiz + quote(nome)) for nome, mes, n, resto in achados]


def cegt(tudo):
    raiz = endereco('cegt')
    html = re.sub(r'<(?!a\b)[^>]*>', ' ', pagina(raiz + 'downloads.htm'))
    achados = re.findall(r'(\d{4})/(\d\d)/(\d\d)\s+([\d.]+)\s*MB\s+(\d+)\s+<a href="(?:[^"]*/)?([\w.-]+\.(?:rar|zip|7z))"', html)
    # O site só atende sem criptografia. O arquivo é lido como texto de partidas e nada dele é executado.
    return [dict(data='-'.join((a, m, d)), n=int(n), bytes=int(float(mb) * 1e6), url=raiz + nome) for a, m, d, mb, n, nome in achados]


def tcec(tudo):
    with bases.pedir(endereco('tcec'), {'Accept': 'application/vnd.github+json'}, prazo=40) as r:d = json.load(r)
    a = next((a for a in d['assets'] if a['name'] == 'TCEC-everything-compact.zip'), None)
    if not a:return []
    return [dict(data=d['published_at'][:10], n=0, bytes=a['size'], url=a['browser_download_url'], soma=(a.get('digest') or '').removeprefix('sha256:'))]


def fishtest(quantos, desde=''):
    """Um teste tem milhares de partidas entre as mesmas duas versões. De cada um dos mais recentes vem só um punhado."""
    raiz, saida, dia, vazios = endereco('fishtest'), [], date.today(), 0
    while len(saida) < quantos and vazios < 30 and dia.isoformat() >= desde:
        try:
            with bases.pedir(raiz + 'api/datasets/official-stockfish/fishtest_pgns/tree/main/%s?recursive=true' % dia.strftime('%y-%m-%d'), prazo=40) as r:lista = json.load(r)
        except bases.urllib.error.HTTPError as e:
            if e.code != 404:raise
            lista = []
        testes = [f for f in lista if f.get('type') == 'file' and re.fullmatch(r'[\w/.-]+\.pgn\.gz', f['path'])]
        vazios = 0 if testes else vazios + 1
        saida += [dict(data=dia.isoformat(), n=POR_TESTE, bytes=min(f.get('size') or 0, POR_TESTE * 1200), url=raiz + 'datasets/official-stockfish/fishtest_pgns/resolve/main/' + f['path'], parte=POR_TESTE) for f in sorted(testes, key=lambda f: f['path'], reverse=True)]
        dia -= timedelta(1)
        avisar(fase='Procurando partidas', feito=len(saida), total=0)
    return saida[:quantos]


def limite(fonte, pedido):
    """O pedido da tela: {tipo: partidas|desde|mb|tudo, valor}. Sem pedido, o padrão da fonte."""
    if fonte not in FONTES:raise ValueError('Fonte desconhecida.')
    padrao = FONTES[fonte]['padrao']
    p = dict(pedido or (dict(tipo='partidas', valor=padrao) if padrao else dict(tipo='tudo')))
    tipo, valor = p.get('tipo'), p.get('valor')
    if tipo == 'tudo' and fonte != 'fishtest':return dict(tipo='tudo')
    if tipo == 'desde' and re.fullmatch(r'(19|20)\d\d-\d\d-\d\d', str(valor)):
        date.fromisoformat(valor)
        return dict(tipo='desde', valor=valor)
    if tipo in ('partidas', 'mb') and type(valor) is int and (100 <= valor <= 5000000 if tipo == 'partidas' else 1 <= valor <= 100000):return dict(tipo=tipo, valor=valor)
    raise ValueError('Limite inválido.')


def planejar(fonte, lim):
    """As fatias que bastam, da mais nova à mais antiga, e o espaço que a base vai ocupar."""
    tipo, valor = lim['tipo'], lim.get('valor')
    alvo = None if tipo in ('tudo', 'desde') else valor if tipo == 'partidas' else max(100, valor * 1000000 // POR_PARTIDA)
    if tipo == 'mb' and alvo > TETO:alvo = max(TETO, valor * 1000000 // POR_CONTAGEM)
    if fonte == 'fishtest':fatias = fishtest(min(2000, -(-alvo // POR_TESTE)) if alvo else 2000, valor if tipo == 'desde' else '')
    else:fatias = dict(ccrl40=lambda t: ccrl('4040', t), ccrlblitz=lambda t: ccrl('404', t), cegt=cegt, tcec=tcec)[fonte](tipo == 'tudo')
    if not fatias:raise ValueError('A página de %s mudou ou não respondeu como antes. Nada foi baixado.' % FONTES[fonte]['nome'])
    fatias.sort(key=lambda f: f['data'], reverse=True)
    if tipo == 'desde':fatias = [f for f in fatias if f['data'] >= valor]
    elif alvo:
        soma, k = 0, 0
        while k < len(fatias) and (soma < alvo or not fatias[k]['n']):soma, k = soma + (fatias[k]['n'] or alvo), k + 1
        fatias = fatias[:k]
    if not fatias:raise ValueError('Não há partidas publicadas depois desta data.')
    n = sum(f['n'] for f in fatias)
    if alvo:n = min(n, alvo) if all(f['n'] for f in fatias) else alvo
    contar = n > TETO
    # Sem o total publicado, vale a relação medida: 25 MB compactados da TCEC.
    return dict(fatias=fatias, partidas=n, alvo=alvo, contar=contar, desde=valor if tipo == 'desde' else '', baixa=sum(f['bytes'] for f in fatias),
                ocupa=n * (POR_CONTAGEM if contar else POR_PARTIDA) or sum(f['bytes'] for f in fatias) * 8)


# --- Leitura dos arquivos ---
def abrir(f):
    """Todas as partidas do arquivo, em linhas, venha ele em 7z, rar, zip, gz ou texto."""
    with open(f, 'rb') as a:inicio = a.read(4)
    if inicio in (b'7z\xbc\xaf', b'Rar!', b'PK\x03\x04'):
        import pacotes
        return pacotes.linhas(f)
    return bases.descompactar(f)[0]


def separar(linhas):
    """O texto de cada partida, sem interpretar: (data, linhas)."""
    atual, corpo, dia = [], False, ''
    for l in linhas:
        if l[:1] == b'[' and l[1:2].isalpha():
            if corpo:
                yield dia, atual
                atual, corpo, dia = [], False, ''
            if l.startswith((b'[Date ', b'[UTCDate ')):dia = l.split(b'"')[1][:10].decode('latin-1').replace('.', '-') if l.count(b'"') > 1 else ''
        elif l.strip():corpo = True
        atual.append(l if l.endswith(b'\n') else l + b'\n')
    if corpo:yield dia, atual


def recortar(f, quantas, desde, sempre=''):
    """As mais novas do arquivo. A primeira leitura só vê as datas."""
    quais = None
    if quantas is not None or desde:
        with abrir(f) as a:dias = [d if d[:4].isdigit() else sempre for d, _ in separar(a)]
        ordem = [i for i, d in enumerate(dias) if not desde or d.replace('??', '31') >= desde]
        if quantas is not None:ordem = sorted(ordem, key=lambda i: (dias[i], i), reverse=True)[:quantas]
        quais = set(ordem)
    with abrir(f) as a:
        for i, (_, texto) in enumerate(separar(a)):
            if quais is None or i in quais:yield texto


def baixar(fatia, destino, antes, total):
    conta, feito, avisado = hashlib.sha256(), 0, 0
    teto = 2 << 30
    with bases.pedir(fatia['url'], prazo=60) as r, open(destino, 'wb') as saida:
        if fatia.get('parte'):
            # Do teste só interessa o começo: o resto nem é baixado.
            d, falta, resto = zlib.decompressobj(31), fatia['parte'] + 1, b''
            while falta > 0 and (parte := r.read(1 << 16)):
                texto = d.decompress(parte)
                falta -= (resto + texto).count(b'\n[Event ')
                resto = texto[-7:]
                saida.write(texto)
                feito += len(parte)
        else:
            while parte := r.read(1 << 17):
                saida.write(parte)
                conta.update(parte)
                feito += len(parte)
                if feito > teto:raise ValueError('O arquivo é maior do que o anunciado. Nada foi guardado.')
                if time.monotonic() - avisado > .3:
                    avisado = time.monotonic()
                    avisar(fase='Baixando', feito=min(antes + feito, total), total=total)
            if r.length:raise ValueError('O arquivo chegou incompleto. Tente de novo.')
    if fatia.get('soma') and conta.hexdigest() != fatia['soma']:raise ValueError('O arquivo chegou incompleto. Tente de novo.')
    return antes + feito


def identidade(tags, corpo):
    """Estes sites não numeram as partidas. O próprio texto diz se uma já entrou."""
    return hashlib.blake2b('|'.join([tags.get(k, '') for k in ('White', 'Black', 'Date', 'Round', 'FEN')] + [' '.join(corpo.split())]).encode(), digest_size=12).hexdigest()


def tarefa_baixar(fonte, pedido='null'):
    lim = limite(fonte, json.loads(pedido))
    avisar(fase='Procurando partidas', feito=0, total=0)
    plano, dados = planejar(fonte, lim), FONTES[fonte]
    ident, destino = 'maquinas-' + fonte, caminho('maquinas-' + fonte)
    maior = max(f['bytes'] for f in plano['fatias'])
    if shutil.disk_usage(pasta()).free < plano['ocupa'] * 1.6 + maior * 2 + (300 << 20):raise ValueError('Não há espaço suficiente no disco.')
    destino.parent.mkdir(exist_ok=True)
    provisorio = destino.with_suffix('.parcial')
    provisorio.unlink(missing_ok=True)
    falta, novas, ignoradas, feito = plano['alvo'], 0, 0, 0
    try:
        with tempfile.TemporaryDirectory(dir=pasta(), prefix='baixando-') as d, closing(bases.abrir(provisorio, True)) as con:
            f = Path(d, 'fatia')
            for k, fatia in enumerate(plano['fatias']):
                if falta is not None and falta <= 0:break
                if k:time.sleep(.5)
                feito = baixar(fatia, f, feito, plano['baixa'])
                pega = fatia.get('parte') if falta is None or fatia.get('parte') and fatia['parte'] < falta else falta
                textos = islice(recortar(f, None, '') , pega) if fatia.get('parte') else recortar(f, pega, plano['desde'], fatia['data'])
                n, i = bases.importar(con, (l for t in textos for l in t), lambda n: avisar(fase='Preparando partidas', feito=novas + n, total=0), identidade=identidade, contar=plano['contar'])
                f.unlink()
                novas, ignoradas = novas + n, ignoradas + i
                if falta is not None:falta -= n
            if not novas:raise ValueError('Nenhuma partida válida encontrada.')
            if plano['contar']:
                avisar(fase='Organizando as posições', feito=0, total=0)
                bases.juntar(con)
            con.executemany('INSERT OR REPLACE INTO sobre VALUES(?,?)', dict(nome=dados['nome'], site=dados['site'], grupo='maquinas', fonte=fonte, limite=json.dumps(lim), total=str(novas), baixada=time.strftime('%Y-%m-%d'),
                            licenca='Partidas de ' + dados['site'], **(dict(contagem='1') if plano['contar'] else {})).items())
            con.commit()
        os.replace(provisorio, destino)
    finally:
        for f in (provisorio, Path(str(provisorio) + '-journal')):f.unlink(missing_ok=True)
    avisar(fim=True, base=ident, novas=novas, ignoradas=ignoradas)


def fontes():
    """O que há para baixar. A lista não usa a internet: ela só é consultada quando a pessoa pede."""
    tenho = {b['id']: b for b in bases.lista()}
    saida = []
    for k, v in FONTES.items():
        b = tenho.get('maquinas-' + k)
        saida.append(dict(v, id=k, base=b and b['id'], ocupa=v['padrao'] * POR_PARTIDA))
    return dict(fontes=saida, porPartida=POR_PARTIDA, porContagem=POR_CONTAGEM, teto=TETO)


if __name__ == '__main__':bases.executar(dict(baixar=tarefa_baixar), FONTES.get((sys.argv + ['', ''])[2], {}).get('site', 'site'))
