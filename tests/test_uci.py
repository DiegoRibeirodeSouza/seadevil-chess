"""Teste de integração com dublê UCI. Não requer Stockfish instalado."""
import socket, struct, sys, tempfile, time, unittest, threading, urllib.request, json, urllib.error
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import os
os.environ['GAMBITO_DADOS']=tempfile.mkdtemp(prefix='gambito-dados-')
os.environ['GAMBITO_SEM_CHAVEIRO']='1'
import gambito as app
from uci import Engine, command, opcao

class UCI(unittest.TestCase):
    def test_quadro_de_aviso_do_zstd(self):
        """Os meses recentes do Lichess começam por um bloco que não tem dados."""
        import subprocess, bases
        texto = b'[Event "x"]\n\n1. e4 *\n'
        with tempfile.TemporaryDirectory() as d:
            f = Path(d, 'mes.pgn.zst')
            for inicio in (b'', b'P*M\x18\x04\x00\x00\x00abcd', b'_*M\x18\x00\x00\x00\x00'):
                f.write_bytes(inicio + subprocess.run(['zstd', '-qc'], input=texto, capture_output=True, check=True).stdout)
                aberto, conferir = bases.descompactar(f)
                with aberto:self.assertEqual(aberto.read(), texto)
                conferir()

    def test_conversa_com_os_motores(self):
        import uci
        antes = uci.conversa(0, 1)['ultima']
        for n in range(5):uci.anotar('A', '<', 'info depth %d' % n)
        uci.anotar('A', '<', 'bestmove e2e4 <b>' + 'x' * 900)
        d = uci.conversa(antes)
        self.assertEqual((len(d['linhas']), d['linhas'][0][2:], len(d['linhas'][-1][4])), (6, ['A', '<', 'info depth 0'], 600))
        self.assertEqual(uci.conversa(d['ultima'])['linhas'], [])
        # Entre processos segue só o último cálculo de cada busca.
        n, falas = uci.resumir(antes)
        self.assertEqual((n, [f[3][:12] for f in falas]), (d['ultima'], ['info depth 4', 'bestmove e2e']))
        for _ in range(7000):uci.anotar('A', '<', 'x')
        self.assertEqual(len(uci.CONVERSA), 6000)

    def test_exclusao_em_outra_aba(self):
        import torneio
        from unittest.mock import patch
        c=dict(motores=['a','b'],nomes=['A','B'],ritmo=['lance',100],desafio=False,voltas=1,semente=0)
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,GAMBITO_DADOS=d), patch.object(torneio,'conferir',return_value=c):
            antigo=torneio.criar(c)
            torneio.excluir(antigo)
            novo=torneio.criar(c)
            torneio.excluir(antigo)
            self.assertIsNotNone(torneio.ver(novo)['torneio'])
            self.assertGreater(novo,antigo)

    def test_cartao_durante_download(self):
        import bases, treino
        from contextlib import closing
        ident='lichess-teste'
        def arquivo(lance):return ('[White "Ana"]\n\n1. '+lance+' *').encode().splitlines(True)
        bases.criar(ident,arquivo('e4'),dict(jogador='Ana'))
        with closing(bases.abrir(bases.caminho(ident))) as con:
            con.executescript(treino.TABELAS)
            con.execute("INSERT INTO erros(partida,lance,lances,melhor) VALUES(1,0,'e2e4','d2d4')")
            con.commit()
        def baixar():
            treino.rever(ident,1,0,{'reps':2})
            yield from arquivo('d4')
        bases.criar(ident,baixar(),{})
        self.assertEqual(treino.erros(ident)['erros'][0]['cartao'],{'reps':2})
        def falha():raise ValueError('Incompleto')
        with self.assertRaises(ValueError):bases.criar(ident,arquivo('c4'),{},falha)
        with closing(bases.abrir(bases.caminho(ident))) as con:
            self.assertEqual(con.execute('SELECT count(*) FROM partidas').fetchone()[0],2)

    def test_excluir_na_largada(self):
        from unittest.mock import patch
        arena=app.Tarefa(lambda e:None)
        with patch.object(app,'arena',arena),patch.object(app.torneio,'excluir') as excluir,patch('subprocess.Popen') as abrir,patch('threading.Thread.start'):
            p=abrir.return_value
            p.poll.return_value=None
            with patch('os.killpg'):
                arena.iniciar('torneio','rodar',7)
                app.dados(dict(acao='torneio-excluir',id=6),'')
                p.terminate.assert_not_called()
                app.dados(dict(acao='torneio-excluir',id=7),'')
                p.terminate.assert_called_once()
                excluir.assert_called_with(7)
                self.assertFalse(arena.ativa())

    def test_pedido_com_espacos(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'São Paulo #2.pgn'
            f.write_text('1. e4')
            with patch.object(sys,'argv',['gambito','--janela',f.as_uri()]):
                self.assertEqual(app.programa.pedido(),str(f))
                self.assertEqual(app.programa.ler_arquivo(app.programa.pedido()),'1. e4')
            with patch.object(sys,'argv',['gambito',d+'/A%20B.pgn']):
                self.assertEqual(app.programa.pedido(),d+'/A%20B.pgn')
            with patch.object(sys,'argv',['gambito','file://outro/pasta/a.pgn']):
                self.assertEqual(app.programa.pedido(),'')

    def test_pgn_crescendo(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'partidas.pgn'
            with f.open('wb') as a:a.truncate(8_000_000)
            self.assertEqual(len(app.programa.ler_arquivo(f)),8_000_000)
            abrir=Path.open
            def cresceu(p,*args,**kw):
                with abrir(p,'ab') as a:a.write(b' ')
                return abrir(p,*args,**kw)
            with patch.object(Path,'open',cresceu),self.assertRaisesRegex(ValueError,'grande demais'):
                app.programa.ler_arquivo(f)

    def test_timer(self):
        clock=dict(wtime=300000,btime=180000,winc=2000,binc=1000)
        self.assertEqual(command(600,clock),'go wtime 300000 btime 180000 winc 2000 binc 1000')
        self.assertEqual(command(60000),'go movetime 60000')
        for invalid in ({},dict(clock,binc=-1),dict(clock,wtime='42'),dict(clock,btime=0)):
            with self.assertRaises(ValueError):command(1000,invalid)

    def test_margem_em_elo(self):
        from torneio import forca
        # Para 15 de 20, os limites de 95% em Elo são 42,05 e 477,30.
        for sinal in (1,-1):
            centro,margem=forca(15,0,5) if sinal==1 else forca(5,0,15)
            self.assertEqual(centro,sinal*191)
            self.assertGreaterEqual(sinal*centro+margem,477.30)
            self.assertLessEqual(sinal*centro-margem,42.05)
        self.assertIsNone(forca(99,0,1)[1])
        self.assertEqual(forca(0,8,0),(0,None))

    def test_tabela_durante_partida(self):
        import torneio
        from contextlib import closing
        from unittest.mock import patch
        c=dict(motores=['a','b'],nomes=['A','B'],ritmo=['lance',100],desafio=False,voltas=1,semente=0)
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,GAMBITO_DADOS=d),patch.object(torneio,'conferir',return_value=c):
            i=torneio.criar(c)
            with closing(torneio.abrir()) as juiz:
                juiz.execute('PRAGMA journal_mode=WAL')
                tela=torneio.abrir()
                def terminar(sql):
                    if sql.startswith('SELECT brancas,pretas,res'):
                        juiz.execute('INSERT INTO jogos VALUES(?,?,?,?,?,?,?,?,?)',(i,0,0,1,1,'mate',None,7,'1-0'))
                        juiz.commit()
                tela.set_trace_callback(terminar)
                with patch.object(torneio,'abrir',return_value=tela):t=torneio.ver(i)['torneio']
                self.assertEqual(t['feito'],len(t['jogos']))
                self.assertEqual(torneio.ver(i)['torneio']['feito'],1)

    def test_copia_ocupada(self):
        import bases, programa, sqlite3
        from unittest.mock import patch
        from contextlib import closing
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,GAMBITO_DADOS=d):
            f=bases.caminho('lichess-ana')
            f.parent.mkdir()
            with closing(bases.abrir(f,True)) as con:
                con.execute("INSERT INTO sobre VALUES('jogador','Ana')")
                con.commit()
                con.execute('BEGIN EXCLUSIVE')
                with patch.object(bases,'abrir',lambda f:sqlite3.connect(f,timeout=0)):
                    programa.proteger()
                self.assertFalse((Path(d)/'versao.txt').exists())
                con.rollback()
            programa.proteger()
            self.assertTrue((Path(d)/'copias'/('antes-da-'+programa.VERSAO)/f.name).is_file())

    def test_lichess_durante_criacao(self):
        from unittest.mock import patch
        arena=app.Tarefa(lambda e:None)
        def criar(config):
            app.jogar.mesa.andamento['teste']={}
            arena.cancelar()
            return 7
        with patch.object(app,'arena',arena),patch.object(app.jogar.mesa,'andamento',{}),patch.object(app.torneio,'criar',criar),patch('subprocess.Popen') as abrir,patch('threading.Thread.start'):
            with self.assertRaisesRegex(ValueError,'partida contra outra pessoa'):
                app.dados(dict(acao='torneio-criar',config={}), '')
            abrir.assert_not_called()

    def test_falhas_interrompidas(self):
        import torneio
        from unittest.mock import patch
        c=dict(motores=['a','b'],nomes=['A','B'],ritmo=['lance',100],desafio=False,voltas=4,semente=0)
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,GAMBITO_DADOS=d),patch.object(torneio,'conferir',return_value=c),patch.object(torneio,'Mesa') as mesa,patch('signal.signal'),patch.object(torneio,'avisar'):
            i=torneio.criar(c)
            a,b=(0,'não abriu',0,[]),(1,'não abriu',0,[])
            mesa.return_value.jogar.side_effect=[a,b,InterruptedError(),a,b,a,b,a,b]
            with self.assertRaises(InterruptedError):torneio.tarefa_rodar(i)
            for total in (3,6):
                torneio.tarefa_rodar(i)
                t=torneio.ver(i)['torneio']
                self.assertEqual(t['feito'],total)
                self.assertIn('A falhou em 3 partidas',t['aviso'])

    def test_opcoes(self):
        self.assertEqual(opcao('option name Hash type spin default 16 min 1 max 33554432'),dict(nome='Hash',tipo='spin',padrao=16,min=1,max=33554432))
        self.assertEqual(opcao('option name UCI_ShowWDL type check default false'),dict(nome='UCI_ShowWDL',tipo='check',padrao=False))
        self.assertEqual(opcao('option name Analysis Contempt type combo default Both var Off var White Side var Both'),dict(nome='Analysis Contempt',tipo='combo',padrao='Both',var=['Off','White Side','Both']))
        self.assertEqual(opcao('option name SyzygyPath type string default <empty>')['padrao'],'')
        self.assertEqual(opcao('option name Debug Log File type string default')['padrao'],'')
        self.assertEqual(opcao('option name EvalFile type string default max min.nnue')['padrao'],'max min.nnue')
        self.assertEqual(opcao('option name Clear Hash type button')['tipo'],'button')
        self.assertIsNone(opcao('info string option'))

    def test_torneio_sem_bestmove_valido(self):
        import torneio
        from unittest.mock import patch, Mock
        c=dict(motores=['a','b'],nomes=['A','B'],ritmo=['lance',100],encurtar=False)
        e=Engine();e.name='A'
        fila=iter(['info depth 8 score cp 20 pv e2e4','bestmove 0000'])
        e._receive=lambda:next(fila)
        with patch('motores.caminho',str),patch('motores.preparo',return_value={'ajustes':{}}):
            mesa=torneio.Mesa(c)
            mesa.abertos={0:Mock(),1:Mock()}
            mesa.abertos[0].search.return_value=e._collect(1,3)
            mesa.abertos[1].search.side_effect=RuntimeError()
            self.assertEqual(mesa.jogar(0,1,'',lambda *a:None),(0,'lance ilegal',0,[]))

    def test_duas_largadas(self):
        import torneio
        from concurrent.futures import ThreadPoolExecutor
        from unittest.mock import patch
        c=dict(motores=['a','b'],nomes=['A','B'],ritmo=['lance',100],desafio=False,voltas=1,semente=0)
        primeira,segunda=threading.Event(),threading.Event()
        def conferir(config):
            if primeira.is_set():segunda.set()
            else:primeira.set();segunda.wait(.4)
            return c
        def criar():
            try:return app.dados(dict(acao='torneio-criar',config=c),'')
            except ValueError:return None
        arena=app.Tarefa(lambda e:None)
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,GAMBITO_DADOS=d),patch.object(torneio,'conferir',conferir),patch.object(app,'arena',arena),patch.object(arena,'acompanhar'),patch('subprocess.Popen') as abrir,ThreadPoolExecutor(2) as pool:
            abrir.return_value.poll.return_value=None
            a=pool.submit(criar)
            self.assertTrue(primeira.wait(2))
            b=pool.submit(criar)
            self.assertEqual(sum(bool(f.result()) for f in (a,b)),1)
            self.assertEqual(len(torneio.ver()['lista']),1)

    def test_reflexao(self):
        """Na vez do outro: com relógio, o lance esperado vira ponderhit; outro lance interrompe. Desligada, nada é pedido."""
        fen='rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'
        depois='rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2'
        with tempfile.TemporaryDirectory() as d:
            motor,diario=Path(d,'motor'),Path(d,'diario')
            motor.write_text("""#!/usr/bin/env python3
import sys
f=open(%r,'a',buffering=1)
fim='info depth 9 score cp 20 pv e2e4 e7e5 g1f3\\nbestmove e2e4 ponder e7e5'
for l in sys.stdin:
    l=l.strip();f.write(l+'\\n')
    if l=='uci':print('id name Falso\\noption name Ponder type check default false\\noption name MultiPV type spin default 1 min 1 max 9\\noption name UCI_Elo type spin default 1320 min 1320 max 3190\\noption name UCI_LimitStrength type check default false\\nuciok',flush=True)
    elif l=='isready':print('readyok',flush=True)
    elif l.startswith('go') and 'ponder' not in l or l in ('ponderhit','stop'):print(fim,flush=True)
    elif l=='quit':break
"""%str(diario))
            motor.chmod(0o755)
            relogio=dict(wtime=60000,btime=60000,winc=0,binc=0)
            e=Engine()
            def pedir(lances,refletir=True):
                antes=len(diario.read_text().splitlines()) if diario.exists() else 0
                r=e.search(str(motor),fen if not lances else depois,500,1,-1,fen,lances,relogio,lambda:False,refletir=refletir)
                time.sleep(.1)
                return r,diario.read_text().splitlines()[antes:]
            try:
                r,linhas=pedir([])
                self.assertEqual(r['lines'][0]['pv'][0],'e2e4')
                self.assertTrue(linhas[-1].startswith('go ponder ') and linhas[-2].endswith('moves e2e4 e7e5'),linhas)
                r,linhas=pedir(['e2e4','e7e5'])
                self.assertEqual((linhas[0],any(l.startswith('go ') and 'ponder' not in l for l in linhas)),('ponderhit',False))
                r,linhas=pedir(['e2e4','c7c5'])
                self.assertEqual((linhas[0],'ponderhit' in linhas),('stop',False))
                e.parar_reflexao()
                self.assertIsNone(e.reflexao)
                r,linhas=pedir(['e2e4','e7e5'],False)
                self.assertFalse([l for l in linhas if 'go ponder' in l or l=='ponderhit'])
            finally:e.close()

    def test_mudou_no_fim(self):
        e=Engine();e.name='Teste'
        fila=iter(['info depth 9 score cp 31 pv e2e4 e7e5','info depth 10 score cp 12 lowerbound pv d2d4','bestmove d2d4'])
        e._receive=lambda:next(fila)
        r=e._collect(1,3)
        self.assertEqual((r['best'],r['lines'][0]['score'],r['nota']),('d2d4',None,31))

    def test_nota_principal(self):
        def ler(*linhas):
            e=Engine();e.name='Teste'
            fila=iter([*linhas,'bestmove d2d4'])
            e._receive=lambda:next(fila)
            return e._collect(1,3)['nota']
        a='info depth 11 score cp 31 pv e2e4'
        b='info depth 12 multipv 2 score cp -500 pv c2c4'
        self.assertEqual(ler(a,b),31)
        self.assertIsNone(ler(b))
        self.assertEqual(ler(a,'info depth 10 score cp 24 pv a2a3'),24)

    def test_info_livre(self):
        e=Engine();e.name='Teste'
        fila=iter(['info string depth 99 score cp 900 pv a2a3',
                   'info depth ? score cp 2 pv h2h3','info depth 9 pv b2b3 score cp',
                   'info depth 10 score cp 12 pv e2e4 e7e5 string d2d4','bestmove e2e4'])
        e._receive=lambda:next(fila)
        r=e._collect(1,-1)
        self.assertEqual((r['depth'],r['lines'][0]['pv']),(10,['e2e4','e7e5']))

    def test_livro_na_retomada(self):
        import torneio
        from unittest.mock import patch
        c=dict(motores=['a','b'],nomes=['A','B'],ritmo=['lance',100],desafio=False,voltas=1,semente=0)
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,GAMBITO_DADOS=d), patch.object(torneio,'conferir',return_value=c), patch.object(torneio,'Mesa') as mesa, patch('signal.signal'), patch.object(torneio,'avisar'):
            i=torneio.criar(c)
            jogar=mesa.return_value.jogar
            empate=(.5,'repetição',None,[])
            jogar.side_effect=[empate,InterruptedError(),empate]
            with patch.object(torneio,'livro',return_value=['e4 e5']),self.assertRaises(InterruptedError):
                torneio.tarefa_rodar(i)
            with patch.object(torneio,'livro',return_value=['d4 d5']):torneio.tarefa_rodar(i)
            self.assertEqual([x.args[:3] for x in jogar.call_args_list[::2]],[(0,1,'e4 e5'),(1,0,'e4 e5')])
            self.assertEqual(torneio.ver(i)['torneio']['feito'],2)

    def test_livro_sem_aprovadas(self):
        import runpy,shutil
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,STOCKFISH='teste'),patch('uci.Engine') as motor,patch('builtins.print'),patch.object(sys,'path',sys.path[:]):
            alvo=Path(d)/'tools/livro.py'
            alvo.parent.mkdir()
            shutil.copyfile(Path(__file__).resolve().parents[1]/'tools/livro.py',alvo)
            livro=Path(d)/'vendor/livro.json'
            livro.parent.mkdir()
            livro.with_name('aberturas.json').write_text('{}')
            livro.write_text('["e4 e5"]')
            motor.return_value.search.return_value={'lines':[{'score':81}]}
            with self.assertRaisesRegex(SystemExit,'Nenhuma abertura'):runpy.run_path(str(alvo))
            self.assertEqual(json.loads(livro.read_text()),['e4 e5'])

    def test_chances_invalidas(self):
        e=Engine();e.name='Maia'
        fen='rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'
        for ruim in ('nan%)','inf%)','-1%)','102%)','?%)',''):
            fila=iter(['info string d2d4 (P: '+ruim,'info string e2e4 (P: 65.5%)','bestmove e2e4'])
            e._receive=lambda:next(fila)
            r=e._first_sight(fen)
            self.assertEqual(r['chances'],{'e2e4':65.5})
            self.assertEqual(r['best'],'e2e4')
            json.dumps(r,allow_nan=False)

    def test_maia(self):
        def lance(fen,*linhas):
            e=Engine();e.name='Maia';fila=iter(linhas);e._receive=lambda:next(fila)
            return e._first_sight(fen)['best']
        info=lambda m,p:'info string %s  (103 ) N: 0 (+ 0) (P: %s%%) (Q: 0.1)'%(m,p)
        inicio='rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'
        vistos={lance(inicio,info('e2e4','60.00'),info('d2d4','30.00'),info('a2a3',' 2.00'),info('node','0.00'),'bestmove e2e4') for _ in range(200)}
        self.assertEqual(vistos,{'e2e4','d2d4'})
        # Fora da abertura não há sorteio, mesmo que a FEN comece no lance 1.
        final='6k1/5ppp/8/8/8/8/6PP/4R1K1 w - - 0 1'
        self.assertEqual({lance(final,info('e1e8','51.00'),info('g1f2','49.00'),'bestmove e1e8') for _ in range(50)},{'e1e8'})
        # Roque descrito como rei toma torre.
        roque='r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 6 4'
        self.assertEqual(lance(roque,info('e1h1','90.00'),info('d2d3','10.00'),'bestmove e1g1') in ('e1g1','d2d3'),True)
        self.assertEqual({lance(roque,info('e1h1','50.00'),info('e1g1','50.00'),'bestmove e1g1') for _ in range(50)},{'e1g1'})

    def test_parar_em_outra_janela(self):
        from unittest.mock import Mock,patch
        arena=app.Tarefa(lambda e:None)
        p=arena.processo=Mock()
        p.poll.return_value=None
        arena.estado={'id':12}
        with patch.object(app,'arena',arena),patch.object(app.ponte,'avisar'):
            with self.assertRaises(ValueError):app.dados(dict(acao='torneio-parar',id=11),'')
            p.terminate.assert_not_called()
            app.dados(dict(acao='torneio-parar',id=12),'')
            p.terminate.assert_called_once()

    def test_material_na_queda(self):
        import torneio
        from regras import Tabuleiro
        from unittest.mock import patch,Mock
        c=dict(motores=['a','b'],nomes=['A','B'],ritmo=['relogio',1000,0],encurtar=False)
        for forte,menor,esperado in [('Q','n',.5),('Q','b',.5),('R','b',.5),('R','n',0)]:
            t=Tabuleiro('7k/8/8/8/5%s2/8/8/K2%s4 w - - 0 1'%(menor,forte))
            self.assertIsNone(t.fim())
            with patch('motores.caminho',str),patch('motores.preparo',return_value={'ajustes':{}}),patch.object(torneio,'Tabuleiro',return_value=t),patch.object(torneio.time,'monotonic',side_effect=[0,2]):
                mesa=torneio.Mesa(c)
                mesa.abertos={0:Mock(),1:Mock()}
                mesa.abertos[0].search.return_value={'best':'d1d2','lines':[]}
                self.assertEqual(mesa.jogar(0,1,'',None)[0],esperado)
        self.assertEqual(Tabuleiro('8/8/8/8/8/k7/2n5/KR6 w - - 0 1').fim(),('0-1','mate'))

    def test_http(self):
        fen='rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'
        with tempfile.TemporaryDirectory() as d, app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler) as srv:
            exe=Path(d)/'fake'
            exe.write_text("""#!/usr/bin/env python3
import sys
for line in sys.stdin:
    cmd=line.strip()
    if cmd=='uci':print('id name Stockfish TEST');print('uciok',flush=True)
    if cmd=='isready':print('readyok',flush=True)
    if cmd=='go movetime 100000':print('info depth 9 score cp 1 pv a2a3',flush=True)
    elif cmd=='stop':print('bestmove a2a3',flush=True)
    elif cmd.startswith('go '):
        print('info depth 15 multipv 1 score cp 23 pv e2e4 e7e5')
        print('info depth 15 multipv 2 score mate -3 pv g2g4')
        print('info depth 16 multipv 1 score cp 45 pv d2d4 d7d5')
        print('info depth 16 multipv 2 score cp 44 upperbound pv g1f3')
        print('bestmove d2d4',flush=True)
""")
            exe.chmod(0o700)
            slow=Path(d)/'slow'
            slow.write_text(exe.read_text().replace("print('info depth 15 multipv 1","import time;print('info depth 6 score cp 1 pv a2a3',flush=True);time.sleep(.1);print('info depth 7 score cp 1 pv a2a3',flush=True);time.sleep(.02);print('info depth 15 multipv 1"))
            slow.chmod(0o700)
            app.ENGINE=str(exe)
            srv.address='127.0.0.1:'+str(srv.server_port)
            threading.Thread(target=srv.serve_forever,daemon=True).start()
            origin='http://'+srv.address
            self.assertIn(app.TOKEN,urllib.request.urlopen(origin).read().decode())
            def call(skill,token=app.TOKEN):
                data=json.dumps(dict(fen=fen,limit=2,ms=200,skill=skill)).encode()
                request=urllib.request.Request(origin+'/analyse',data,{'Origin':origin,'X-Gambito':token})
                return json.load(urllib.request.urlopen(request))
            with self.assertRaises(urllib.error.HTTPError):call(0,'wrong')
            self.assertEqual(call(0)['lines'][0]['pv'][0],'d2d4')
            duel=call(3)
            self.assertEqual(duel['best'],'d2d4')
            self.assertEqual(duel['engine'],'Stockfish TEST')
            self.assertEqual(duel['lines'][0]['score'],45)
            self.assertEqual([l['score'] for l in call(-1)['lines']],[23,-29994])
            with self.assertRaises(ValueError):app.validate(fen+'\nquit')
            self.assertEqual(call(-1)['depth'],15)
            data=json.dumps(dict(fen=fen,limit=2,ms=200,skill=-1,stream=True)).encode()
            with urllib.request.urlopen(urllib.request.Request(origin+'/analyse',data,{'Origin':origin,'X-Gambito':app.TOKEN})) as r:
                self.assertEqual(r.headers['Content-Type'],'application/x-ndjson')
                rows=[json.loads(line) for line in r]
            self.assertEqual((rows[-1]['done'],rows[-1]['depth']),(True,15))
            seen=[]
            app.ENGINE=str(slow)
            app.analyse(fen,200,1,-1,emit=seen.append)
            app.ENGINE=str(exe)
            self.assertEqual([r['depth'] for r in seen],[7])
            self.assertEqual(app.analyse(fen,200,1,-1)['depth'],16)
            with self.assertRaises(ValueError):app.analyse(fen,200,1,-1,fen,['bad'])
            pid=app.session.process.pid
            # Conexão cortada pelo navegador no meio da busca não derruba o motor.
            body=json.dumps(dict(fen=fen,limit=1,ms=100000,skill=-1,stream=True)).encode()
            head='POST /analyse HTTP/1.1\r\nHost: %s\r\nOrigin: %s\r\nX-Gambito: %s\r\nContent-Length: %d\r\n\r\n'%(srv.address,origin,app.TOKEN,len(body))
            for _ in range(5):
                link=socket.create_connection(('127.0.0.1',srv.server_port))
                link.sendall(head.encode()+body);time.sleep(.1)
                link.setsockopt(socket.SOL_SOCKET,socket.SO_LINGER,struct.pack('ii',1,0));link.close()
                time.sleep(.1)
            self.assertEqual(app.analyse(fen,200,1,-1)['depth'],16)
            self.assertEqual(app.session.process.pid,pid)
            timed=app.analyse(fen,1300,1,3,fen,[],dict(wtime=300000,btime=60000,winc=500,binc=3000))
            self.assertEqual(timed['best'],'d2d4')
            self.assertEqual(app.session.process.pid,pid)
            app.session.close()
            self.assertIsNone(app.session.process)
            srv.shutdown()
    def test_torneio_interrompido(self):
        import fcntl, signal
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'motor'
            f.touch()
            motor="import os,sys,fcntl,time; f=open(sys.argv[1]); fcntl.flock(f,2); print(os.getpid(),flush=True); time.sleep(20)"
            (Path(d)/'torneio.py').write_text("""import json,subprocess,sys,time
p=subprocess.Popen([sys.executable,'-c',%r,sys.argv[1]],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
print(json.dumps({'pid':int(p.stdout.readline())}),flush=True)
time.sleep(20)
"""%motor)
            pronto=threading.Event()
            t=app.Tarefa(lambda estado:pronto.set())
            with patch.object(app,'ROOT',Path(d)):t.iniciar('torneio',f,1)
            self.assertTrue(pronto.wait(4))
            pid=t.estado['pid']
            try:
                t.cancelar()
                with f.open() as a:
                    for _ in range(50):
                        try:fcntl.flock(a,fcntl.LOCK_EX|fcntl.LOCK_NB);break
                        except BlockingIOError:time.sleep(.01)
                    else:self.fail('Motor continuou vivo depois da interrupção')
            finally:
                try:os.kill(pid,signal.SIGKILL)
                except ProcessLookupError:pass

    def test_task_ends_before_process(self):
        # A última mensagem chega antes de o processo sair. Já dá para começar outra tarefa.
        import subprocess,sys
        import gambito as app
        t=app.Tarefa()
        t.processo=p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(.6)'])
        t.estado={'fase':'Baixando'}
        self.assertTrue(t.ativa())
        with self.assertRaises(ValueError):t.iniciar('motores','baixar','nada')
        t.estado={'fim':True}
        self.assertFalse(t.ativa())
        t.iniciar('motores','baixar','nada')
        self.assertIsNotNone(p.poll());self.assertIsNot(t.processo,p)
        for _ in range(100):
            if t.estado.get('erro'):break
            time.sleep(.05)
        self.assertEqual(t.estado['erro'],'Motor fora do catálogo.')
        t.cancelar()
    def test_estouro_contra_rei(self):
        import torneio
        from regras import Tabuleiro
        from unittest.mock import patch, Mock
        c=dict(motores=['a','b'],nomes=['A','B'],ritmo=['relogio',1000,0],encurtar=False)
        t=Tabuleiro('7k/8/8/8/8/8/8/R3K3 w - - 0 1')
        with patch('motores.caminho',str),patch('motores.preparo',return_value={'ajustes':{}}),patch.object(torneio,'Tabuleiro',return_value=t):
            mesa=torneio.Mesa(c)
            mesa.abertos={0:Mock(),1:Mock()}
            mesa.abertos[0].search.side_effect=TimeoutError()
            with patch.object(torneio.time,'monotonic',side_effect=[0,7]):
                self.assertEqual(mesa.jogar(0,1,'',None)[:3],(.5,'tempo, sem material para dar mate',None))
            with patch.object(torneio.time,'monotonic',side_effect=[0,.1]):
                self.assertEqual(mesa.jogar(0,1,'',None)[:3],(0,'não respondeu a tempo',0))

    def test_cancel_keeps_engine(self):
        fen='rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'
        with tempfile.TemporaryDirectory() as d:
            exe=Path(d)/'fake'
            exe.write_text("""#!/usr/bin/env python3
import sys
for line in sys.stdin:
    cmd=line.strip()
    if cmd=='uci':print('uciok',flush=True)
    if cmd=='isready':print('readyok',flush=True)
    if cmd=='go movetime 9000':print('info depth 9 score cp 900 pv a2a3',flush=True)
    if cmd=='stop':print('info depth 10 score cp 901 pv a2a3');print('bestmove a2a3',flush=True)
    if cmd=='go movetime 100':print('info depth 3 score cp 20 pv e2e4');print('bestmove e2e4',flush=True)
    if cmd=='quit':break
""")
            exe.chmod(0o700)
            engine=Engine()
            def ask(ms,cancelled=lambda:False):
                return engine.search(str(exe),fen,ms,1,-1,None,None,None,cancelled)
            self.assertEqual(ask(100)['lines'][0]['pv'],['e2e4'])
            pid=engine.process.pid
            stop=time.monotonic()+.2
            with self.assertRaises(InterruptedError):ask(9000,lambda:time.monotonic()>stop)
            # O resto da busca cancelada não pode aparecer na seguinte.
            self.assertEqual(ask(100)['lines'][0]['pv'],['e2e4'])
            self.assertEqual(engine.process.pid,pid)
            failed=[]
            def long():
                try:ask(9000)
                except InterruptedError:failed.append(True)
            t=threading.Thread(target=long);t.start();time.sleep(.3)
            began=time.monotonic();engine.close();t.join(2)
            self.assertLess(time.monotonic()-began,2)
            self.assertTrue(failed)
            self.assertIsNone(engine.process)

    def test_dois_arquivos(self):
        import io
        from types import SimpleNamespace
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d,patch.object(app.ponte,'tocar'),patch.object(app.programa,'instalada',return_value=app.VERSAO),patch.object(app,'CHAVE','teste'):
            for nome,lance in [('a','e4'),('b','d4')]:
                f=Path(d)/(nome+'.pgn')
                f.write_text('1. '+lance)
                corpo=json.dumps(dict(acao='abrir',arquivo=str(f),id=nome)).encode()
                h={'Host':'teste','X-Gambito':'teste','Content-Length':str(len(corpo))}
                app.Handler.do_POST(SimpleNamespace(path='/programa',headers=h,server=SimpleNamespace(address='teste'),rfile=io.BytesIO(corpo),reply=lambda b:None))
            ler=lambda nome:app.dados(dict(acao='arquivo',id=nome),'')
            self.assertEqual(ler('b'),dict(nome='b.pgn',texto='1. d4'))
            self.assertEqual(ler('b'),{})
            self.assertEqual(ler('a'),dict(nome='a.pgn',texto='1. e4'))

    def test_equipe(self):
        """Vários motores na mesma partida: entrega completa, cancelamento, motor que morre e memória devolvida."""
        import equipe
        from unittest.mock import patch
        codigo="""#!/usr/bin/env python3
import sys,os,time
n=0
for l in sys.stdin:
    l=l.strip()
    if l=='uci':print('id name Duble\\noption name Threads type spin default 1 min 1 max 64\\noption name Hash type spin default 16 min 1 max 1024\\noption name MultiPV type spin default 1 min 1 max 500\\nuciok',flush=True)
    elif l=='isready':print('readyok',flush=True)
    elif l.startswith('position'):n=len(l.split('moves')[1].split()) if 'moves' in l else 0
    elif l.startswith('go'):
        if os.path.exists(sys.argv[0]+'.morre') and n>=5:os._exit(1)
        time.sleep(.03)
        print('info depth 9 multipv 1 score cp %d nodes 1 pv e2e4\\nbestmove e2e4'%n,flush=True)
    elif l=='quit':break
"""
        lances=['g1f3','g8f6','f3g1','f6g8']*6
        inicial='rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'
        todas=list(range(len(lances)+1))
        with tempfile.TemporaryDirectory() as d, patch.object(equipe,'LUGARES',3):
            exe=Path(d)/'motor'
            exe.write_text(codigo);exe.chmod(0o755)
            time_=equipe.Equipe()
            vivos=lambda:[m.process.pid for m in time_.motores if m.process and m.process.poll() is None]
            rodar=lambda recebe,cancelado=lambda:False,quais=todas,preparo={}:time_.rodar(str(exe),preparo,inicial,lances,quais,100,recebe,cancelado)
            try:
                veio=[]
                rodar(lambda i,r:veio.append(i))
                self.assertEqual(sorted(veio),todas,'cada posição chega uma vez só')
                self.assertEqual(len(vivos()),3)
                # Cancelar no meio: para logo, não entrega mais nada e o próximo pedido funciona.
                meio=[]
                t=time.monotonic()
                with self.assertRaises(InterruptedError):rodar(lambda i,r:meio.append(i),lambda:len(meio)>=3)
                self.assertLess(time.monotonic()-t,1.5)
                n=len(meio);time.sleep(.2)
                self.assertEqual(len(meio),n)
                self.assertLess(n,len(todas))
                veio.clear();rodar(lambda i,r:veio.append(i))
                self.assertEqual(sorted(veio),todas)
                # Motor que cai: o erro aparece, em vez de a análise ficar esperando para sempre.
                Path(str(exe)+'.morre').touch()
                t=time.monotonic()
                with self.assertRaises(Exception) as caso:rodar(lambda i,r:None)
                self.assertNotIsInstance(caso.exception,InterruptedError)
                self.assertLess(time.monotonic()-t,8)
                Path(str(exe)+'.morre').unlink()
                veio.clear();rodar(lambda i,r:veio.append(i))
                self.assertEqual(sorted(veio),todas,'depois da queda, volta a funcionar')
                # Quem limitou o motor a uma linha de cálculo é respeitado.
                time_.fechar();rodar(lambda i,r:None,preparo={'ajustes':{'Threads':1}})
                self.assertEqual(len(vivos()),1)
                time_.soltar(60);self.assertEqual(len(vivos()),1,'recém-usado, fica aberto')
                processos=[m.process for m in time_.motores]
                time_.soltar(0);self.assertEqual(time_.motores,[])
                for x in processos:self.assertIsNotNone(x.poll(),'o processo terminou de verdade')
            finally:time_.fechar()

    def test_queda_no_meio(self):
        """Conexão que cai no meio, ou defeito inesperado: a página recebe uma resposta, nunca fica esperando."""
        import bases, http.client, io
        from contextlib import redirect_stderr
        from unittest.mock import patch
        with app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler) as srv:
            srv.address='127.0.0.1:'+str(srv.server_port)
            threading.Thread(target=srv.serve_forever,daemon=True).start()
            def pedir():
                r=urllib.request.Request('http://'+srv.address+'/dados',json.dumps({'acao':'catalogo'}).encode(),{'Content-Type':'application/json','X-Gambito':app.TOKEN,'Origin':'http://'+srv.address})
                return json.loads(urllib.request.urlopen(r,timeout=5).read())
            for falha,texto in ((http.client.IncompleteRead(b'x',9),'caiu no meio'),(RuntimeError('defeito'),'Diagnóstico')):
                ruido=io.StringIO()
                with patch.object(bases,'catalogo',side_effect=falha),redirect_stderr(ruido):saida=pedir()
                self.assertIn(texto,saida['erro'])
            self.assertIn('RuntimeError: defeito',ruido.getvalue(),'o registro guarda o detalhe')
            srv.shutdown()

    def test_dia_da_revisao(self):
        """22h30 em São Paulo ainda é hoje, embora a data gravada, universal, já seja a de amanhã."""
        import estudo
        from datetime import datetime, timedelta, timezone
        sp=timezone(timedelta(hours=-3));noite=datetime(2026,12,25,22,30,tzinfo=sp)
        for due,sim in (('2026-12-26T01:30:00.000Z',True),('2026-12-26T02:59:00.000Z',True),('2026-12-26T03:00:00.000Z',False),('2026-12-20T00:00:00.000Z',True),('2027-01-01T02:00:00.000Z',False),('',True)):
            self.assertEqual(estudo.venceu({'due':due},noite),sim,due)
        self.assertTrue(estudo.venceu({'due':'2027-01-01T02:00:00.000Z'},datetime(2026,12,31,23,30,tzinfo=sp)))

    def test_trava_ate_o_fim(self):
        """Sem contato com o Lichess, a ajuda só volta quando os dois relógios já teriam acabado."""
        import jogar
        self.assertEqual(jogar.limite(dict(w=60000,b=60000)),600)
        self.assertEqual(jogar.limite(dict(w=1800000,b=1500000)),3360)
        self.assertEqual(jogar.limite({}),600)

    def test_tarefa_fecha_canais(self):
        import gc, warnings
        t=app.Tarefa(lambda e:None)
        with warnings.catch_warnings(record=True) as avisos:
            warnings.simplefilter('always')
            for _ in range(2):
                t.iniciar('bases','nada');time.sleep(.05);t.cancelar()
            time.sleep(.5);gc.collect()
        self.assertEqual([str(a.message) for a in avisos if a.category is ResourceWarning],[])

if __name__=='__main__':unittest.main()
