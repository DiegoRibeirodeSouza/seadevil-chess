#!/usr/bin/env python3
"""Cópias dos dados da pessoa.

A de todo dia é feita sozinha e guarda os sete últimos dias em que o Seadevil foi aberto. A completa junta tudo num
arquivo só, para guardar fora ou levar a outro computador. Nunca entram a conta do Lichess, as chaves do programa,
nem o que dá para baixar de novo (motores, tabelas de finais, exercícios e torneios de mestres).
"""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile, time, zipfile
from contextlib import closing
from pathlib import Path
from bases import avisar, caminho, executar, lista, pasta
from versao import VERSAO

FICHA, DIAS = 'gambito-copia.json', 7
DENTRO = re.compile(r'(estudo|torneios)\.sqlite|bases/([a-z0-9_-]{1,80})\.sqlite')


def copiar(de, para):
    """Cópia coerente de uma base que pode estar em uso."""
    def progresso(estado, faltam, total):
        # backup() tentaria de novo para sempre se a origem continuasse ocupada.
        if estado in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):raise sqlite3.OperationalError('Base ocupada.')
    with closing(sqlite3.connect(de, timeout=10)) as a, closing(sqlite3.connect(para, timeout=10)) as b:a.backup(b, progress=progresso)


def sadia(f):
    try:
        with closing(sqlite3.connect('file:%s?mode=ro' % str(f).replace('?', '%3f').replace('#', '%23'), uri=True)) as con:
            return con.execute('PRAGMA quick_check(1)').fetchone()[0] == 'ok' and not con.execute("SELECT count(*) FROM sqlite_master WHERE type IN ('trigger','view')").fetchone()[0]
    except sqlite3.Error:return False


def diaria():
    """Uma cópia por dia dos estudos, preferências e treinos. Uma base estragada nunca expulsa as cópias boas."""
    f = pasta() / 'estudo.sqlite'
    d = pasta() / 'copias' / 'dias'
    alvo = d / ('estudo-%s.sqlite' % time.strftime('%Y-%m-%d'))
    if not f.is_file() or alvo.exists():return
    d.mkdir(parents=True, exist_ok=True)
    novo = alvo.with_suffix('.parcial')
    try:
        novo.unlink(missing_ok=True)
        copiar(f, novo)
        if not sadia(novo):raise sqlite3.DatabaseError('a base dos estudos está com defeito')
        os.replace(novo, alvo)
        for velha in sorted(d.glob('estudo-????-??-??.sqlite'))[:-DIAS]:velha.unlink()
    except (OSError, sqlite3.Error) as e:print('Não foi possível fazer a cópia do dia:', e, file=sys.stderr)
    finally:novo.unlink(missing_ok=True)


def downloads():
    if os.environ.get('GAMBITO_COPIAS'):return Path(os.environ['GAMBITO_COPIAS'])
    try:d = subprocess.run(['xdg-user-dir', 'DOWNLOAD'], capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):d = ''
    return Path(d) if d and Path(d).is_dir() else Path.home()


