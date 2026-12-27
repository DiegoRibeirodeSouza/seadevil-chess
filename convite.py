"""Convites para jogar com um amigo: onde fica o servidor e como falar com ele.

Sem servidor configurado, o Seadevil liga um aqui dentro, só para ensaio: ele atende apenas este computador.
"""
import json, os, re, secrets, threading, urllib.error, urllib.parse
import chaves
from bases import pasta, pedir

RITMOS = ((3, 2), (5, 0), (5, 3), (10, 0), (15, 10), (30, 0))
RESPOSTAS = {'Opponent left': 'Seu adversário já saiu.', 'Draw already offered': 'Você já propôs empate neste lance.', 'Opponent is still here': 'Seu adversário voltou.',
    'Invalid host key': 'O servidor não aceitou a chave. Confira em Servidor de convites.', 'Server is full': 'O servidor está cheio. Tente mais tarde.', 'No such game': 'Esta partida não existe mais no servidor.',
    'Invalid time control': 'Este servidor de convites ainda não aceita correspondência. Ele precisa ser atualizado.',
    'Not your turn': 'Ainda não é a sua vez.', 'Illegal move': 'O servidor não aceitou este lance.', 'Chat is closed': 'A conversa já foi encerrada.', 'No rematch available': 'Não dá mais para pedir revanche.',
    'Game can no longer be aborted': 'A partida já começou. Agora só dá para abandonar.'}
trava = threading.Lock()
local = None


class Pausa(ValueError):
    """O site pediu para esperar. A partida continua de pé."""


def arquivo():return pasta() / 'convites.json'


def ajuste():
    try:d = json.loads(arquivo().read_text())
    except (OSError, ValueError):d = {}
    return dict(servidor=str(d.get('servidor') or ''), nome=str(d.get('nome') or ''))


def anotar(**mais):
    novo = arquivo().with_suffix('.novo')
    with open(os.open(novo, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as f:json.dump({**ajuste(), **mais}, f, ensure_ascii=False)
    os.replace(novo, arquivo())


def limpo(endereco):
    """Só o começo do endereço. Fora deste computador, sempre com HTTPS: a chave passa por ali."""
    endereco = endereco.strip()
    u = urllib.parse.urlsplit(endereco if '://' in endereco else 'https://' + endereco)
    casa = u.hostname in ('127.0.0.1', 'localhost')
    if not (u.scheme == 'https' or casa and u.scheme == 'http') or not re.fullmatch(r'[a-z0-9.-]+(:\d{1,5})?', u.netloc.lower()):raise ValueError('Escreva o endereço do servidor, como https://xadrez.exemplo.com.br.')
    return u.scheme + '://' + u.netloc.lower()


def configurar(endereco, chave):
    """Guarda o servidor depois de conferir que ele responde e aceita a chave. Sem endereço, volta ao ensaio."""
    if not endereco.strip():
        chaves.apagar('convites')
        return anotar(servidor='')
    site, chave = limpo(endereco), chave.strip()
    if not chave:
        # A chave de um servidor nunca é mandada para outro.
        if site != ajuste()['servidor'] or not chaves.ler('convites'):raise ValueError('Cole a chave que o servidor mostrou quando foi instalado.')
        chave = chaves.ler('convites')
    chaves.conferir('convites', chave)
    try:
        with chamar(dict(site=site, chave=chave), '/api/account') as r:json.load(r)
    except ValueError as e:raise e if type(e) is ValueError else ValueError('Este endereço não é de um servidor de convites do Seadevil.')
    except OSError:raise ValueError('O servidor não respondeu. Confira o endereço.')
    chaves.guardar('convites', chave)
    anotar(servidor=site)


def ensaio():
    """O servidor de ensaio, dentro do próprio Seadevil. Só atende 127.0.0.1."""
    global local
    with trava:
        if not local:
            import clube
            chave = secrets.token_urlsafe(32)
            juiz = clube.Clube(pasta() / 'convites', chave)
            try:s = clube.Servidor(('127.0.0.1', 0 if 'GAMBITO_DADOS' in os.environ else 17866), juiz)
            except OSError:s = clube.Servidor(('127.0.0.1', 0), juiz)
            threading.Thread(target=s.serve_forever, daemon=True).start()
            local = dict(site='http://127.0.0.1:%d' % s.server_port, chave=chave, ensaio=True, servidor=s)
        return local


def destino():
    site = ajuste()['servidor']
    if not site:
        e = ensaio()
        return dict(site=e['site'], chave=e['chave'], ensaio=True)
    chave = chaves.ler('convites')
    if not chave:raise ValueError('Falta a chave do servidor. Cole de novo em Servidor de convites.')
    return dict(site=site, chave=chave, ensaio=False)


def chamar(lugar, caminho, dados=None, prazo=15):
    """Pedido ao servidor de convites. As recusas viram um texto para a tela; a falta de rede continua sendo OSError."""
    try:return pedir(lugar['site'] + caminho, {'Authorization': 'Bearer ' + lugar['chave']}, None if dados is None else urllib.parse.urlencode(dados).encode(), None if dados is None else 'POST', prazo)
    except urllib.error.HTTPError as e:
        if e.code >= 500 and e.code != 503:raise OSError('servidor fora do ar') from None
        try:motivo = str(json.loads(e.read())['error'])
        except (ValueError, KeyError, TypeError, OSError):motivo = ''
        # Sem o motivo, quem respondeu foi o caminho até o servidor, e não ele.
        if e.code == 503 and not motivo:raise OSError('servidor fora do ar') from None
        if e.code == 429:raise Pausa('Muitos pedidos seguidos. Espere um minuto.') from None
        raise ValueError(next((v for k, v in RESPOSTAS.items() if motivo.startswith(k)), 'O servidor de convites não aceitou o pedido.')) from None
