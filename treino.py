#!/usr/bin/env python3
"""Procura os erros do jogador nas partidas baixadas, para o treino. Roda em outro processo, com calma.

Usa a avaliação que veio do Lichess, quando existe. Senão, passa o motor por todos os lances.
Os erros encontrados são sempre conferidos com mais tempo.
"""
import json, os, queue, re, zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing
import casa, equipe, motores, uci
from diagnostico import TABELAS as RESUMOS, chance, ler
from bases import INICIAL, abrir, avisar, caminho, executar, seguir, uci as lance_uci

TABELAS = '''
CREATE TABLE IF NOT EXISTS revistas(partida INTEGER PRIMARY KEY);
CREATE TABLE IF NOT EXISTS erros(partida INTEGER, lance INTEGER, inicial TEXT, lances TEXT, melhor TEXT, antes INTEGER, depois INTEGER, cartao TEXT,
  PRIMARY KEY(partida, lance));
'''
# Só conta o erro que tirou 10 pontos ou mais de quem ainda tinha pelo menos 25% de chance.
MINIMO, VIVO, POR_PARTIDA = 10, 25, 4


def tarefa_erros(ident, quantas):
    exe = os.environ['GAMBITO_MOTOR']
    with closing(abrir(caminho(ident))) as con:
        con.executescript(TABELAS + RESUMOS)
        s = dict(con.execute('SELECT * FROM sobre'))
        jogador = s.get('jogador', '').lower()
        if not jogador:raise ValueError('Esta base não é de um jogador.')
        fila = con.execute('SELECT id,brancas,pgn FROM partidas WHERE id NOT IN (SELECT partida FROM revistas) ORDER BY data DESC, id LIMIT ?', (int(quantas),)).fetchall()
        # Uma partida por núcleo, cada uma com o seu motor. Este processo tem prioridade baixa e não atrapalha o resto do computador.
        # O motor de crazyhouse precisa receber a variante e a rede ao abrir, e trabalha sozinho.
        lugares = 1 if s.get('variante') else max(1, min(equipe.LUGARES, len(fila)))
        ajustes = {**(motores.preparo(exe)['ajustes'] if s.get('variante') else {}), 'Threads': max(1, (os.cpu_count() or 2) // 2) if lugares == 1 else 1, 'Hash': 64}
        livres, total = queue.SimpleQueue(), 0
        abertos = [uci.Engine() for _ in range(lugares)]
        for m in abertos:livres.put(m)

        def examinar(item):
            numero, brancas, pgn = item
            motor = livres.get()
            try:return numero, *revisar(motor, exe, zlib.decompress(pgn).decode(), brancas.lower() == jogador, ajustes, lugares > 1)
            finally:livres.put(motor)

        try:
            with ThreadPoolExecutor(lugares) as fios:
                avisar(fase='Procurando seus erros', feito=0, total=len(fila), unidade='partidas')
                for n, feita in enumerate(as_completed([fios.submit(examinar, x) for x in fila])):
                    try:numero, achados, valores = feita.result()
                    except BaseException:
                        fios.shutdown(wait=False, cancel_futures=True)
                        raise
                    con.executemany('INSERT OR REPLACE INTO erros VALUES(?,?,?,?,?,?,?,NULL)', [(numero, *e) for e in achados])
                    con.execute('INSERT OR REPLACE INTO revistas VALUES(?)', (numero,))
                    # As avaliações do exame também servem ao diagnóstico.
                    if valores:
                        con.execute('INSERT OR REPLACE INTO avaliadas VALUES(?,?)', (numero, json.dumps(valores)))
                        con.execute('DELETE FROM resumos WHERE partida=?', (numero,))
                    # Cada partida fica guardada: cancelar não perde o que já foi feito.
                    con.commit()
                    total += len(achados)
                    avisar(fase='Procurando seus erros', feito=n + 1, total=len(fila), unidade='partidas')
        finally:
            for m in abertos:m.close()
    avisar(fim=True, base=ident, aviso='Nenhuma partida nova para examinar.' if not fila else
           '%d erros encontrados em %d partidas.' % (total, len(fila)) if total != 1 else '1 erro encontrado.')


def revisar(motor, exe, pgn, de_brancas, preparo=None, leve=False):
    cabeca, _, corpo = pgn.partition('\n\n')
    m = re.search(r'^\[FEN "([^"]+)"\]', cabeca, re.M)
    solta = re.search(r'^\[Variant "crazyhouse"\]', cabeca, re.M | re.I)
    inicial = m[1] if m else INICIAL
    if solta:inicial = casa.normal(m[1]) if m else casa.INICIAL
    sans, evs, _ = ler(corpo)
    mate = '#' in re.sub(r'\{[^}]*\}', '', corpo)
    if len(sans) < 8:return [], None
    lances = [lance_uci(l) for _, l in (casa.seguir if solta else seguir)(sans, inicial, 9999)]
    primeira = inicial.split()[1] == 'w'
    vez = lambda i: primeira == (i % 2 == 0)

    def medir(i, ms):
        """Avaliação para as brancas e melhor linha antes do lance i."""
        if i == len(lances) and mate:return (30000 if not vez(i) else -30000), []
        r = motor.search(exe, inicial, ms, 1, -1, inicial, lances[:i], None, lambda: False, None, preparo)
        if not r['lines']:return 0, []
        return r['lines'][0]['score'] * (1 if vez(i) else -1), r['lines'][0]['pv'][:8]

    # Uma linha de cálculo precisa de mais tempo para ver o mesmo que duas.
    firme = 900 if leve else 600
    lado = 1 if de_brancas else -1
    if mate:evs[-1] = 30000 if vez(len(lances) - 1) else -30000
    medidas = None in evs
    if medidas:valores = [medir(i, 130 if leve else 80)[0] for i in range(len(lances) + 1)]
    else:valores = [15] + evs
    dele = lambda v: chance(v) if de_brancas else 100 - chance(v)
    queda = lambda a, d: (chance(a) - chance(d)) * lado
    suspeitos = sorted((-queda(valores[i], valores[i + 1]), i) for i in range(len(lances)) if vez(i) == de_brancas and dele(valores[i]) >= VIVO - 5)
    saida = []
    for q, i in suspeitos[:POR_PARTIDA * 2]:
        if -q < MINIMO or len(saida) == POR_PARTIDA:break
        antes, melhor = medir(i, firme)
        depois, _ = medir(i + 1, firme)
        if melhor and melhor[0] != lances[i] and dele(antes) >= VIVO and queda(antes, depois) >= MINIMO:
            saida.append((i, inicial, ' '.join(lances[:i + 1]), ' '.join(melhor), antes, depois))
    return saida, valores if medidas else None


def erros(ident):
    with closing(abrir(caminho(ident))) as con:
        con.executescript(TABELAS)
        jogador = dict(con.execute('SELECT * FROM sobre')).get('jogador', '').lower()
        linhas = con.execute('SELECT e.partida,e.lance,e.inicial,e.lances,e.melhor,e.antes,e.depois,p.brancas,p.pretas,p.data,e.cartao FROM erros e JOIN partidas p ON p.id=e.partida ORDER BY p.data DESC,e.partida,e.lance').fetchall()
        falta = con.execute('SELECT count(*) FROM partidas WHERE id NOT IN (SELECT partida FROM revistas)').fetchone()[0]
    return dict(falta=falta, erros=[dict(base=ident, id=r[0], lance=r[1], inicial=r[2], lances=r[3].split(), melhor=r[4].split(), antes=r[5], depois=r[6],
                                       rival=r[8] if r[7].lower() == jogador else r[7], data=r[9], cartao=json.loads(r[10]) if r[10] else None) for r in linhas])


def rever(ident, numero, lance, cartao):
    if not isinstance(cartao, dict) or len(texto := json.dumps(cartao)) > 1000:raise ValueError('Pedido inválido.')
    with closing(abrir(caminho(ident))) as con:
        con.execute('UPDATE erros SET cartao=? WHERE partida=? AND lance=?', (texto, int(numero), int(lance)))
        con.commit()


if __name__ == '__main__':executar(dict(erros=tarefa_erros), 'Lichess')
