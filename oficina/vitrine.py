"""Fotos da apresentação (docs/img). STOCKFISH=... python3 -B oficina/vitrine.py [grupos]  Com IDIOMA=en, a tela sai em inglês. Usa perfil temporário: nada do usuário aparece."""
import os, sys, time, json
from pathlib import Path
R = Path(__file__).resolve().parents[1];grupos = sys.argv[1:] or ['analise', 'tres', 'jogos', 'cburnett', 'casa'];sys.argv = ['x'];sys.path.insert(0, str(R / 'tests'))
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
print(p.errors);p.close();app.fechar()
