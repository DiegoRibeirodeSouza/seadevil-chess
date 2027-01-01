#!/usr/bin/env python3
"""Procura os erros do jogador nas partidas baixadas, para o treino. Roda em outro processo, com calma.

Usa a avaliação que veio do Lichess, quando existe. Senão, passa o motor por todos os lances.
Os erros encontrados são sempre conferidos com mais tempo.
"""
import json, os, queue, re, time, zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing
from datetime import date, timedelta
import casa, diagnostico, equipe, motores, uci
from diagnostico import chance, ler
from bases import INICIAL, abrir, avisar, caminho, executar, seguir, uci as lance_uci

TABELAS = '''
CREATE TABLE IF NOT EXISTS revistas(partida INTEGER PRIMARY KEY);
CREATE TABLE IF NOT EXISTS erros(partida INTEGER, lance INTEGER, inicial TEXT, lances TEXT, melhor TEXT, antes INTEGER, depois INTEGER, cartao TEXT,
  PRIMARY KEY(partida, lance));
CREATE TABLE IF NOT EXISTS escolhas(partida INTEGER PRIMARY KEY, ms INTEGER, lugares TEXT);
'''
# Só conta o erro que tirou 10 pontos ou mais de quem ainda tinha pelo menos 25% de chance.
MINIMO, VIVO, POR_PARTIDA = 10, 25, 4


# Milissegundos por posição na varredura e na conferência de cada suspeito. O Rápido não confere: serve à média, não ao treino dos erros.
NIVEIS = {1: (50, 0), 2: (130, 900), 3: (500, 2500)}
RITMOS = ('bullet', 'blitz', 'rapida', 'classica', 'correspondencia')


def escolha(f):
    """Pedaço de SQL e valores dos filtros da tela, sobre partidas p e resumos r."""
    onde, valores = ['r.cor IS NOT NULL'], []
    if f.get('ritmo'):
        if f['ritmo'] not in RITMOS:raise ValueError('Pedido inválido.')
        onde.append('r.ritmo=?')
        valores.append(f['ritmo'])
    if f.get('cor'):
        if f['cor'] not in ('w', 'b'):raise ValueError('Pedido inválido.')
        onde.append('r.cor=?')
        valores.append(f['cor'])
    if f.get('meses'):
        onde.append('p.data>=?')
        valores.append((date.today() - timedelta(round(30.4 * min(600, int(f['meses']))))).strftime('%Y.%m.%d'))
    if f.get('abertura'):
        nome = str(f['abertura'])[:200]
        onde.append('(r.abertura=? OR substr(r.abertura,1,?)=?)')
        valores += [nome, len(nome) + 3, nome + ' · ']
    return ' AND '.join(onde), valores


def pendentes(nivel):
    """O que ainda falta fazer em cada nível. A avaliação que veio do Lichess vale por uma varredura."""
    if nivel == 1:return 'r.precisao IS NULL AND r.lances>=4'
    if nivel == 2:return 'p.id NOT IN (SELECT partida FROM revistas)'
    return '(p.id NOT IN (SELECT partida FROM revistas) OR p.id IN (SELECT a.partida FROM avaliadas a LEFT JOIN niveis n ON n.partida=a.partida WHERE coalesce(n.nivel,2)<3))'


def previsao(ident, filtros):
    """Quantas partidas faltam em cada nível e quantos segundos cada uma deve levar neste computador."""
    with closing(abrir(caminho(ident))) as con:
        con.executescript(TABELAS)
        if not diagnostico.preparar(con):raise ValueError('Esta base não é de um jogador.')
        onde, valores = escolha(filtros)
        lugares, saida = 1 if de_variante(con) else equipe.LUGARES, {}
        for nivel, (ms, firme) in NIVEIS.items():
            n, meios, sem = con.execute('SELECT count(*),coalesce(avg(r.lances*2),0),coalesce(avg(r.precisao IS NULL OR p.id IN (SELECT partida FROM avaliadas)),0) FROM partidas p JOIN resumos r ON r.partida=p.id WHERE %s AND %s' % (onde, pendentes(nivel)), valores).fetchone()
            # Numa partida comum, cerca de três suspeitos vão à conferência, com duas buscas cada.
            saida[nivel] = dict(faltam=n, cada=round((meios * sem * (ms + 6) + 6 * firme) / 1000 / lugares, 2))
        total, avaliadas = con.execute('SELECT count(*),count(r.precisao) FROM partidas p JOIN resumos r ON r.partida=p.id WHERE ' + onde, valores).fetchone()
    return dict(total=total, avaliadas=avaliadas, niveis=saida)


def de_variante(con):
    return bool((con.execute('SELECT valor FROM sobre WHERE chave="variante"').fetchone() or [''])[0])