def tarefa_completa(destino=''):
    d, onde = pasta(), Path(destino) if destino else downloads()
    # Os torneios de mestres e as partidas de máquinas voltam com um clique e são os arquivos maiores.
    minhas = [b for b in lista(estrita=True) if not b['id'].startswith(('torneios-', 'maquinas-', 'mestres-'))]
    partes = [(n, d / n) for n in ('estudo.sqlite', 'torneios.sqlite') if (d / n).is_file()] + [('bases/' + b['id'] + '.sqlite', caminho(b['id'])) for b in minhas]
    if not partes:raise ValueError('Ainda não há nada para copiar.')
    total = sum(f.stat().st_size for _, f in partes)
    if min(shutil.disk_usage(onde).free, shutil.disk_usage(d).free) < total * 1.2 + 20_000_000:raise ValueError('Não há espaço suficiente no disco.')
    nome, n = 'Seadevil %s' % time.strftime('%Y-%m-%d'), 2
    alvo = onde / (nome + '.zip')
    while alvo.exists():alvo, n = onde / ('%s (%d).zip' % (nome, n)), n + 1
    feito = 0
    # A pasta provisória é apagada mesmo se a tarefa for cancelada no meio.
    with tempfile.TemporaryDirectory(dir=d, prefix='baixando-') as t:
        pronta = Path(t, 'copia.zip')
        with open(os.open(pronta, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as saida, zipfile.ZipFile(saida, 'w', zipfile.ZIP_DEFLATED, compresslevel=3) as z:
            z.writestr(FICHA, json.dumps(dict(app='gambito-completa', formato=1, versao=VERSAO, data=time.strftime('%Y-%m-%d %H:%M'), bases=[dict(id=b['id'], nome=b['nome'], total=b['total']) for b in minhas]), ensure_ascii=False))
            for dentro, f in partes:
                avisar(fase='Copiando', feito=feito, total=total)
                copia = Path(t, 'parte')
                copiar(f, copia)
                z.write(copia, dentro)
                copia.unlink()
                feito += f.stat().st_size
        with zipfile.ZipFile(pronta) as z:
            if z.testzip():raise ValueError('A cópia saiu com defeito. Tente de novo.')
        shutil.move(pronta, alvo)
    avisar(fim=True, aviso='Cópia completa em %s, com %s.' % (str(alvo).replace(str(Path.home()), '~'), 'os estudos e %d base%s' % (len(minhas), '' if len(minhas) == 1 else 's') if minhas else 'os estudos e as preferências'))


def ficha(f):
    """A ficha de uma cópia completa, ou None se o arquivo for outra coisa."""
    try:
        with zipfile.ZipFile(f) as z:
            if z.getinfo(FICHA).file_size > 200_000:return None
            d = json.loads(z.read(FICHA))
            return d if d.get('app') == 'gambito-completa' else None
    except (OSError, KeyError, ValueError, zipfile.BadZipFile, AttributeError):return None


def tarefa_restaurar(f):
    d = pasta()
    try:
        if not ficha(f):raise ValueError('Este arquivo não é uma cópia completa do Seadevil.')
        with zipfile.ZipFile(f) as z, tempfile.TemporaryDirectory(dir=d, prefix='baixando-') as t:
            partes = [i for i in z.infolist() if DENTRO.fullmatch(i.filename)]
            total, feito, prontas = sum(i.file_size for i in partes), 0, []
            if shutil.disk_usage(d).free < total * 1.2 + 20_000_000:raise ValueError('Não há espaço suficiente no disco.')
            # Primeiro tudo é aberto e conferido. Um arquivo estragado não muda nada do que já existe.
            for k, i in enumerate(partes):
                saida, escrito = Path(t, str(k)), 0
                with z.open(i) as a, open(saida, 'wb') as b:
                    while parte := a.read(1 << 20):
                        escrito += len(parte)
                        if escrito > i.file_size:raise ValueError('A cópia está com defeito.')
                        b.write(parte)
                        avisar(fase='Conferindo a cópia', feito=feito + escrito, total=total)
                feito += escrito
                if not sadia(saida):raise ValueError('A cópia está com defeito. Nada foi alterado.')
                prontas.append((i.filename, saida))
            novas = iguais = 0
            for nome, saida in prontas:
                if nome == 'estudo.sqlite':
                    atual = d / nome
                    if atual.is_file():
                        (d / 'copias').mkdir(exist_ok=True)
                        copiar(atual, d / 'copias' / ('antes-de-restaurar-%s.sqlite' % time.strftime('%Y-%m-%d-%H%M%S')))
                        for velha in sorted((d / 'copias').glob('antes-de-restaurar-*.sqlite'))[:-3]:velha.unlink()
                    copiar(saida, atual)
                    continue
                destino = d / nome
                destino.parent.mkdir(exist_ok=True)
                if destino.exists():iguais += nome != 'torneios.sqlite'
                else:
                    os.replace(saida, destino)
                    novas += nome != 'torneios.sqlite'
        avisar(fim=True, recarregar=True, aviso='Estudos, preferências e treinos restaurados.' + (' %d base%s de partidas de volta.' % (novas, '' if novas == 1 else 's') if novas else '') +
               (' %d já existia%s aqui e %s.' % (iguais, '' if iguais == 1 else 'm', 'ficou como estava' if iguais == 1 else 'ficaram como estavam') if iguais else ''))
    except (zipfile.BadZipFile, EOFError):raise ValueError('O arquivo está com defeito. Nada foi alterado.')
    finally:Path(f).unlink(missing_ok=True)


if __name__ == '__main__':executar(dict(completa=tarefa_completa, restaurar=tarefa_restaurar), 'Lichess')
