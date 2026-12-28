"""Registro local do que o Lichess manda em cada partida: tempos, lances, relógios, avisos de saída e respostas aos pedidos.

Serve para entender o que houve quando algo estranho acontece. Fica em ~/.local/share/gambito/lichess-partidas.log, tem
tamanho limitado e nunca sai do computador sozinho. Nomes, conversa, endereço da partida e chaves não entram.
"""
import json, os, re, threading, time
import bases

LIMITE = 1_000_000
# Só o que está nesta lista é gravado. Um campo novo do Lichess fica de fora até alguém conferir o que ele traz.
FICAM = set('''type status winner wtime btime winc binc wdraw bdraw wtakeback btakeback expiration idleMillis millisToMove gone claimWinInSeconds
 rated speed variant key clock initial increment daysPerTurn timeControl limit days compat board declineReasonKey ratingDiff source room color finalColor state'''.split())
trava = threading.Lock()


def arquivo():
    return bases.pasta() / 'lichess-partidas.log'


def limpar(e):
    d = {k: limpar(v) if isinstance(v, dict) else v for k, v in e.items() if k in FICAM and isinstance(v, (dict, str, int, float, bool))}
    # Os lances vêm todos a cada vez: bastam a conta e o último.
    if isinstance(e.get('moves'), str):
        m = e['moves'].split()
        d.update(lances=len(m), ultimo=m[-1] if m else '')
    for k in ('game', 'challenge'):
        if isinstance(e.get(k), dict):d.update({x: y for x, y in limpar(e[k]).items() if x not in d})
    if e.get('rematchOf') or isinstance(e.get('challenge'), dict) and e['challenge'].get('rematchOf'):d['revanche'] = True
    return d


def pedido(caminho):
    """O pedido sem o nome de quem foi desafiado nem o código da partida."""
    p = caminho.strip('/').split('/')
    if p[:3] == ['api', 'board', 'game']:return '/'.join(p[4:])
    if p[:2] == ['api', 'challenge']:return 'desafio' + ('/' + p[-1] if len(p) > 3 or p[-1] in ('ai', 'open') else '')
    return 'procura' if p[-1] == 'seek' else ''


def resposta(motivo):
    # "You are already playing Fulano": o nome fica de fora.
    return re.sub(r'(already playing|user:?|challenge) .*', r'\1 …', motivo)[:160]


def anotar(**k):
    try:
        linha = time.strftime('%Y-%m-%d %H:%M:%S') + '.%03d ' % (time.time() % 1 * 1000) + json.dumps(k, ensure_ascii=False, separators=(',', ':')) + '\n'
        with trava:
            f = arquivo()
            if f.exists() and f.stat().st_size > LIMITE:os.replace(f, f.with_suffix('.antigo.log'))
            with open(os.open(f, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), 'a', encoding='utf-8') as s:s.write(linha)
    # O registro nunca atrapalha a partida.
    except (OSError, TypeError, ValueError):pass
