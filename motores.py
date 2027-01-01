#!/usr/bin/env python3
"""Motores de xadrez UCI: acha os instalados, baixa os do catálogo e confere cada um antes de usar.

O catálogo aponta para as publicações oficiais no GitHub. O arquivo só é executado se a
impressão digital (SHA-256) for a mesma que o GitHub informou quando o catálogo foi escrito.
"""
import fnmatch, hashlib, json, os, platform, re, shutil, sys, tarfile, tempfile, threading, time, zipfile
from pathlib import Path
import tabelas
from bases import avisar, executar, pasta, pedir
from uci import HASH_MB, THREADS, Engine

# A FEN com bolso, mesmo vazio, é de crazyhouse. Só os motores marcados com essa variante a entendem.
CASA = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR[] w KQkq - 0 1'
INICIAL = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'
GITHUB = 'https://github.com/'
# A Maia é só a rede. Quem a abre é o programa da Leela, que não tem versão oficial para Linux: vale a do Homebrew.
BREW, ACESSO = 'https://ghcr.io/v2/homebrew/core/', {'Authorization': 'Bearer QQ=='}
NIVEIS = {
    1100: 'e1cf1cd0c96b8a4fa6a275f4b9fd54ed1ffebf9fe44641b9fceded310e9619c4',
    1200: 'ead4ba953f233ae732999ebc1e2b675378148527ebcfad2f0acbc5e4c224d98e',
    1300: '36195f87bf4761834baa0bf87472b18509a7261a9d7d6f1a8443261369a733f2',
    1400: 'd5353ea6766356dad2d28920c6692f37a5f30963767f1a3105d33b4d0af011e8',
    1500: '35ab6f20421d59e1df3b17c5a5016947af4c6761368ef84044a9a9c7619a9a00',
    1600: 'd2c9e5948581acf4b9fc0b1e720c5dc0fe64ce80cfc4a239d3f8a42e1176c876',
    1700: 'd277eacd792d340a30abb464dc65127254e65cac57abca17facc469889b96478',
    1800: '0031ad7c4256b1fd09fbebd28418d644d68b26cd2a45df4967ccf5c7ec9c4965',
    1900: 'e2f565f42d7cd9f122557e6dc4eb84e5bbaedceda1d404dc485d3611c7c97a12',
}
# O nome do arquivo é o nível. O carregador do sistema usa as bibliotecas desta pasta e nada é instalado fora dela.
MAIA = """#!/bin/sh
d=$(dirname "$(readlink -f "$0")")
exec /lib64/ld-linux-x86-64.so.2 --library-path "$d/lib" "$d/lc0" --weights="$d/maia-$(basename "$0").pb.gz" "$@"
"""
CRAZYARA = """#!/bin/sh
d=$(dirname "$(readlink -f "$0")")
cd "$d" && LD_LIBRARY_PATH="$d/lib" exec ./CrazyAra "$@"
"""
# uma: o motor só informa a melhor linha, sem alternativas. forca: lista CCRL Blitz de 22/12/2026, https://computerchess.org.uk/ccrl/404/
CATALOGO = [
    dict(id='stockfish-19', nome='Stockfish 19', forca=3805, licenca='GPL-3.0', nota='O mais forte e a referência para análise.', tamanho=81388977, precisa=[],
         url=GITHUB + 'official-stockfish/Stockfish/releases/download/sf_19/stockfish-linux-x86-64-universal.tar.gz',
         sha='9defc0d4e55d49c65a6d042f3e571a39fcea499ade6dbe741b53b8c65e03611f', dentro='stockfish/stockfish-linux-x86-64-universal'),
    dict(id='triumviratus-9', nome='Triumviratus 9', forca=3787, licenca='GPL-3.0', nota='Lançado em dezembro de 2026. A força é da versão 8.', tamanho=208876352, precisa=['avx2', 'bmi2'],
         url=GITHUB + 'Tors3/Triumviratus/releases/download/v9.0/Triumviratus_9.0_linux_avx2',
         sha='5eabe7a54494c22eb14462513a41991279220283dea693851621f753cb435e4b'),
    dict(id='plentychess-8', nome='PlentyChess 8', forca=3773, licenca='GPL-3.0', nota='Rede neural, escrito em C++.', tamanho=53602208, precisa=['avx2', 'bmi2'],
         url=GITHUB + 'Yoshie2000/PlentyChess/releases/download/b-v8.0.0/PlentyChess-8.0.0-linux-bmi2',
         sha='42ecf34dfb60c628921b67704cc0364b4444f5dfccfac7ea1d644ec5da27d904'),
    dict(id='reckless-0-9', nome='Reckless 0.9', forca=3770, licenca='AGPL-3.0', nota='Finalista do campeonato TCEC em 2026.', tamanho=65004440, precisa=['avx2'],
         url=GITHUB + 'codedeliveryservice/Reckless/releases/download/v0.9.0/reckless-linux-avx2',
         sha='09ba1634faaffec55d237a7efecfb27d5152f6f1400f24dd63af9bde00a054f6'),
    dict(id='coda-0-9', nome='Coda 0.9.5', forca=3769, licenca='GPL-3.0', nota='A força é da versão 0.9.4.', tamanho=98475488, precisa=['avx2', 'bmi2'],
         url=GITHUB + 'adamtwiss/coda/releases/download/v0.9.5/coda-0.9.5-linux-x86-64-v3',
         sha='2c5c5b257001fdde1381d6c4c18ebb78c7554eeb0468806c30c3c11c4e2f0230'),
    dict(id='hobbes-4', uma=True, nome='Hobbes 4', forca=3759, licenca='MIT', nota='Rede neural, escrito em Rust.', tamanho=91996560, precisa=['avx2'],
         url=GITHUB + 'kelseyde/hobbes-chess-engine/releases/download/4.0/hobbes-linux-avx2',
         sha='d558de76f1487863d21528d84a1fed8fe4462b44da726bda90415cd46ee8cdde'),
    dict(id='pawnocchio-2', uma=True, nome='Pawnocchio 2', forca=3759, licenca='GPL-3.0', nota='Rede neural, escrito em Zig.', tamanho=70186576, precisa=['avx2', 'bmi2'],
         url=GITHUB + 'JonathanHallstrom/pawnocchio/releases/download/v2.0.1/pawnocchio-2.0.1-linux-x86_64_v3',
         sha='4c8b88c2d1f8140b738a3dbbfe65837dbe8c5ff0357f89b54031e003fa4b8fcd'),
    dict(id='viridithas-20', uma=True, nome='Viridithas 20', forca=3751, licenca='AGPL-3.0', nota='Rede neural, escrito em Rust.', tamanho=57800608, precisa=['avx2', 'bmi2'],
         url=GITHUB + 'cosmobobak/viridithas/releases/download/v20.0.0/viridithas-20-linux-x86-64-v3',
         sha='eb53de2fde546f3ba294407e3e8986dc3859bb1818f2ef4cf2fd85d077779973'),
    dict(id='stormphrax-8', nome='Stormphrax 8', forca=3747, licenca='GPL-3.0', nota='Rede neural, escrito em C++.', tamanho=56785872, precisa=['avx2', 'bmi2'],
         url=GITHUB + 'Ciekce/Stormphrax/releases/download/v8.0.0/stormphrax-8.0.0-avx2-bmi2',
         sha='01aa7cfa6135a5ddd24ad80a85945b0b1c310d7f1f3fb41e3bea4951f38ef8f7'),
    dict(id='justbot-0-6', uma=True, nome='JustBot 0.6', forca=3747, licenca='AGPL-3.0', nota='O menor arquivo entre os mais fortes.', tamanho=26046264, precisa=['avx2'],
         url=GITHUB + 'HasanFakih21/JustBot/releases/download/v0.6.0/justbot-linux-avx2',
         sha='d53d0bba667951812497fefcf7849271acb8fc0c011676273d4f854c752a0391'),
    dict(id='lynx-1-11', uma=True, nome='Lynx 1.11', forca=3364, licenca='MIT', nota='Sem rede neural, com avaliação clássica. Leve, um estilo diferente dos outros.', tamanho=14278102, precisa=[],
         url=GITHUB + 'lynx-chess/Lynx/releases/download/v1.11.0/Lynx-1.11.0-linux-x64.zip',
         sha='123faf887673c2b7a018132c3909c785693c9a33e3793fc7a69c25a3e27e396c'),
    dict(id='maia', nome='Maia', forca=0, licenca='GPL-3.0', tamanho=58927571, precisa=[], url=GITHUB + 'CSSLab/maia-chess', niveis=list(NIVEIS), comando=MAIA,
         nota='Joga como gente, com os erros de cada nível. Nove adversários, de 1100 a 1900. Não serve para análise.', partes=[
             dict(url=BREW + 'lc0/blobs/sha256:1a93866bbecf3dc8dedea5c51bc9028e0743bbb0a68648a40a72930da9d2b221', acesso=ACESSO,
                  sha='1a93866bbecf3dc8dedea5c51bc9028e0743bbb0a68648a40a72930da9d2b221', leva={'lc0/*/libexec/lc0': 'lc0'}),
             dict(url=BREW + 'abseil/blobs/sha256:6dea888d16304b96a1a0daf107f9ce755c502e046d8dde0c0fbb00a2bf0abde9', acesso=ACESSO,
                  sha='6dea888d16304b96a1a0daf107f9ce755c502e046d8dde0c0fbb00a2bf0abde9', leva={'abseil/*/lib/libabsl_*.so.*': 'lib/'}),
             dict(url=BREW + 'openblas/blobs/sha256:e144980ce9ba119e05b4683cda44ac25e6ac01e5cdb550fc9ae404959ce0522c', acesso=ACESSO,
                  sha='e144980ce9ba119e05b4683cda44ac25e6ac01e5cdb550fc9ae404959ce0522c', leva={'openblas/*/lib/libopenblasp-*.so': 'lib/libopenblas.so.0'}),
             *[dict(url=GITHUB + 'CSSLab/maia-chess/releases/download/v1.0/maia-%d.pb.gz' % n, sha=h, guarda='maia-%d.pb.gz' % n) for n, h in NIVEIS.items()]]),
    # Crazyhouse. O GitHub não publica a impressão digital destes arquivos, que são antigos: foi calculada em 24/12/2026.
    # A da rede confere com o próprio nome dela.
    dict(id='fairy-casa', nome='Fairy-Stockfish', variante='crazyhouse', forca=0, licenca='GPL-3.0', nota='Responde na hora. É o indicado para analisar crazyhouse.', tamanho=60868443, precisa=['avx2', 'bmi2'],
         url=GITHUB + 'fairy-stockfish/Fairy-Stockfish', fixos={'UCI_Variant': 'crazyhouse', 'EvalFile': 'crazyhouse-8ebf84784ad2.nnue'}, partes=[
             dict(url=GITHUB + 'fairy-stockfish/Fairy-Stockfish/releases/download/fairy_sf_14/fairy-stockfish_x86-64-bmi2', guarda='motor',
                  sha='9c8ff22d7474100cf067a8f2a83b278619369997aa9d0e69284c465f160e3419'),
             dict(url=GITHUB + 'gbtami/Fairy-Stockfish-NNUE-Catalogue/releases/download/networks/crazyhouse-8ebf84784ad2.nnue', guarda='crazyhouse-8ebf84784ad2.nnue',
                  sha='8ebf84784ad20fa33df403e60211818a7486db7cb8c3decfc86a80238d254f43')]),
    dict(id='crazyara', nome='CrazyAra', variante='crazyhouse', forca=0, licenca='GPL-3.0', nota='Pensa por rede neural, com outro estilo. Leva um segundo para a primeira sugestão.', tamanho=75352516, precisa=['avx2'],
         url=GITHUB + 'QueensGambit/CrazyAra', fixos={'UCI_Variant': 'crazyhouse'}, comando=CRAZYARA, partes=[
             dict(url=GITHUB + 'QueensGambit/CrazyAra/releases/download/0.9.5/CrazyAra_ClassicAra_MultiAra_0.9.5.post0_Linux_MKL.zip',
                  sha='439771ae9d166918e5486005bdcc880faaf8d7edf1958919347bd00eab8efb5b',
                  leva={'CrazyAra': 'CrazyAra', 'libmxnet.so': 'lib/libmxnet.so', 'libiomp5.so': 'lib/libomp.so.5', 'LICENSE_*': 'licencas/', 'AUTHORS_CRAZYARA': 'licencas/'}),
             dict(url=GITHUB + 'QueensGambit/CrazyAra/releases/download/0.7.0/model-os-96-risev2.zip',
                  sha='3726b7e68e669de6154ef8d3689796a4a5d723bd908b514b854587bf148a708e',
                  leva={'*/model/*.params': 'model/CrazyAra/crazyhouse/', '*/model/*-symbol.json': 'model/CrazyAra/crazyhouse/'})]),
]
# Motores UCI que as distribuições costumam instalar.
CONHECIDOS = 'stockfish lc0 ethereal berserk fruit toga2 glaurung komodo rubichess'.split()
trava = threading.RLock()


