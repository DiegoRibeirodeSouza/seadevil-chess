"""Fotos da apresentação (docs/img). STOCKFISH=... python3 -B oficina/vitrine.py [grupos]  Com IDIOMA=en, a tela sai em inglês. Usa perfil temporário: nada do usuário aparece."""
import os, sys, time, json
from pathlib import Path
R = Path(__file__).resolve().parents[1];grupos = sys.argv[1:] or ['analise', 'tres', 'jogos', 'cburnett', 'casa', 'mestre'];sys.argv = ['x'];sys.path.insert(0, str(R / 'tests'))
os.environ.setdefault("GAMBITO_CHROME", "--use-angle=gl")  # o 3D pede a placa de vídeo
from navegador import *
L = "e4 d6 d4 Nf6 Nc3 g6 Be3 Bg7 Qd2 c6 f3 b5 Nge2 Nbd7 Bh6 Bxh6 Qxh6 Bb7 a3 e5 O-O-O Qe7 Kb1 a6 Nc1 O-O-O Nb3 exd4 Rxd4 c5 Rd1 Nb6 g3 Kb8 Na5 Ba8 Bh3 d5 Qf4+ Ka7 Rhe1 d4 Nd5 Nbxd5 exd5 Qd6 Rxd4 cxd4 Re7+ Kb6 Qxd4+ Kxa5 b4+ Ka4 Qc3 Qxd5 Ra7 Bb7 Rxb7 Qc4 Qxf6 Kxa3 Qxa6+ Kxb4 c3+ Kxc3 Qa1+ Kd2 Qb2+ Kd1 Bf1 Rd2 Rd7 Rxd7 Bxc4 bxc4 Qxh8 Rd3 Qa8 c3 Qa4+ Ke1 f4 f5 Kc1 Rd2 Qa7".split()
PGN = '[Event "Hoogovens"]\n[Site "Wijk aan Zee"]\n[Date "1999.01.20"]\n[White "Kasparov, Garry"]\n[Black "Topalov, Veselin"]\n[WhiteElo "2812"]\n[BlackElo "2700"]\n[Result "1-0"]\n\n' + ' '.join(('%d. ' % (i // 2 + 1) if i % 2 == 0 else '') + m for i, m in enumerate(L)) + ' 1-0'
if os.environ.get('IDIOMA') == 'en':(Path(DADOS.name) / 'idioma').write_text('en')
app, url = serve();p = Page(url, (1600, 1000));p.until(READY);p.js("globalThis.softScene=true;1")
conj = lambda n, v=0:p.js("cfg.pieceStyle=pieceSets.indexOf('%s');cfg.view=%d;draw();1" % (n, v))
if 'analise' in grupos:
    p.js('cfg.ms=300;readGame(%s)' % json.dumps(PGN));p.click('review');p.until('!reviewing', 90);p.js("!power&&$('power').click();go(46);1");conj('Barroco');time.sleep(3);p.js("$('toast').style.visibility='hidden';1");p.shot('analise')
    p.click('openReport');time.sleep(1.5);p.shot('relatorio');p.key('Escape')
    conj('Barroco', 1);p.until("scene.sets[set3d()]?.ready", 25);p.js("turnTo(-26,54);tilt.zoom*=1.24;restView();placeBoard();paintSoon();1");time.sleep(2.5);p.shot('tres-analise')
if 'tres' in grupos:
    p.js("setup(start,'e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d4 exd4 cxd4'.split(' '),{power:false});cfg.arrows=false;power&&$('power').click();1")
    for n in ('Barroco', 'Vivo', 'Vapor', 'Mármore', 'Fibonacci', 'Bronze'):
        conj(n, 1);p.until("scene.sets[set3d()]?.ready", 25);p.js("tilt.zoom=1;turnTo(-28,56);tilt.zoom*=1.75;restView();placeBoard();paintSoon();1");time.sleep(1);p.shot('3d-' + n)
if 'jogos' in grupos:
    p.js("setup(start,'e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d4 exd4'.split(' '),{power:false});cfg.arrows=false;power&&$('power').click();1")
    for n in ('Barroco', 'Egito', 'Porcelana', 'Fossa', 'Sertão', 'Vapor', 'Corcel', 'Seadevil', 'Buril'):conj(n);time.sleep(.7);p.shot('2d-' + n)
if 'cburnett' in grupos:
    p.js("cfg.ms=1500;setup(start,'e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d4 exd4'.split(' '),{power:true});1");conj('Cburnett');time.sleep(5);p.shot('cburnett')
    conj('Cburnett', 1);p.until("scene.sets[set3d()]?.ready", 25);p.js("turnTo(-26,54);tilt.zoom*=1.24;restView();placeBoard();paintSoon();1");time.sleep(2);p.shot('cburnett-3d')
if 'casa' in grupos:
    # Usa o Fairy-Stockfish já instalado neste computador, só para leitura.
    aqui = json.loads((Path.home() / '.local/share/gambito/motores.json').read_text())['fairy-casa']
    (Path(DADOS.name) / 'motores.json').write_text(json.dumps({'fairy-casa': aqui}));p.js("loadMotors();1");time.sleep(1);p.js("newCasa();1");time.sleep(1)
    p.js("readGame('[Event \"Crazyhouse\"]\\n[Variant \"Crazyhouse\"]\\n\\n1. e4 e5 2. Nf3 Nc6 3. Bc4 Nf6 4. d3 Bc5 5. O-O O-O 6. Bg5 h6 7. Bxf6 Qxf6 8. Nc3 Bxf2+ 9. Rxf2 d6 10. Nd5 Qd8 11. N@f5 Bxf5 12. exf5 P@g4 *');go(path.length-1);1");conj('Cburnett');p.until(READY, 20);time.sleep(4);print(p.js("[g.fen(),$('engineName').textContent,rows.length]"));p.shot('crazyhouse')
if 'mestre' in grupos:
    # As telas pessoais com partidas de Mikhail Tal a partir de 1970, baixadas do PGN Mentor e lidas da base deste computador. Nada do usuário aparece.
    import sqlite3, zlib, bases
    from contextlib import closing
    EN = os.environ.get('IDIOMA') == 'en';diz = lambda pt, en:en if EN else pt
    guardada = Path(os.environ.get('GAMBITO_VITRINE', '/nada'));f = bases.pasta() / 'bases' / 'lichess-tal.sqlite';f.parent.mkdir(exist_ok=True)
    if guardada.exists():f.write_bytes(guardada.read_bytes())
    else:
        con = sqlite3.connect('file:%s?mode=ro' % (Path.home() / '.local/share/gambito/bases/mestres-pgnmentor.sqlite'), uri=True)
        textos = [zlib.decompress(r[0]).decode().rstrip() + '\n\n' for r in con.execute("SELECT pgn FROM partidas WHERE (brancas LIKE 'Tal,%' OR pretas LIKE 'Tal,%') AND data>='1970' AND elo>0 ORDER BY data")]
        with closing(bases.abrir(f, True)) as con:
            bases.importar(con, ''.join(textos).encode().splitlines(True))
            con.executemany('INSERT OR REPLACE INTO sobre VALUES(?,?)', [('nome', 'Mikhail Tal'), ('jogador', 'Tal, Mihail')]);con.commit()
        print(len(textos), 'partidas')
    p.js("openMine();1");p.until("view==='retrato'||!!myBase()", 20)
    if not guardada.exists():
        p.js("ask('examinar',{base:myBase().id,quantas:%s,nivel:2,filtros:{}}).then(()=>1)" % os.environ.get('QUANTAS', '60'));time.sleep(2)
        fim = time.time() + 540
        while time.time() < fim and p.js("ask('andamento',{}).then(t=>!t.fim&&!t.erro)"):time.sleep(1)
        print(p.js("ask('andamento',{}).then(t=>JSON.stringify(t))"))
        if os.environ.get('GAMBITO_VITRINE'):
            with closing(sqlite3.connect(f)) as a, closing(sqlite3.connect(guardada)) as b:a.backup(b)
    else:
        import gambito
        pede = lambda qual, **d:gambito.professor(qual, d)
        conj('Cburnett');p.js("cfg.dark=false;1")
        p.js("openStats();1");p.until("view==='estatisticas'&&!!$('statBody')")
        for tab in ('resumo', 'raiox', 'lances', 'aberturas'):
            p.js("$('statTabs').querySelector('[data-v=%s]').click()" % tab);p.until("$('statBody').children.length>0&&!$('statBody').querySelector('[role=status]')", 30);time.sleep(1.2);p.shot('mestre-' + tab)
        p.js("$('statTabs').querySelector('[data-v=resumo]').click();1");time.sleep(1.5);p.js("[...document.querySelectorAll('#statBody .panel')].find(x=>/^(Rating)/.test(x.textContent.trim())).scrollIntoView();1");time.sleep(.5);p.shot('mestre-rating');p.js("$('statTabs').querySelector('[data-v=aberturas]').click()");time.sleep(1.5)
        p.js("document.querySelector('#statAlbum')?.scrollIntoView();1");time.sleep(.5);p.shot('mestre-album')
        p.js("playOpening(...(x=>[mother(x.name),x.name])(findOpening(%s)));1" % json.dumps(diz('Siciliana Najdorf', 'Sicilian Najdorf')));p.until("$('modal').open&&openShow.i===openShow.line.moves.length&&!openShow.play", 30);time.sleep(.5);p.shot('mestre-minitabuleiro');p.js("closeModal();1")
        p.js("openStart();1");p.until("view==='inicio'&&!!meet?.e", 60);time.sleep(1);p.shot('mestre-inicio')
        p.js("meetPlay(new Chess(meet.e.fen).move(obj((meet.e.linhas[1]||meet.e.linhas[0]).uci)));1");time.sleep(5);p.shot('mestre-inicio-respostas')
        pede('propor_treinos', titulo=diz('A calma depois do erro', 'Staying calm after a mistake'), recado=diz('Com vantagem, você converte muito bem. O ponto a treinar é o lance seguinte a um erro.', 'With an advantage you convert very well. The point to train is the move right after a mistake.'), treinos=[
            dict(tipo='erros', motivo=diz('Nos três lances depois de um erro, você erra 14,7 vezes em cem. No resto da partida, 3,0.', 'In the three moves after a mistake you err 14.7 times in a hundred. In the rest of the game, 3.0.')),
            dict(tipo='jogar', abertura='Defesa Siciliana', lado='brancas', forca=2000, motivo=diz('Você já a jogou em 301 partidas. Vale treinar as posições difíceis dela.', 'You have played it in 301 games. Its difficult positions are worth training.')),
            dict(tipo='final', final='lucena', motivo=diz('Quase metade dos seus erros graves acontece no final.', 'Almost half of your blunders happen in the endgame.'))])
        time.sleep(1.5);p.shot('mestre-treino')
        pede('mostrar_estatistica', painel='erro_em_sequencia', texto=diz('Compare as duas linhas. **O que muda no seu jogo logo depois de um erro?**', 'Compare the two lines. **What changes in your play right after a mistake?**'));time.sleep(1);p.shot('mestre-professor')
        p.js("toAnalysis?.();setup(start,%s);1" % json.dumps('e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6 Bg5 e6 f4'.split()))
        p.js("ask('diario-guardar',{titulo:%s,texto:%s,humor:'',...diaryContext()}).then(()=>openDiary());1" % tuple(json.dumps(x) for x in (diz('Najdorf com Bg5', 'Najdorf with Bg5'), diz('O peão em f4 prepara e5. Antes de atacar, conferir se o bispo em g5 está seguro.', 'The pawn on f4 prepares e5. Before attacking, check that the bishop on g5 is safe.'))));time.sleep(2);p.shot('mestre-diario')
print(p.errors);p.close();app.fechar()
