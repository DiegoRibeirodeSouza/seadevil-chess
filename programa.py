"""O Seadevil como programa instalado: janela própria, encerramento sozinho, atualização e cópia dos dados."""
from pathlib import Path
import json, os, re, shutil, sqlite3, subprocess, sys, time, urllib.parse, urllib.request, webbrowser
import bases, ponte
from versao import VERSAO

AQUI = Path(__file__).resolve().parent
# Navegadores que abrem um endereço em janela própria. O nome do atalho é também o do comando.
JANELA = {'google-chrome', 'google-chrome-stable', 'chromium', 'brave-browser', 'microsoft-edge', 'vivaldi-stable'}
DESPEDIDA, SUMICO = 20, 6 * 3600
# Até quando esperar pela volta da página de autorização do Lichess, que sai do Seadevil.
espera = 0


def instalada():
    """A versão que está no disco. Muda quando um pacote novo é instalado com o programa aberto."""
    try:return re.search(r"VERSAO = '([\d.]+)'", (AQUI / 'versao.py').read_text())[1]
    except (OSError, TypeError):return VERSAO


def abrir(url):
    """Abre no navegador padrão, onde estão os estudos, e em janela própria quando ele permite."""
    try:nome = subprocess.run(['xdg-settings', 'get', 'default-web-browser'], capture_output=True, text=True, timeout=5).stdout.strip().removesuffix('.desktop')
    except (OSError, subprocess.SubprocessError):nome = ''
    exe = shutil.which(nome) if nome in JANELA else None
    if not exe:return webbrowser.open(url)
    # O navegador continua aberto depois que o Seadevil fecha e não deve ser confundido com ele.
    meio = {k: v for k, v in os.environ.items() if not k.startswith('GIO_LAUNCHED') and k not in ('DESKTOP_STARTUP_ID', 'XDG_ACTIVATION_TOKEN')}
    subprocess.Popen([exe, '--app=' + url], env=meio, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def avisar(texto):
    """Um aviso na área de trabalho."""
    import idioma
    if shutil.which('notify-send'):subprocess.run(['notify-send', '-i', 'gambito', 'Seadevil Chess', idioma.dizer(texto)])


def falha(texto):
    """Pelo ícone não há terminal: o aviso aparece na área de trabalho."""
    if not sys.stderr.isatty():avisar(texto)
    sys.exit(texto)


def chamar(acao, **mais):
    """Fala com o Seadevil que já está aberto. Devolve None se não houver resposta."""
    try:
        c = json.loads((bases.pasta() / 'professor.json').read_text())
        with urllib.request.urlopen(urllib.request.Request('http://' + c['endereco'] + '/programa', json.dumps(dict(acao=acao, **mais)).encode(), {'X-Gambito': c['chave']}), timeout=5) as r:
            return json.load(r)
    except (OSError, ValueError, KeyError):return None


def pedido():
    """O arquivo que o sistema mandou abrir, se houver."""
    f = next((a for a in sys.argv[1:] if not a.startswith('--')), '')
    if f.startswith('file://'):
        url = urllib.parse.urlsplit(f)
        if url.netloc.lower() not in ('', 'localhost'):return ''
        f = urllib.request.url2pathname(url.path)
    return os.path.abspath(f) if f else ''


def ler_arquivo(f):
    """Texto de uma partida ou posição aberta pelo gerenciador de arquivos."""
    try:
        # Um PGN em exportação ainda pode crescer enquanto a janela abre.
        with Path(f).open('rb') as entrada:conteudo = entrada.read(8_000_001)
        if len(conteudo) > 8_000_000:raise ValueError('Este arquivo é grande demais para abrir no tabuleiro. Em Partidas, use Importar PGN para criar uma base.')
        return bases.texto(conteudo)
    except OSError:raise ValueError('Não foi possível ler ' + os.path.basename(f) + '.')


def aguardar(ocupado, encerrar):
    """Encerra o programa depois que a última janela se fecha.

    A página avisa ao fechar. Se ela some sem avisar, o navegador pode só tê-la adormecido: aí a espera é longa.
    """
    vazio = None
    while True:
        time.sleep(1)
        agora = time.monotonic()
        if ponte.ouvindo() or ocupado() or agora < espera:vazio = None
        elif vazio is None:vazio = agora
        elif agora - vazio > (DESPEDIDA if ponte.despediu() else SUMICO):return encerrar()


def proteger():
    """Na primeira abertura de cada versão, copia o que não dá para baixar de novo. Guarda as três últimas cópias."""
    d = bases.pasta()
    marca, alvo = d / 'versao.txt', d / 'copias' / ('antes-da-' + VERSAO)
    try:
        if marca.exists() and marca.read_text().strip() == VERSAO:return
        meus = [d / 'estudo.sqlite', *(d / 'bases' / (b['id'] + '.sqlite') for b in bases.lista(estrita=True) if b['jogador'])]
        meus = [f for f in meus if f.is_file() and f.stat().st_size < 200_000_000]
        if meus and not alvo.exists():
            novo = alvo.with_name(alvo.name + '.parcial')
            shutil.rmtree(novo, ignore_errors=True)
            novo.mkdir(parents=True)
            for f in meus:
                de, para = sqlite3.connect(f), sqlite3.connect(novo / f.name)
                # backup() tenta de novo indefinidamente quando a origem continua ocupada.
                def progresso(estado, faltam, total):
                    if estado in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):raise sqlite3.OperationalError('Base ocupada.')
                try:de.backup(para, progress=progresso)
                finally:de.close();para.close()
            novo.rename(alvo)
            for velha in sorted((c for c in alvo.parent.glob('antes-da-*') if c != alvo), key=lambda c: c.stat().st_mtime)[:-2]:shutil.rmtree(velha, ignore_errors=True)
        marca.write_text(VERSAO + '\n')
    except (OSError, sqlite3.Error) as e:print('Não foi possível copiar os dados antes da atualização:', e, file=sys.stderr)
