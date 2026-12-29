#!/usr/bin/env python3
"""Partidas de mestres da PGN Mentor, por jogador ou por abertura, sem repetir o que já está nas outras bases de gente.

A lista é lida da página na hora. Tudo vai para uma base só: a mesma partida costuma estar no arquivo dos dois jogadores e no da abertura.
"""
import html, json, os, re, sqlite3, sys, tempfile, time
from contextlib import closing
from pathlib import Path
import bases, maquinas
from bases import avisar, simples

SITE = 'https://www.pgnmentor.com/'
IDENT = 'mestres-pgnmentor'
FIGURAS = dict(Knight='N', Bishop='B', Rook='R', Queen='Q', King='K')


def endereco():return os.environ.get('GAMBITO_MESTRES') or SITE


def limpo(s):return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def catalogo():
    """Os arquivos por jogador e por abertura, com o que já foi baixado."""
    try:
        with bases.pedir(endereco() + 'files.html', prazo=40) as r:pagina = r.read(20 << 20).decode('latin-1')
    except bases.urllib.error.HTTPError as e:raise ValueError('O %s respondeu com erro %s.' % ('pgnmentor.com', e.code)) from None
    except OSError:raise ValueError('Sem conexão com o %s.' % 'pgnmentor.com') from None
    pagina = re.sub(r'<img[^>]*alt="(\w+)"[^>]*>', lambda m: FIGURAS.get(m[1], ''), pagina)
    jogadores = re.findall(r'<a href="players/([\w-]+)\.zip">[^<]*</a>.*?</td>\s*<td[^>]*>([^<]*), ([\d,]+) games', pagina, re.S)
    aberturas = re.findall(r'<a href="openings/([\w-]+)\.zip">[^<]*</a>.*?</td>\s*<td[^>]*>\s*(.*?)<br />\s*([\d,]+) games\s*</td>\s*<td[^>]*>(.*?)</td>', pagina, re.S)
    if not jogadores or not aberturas:raise ValueError('A página de %s mudou ou não respondeu como antes. Nada foi baixado.' % 'PGN Mentor')
    tenho = baixados()
    numero = lambda s: int(s.replace(',', ''))
    saida = [dict(id='players/' + f, tipo='jogador', nome=limpo(nome), n=numero(n)) for f, nome, n in jogadores]
    saida += [dict(id='openings/' + f, tipo='abertura', nome=limpo(nome), n=numero(n), lances=limpo(re.split(r'<br ?/?>', lances)[0])) for f, nome, n, lances in aberturas]
    return [dict(x, tenho=tenho.get(x['id'])) for x in saida]


def baixados():
    try:return json.loads(bases.sobre(IDENT).get('arquivos', '{}'))
    except (ValueError, sqlite3.Error):return {}


# --- A mesma partida, escrita por outra pessoa ---
def sobrenome(s):return (re.split(r'[\s,.]+', simples(s).strip()) or [''])[0]


class Repetidas:
    """Procura a partida nas outras bases de gente pela posição mais funda que elas guardam.

    Sites diferentes escrevem nomes e datas de jeitos diferentes, e às vezes cortam o último lance. Vale como a mesma partida:
    os mesmos lances, com até dois de diferença no fim, no mesmo ano, com pelo menos um dos sobrenomes; ou uma partida longa idêntica.
    """
    def __init__(self):
        self.cons = [bases.abrir(bases.caminho(b)) for b in bases.escolhidas('todas') if b != IDENT]
        self.n = 0

    def __call__(self, minha, tags, lista, passos):
        # W.O. e abandonos no começo não ensinam nada, e procurar o par de um 1.e4 percorreria a base inteira.
        if len(passos) < 6:return True
        chave, lance = passos[-1]
        lances = [l.rstrip('+#') for l in lista]
        ano = (tags.get('Date') or '')[:4]
        nomes = sobrenome(tags.get('White', '')), sobrenome(tags.get('Black', ''))
        # A própria base é lida por quem a está gravando: outra ligação ficaria esperando.
        for con in (minha, *self.cons):
            # Empates curtos se repetem às centenas: o ano reduz os candidatos antes de abrir o texto.
            for brancas, pretas, data, pgn in con.execute('SELECT brancas,pretas,data,pgn FROM partidas WHERE id IN (SELECT partida FROM posicoes WHERE chave=? AND lance=?)', (chave, lance)):
                perto = not (ano.isdigit() and data[:4].isdigit()) or abs(int(ano) - int(data[:4])) <= 1
                parecido = nomes[0] == sobrenome(brancas) or nomes[1] == sobrenome(pretas)
                if not (perto and parecido) and len(lances) < bases.MEIOS_LANCES:continue
                outra = [l.rstrip('+#') for l in bases.lances(bases.zlib.decompress(pgn).decode().split('\n\n', 1)[-1])]
                k = min(len(outra), len(lances))
                if lances[:k] == outra[:k] and (len(outra) == len(lances) if not (perto and parecido) else abs(len(outra) - len(lances)) <= 2):
                    self.n += 1
                    return True
        return False

    def fechar(self):
        for c in self.cons:c.close()


def tarefa_baixar(ident):
    if not re.fullmatch(r'(players|openings)/[\w-]{1,60}', ident):raise ValueError('Fonte desconhecida.')
    avisar(fase='Baixando', feito=0, total=0)
    bases.pasta().mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=bases.pasta(), prefix='baixando-') as d:
        f = Path(d, 'arquivo.zip')
        with bases.pedir(endereco() + ident + '.zip', prazo=60) as r, open(f, 'wb') as saida:
            total, feito, avisado = r.length or 0, 0, 0
            while parte := r.read(1 << 16):
                saida.write(parte)
                feito += len(parte)
                if feito > 200 << 20:raise ValueError('O arquivo é maior do que o anunciado. Nada foi guardado.')
                if time.monotonic() - avisado > .3:
                    avisado = time.monotonic()
                    avisar(fase='Baixando', feito=feito, total=total)
            if r.length:raise ValueError('O arquivo chegou incompleto. Tente de novo.')
        ja, novas = Repetidas(), 0
        arquivo, conferir = bases.descompactar(f)
        try:
            with arquivo:
                try:novas, _ = bases.gravar(IDENT, arquivo, dict(nome='Mestres · PGN Mentor', licenca='pgnmentor.com'), conferir, identidade=maquinas.identidade, repetida=ja)
                except bases.SemPartidas:
                    if not ja.n:raise
        finally:ja.fechar()
    # Sem nenhuma nova e sem base ainda, não há onde anotar, nem o que mostrar.
    if bases.caminho(IDENT).exists():
        with closing(bases.abrir(bases.caminho(IDENT))) as con, con:
            antes = json.loads((con.execute('SELECT valor FROM sobre WHERE chave="arquivos"').fetchone() or ['{}'])[0])
            antes[ident] = dict(novas=novas + antes.get(ident, {}).get('novas', 0), data=time.strftime('%Y-%m-%d'))
            con.execute('INSERT OR REPLACE INTO sobre VALUES("arquivos",?)', (json.dumps(antes),))
    avisar(fim=True, base=IDENT, novas=novas, repetidas=ja.n)


if __name__ == '__main__':bases.executar(dict(baixar=tarefa_baixar), 'pgnmentor.com')