def tarefa_erros(ident, quantas, nivel='2', filtros='{}'):
    exe, nivel = os.environ['GAMBITO_MOTOR'], int(nivel)
    varrer, firme = NIVEIS[nivel]
    with closing(abrir(caminho(ident))) as con:
        con.executescript(TABELAS)
        s = dict(con.execute('SELECT * FROM sobre'))
        jogador = diagnostico.preparar(con)
        if not jogador:raise ValueError('Esta base não é de um jogador.')
        onde, valores = escolha(json.loads(filtros))
        fila = con.execute('SELECT p.id,p.brancas,p.pgn FROM partidas p JOIN resumos r ON r.partida=p.id WHERE %s AND %s ORDER BY p.data DESC, r.hora DESC, p.id LIMIT ?' % (onde, pendentes(nivel)), (*valores, int(quantas))).fetchall()
        # Uma partida por núcleo, cada uma com o seu motor. Este processo tem prioridade baixa e não atrapalha o resto do computador.
        # O motor de crazyhouse precisa receber a variante e a rede ao abrir, e trabalha sozinho.
        lugares = 1 if s.get('variante') else max(1, min(equipe.LUGARES, len(fila)))
        ajustes = {**(motores.preparo(exe)['ajustes'] if s.get('variante') else {}), 'Threads': max(1, (os.cpu_count() or 2) // 2) if lugares == 1 else 1, 'Hash': 64}
        livres, total = queue.SimpleQueue(), 0
        nome = 'Medindo a precisão' if nivel == 1 else 'Procurando os erros'
        abertos = [uci.Engine() for _ in range(lugares)]
        for m in abertos:livres.put(m)

        def examinar(item):
            numero, brancas, pgn = item
            motor = livres.get()
            try:return numero, *revisar(motor, exe, zlib.decompress(pgn).decode(), brancas.lower() == jogador, ajustes, varrer, firme)
            finally:livres.put(motor)

        try:
            with ThreadPoolExecutor(lugares) as fios:
                comeco = time.monotonic()
                avisar(fase=nome, feito=0, total=len(fila), unidade='partidas')
                for n, feita in enumerate(as_completed([fios.submit(examinar, x) for x in fila])):
                    try:numero, achados, valores = feita.result()
                    except BaseException:
                        fios.shutdown(wait=False, cancel_futures=True)
                        raise
                    if firme:
                        # Numa segunda passada, mais funda, some o erro que não se confirmou. O que a pessoa já treina fica, com o calendário dele.
                        con.execute('DELETE FROM erros WHERE partida=? AND cartao IS NULL', (numero,))
                        con.executemany('INSERT INTO erros VALUES(?,?,?,?,?,?,?,NULL) ON CONFLICT(partida,lance) DO UPDATE SET melhor=excluded.melhor,antes=excluded.antes,depois=excluded.depois', [(numero, *e) for e in achados])
                        con.execute('INSERT OR REPLACE INTO revistas VALUES(?)', (numero,))
                    # As avaliações do exame também servem ao diagnóstico.
                    if valores:
                        con.execute('INSERT OR REPLACE INTO avaliadas VALUES(?,?)', (numero, json.dumps(valores)))
                        con.execute('INSERT OR REPLACE INTO niveis VALUES(?,?)', (numero, nivel))
                        con.execute('DELETE FROM resumos WHERE partida=?', (numero,))
                    # Cada partida fica guardada: cancelar não perde o que já foi feito.
                    con.commit()
                    total += len(achados)
                    # O prazo é medido nas partidas já feitas, neste computador e com o que mais estiver aberto.
                    resta = (time.monotonic() - comeco) / (n + 1) * (len(fila) - n - 1) if n + 1 >= 2 * lugares else None
                    avisar(fase=nome, feito=n + 1, total=len(fila), unidade='partidas', **(dict(resta=round(resta)) if resta else {}))
        finally:
            for m in abertos:m.close()
    avisar(fim=True, base=ident, aviso='Nenhuma partida nova para examinar.' if not fila else
           '%d partidas medidas.' % len(fila) if nivel == 1 and len(fila) > 1 else '1 partida medida.' if nivel == 1 else
           '%d erros encontrados em %d partidas.' % (total, len(fila)) if total != 1 else '1 erro encontrado.')


def revisar(motor, exe, pgn, de_brancas, preparo=None, varrer=130, firme=900):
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

    lado = 1 if de_brancas else -1
    if mate:evs[-1] = 30000 if vez(len(lances) - 1) else -30000
    medidas = None in evs
    # Do fim para o começo: o motor chega a cada posição já conhecendo o que veio depois dela.
    if medidas:valores = [medir(i, varrer)[0] for i in range(len(lances), -1, -1)][::-1]
    else:valores = [15] + evs
    if not firme:return [], valores if medidas else None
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


TRES = 200    # Milissegundos por posição para achar os três melhores lances.
UNICO = 15   # O segundo melhor custa pelo menos isto em chance de vitória: só um lance serve.


def sinais(lances, tres):
    """Um sinal por meio-lance: 1, 2 ou 3 se foi o primeiro, o segundo ou o terceiro lance do motor; 0 se foi outro; - se só havia um lance possível.
    Nas posições de lance único, em que o segundo melhor já custa caro, os sinais são a, b, c e z. tres: [(avaliação de quem joga, lance)] por posição."""
    saida, chance = '', diagnostico.chance
    for i, (u, t) in enumerate(zip(lances, tres)):
        nomes = [m for _, m in t]
        if len(t) < 2:saida += '-';continue
        x = nomes.index(u) + 1 if u in nomes else 0
        unico = None not in (t[0][0], t[1][0]) and chance(t[0][0]) - chance(t[1][0]) >= UNICO
        # Retomar na casa em que o outro acabou de chegar todo mundo vê: não conta como lance difícil.
        if unico and i and t[0][1][2:4] == lances[i - 1][2:4]:unico = False
        saida += 'zabc'[x] if unico else str(x)
    return saida


def lugares_dos_lances(motor, exe, pgn, preparo=None, ms=TRES):
    """Os sinais de uma partida, com o motor procurando os três melhores lances de cada posição."""
    cabeca, _, corpo = pgn.partition('\n\n')
    m = re.search(r'^\[FEN "([^"]+)"\]', cabeca, re.M)
    solta = re.search(r'^\[Variant "crazyhouse"\]', cabeca, re.M | re.I)
    inicial = m[1] if m else INICIAL
    if solta:inicial = casa.normal(m[1]) if m else casa.INICIAL
    lances = [lance_uci(l) for _, l in (casa.seguir if solta else seguir)(ler(corpo)[0], inicial, 9999)]
    saida = []
    for i in range(len(lances) - 1, -1, -1):
        saida.append([(l['score'], l['pv'][0]) for l in motor.search(exe, inicial, ms, 3, -1, inicial, lances[:i], None, lambda: False, None, preparo)['lines'] if l['pv']])
    return sinais(lances, saida[::-1])


def sem_escolhas(con, filtros):
    onde, valores = escolha(filtros)
    return 'FROM partidas p JOIN resumos r ON r.partida=p.id WHERE %s AND r.lances>=4 AND p.id NOT IN (SELECT partida FROM escolhas)' % onde, valores


def previsao_escolhas(ident, filtros):
    with closing(abrir(caminho(ident))) as con:
        con.executescript(TABELAS)
        if not diagnostico.preparar(con):raise ValueError('Esta base não é de um jogador.')
        de, valores = sem_escolhas(con, filtros)
        n, meios = con.execute('SELECT count(*),coalesce(avg(r.lances*2),0) ' + de, valores).fetchone()
        return dict(faltam=n, cada=round(meios * (TRES + 6) / 1000 / (1 if de_variante(con) else equipe.LUGARES), 2))


def tarefa_escolhas(ident, quantas, filtros='{}'):
    exe = os.environ['GAMBITO_MOTOR']
    with closing(abrir(caminho(ident))) as con:
        con.executescript(TABELAS)
        if not diagnostico.preparar(con):raise ValueError('Esta base não é de um jogador.')
        de, valores = sem_escolhas(con, json.loads(filtros))
        fila, solta = con.execute('SELECT p.id,p.pgn ' + de + ' ORDER BY p.data DESC,r.hora DESC,p.id LIMIT ?', (*valores, int(quantas))).fetchall(), de_variante(con)
        lugares = 1 if solta else max(1, min(equipe.LUGARES, len(fila)))
        ajustes = {**(motores.preparo(exe)['ajustes'] if solta else {}), 'Threads': max(1, (os.cpu_count() or 2) // 2) if lugares == 1 else 1, 'Hash': 64}
        livres, abertos, nome = queue.SimpleQueue(), [uci.Engine() for _ in range(lugares)], 'Contando os lances de máquina'
        for m in abertos:livres.put(m)

        def contar(item):
            motor = livres.get()
            try:return item[0], lugares_dos_lances(motor, exe, zlib.decompress(item[1]).decode(), ajustes)
            finally:livres.put(motor)

        try:
            with ThreadPoolExecutor(lugares) as fios:
                comeco = time.monotonic()
                avisar(fase=nome, feito=0, total=len(fila), unidade='partidas')
                for n, feita in enumerate(as_completed([fios.submit(contar, x) for x in fila])):
                    try:numero, marcas = feita.result()
                    except BaseException:
                        fios.shutdown(wait=False, cancel_futures=True)
                        raise
                    con.execute('INSERT OR REPLACE INTO escolhas VALUES(?,?,?)', (numero, TRES, marcas))
                    con.commit()
                    resta = (time.monotonic() - comeco) / (n + 1) * (len(fila) - n - 1) if n + 1 >= 2 * lugares else None
                    avisar(fase=nome, feito=n + 1, total=len(fila), unidade='partidas', **(dict(resta=round(resta)) if resta else {}))
        finally:
            for m in abertos:m.close()
    avisar(fim=True, base=ident, aviso='Nenhuma partida nova para contar.' if not fila else '1 partida contada.' if len(fila) == 1 else '%d partidas contadas.' % len(fila))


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


if __name__ == '__main__':executar(dict(erros=tarefa_erros, escolhas=tarefa_escolhas), 'Lichess')