def catalogo():
    outro = os.environ.get('GAMBITO_CATALOGO')
    if outro:return json.loads(Path(outro).read_text())
    if platform.system() != 'Linux' or platform.machine() != 'x86_64':return []
    try:tem = set(re.search(r'^flags\s*:(.*)$', Path('/proc/cpuinfo').read_text(), re.M)[1].split())
    except (OSError, TypeError):tem = set()
    return [m for m in CATALOGO if set(m['precisa']) <= tem]


def registro():
    try:return json.loads((pasta() / 'motores.json').read_text())
    except (OSError, ValueError):return {}


def gravar(r):
    novo = pasta() / 'motores.novo'
    novo.write_text(json.dumps(r, ensure_ascii=False, indent=1))
    os.replace(novo, pasta() / 'motores.json')


def de_casa(fen):
    return isinstance(fen, str) and '[' in fen


def para_casa(motor=None):
    """O motor de crazyhouse pedido ou, sem pedido, o primeiro instalado, na ordem do catálogo."""
    r = registro()
    if motor:
        if r.get(motor, {}).get('variante') != 'crazyhouse':raise ValueError('Este motor não joga crazyhouse.')
        return motor
    ordem = [m['id'] for m in CATALOGO if m.get('variante')]
    tem = sorted((i for i, m in r.items() if m.get('variante') == 'crazyhouse'), key=lambda i: ordem.index(i) if i in ordem else 99)
    if not tem:raise ValueError('Nenhum motor de crazyhouse instalado.')
    return tem[0]


