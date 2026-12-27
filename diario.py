"""Registro local de falhas. Pelo ícone não há terminal, e sem isto um defeito não deixaria rastro.

O arquivo fica em ~/.local/share/gambito/gambito.log, tem tamanho limitado e nunca sai do computador sozinho.
"""
import os, platform, shutil, sys, threading, time
from pathlib import Path
import bases
from versao import VERSAO

LIMITE = 300_000


INGLES = ((' núcleos ·', ' cores ·'), (' GB de memória', ' GB of memory'), ('\nMotor principal: nenhum\n', '\nMain engine: none\n'), ('\nMotor principal: ', '\nMain engine: '), ('\nMotores: nenhum\n', '\nEngines: none\n'), ('\nMotores: ', '\nEngines: '),
    ('\nBases: ', '\nDatabases: '), (', com ', ', with '), (' partidas\nLivre no disco: ', ' games\nFree disk space: '), ('Últimas falhas registradas:', 'Latest recorded failures:'), ('\nNenhuma.', '\nNone.'))


def arquivo():
    return bases.pasta() / 'gambito.log'


class Diario:
    """Fica no lugar da saída de erros: mostra no terminal, como antes, e guarda com data e hora."""
    def __init__(self, antigo):
        self.antigo, self.lock, self.resto, self.gasto = antigo, threading.Lock(), '', 0

    def write(self, texto):
        try:self.antigo.write(texto)
        except (OSError, ValueError, AttributeError):pass
        with self.lock:
            *linhas, self.resto = (self.resto + texto).split('\n')
            linhas = [l for l in linhas if l.strip()]
            if linhas and self.gasto < LIMITE:
                bloco = ''.join(time.strftime('%Y-%m-%d %H:%M:%S ') + l[:600] + '\n' for l in linhas)
                self.gasto += len(bloco)
                try:
                    with open(os.open(arquivo(), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), 'a', encoding='utf-8') as f:f.write(bloco)
                except OSError:pass
        return len(texto)

    def __getattr__(self, nome):return getattr(self.antigo, nome)


def ligar():
    if isinstance(sys.stderr, Diario):return
    try:
        if arquivo().stat().st_size > LIMITE:os.replace(arquivo(), arquivo().with_suffix('.antigo.log'))
    except OSError:pass
    sys.stderr = Diario(sys.stderr)


contadas = 0
def da_tela(texto):
    """Falha que aconteceu na página. Uma tela com defeito repetido não enche o disco."""
    global contadas
    contadas += 1
    if contadas <= 40:print('Falha na tela:', ' | '.join(str(texto)[:1500].splitlines()), file=sys.stderr)


def saude(motor, motores):
    """O que ajuda a entender um defeito, sem nome de conta, partidas nem chaves."""
    d, casa = bases.pasta(), str(Path.home())
    try:sistema = platform.freedesktop_os_release().get('PRETTY_NAME', '')
    except OSError:sistema = platform.system()
    try:memoria = '%.1f GB de memória' % (os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 1e9)
    except (OSError, ValueError):memoria = ''
    lista = bases.lista()
    try:linhas = arquivo().read_text(encoding='utf-8', errors='replace').splitlines()[-60:]
    except OSError:linhas = []
    texto = '\n'.join(['Seadevil Chess ' + VERSAO, '%s · Python %s · %d núcleos · %s' % (sistema, platform.python_version(), os.cpu_count() or 0, memoria),
        'Motor principal: ' + (motor or 'nenhum'), 'Motores: ' + (', '.join(motores) or 'nenhum'),
        'Bases: %d, com %d partidas' % (len(lista), sum(b['total'] for b in lista)),
        'Livre no disco: %.1f GB' % (shutil.disk_usage(d).free / 1e9), '', 'Últimas falhas registradas:', *(linhas or ['Nenhuma.'])])
    import idioma
    if idioma.atual() == 'en':
        for pt, en in INGLES:texto = texto.replace(pt, en, 1)
    return dict(texto=texto.replace(casa, '~'))