def fixos(m):
    """O que este motor sempre recebe ao abrir, antes dos ajustes da pessoa."""
    return m['fixos'] if m.get('fixos') else de_tabelas()


def testar(caminho, ajustes=None, fen=INICIAL):
    """Abre o motor, pede um lance e devolve o nome que ele informa."""
    motor = Engine()
    try:r = motor.search(str(caminho), fen, 100, 1, -1, None, None, None, lambda: False, None, ajustes)
    except Exception:r = {}
    finally:motor.close()
    if not (r.get('lines') and r.get('engine')):raise ValueError('Este arquivo não respondeu como um motor UCI, ou não funciona neste processador.')
    return r['engine']


def assinatura(f):
    s = os.stat(f)
    return [s.st_size, int(s.st_mtime)]


def ident(caminho):
    return 'pc-' + hashlib.sha256(str(caminho).encode()).hexdigest()[:10]


def lista(principal=None):
    """Motores prontos para uso. Os do sistema são testados uma vez e lembrados."""
    with trava:
        r, mudou = registro(), False
        achados = [principal] if principal else []
        for n in CONHECIDOS:achados += [shutil.which(n), '/usr/games/' + n]
        vistos = {os.path.realpath(m['caminho']) for m in r.values()}
        for f in achados:
            if not f or not os.access(f, os.X_OK) or not os.path.isfile(f) or os.path.realpath(f) in vistos:continue
            vistos.add(os.path.realpath(f))
            try:nome = testar(f)
            except ValueError:nome = ''
            r[ident(f)], mudou = dict(nome=nome, caminho=str(f), origem='sistema', sinal=assinatura(f)), True
        for i, m in list(r.items()):
            if not os.path.isfile(m['caminho']):
                del r[i]
                mudou = True
            elif m['origem'] != 'baixado' and m['sinal'] != assinatura(m['caminho']):
                # O arquivo foi trocado, por atualização do sistema por exemplo.
                try:m['nome'] = testar(m['caminho'])
                except ValueError:m['nome'] = ''
                m['sinal'], mudou = assinatura(m['caminho']), True
        if mudou:gravar(r)
        base = os.path.realpath(principal) if principal else None
        forcas = {k: m['forca'] for m in CATALOGO for k in (m['id'], m['nome'])}
        return [dict(id=i, nome=m['nome'], origem=m['origem'], licenca=m.get('licenca', ''), principal=os.path.realpath(m['caminho']) == base,
                     ajustes=len(m.get('ajustes', {})), grupo=m.get('grupo', ''), variante=m.get('variante', ''),
                     forca=forcas.get(i) or forcas.get(m['nome']) or 0, regua='stockfish' in m['nome'].lower())
                for i, m in r.items() if m['nome']]


def caminho(i):
    m = registro().get(i)
    if not m or not os.access(m['caminho'], os.X_OK):raise ValueError('Motor não encontrado.')
    return m['caminho']


def sem_registro(f):
    return all(m['caminho'] != f for m in registro().values())


def indicar(f):
    f = os.path.abspath(os.path.expanduser(f.strip().strip('\'"')))
    if not os.path.isfile(f):raise ValueError('Não há um arquivo neste caminho.')
    if not os.access(f, os.X_OK):raise ValueError('O arquivo não está marcado como executável.')
    nome = testar(f)
    with trava:
        r = registro()
        if any(os.path.realpath(m['caminho']) == os.path.realpath(f) for m in r.values()):raise ValueError('Este motor já está na lista.')
        r[ident(f)] = dict(nome=nome, caminho=f, origem='indicado', sinal=assinatura(f))
        gravar(r)
    return nome


def remover(i):
    """Apaga o que o Seadevil baixou. Motor de fora só sai da lista."""
    with trava:
        r = registro()
        grupo = [k for k, m in r.items() if m.get('grupo') == i]
        if grupo:
            for k in grupo:del r[k]
            gravar(r)
            return shutil.rmtree(pasta() / 'motores' / i, ignore_errors=True)
        m = r.get(i)
        if not m or m['origem'] == 'sistema':raise ValueError('Este motor faz parte do sistema.')
        del r[i]
        gravar(r)
        if m['origem'] == 'baixado':shutil.rmtree(pasta() / 'motores' / i, ignore_errors=True)


# --- Ajustes. O que o próprio Seadevil controla, ou não usa, fica fora da tela.
RESERVADAS = {'multipv', 'skill level', 'ponder', 'uci_chess960', 'uci_variant', 'uci_analysemode', 'uci_opponent', 'uci_engineabout'}
# Não fazem sentido no crazyhouse, ou trocariam o que faz o motor funcionar aqui.
ALHEIAS = {'protocol', 'variantpath', 'syzygypath', 'syzygyprobedepth', 'syzygyprobelimit', 'syzygy50moverule', 'tsumemode', 'model_directory', 'context', 'first_device_id', 'last_device_id', 'log_file', 'fixed_movetime', 'nodes', 'nodes_limit', 'simulations', 'timeout_ms'}


def memoria():
    try:return os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') >> 20
    except (OSError, ValueError):return 2048


def opcoes(i):
    """Opções do motor, com o padrão do Seadevil e o valor escolhido pelo usuário."""
    motor = Engine()
    try:todas = motor.describe(caminho(i))
    except (OSError, RuntimeError, TimeoutError):raise ValueError('O motor não abriu.')
    finally:motor.close()
    dono = registro()[i]
    meus, saida = dono.get('ajustes', {}), []
    for o in todas:
        n = o['nome'].lower()
        if n in RESERVADAS or o['tipo'] == 'button' or o['nome'] in dono.get('fixos', {}):continue
        if dono.get('variante') and n in ALHEIAS:continue
        # Limites do computador. Memória demais travaria a máquina inteira.
        if n == 'threads':o.update(padrao=min(THREADS, o['max'] or THREADS), max=min(o['max'] or 1024, os.cpu_count() or 1))
        if n == 'hash':o.update(padrao=min(HASH_MB, o['max'] or HASH_MB), max=min(o['max'] or 1 << 20, max(HASH_MB, memoria() // 2)))
        saida.append(dict(o, valor=meus.get(o['nome'], o['padrao'])))
    return dict(nome=registro()[i]['nome'], opcoes=saida, tabelas=bool(tabelas.pronta()))


def conferir(o, v):
    if o['tipo'] == 'check' and type(v) is bool:return v
    if o['tipo'] == 'spin' and type(v) is int and (o['min'] is None or v >= o['min']) and (o['max'] is None or v <= o['max']):return v
    if o['tipo'] == 'combo' and v in o.get('var', []):return v
    # Uma quebra de linha viraria outro comando para o motor.
    if o['tipo'] == 'string' and isinstance(v, str) and len(v) <= 500 and v.isprintable():return v.strip()
    raise ValueError('Valor inválido em %s.' % o['nome'])


def ajustar(i, novos):
    """Guarda só o que foge do padrão, depois de ver o motor jogar com esses valores."""
    tem = {o['nome']: o for o in opcoes(i)['opcoes']}
    if not isinstance(novos, dict) or not set(novos) <= set(tem):raise ValueError('Opção desconhecida.')
    novos = {n: conferir(tem[n], v) for n, v in novos.items()}
    novos = {n: v for n, v in novos.items() if v != tem[n]['padrao']}
    if novos:
        dono = registro()[i]
        try:testar(caminho(i), {**fixos(dono), **novos}, CASA if dono.get('variante') else INICIAL)
        except ValueError:raise ValueError('O motor não respondeu com esses valores. Nada mudou.')
    with trava:
        r = registro()
        r[i]['ajustes'] = novos
        gravar(r)
    return len(novos)


def de_tabelas():
    d = tabelas.pronta()
    return {'SyzygyPath': str(d)} if d else {}


def preparo(exe):
    """O que enviar ao motor ao abrir (tabelas de finais e ajustes do usuário) e, se ele imita gente, o nome."""
    real = os.path.realpath(exe)
    m = next((m for m in registro().values() if os.path.realpath(m['caminho']) == real), {})
    if m.get('grupo'):return dict(ajustes={'Threads': 1, 'VerboseMoveStats': True, 'PolicyTemperature': '1.0'}, humano=m['nome'])
    return dict(ajustes={**fixos(m), **m.get('ajustes', {})})


def tarefa_baixar(i):
    m = next((m for m in catalogo() if m['id'] == i), None)
    if not m:raise ValueError('Motor fora do catálogo.')
    if shutil.disk_usage(pasta()).free < m['tamanho'] * 4:raise ValueError('Não há espaço suficiente no disco.')
    with tempfile.TemporaryDirectory(dir=pasta(), prefix='baixando-') as d:
        destino, pacote = Path(d, 'pronto'), Path(d, 'pacote')
        destino.mkdir()
        exe = destino / 'motor'
        feito, prontos = 0, []
        for parte in m.get('partes') or [m]:
            feito = baixar(m, parte, pacote, feito)
            if 'leva' in parte:abrir_partes(pacote, parte['leva'], destino)
            elif 'guarda' in parte:os.replace(pacote, destino / parte['guarda'])
            else:abrir_pacote(pacote, m, exe)
        avisar(fase='Testando ' + m['nome'], feito=0, total=0)
        for n in m.get('niveis') or ['motor']:
            exe = destino / str(n)
            if 'comando' in m:exe.write_text(m['comando'])
            exe.chmod(0o700)
            prontos.append((n, testar(exe, m.get('fixos'), CASA if m.get('variante') else INICIAL)))
        nome = m['nome'] if m.get('variante') else prontos[0][1]
        final = pasta() / 'motores' / i
        final.parent.mkdir(exist_ok=True)
        shutil.rmtree(final, ignore_errors=True)
        os.replace(destino, final)
    r = registro()
    if 'niveis' in m:
        nome = m['nome']
        for n, _ in prontos:
            r['%s-%s' % (i, n)] = dict(nome='%s %s' % (nome, n), caminho=str(final / str(n)), origem='baixado', grupo=i, licenca=m['licenca'], fonte=m['url'], sinal=assinatura(final / str(n)))
    else:
        r[i] = dict(nome=nome, caminho=str(final / 'motor'), origem='baixado', licenca=m['licenca'], fonte=m['url'], sinal=assinatura(final / 'motor'))
        if m.get('variante'):r[i].update(variante=m['variante'], fixos=m['fixos'])
    gravar(r)
    avisar(fim=True, motor=i, aviso='Instalado: ' + nome + '.')


def baixar(m, parte, alvo, feito):
    conta, avisado = hashlib.sha256(), 0
    with pedir(parte['url'], parte.get('acesso'), prazo=60) as r, open(alvo, 'wb') as saida:
        while pedaco := r.read(1 << 17):
            saida.write(pedaco)
            conta.update(pedaco)
            feito += len(pedaco)
            if feito > m['tamanho'] * 2:raise ValueError('O arquivo não é o esperado. Nada foi instalado.')
            if time.monotonic() - avisado > .3:
                avisado = time.monotonic()
                avisar(fase='Baixando ' + m['nome'], feito=feito, total=m['tamanho'])
    if conta.hexdigest() != parte['sha']:raise ValueError('O arquivo não confere com o publicado pelo autor. Nada foi instalado.')
    return feito


def abrir_partes(pacote, leva, destino):
    """Tira do pacote só os arquivos da lista. O nome de destino é nosso, nunca o caminho que veio no pacote."""
    achou = set()

    def tirar(caminho, abrir):
        for molde, nome in leva.items():
            if not fnmatch.fnmatch(caminho, molde):continue
            alvo = destino / (nome + Path(caminho).name if nome.endswith('/') else nome)
            alvo.parent.mkdir(parents=True, exist_ok=True)
            with abrir() as a, open(alvo, 'wb') as b:shutil.copyfileobj(a, b)
            alvo.chmod(0o700)
            achou.add(molde)
    if zipfile.is_zipfile(pacote):
        with zipfile.ZipFile(pacote) as z:
            for membro in z.infolist():
                # Atalhos dentro do zip vêm como arquivos comuns com o destino escrito. Nenhum da lista é atalho.
                if not membro.is_dir() and membro.external_attr >> 28 != 0o12:tirar(membro.filename, lambda: z.open(membro))
    else:
        with tarfile.open(pacote) as t:
            for membro in t:
                if membro.isfile():tirar(membro.name, lambda: t.extractfile(membro))
    if achou != set(leva):raise ValueError('Pacote inesperado.')


def abrir_pacote(pacote, m, exe):
    """Tira do pacote só o executável. Nenhum outro arquivo é gravado."""
    with open(pacote, 'rb') as f:inicio = f.read(4)
    if inicio == b'PK\x03\x04':
        with zipfile.ZipFile(pacote) as z:
            dentro = m.get('dentro') or max(z.infolist(), key=lambda x: x.file_size).filename
            with z.open(dentro) as a, open(exe, 'wb') as b:shutil.copyfileobj(a, b)
    elif inicio[:2] == b'\x1f\x8b':
        with tarfile.open(pacote) as t:
            membro = t.getmember(m['dentro'])
            if not membro.isfile():raise ValueError('Pacote inesperado.')
            with t.extractfile(membro) as a, open(exe, 'wb') as b:shutil.copyfileobj(a, b)
    else:os.replace(pacote, exe)


if __name__ == '__main__':executar(dict(baixar=tarefa_baixar), 'site do motor')
