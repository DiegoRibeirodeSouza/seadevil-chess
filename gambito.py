#!/usr/bin/env python3
"""Seadevil. Ponte opcional para um Stockfish instalado no sistema."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import errno, http.client, json, os, re, secrets, shutil, signal, sqlite3, subprocess, tempfile, urllib.error, urllib.parse, sys, select, socket, atexit, threading, time, traceback
import anotacoes, aula, bases, copias, correio, diagnostico, diario, encontros, equipe, estatisticas, estudo, idioma, jogar, lichess, maquinas, mestres, motores, parecer, ponte, programa, retrato, tabelas, torneio, treino
import uci
from uci import Engine, MOVE
from versao import VERSAO

ROOT = Path(__file__).resolve().parent
ENGINE = os.environ.get('STOCKFISH')
SISTEMA = shutil.which('stockfish') or ('/usr/games/stockfish' if os.access('/usr/games/stockfish',os.X_OK) else None)
TOKEN = secrets.token_hex(24)
# Outra chave, para o professor por MCP. Fica num arquivo que só o dono da conta do computador lê.
CHAVE = secrets.token_hex(24)
session = Engine()
# Outros motores abertos, do mais antigo ao mais recente. Num duelo há dois em uso.
outras,trava={},threading.Lock()
# Com reflexão, cada lado do duelo tem o seu processo, mesmo que os dois usem o mesmo motor.
duelistas={}
# Os que analisam uma partida inteira, cada um com um trecho. Fecham logo depois.
turma=equipe.Equipe()
# O professor que conversa ao lado do tabuleiro.
professora=aula.Aula()
atexit.register(professora.fechar)

def fechar():
    session.close();turma.fechar()
    with trava:abertas=[*outras.values(),*(e for _,e in duelistas.values())];outras.clear();duelistas.clear()
    for e in abertas:e.close()
atexit.register(fechar)

# Um motor aberto ocupa de 100 a 600 MB, mesmo sem calcular. O principal espera mais, porque reabri-lo atrasa a primeira seta em 0,3 s.
PARADO,PARADO_OUTRO,FOLGA=300,60,3
folga=0.0
def descanso():
    """Fecha os motores que ninguém está usando. Com a folga pedida pela tela, todos os parados saem logo."""
    global folga
    pedida=folga
    with trava:lista=list(outras.items())
    for exe,e in lista:
        if e.soltar(FOLGA if pedida and e.usado<pedida else PARADO_OUTRO):
            with trava:
                if outras.get(exe) is e and not e.process:outras.pop(exe)
    with trava:lista=list(duelistas.items())
    for lado,(exe,e) in lista:
        if e.soltar(FOLGA if pedida and e.usado<pedida else PARADO_OUTRO):
            with trava:
                if duelistas.get(lado)==(exe,e) and not e.process:duelistas.pop(lado)
    session.soltar(FOLGA if pedida and session.usado<pedida else PARADO)
    turma.soltar()
    professora.descansar()
def zelar():
    while True:
        time.sleep(1)
        try:descanso()
        except Exception as exc:print('Falha ao soltar motor:',exc,file=sys.stderr)

TRAVADO='Durante a partida contra outra pessoa, o Seadevil não analisa nem consulta partidas.'
# O que continua valendo com uma partida em andamento.
LIVRES={'inicio','andamento','jogar','motores','cancelar','resposta','falha','saude','pasta'}

def travar():
    """Uma partida começou: fecha os motores e o exame de partidas."""
    fechar()
    if tarefa.ativa() and tarefa.modulo=='treino':tarefa.cancelar()
    arena.cancelar()
    professora.fechar()
jogar.ao_travar=lambda:threading.Thread(target=travar,daemon=True).start()

def principal():
    """O motor padrão: o indicado em STOCKFISH ou o Stockfish mais novo da lista. Sem nenhum, vale o primeiro motor que houver."""
    if ENGINE:return ENGINE
    prontos=[m for m in motores.registro().values() if m['nome'] and not m.get('grupo') and not m.get('variante') and os.access(m['caminho'],os.X_OK)]
    def idade(m):
        v=re.fullmatch(r'Stockfish (\d+)(?:\.(\d+))?',m['nome'])
        return (int(v[1]),int(v[2] or 0)) if v else (0,0)
    melhor=max(prontos,key=idade,default=None)
    if melhor and idade(melhor)>(0,0):return melhor['caminho']
    return SISTEMA or (prontos[0]['caminho'] if prontos else None)

def sessao(motor):
    exe=motores.caminho(motor) if motor else principal()
    if not exe:raise ValueError('Nenhum motor instalado')
    if exe==principal():return session,exe
    with trava:
        e=outras.pop(exe,None) or Engine()
        outras[exe]=e
        velhas=[outras.pop(k) for k in list(outras)[:-2]]
    for v in velhas:v.close()
    return e,exe

def duelista(motor,lado):
    """O motor de um lado do duelo com reflexão. Os dois calculam juntos, então cada um fica com metade dos núcleos."""
    exe=motores.caminho(motor) if motor else principal()
    if not exe:raise ValueError('Nenhum motor instalado')
    with trava:
        velho=duelistas.get(lado)
        if not velho or velho[0]!=exe:duelistas[lado]=(exe,Engine())
        e=duelistas[lado][1]
    if velho and velho[1] is not e:velho[1].close()
    preparo=motores.preparo(exe)
    a=preparo['ajustes']
    chave=next((k for k in a if k.lower()=='threads'),'Threads')
    preparo['ajustes']={**a,chave:max(1,min(int(a.get(chave) or uci.THREADS),uci.THREADS//2))}
    return e,exe,preparo

def parar_reflexao():
    with trava:lista=[e for _,e in duelistas.values()]
    for e in lista:e.parar_reflexao()

def validate(fen,casa=False):
    """Com casa=True aceita também o crazyhouse: bolso entre colchetes e ~ depois de peça promovida."""
    if casa:fen=re.sub(r'\[[pnbrqPNBRQ]{0,62}\]','',re.sub(r'(?<=[qrbnQRBN])~','',fen),count=1)
    if not re.fullmatch(r'[kqrnbpKQRNBP1-8/]+ [wb] (?:-|[KQkq]{1,4}) (?:-|[a-h][36]) [0-9]{1,3} [0-9]{1,6}',fen):
        raise ValueError()
    board=fen.split()[0]
    ranks=board.split('/')
    if (len(ranks)!=8 or any(sum(int(c) if c.isdigit() else 1 for c in r)!=8 for r in ranks)
        or board.count('k')!=1 or board.count('K')!=1
        or re.search('[Pp]',ranks[0]+ranks[7])):
        raise ValueError()

class Guardada(Exception):
    """A posição é de uma partida por correspondência combinada sem motor."""

def analyse(fen,ms,limit,skill,initial=None,moves=None,clocks=None,cancelled=lambda: False,emit=None,motor=None,refletir=False,limpo=False):
    casa=motores.de_casa(fen)
    if initial is not None:
        validate(initial,casa)
        if motores.de_casa(initial)!=casa:raise ValueError()
        if not isinstance(moves,list) or len(moves)>1600 or not all(MOVE.fullmatch(m) for m in moves):
            raise ValueError()
    if jogar.mesa.travado():raise PermissionError(TRAVADO)
    validate(fen,casa)
    rival=not casa and correio.protegida(fen)
    if rival:raise Guardada(rival)
    if casa:motor=motores.para_casa(motor)
    elif motor and motores.registro().get(motor,{}).get('variante'):raise ValueError('Este motor é só de crazyhouse.')
    if not (1<=limit<=5 and (-1<=skill<=3 or 400<=skill<=4000)):
        raise ValueError()
    if refletir:
        quem,exe,preparo=duelista(motor,fen.split()[1])
        return quem.search(exe,fen,ms,limit,skill,initial,moves,clocks,cancelled,emit,refletir=True,**preparo)
    quem,exe=sessao(motor)
    return quem.search(exe,fen,ms,limit,skill,initial,moves,clocks,cancelled,emit,limpo=limpo and not casa,**motores.preparo(exe))

def olhar(fen,ms,linhas):
    # Para a posição do dia. Uma posição protegida da correspondência fica de fora, como as que não servem.
    try:return analyse(fen,ms,linhas,-1)
    except Guardada as e:raise ValueError(str(e)) from None

def revisar(initial,moves,indices,ms,motor,cancelled,emit):
    """Avalia várias posições da mesma partida. Cada resposta sai assim que fica pronta, fora de ordem."""
    casa=motores.de_casa(initial)
    validate(initial,casa)
    if not isinstance(moves,list) or len(moves)>1600 or not all(MOVE.fullmatch(m) for m in moves):raise ValueError()
    if not isinstance(indices,list) or not 0<len(indices)<=len(moves)+1 or not all(type(i) is int and 0<=i<=len(moves) for i in indices):raise ValueError()
    if not 50<=ms<=5000:raise ValueError()
    if jogar.mesa.travado():raise PermissionError(TRAVADO)
    if casa:motor=motores.para_casa(motor)
    elif motor and motores.registro().get(motor,{}).get('variante'):raise ValueError('Este motor é só de crazyhouse.')
    rival=not casa and correio.protegida_em(initial,moves,indices)
    if rival:raise Guardada(rival)
    exe=motores.caminho(motor) if motor else principal()
    if not exe:raise ValueError('Nenhum motor instalado')
    turma.rodar(exe,motores.preparo(exe),initial,moves,indices,ms,lambda i,r:emit({'i':i,**r}),lambda:cancelled() or jogar.mesa.travado())
    return {'lines':[]}

class Tarefa:
    """Uma importação por vez, em outro processo. A página pergunta o andamento."""
    def __init__(self,ao_mudar=None):
        self.lock,self.processo,self.estado,self.modulo,self.ao_mudar=threading.RLock(),None,{},'',ao_mudar

    def ativa(self):
        # Depois da última mensagem o processo ainda leva um instante para sair. O trabalho já acabou.
        return self.processo is not None and self.processo.poll() is None and not (self.estado.get('fim') or self.estado.get('erro'))

    def iniciar(self,modulo,*args,**ambiente):
        with self.lock:
            if self.ativa():raise ValueError('Já há uma tarefa em andamento. Espere terminar.')
            if self.processo is not None:self.processo.wait(10)
            # O Lichess pode ter começado enquanto o pedido gravava a configuração.
            if modulo=='torneio' and jogar.mesa.travado():raise ValueError(TRAVADO)
            self.estado,self.modulo={'fase':'Começando','feito':0,'total':0},modulo
            if modulo=='torneio':self.estado['id']=int(args[1])
            self.processo=subprocess.Popen([sys.executable,'-B',str(ROOT/(modulo+'.py')),*map(str,args)],env={**os.environ,**ambiente},
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=modulo=='torneio')
            threading.Thread(target=self.acompanhar,args=(self.processo,),daemon=True).start()

    def acompanhar(self,processo):
        with processo.stdout,processo.stderr:
            for linha in processo.stdout:
                try:estado=json.loads(linha)
                except ValueError:continue
                if processo is self.processo:
                    for quando,quem,sentido,texto in estado.pop('conversa',()):uci.anotar('Torneio · '+quem,sentido,texto,quando)
                    self.estado=estado
                    if self.ao_mudar:self.ao_mudar(estado)
            falha=processo.stderr.read()
        processo.wait()
        if processo is self.processo and not (self.estado.get('fim') or self.estado.get('erro')):
            if falha:print('Falha na base:',falha.strip().splitlines()[-1],file=sys.stderr)
            self.estado={'erro':'A tarefa foi interrompida.'}

    def cancelar(self,numero=None):
        with self.lock:
            if self.processo is None:return
            if numero is not None and self.ativa() and self.estado.get('id')!=numero:
                raise ValueError('Outro torneio está em andamento.')
            if self.ativa():
                self.processo.terminate()
                try:self.processo.wait(5)
                except subprocess.TimeoutExpired:self.processo.kill()
                # Se o árbitro saiu durante a abertura ou o fechamento, ainda pode haver motores no grupo.
                if self.modulo=='torneio':
                    try:os.killpg(self.processo.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                self.processo.wait()
            self.processo,self.estado=None,{}
        # O processo encerrado não chega a apagar o que estava pela metade.
        if not self.ao_mudar:limpar()

tarefa=Tarefa()
atexit.register(tarefa.cancelar)

# O torneio anda ao lado das outras tarefas. As abas só precisam saber quando uma partida termina.
placar=None
def andou(estado):
    global placar
    agora=(estado.get('id'),estado.get('feito'),bool(estado.get('fim') or estado.get('erro')))
    if agora!=placar:
        placar=agora
        ponte.avisar()
arena=Tarefa(andou)
largada=threading.Lock()
atexit.register(arena.cancelar)
def no_torneio():
    e=arena.estado
    return {'ativo':arena.ativa(),'id':e.get('id'),'feito':e.get('feito',0),'total':e.get('total',0)}

def limpar():
    d=bases.pasta()
    for f in [*d.glob('bases/*.parcial*'),*d.glob('envio-*'),*d.glob('finais/*.parcial')]:f.unlink(missing_ok=True)
    for f in d.glob('baixando-*'):shutil.rmtree(f,ignore_errors=True)

def da_escolha(req):
    f=dict(req.get('filtros') or {})
    if f.get('abertura') and idioma.atual()=='en':f['abertura']=idioma.nomes_de_abertura()[1].get(f['abertura'],f['abertura'])
    return f

def dados(req,endereco):
    """Pedidos da tela de partidas. Só entrar, baixar, catálogo e as fontes do Lichess usam a internet."""
    acao=req.get('acao')
    if acao not in LIVRES and jogar.mesa.travado():raise ValueError(TRAVADO)
    if acao=='jogar':return jogar.acao(req)
    if acao=='descansar':
        global folga
        folga=time.monotonic()
        return {}
    if acao=='resposta':
        ponte.responder(str(req['id']),dict(req['resposta']))
        return {}
    if acao=='falha':
        diario.da_tela(req.get('texto',''))
        return {}
    if acao=='refletir-parar':return parar_reflexao() or {}
    if acao=='conversa':return uci.conversa(int(req.get('desde') or 0))
    if acao=='aula':return professora.ver(int(req.get('desde',-1)))
    if acao=='aula-falar':
        professora.falar(req['texto'],req.get('tela') or '',str(req.get('nivel') or 'rapido'),str(req.get('servico') or 'claude'),req.get('onde'))
        return professora.ver()
    if acao=='aula-chave':
        ficou=professora.chave(str(req.get('servico')),str(req.get('chave') or ''))
        return {**professora.ver(),'ficou':ficou}
    if acao in ('aula-parar','aula-nova'):
        professora.parar() if acao=='aula-parar' else professora.nova()
        return professora.ver()
    if acao=='saude':return diario.saude(principal(),[m['nome'] for m in motores.registro().values() if m['nome']])
    if acao=='pasta':
        subprocess.Popen(['xdg-open',str(bases.pasta())],start_new_session=True,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        return {}
    fonte=str(req.get('base',''))
    internet=fonte in ('masters','lichess')
    if acao=='inicio':
        c=lichess.conta()
        return {'bases':bases.lista(),'conta':{'nome':c['nome'],'ratings':c.get('ratings',[]),'jogar':bool(c.get('jogar'))} if c else None,'tarefa':tarefa.estado if tarefa.ativa() else {}}
    if acao=='andamento':return tarefa.estado
    if acao=='arquivo':
        with trava_arquivos:f=arquivos.pop(req.get('id','1'),'')
        return {'nome':os.path.basename(f),'texto':programa.ler_arquivo(f)} if f else {}
    if acao=='idioma':
        idioma.mudar(req.get('para'))
        # A próxima pergunta ao professor já abre no idioma novo. A resposta em curso termina no antigo.
        professora.trocar()
        return {}
    if acao=='atualizar':
        if ocupado() or arena.ativa():raise ValueError('Há uma partida, um torneio ou uma tarefa em andamento. Atualize quando ela terminar.')
        encerrar(True)
        return {}
    if acao=='posicao':
        validate(req['fen'],True)
        return lichess.explorar(fonte,req['fen'],req.get('niveis') or ()) if internet else bases.posicao(fonte,req['fen'])
    if acao=='nuvem':
        validate(req['fen'])
        # A mesma trava do motor: nem a posição de uma partida combinada sem ajuda sai daqui.
        if correio.protegida(req['fen']):return {'linhas':[]}
        return lichess.nuvem(req['fen'],max(1,min(5,int(req.get('n') or 1))))
    if acao=='procurar':
        if req.get('fen'):validate(req['fen'],True)
        abertura=str(req.get('abertura') or '')[:600]
        if idioma.atual()=='en':abertura='|'.join(idioma.nomes_de_abertura()[1].get(a,a) for a in abertura.split('|'))
        return bases.procurar(fonte,str(req.get('busca',''))[:120],req.get('fen'),int(req.get('pular',0)),[str(f) for f in req.get('filtros') or []][:8],abertura)
    if acao=='abrir':return lichess.partida(fonte,str(req['id'])) if internet else bases.partida(fonte,req['id'])
    if acao=='catalogo':return {'meses':bases.catalogo()}
    if acao=='encontro':return {'encontro':encontros.do_dia(fonte,olhar,[str(x)[:20] for x in (req.get('vistos') or [])[-2000:]])}
    if acao=='encontro-lance':return encontros.lance(str(req['fen']),str(req['uci']),float(req['melhor']),olhar)
    if acao=='mestres':return {'arquivos':mestres.catalogo()}
    if acao=='maquinas':return maquinas.fontes()
    if acao=='maquinas-plano':
        plano=maquinas.planejar(str(req['fonte']),maquinas.limite(str(req['fonte']),req.get('limite')))
        return dict(partidas=plano['partidas'],ocupa=plano['ocupa'],contar=plano['contar'],desde=min(f['data'] for f in plano['fatias']),ate=max(f['data'] for f in plano['fatias']))
    if acao=='motores':return {'motores':motores.lista(principal()),'catalogo':[{k:m.get(k) for k in ('id','nome','nota','licenca','tamanho','forca','uma','variante')} for m in motores.catalogo()],'tabelas':tabelas.estado(),'tarefa':tarefa.estado if tarefa.ativa() else {}}
    if acao=='opcoes':return motores.opcoes(str(req['id']))
    if acao=='ajustar':return {'ajustes':motores.ajustar(str(req['id']),req['ajustes'])}
    if acao=='finais':
        validate(req['fen'])
        return lichess.finais(req['fen'])
    if acao=='indicar':return {'nome':motores.indicar(str(req['caminho'])[:500])}
    if acao=='erros':return treino.erros(fonte)
    if acao=='diagnostico':return diagnostico.linhas(fonte)
    if acao=='maquina-previsao':return treino.previsao_escolhas(fonte,da_escolha(req))
    if acao=='estatisticas':return estatisticas.somar(fonte,str(req.get('ritmo') or '')[:20],int(req.get('meses') or 0))
    if acao=='exame-previsao':return treino.previsao(fonte,da_escolha(req))
    if acao=='parecer':return parecer.montar(fonte,da_escolha(req))
    if acao=='raio-x':return diagnostico.raiox(fonte,str(req['cor']),da_escolha({'filtros':{'abertura':str(req['abertura'])}})['abertura'])
    if acao=='repertorio':return estudo.repertorio()
    if acao=='repertorio-sugerir':return diagnostico.sugerir(fonte,str(req['cor']),da_escolha({'filtros':{'abertura':str(req.get('abertura') or '')}})['abertura'])
    if acao=='repertorio-guardar':return {'mudou':estudo.guardar(req['linhas'])}
    if acao=='repertorio-trocar':return {'mudou':estudo.trocar(req['tirar'],req['linhas'])}
    if acao=='repertorio-tirar':
        estudo.tirar(req['id'])
        return {}
    if acao=='repertorio-cartao':
        estudo.marcar(req['chave'],req['cartao'],req.get('certo') is True)
        return {}
    if acao=='torneio':return {**torneio.ver(req.get('id')),'agora':arena.estado if arena.ativa() else {}}
    if acao=='torneio-agora':return {'agora':arena.estado if arena.ativa() else {}}
    if acao in ('torneio-criar','torneio-seguir'):
        with largada:
            if arena.ativa():raise ValueError('Já há um torneio em andamento.')
            criar=acao=='torneio-criar'
            numero=torneio.criar(req['config']) if criar else int(req['id'])
            arena.iniciar('torneio','rodar',numero)
            return {'id':numero} if criar else {}
    if acao=='torneio-parar':
        arena.cancelar(int(req['id']))
        ponte.avisar()
        return {}
    if acao=='torneio-excluir':
        i=int(req['id'])
        with arena.lock:
            if arena.ativa() and arena.estado.get('id')==i:arena.cancelar()
            torneio.excluir(i)
        return {}
    if acao=='torneio-partida':return torneio.partida(req['id'],req['n'])
    if acao=='torneio-pgn':return torneio.todas(req['id'])
    if acao=='taticas':return estudo.situacao()
    if acao=='tatica':return estudo.proxima(str(req.get('tema') or ''))
    if acao=='tatica-feita':return estudo.concluir(str(req['id']),req['certo'],req.get('cartao'),req.get('corrida') is True)
    if acao=='dias':return estudo.dias()
    if acao=='diario':return anotacoes.pagina(str(req.get('antes') or ''),str(req.get('busca') or '')[:120],str(req.get('autor') or ''),req.get('com_partida') is True)
    if acao=='diario-guardar':return anotacoes.guardar(req)
    if acao=='diario-apagar':return anotacoes.apagar(req['id'])
    if acao=='diario-ajuste':return anotacoes.ajustar(req.get('qual'),req.get('ligado'))
    if acao=='diario-exportar':return anotacoes.exportar()
    if acao=='analise':return estudo.analise(req.get('inicial'),req.get('lances'))
    if acao=='analise-guardar':return estudo.guardar_analise(req.get('inicial'),req.get('lances'),req['valores'],req['melhores'],req.get('funda'))
    if acao=='feito':
        estudo.contar(str(req['tipo']),req.get('n',1),req.get('certos',0))
        return {}
    if acao=='corrida':return estudo.corrida()
    if acao=='corrida-fim':return estudo.corrida_fim(*(req[k] for k in ('modo','certas','erros','maior','seguidas')))
    if acao=='guardar-minha':
        novas=bases.guardar('maquina','Contra a máquina',idioma.guardavel(str(req['pgn'])),'Você')
        if novas:estudo.contar('partida')
        return {'novas':novas}
    if acao=='rever':
        treino.rever(fonte,req['id'],req['lance'],req['cartao'])
        if not req['cartao'].get('fora'):estudo.contar('erros',1,req.get('certo') is True)
        return {}
    if acao=='guardar':return {'novas':bases.guardar('duelos','Duelos entre motores',str(req['pgn']))}
    if acao=='baixar-taticas':tarefa.iniciar('estudo','taticas')
    elif acao=='copia-completa':tarefa.iniciar('copias','completa')
    elif acao=='motor':tarefa.iniciar('motores','baixar',req['id'])
    elif acao=='tabelas':tarefa.iniciar('tabelas','baixar')
    elif acao=='apagar-tabelas':
        if tarefa.ativa():raise ValueError('Já há uma tarefa em andamento. Espere terminar.')
        tabelas.apagar()
    elif acao=='remover':
        motores.remover(req['id'])
        # Fecha os que ficaram abertos sem o arquivo.
        with trava:velhas=[outras.pop(k) for k in list(outras) if not os.path.exists(k) or motores.sem_registro(k)]
        for e in velhas:e.close()
    elif acao=='examinar':
        exe=motores.caminho(motores.para_casa()) if bases.sobre(fonte).get('variante') else principal()
        if not exe:raise ValueError('Instale um motor para examinar as partidas.')
        nivel=int(req.get('nivel') or 2)
        if nivel not in treino.NIVEIS:raise ValueError('Pedido inválido.')
        filtros=da_escolha(req)
        treino.escolha(filtros)
        tarefa.iniciar('treino','erros',fonte,max(1,min(1000000,int(req['quantas']))),nivel,json.dumps(filtros),GAMBITO_MOTOR=exe)
    elif acao=='maquina-contar':
        exe=motores.caminho(motores.para_casa()) if bases.sobre(fonte).get('variante') else principal()
        if not exe:raise ValueError('Instale um motor para contar os lances.')
        filtros=da_escolha(req)
        treino.escolha(filtros)
        tarefa.iniciar('treino','escolhas',fonte,max(1,min(1000000,int(req['quantas']))),json.dumps(filtros),GAMBITO_MOTOR=exe)
    elif acao=='baixar':tarefa.iniciar('bases','baixar',req['mes'])
    elif acao=='mestres-baixar':tarefa.iniciar('mestres','baixar',str(req['id']))
    elif acao=='maquinas-baixar':
        # A ordenação de milhões de posições usa o disco dos dados, não o /tmp, que pode ser memória.
        tarefa.iniciar('maquinas','baixar',str(req['fonte']),json.dumps(maquinas.limite(str(req['fonte']),req.get('limite'))),SQLITE_TMPDIR=str(bases.pasta()))
    elif acao=='jogador':tarefa.iniciar('bases','jogador','Chess.com' if req.get('site')=='Chess.com' else 'Lichess',str(req['nome']).strip().removeprefix('@'),str(req['quanto']))
    elif acao=='cancelar':tarefa.cancelar()
    elif acao=='excluir':bases.excluir(fonte)
    elif acao=='entrar':
        programa.espera=time.monotonic()+900
        return {'url':lichess.entrar('http://'+endereco+'/lichess',req.get('jogar') is True)}
    elif acao=='sair':
        jogar.mesa.desligar()
        return {'avisado':lichess.sair()}
    else:raise ValueError('Pedido desconhecido.')
    return {}

# Fechar a janela interrompe o torneio, que continua depois de onde parou.
def ocupado():
    return tarefa.ativa() or jogar.mesa.travado()

servidor,reabrir,PAGINAS=None,False,{}

def ler_pagina(i):return PAGINAS.get(i) or idioma.pagina(i).read_text(encoding='utf-8')

# Cada janela recolhe apenas o arquivo do seu pedido, mesmo se chegar fora de ordem.
arquivos,trava_arquivos={},threading.Lock()

def encerrar(volta=False):
    """Fecha o programa. Com volta, ele abre de novo em seguida, já na versão que está no disco."""
    global reabrir
    reabrir=volta
    if servidor:threading.Thread(target=servidor.shutdown,daemon=True).start()

def publicar(endereco):
    """Diz ao professor (professor.py) onde o Seadevil está aberto."""
    f=bases.pasta()/'professor.json'
    f.unlink(missing_ok=True)
    with open(os.open(f,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as a:json.dump({'endereco':endereco,'chave':CHAVE},a)
    atexit.register(recolher)

def recolher():
    f=bases.pasta()/'professor.json'
    try:
        if json.loads(f.read_text())['chave']==CHAVE:f.unlink()
    except (OSError,ValueError,KeyError):pass

def minha():
    """A base com as partidas do dono da conta, ou a primeira de um jogador."""
    eu=(lichess.conta().get('nome') or '').lower()
    dele=[b for b in bases.lista() if b['jogador'] and not b['variante']]
    return next((b['id'] for b in dele if b['jogador'].lower()==eu),dele[0]['id'] if dele else '')

# Pedidos que a tela atende: nome na página e segundos de espera.
NA_TELA={'ver_tabuleiro':('tabuleiro',8),'avaliar_posicao':('avaliar',25),'analisar_partida':('analisar',170),'mostrar_no_tabuleiro':('mostrar',8),'esperar_lance':('esperar',72),'ver_ameaca':('ameaca',22),'voltar_a_partida':('voltar',8),'abrir_partida':('abrir',15),
    'examinar_posicao':('examinar',8),'roteiro_da_partida':('roteiro',15),'apresentar_partida':('apresentar',15),'controlar_apresentacao':('controlar',62),'anotar_no_diario':('anotar',8),
    'mostrar_estatistica':('mostrarEstatistica',25),'abrir_abertura':('abertura',15),'propor_treinos':('treinos',15),'montar_partida':('partidaAula',15),'jogar_lance':('jogarLance',72)}

def professor(nome,d):
    if jogar.mesa.travado():raise ValueError('Há uma partida em andamento contra outra pessoa. Ajuda externa é proibida, e o professor volta quando ela terminar.')
    if nome in NA_TELA:
        if nome=='anotar_no_diario' and not anotacoes.ajustes()['escreve']:raise ValueError(anotacoes.DESLIGADO)
        pagina,prazo=NA_TELA[nome]
        r=ponte.perguntar(pagina,d,prazo)
        # A partida pode ter começado durante a espera.
        if jogar.mesa.travado():raise ValueError('Uma partida contra outra pessoa começou. O professor volta quando ela terminar.')
        # O que o professor apresenta fica no diário, sem depender de ele lembrar.
        onde=r.pop('diario',None)
        if nome=='anotar_no_diario':
            anotacoes.do_professor('aula',str(d.get('titulo') or 'Aula'),str(d.get('texto') or '')+('\n\n**Para treinar:** '+str(d['treinar']) if d.get('treinar') else ''),onde)
            return {'anotado':True}
        if nome=='apresentar_partida' and onde:
            try:r['guardada_no_diario']=bool(anotacoes.do_professor('apresentacao',str(d.get('titulo') or 'Apresentação'),'',onde))
            except (ValueError,KeyError,TypeError,sqlite3.Error) as e:print('Diário:',e,file=sys.stderr)
        # O nome da conta diz de que lado a pessoa jogou, melhor do que a posição do tabuleiro.
        eu=(lichess.conta().get('nome') or '').lower()
        for cor,quem in (r.get('jogadores') or {}).items():
            if eu and cor in ('brancas','pretas') and str(quem or '').lower().split(' ')[-1]==eu:r['lado_da_pessoa']=cor
        return r
    if nome=='ler_diario':return anotacoes.ler(str(d.get('busca') or '')[:120],d.get('quantas') or 15)
    if nome=='listar_partidas':
        base=str(d.get('base') or minha())
        todas=[{'id':b['id'],'nome':b['nome'],'partidas':b['total']} for b in bases.lista()]
        if not base:return {'bases':todas,'aviso':'Não há partidas da própria pessoa. Ela pode baixar as dela em Partidas.'}
        r=bases.procurar(base,str(d.get('busca') or '')[:120],None,int(d.get('pular') or 0))
        return {'base':base,'total':r['total'],'partidas':[{'id':p['id'],'brancas':p['brancas'],'pretas':p['pretas'],'resultado':['1-0','1/2-1/2','0-1','*'][p['res']],'data':p['data'],'info':p['info'],'maior_rating':p['elo']} for p in r['partidas'][:30]],'bases':todas}
    if nome=='meus_erros':
        base=minha()
        if not base:raise ValueError('Não há partidas da própria pessoa. Ela pode baixar as dela em Partidas.')
        r=treino.erros(base)
        if not r['erros']:raise ValueError('O Seadevil ainda não examinou as partidas. A pessoa pode pedir em Treino, Meus erros.')
        def nota(v):return ('brancas' if v>0 else 'pretas')+' dão mate' if abs(v)>=29000 else '%+.2f'%(v/100)
        return {'base':base,'total':len(r['erros']),'partidas_sem_exame':r['falta'],'erros':[{'partida':e['id'],'meio_lance':e['lance']+1,'data':e['data'],'contra':e['rival'],'quem':'brancas' if (e['lance']%2==0)==(e['inicial'].split()[1]=='w') else 'pretas',
            'abertura_ou_inicio':' '.join(e['lances'][:12]),'jogou':e['lances'][-1],'melhor':' '.join(e['melhor'][:5]),'antes':nota(e['antes']),'depois':nota(e['depois'])} for e in r['erros'][:max(1,min(40,int(d.get('quantos') or 15)))]],
            'como_usar':'Lances por casas (g1f3). Para ver a posição, use abrir_partida com a base e a partida e depois mostrar_no_tabuleiro com meio_lance menos 1.'}
    if nome=='parecer_do_jogador':
        base=minha()
        if not base:raise ValueError('Não há partidas da própria pessoa. Ela pode baixar as dela em Partidas.')
        r=parecer.montar(base,da_escolha({'filtros':{k:v for k,v in (('ritmo',d.get('ritmo')),('cor',{'brancas':'w','pretas':'b'}.get(d.get('cor'))),('meses',d.get('meses'))) if v}}))
        if not r['avaliadas']:raise ValueError('O Seadevil ainda não examinou as partidas. A pessoa pode pedir em Treino, Meus erros.')
        return parecer.resumo(base,r)
    if nome in ('estatisticas_do_jogador','raio_x_da_abertura'):
        base=minha()
        if d.get('variante')=='crazyhouse':
            dono=bases.sobre(base).get('jogador','').lower() if base else ''
            base=next((b['id'] for b in bases.lista() if b['variante'] and b['jogador'] and (not dono or b['jogador'].lower()==dono)),'')
        if not base:raise ValueError('Não há partidas da própria pessoa nessa variante. Ela pode baixar as dela em Partidas.')
        if nome=='estatisticas_do_jogador':
            f=da_escolha({'filtros':{k:v for k,v in (('ritmo',d.get('ritmo')),('meses',d.get('meses'))) if v}})
            return retrato.montar(base,str(d.get('assunto') or 'resumo'),f.get('ritmo') or '',int(f.get('meses') or 0))
        cor={'brancas':'w','pretas':'b'}.get(d.get('cor'))
        if not cor:raise ValueError('Diga a cor: brancas ou pretas.')
        r=diagnostico.raiox(base,cor,da_escolha({'filtros':{'abertura':str(d.get('abertura') or '').split(' · ')[0][:120]}})['abertura'])
        if not r.get('total'):raise ValueError('A pessoa não jogou essa abertura com essa cor. Os nomes estão em estatisticas_do_jogador, assunto aberturas.')
        return dict(r,base=base,como_ler='Lances por casas (g1f3). "momentos" são as posições em que a pessoa mais perde: "caminho" leva até ela, "lances" diz o que ela jogou ali, quantas vezes e quanto custou em pontos de chance de vitória. Confira o lance certo com avaliar_posicao, passando o caminho em "lances" a partir da posição inicial, e mostre com mostrar_no_tabuleiro.')
    if nome=='aberturas_jogadas':
        fen=str(d.get('fen') or ponte.perguntar('tabuleiro',{},8)['posicao'])
        validate(fen,True)
        r=bases.posicao(str(d.get('base') or 'todas'),fen)
        return {'posicao':fen,'lances':[{'lance':m['uci'],'partidas':m['n'],'vitorias_brancas':m['b'],'empates':m['e'],'vitorias_pretas':m['p']} for m in r['lances']]}
    raise ValueError('Ferramenta desconhecida.')

REGRAS=("default-src 'none'; script-src 'nonce-%s'; worker-src blob:; style-src 'unsafe-inline'; img-src 'self' data: blob:; font-src data:; media-src data: blob:; "
    "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")

# As únicas imagens servidas: as peças de madeira e o tabuleiro 3D.
ARTE=re.compile(r'/arte/(?:(?:2d/(?:staunton|entalhe|catenaria|nautilus|buril|vapor|marmore|bronze|vivo|barroco|egito|porcelana|fossa|sertao|buxo|ebano|jacaranda|brasa|lapis|regente|salao|alphadia|skaknew|mpchess)|3d/(?:staunton|entalhe))/[wb][KQRBNP]\.webp|textura/(?:vivo|barroco|ebano|jacaranda|brasa|lapis)/[wb][KQRBNP]\.webp|3d/(?:casas|moldura)\.webp|malhas/(?:staunton|entalhe|catenaria|nautilus|aurea|fibonacci|cburnett|vapor|marmore|bronze|vivo|barroco|buxo|ebano|jacaranda|brasa|lapis)\.bin)')

class Servidor(ThreadingHTTPServer):
    def handle_error(self,request,client_address):
        # O navegador corta conexões ao trocar de página. Só o resto interessa ao registro.
        if not isinstance(sys.exc_info()[1],ConnectionError):super().handle_error(request,client_address)

class Handler(BaseHTTPRequestHandler):
    def log_request(self,*_):pass

    def dizer(self,saida):
        """Uma resposta em JSON, com os avisos no idioma escolhido."""
        self.reply(json.dumps(saida if idioma.atual()=='pt' else idioma.traduzir(saida)).encode())

    def reply(self,data,media='application/json',regras='',guardar=False):
        self.send_response(200)
        self.send_header('Content-Type',media)
        self.send_header('X-Content-Type-Options','nosniff')
        if regras:
            self.send_header('Content-Security-Policy',regras)
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Cross-Origin-Opener-Policy','same-origin')
        # O endereço das imagens leva a versão: o navegador pode guardá-las.
        self.send_header('Cache-Control','max-age=31536000, immutable' if guardar else 'no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        caminho,_,consulta=self.path.partition('?')
        if self.headers.get('Host')!=self.server.address:return self.send_error(404)
        if ARTE.fullmatch(caminho):
            try:return self.reply((ROOT/caminho[1:]).read_bytes(),'image/webp' if caminho.endswith('webp') else 'application/octet-stream',guardar=consulta.startswith('v='))
            except OSError:return self.send_error(404)
        if caminho not in ('/','/lichess'):return self.send_error(404)
        if caminho=='/lichess':
            # Volta da página de autorização. O código sai do endereço antes de a página abrir.
            programa.espera=0
            self.send_response(303)
            self.send_header('Location','/?conta='+lichess.voltar(consulta))
            self.send_header('Content-Length','0')
            return self.end_headers()
        page=ler_pagina(idioma.atual()).replace('const versao="" /*VERSAO*/','const versao='+json.dumps(VERSAO)).replace('const dados="" /*LOCAL_DATA*/','const dados='+json.dumps(TOKEN))
        if principal():page=page.replace('const bridge="" /*LOCAL_ONLY*/','const bridge='+json.dumps(TOKEN))
        try:
            # A última troca: o que vem dos estudos não passa por nenhuma outra substituição.
            page=page.replace('const guardado=null /*LOCAL_STORE*/','const guardado='+json.dumps(estudo.da_tela()).replace('<','\\u003c'),1)
        except (OSError,sqlite3.Error) as e:print('Não foi possível ler os estudos:',e,file=sys.stderr)
        # Só o código desta página roda, e ela só fala com este programa. Um texto vindo de uma partida ou conversa não vira comando.
        sinal=secrets.token_urlsafe(16)
        page=page.replace('<script>','<script nonce="'+sinal+'">',1)
        self.reply(page.encode(),'text/html; charset=utf-8',REGRAS%sinal)

    def responder_dados(self):
        try:
            size=int(self.headers['Content-Length'])
            if self.path=='/importar':
                if not 0<size<20_000_000_000:raise ValueError('Arquivo vazio ou grande demais.')
                if tarefa.ativa():raise ValueError('Já há uma tarefa em andamento. Espere terminar.')
                if shutil.disk_usage(bases.pasta()).free<size*4:raise ValueError('Não há espaço suficiente no disco.')
                alvo,nome=tempfile.mkstemp(prefix='envio-',dir=bases.pasta())
                try:
                    with open(alvo,'wb') as f:
                        while size:
                            parte=self.rfile.read(min(size,1<<20))
                            if not parte:raise ValueError('O envio foi interrompido.')
                            f.write(parte);size-=len(parte)
                    if self.headers.get('X-Copia'):tarefa.iniciar('copias','restaurar',nome)
                    else:tarefa.iniciar('bases','arquivo',nome,urllib.parse.unquote(self.headers.get('X-Nome','')))
                except BaseException:
                    Path(nome).unlink(missing_ok=True);raise
                saida={}
            elif self.path=='/guardar':
                if not 0<size<200_000_000:raise ValueError('Pedido inválido.')
                saida=estudo.guardar_tela(self.headers.get('X-Chave',''),self.rfile.read(size).decode(),int(self.headers.get('X-Versao','')))
            else:
                if not 0<size<300000:raise ValueError('Pedido inválido.')
                saida=dados(json.loads(self.rfile.read(size)),self.server.address)
        except urllib.error.HTTPError as e:
            saida={'erro':{401:'O Lichess pede que você entre na sua conta para esta consulta.',404:'Não encontrado no Lichess.',
                429:'O Lichess pediu uma pausa. Tente de novo em um minuto.'}.get(e.code,'O Lichess respondeu com erro %d.'%e.code)}
        except urllib.error.URLError:saida={'erro':'Sem conexão com o Lichess.'}
        except TimeoutError:saida={'erro':'O Lichess demorou a responder.'}
        except ValueError as e:saida={'erro':str(e) or 'Pedido inválido.'}
        except (KeyError,TypeError):saida={'erro':'Pedido inválido.'}
        except http.client.HTTPException:saida={'erro':'A conexão caiu no meio. Tente de novo.'}
        except (OSError,sqlite3.Error) as e:
            print('Falha nas bases:',e,file=sys.stderr)
            saida={'erro':'Não foi possível ler ou gravar a base.'}
        except Exception:
            # Nada pode deixar a página esperando sem resposta. O detalhe fica no registro, para o conserto.
            traceback.print_exc()
            saida={'erro':'Algo falhou aqui dentro. O registro em Ajuda, Diagnóstico, tem os detalhes.'}
        try:self.dizer(saida)
        except (BrokenPipeError,ConnectionResetError):pass

    def desligou(self):
        # Ao trocar de posição o navegador pode cortar a conexão. Isso não é falha do motor.
        try:
            if select.select([self.connection],[],[],0)[0]:
                return not self.connection.recv(1,socket.MSG_PEEK)
        except OSError:return True
        return False

    def escutar(self):
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<2000:raise ValueError()
            req=json.loads(self.rfile.read(size))
            if req.get('tchau') is True:
                ponte.despedir(req['aba'])
                return self.reply(b'{}')
            saida=ponte.escuta(req['aba'],int(req['desde']),int(req['foco']),jogar.mesa.retrato,self.desligou)
            nova=programa.instalada()
            self.dizer(dict(saida,torneio=no_torneio(),nova=nova if nova!=VERSAO else ''))
        except (InterruptedError,BrokenPipeError,ConnectionResetError):pass
        except (ValueError,KeyError,TypeError):self.send_error(400)

    def ensinar(self):
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<20000:raise ValueError('Pedido inválido.')
            req=json.loads(self.rfile.read(size))
            saida=professor(req['nome'],dict(req.get('dados') or {}))
        except ValueError as e:saida={'erro':str(e) or 'Pedido inválido.'}
        except (KeyError,TypeError,IndexError):saida={'erro':'Pedido inválido.'}
        except (OSError,sqlite3.Error):saida={'erro':'Não foi possível ler a base de partidas.'}
        try:self.dizer(saida)
        except (BrokenPipeError,ConnectionResetError):pass

    def do_POST(self):
        # O professor não é uma página: traz a própria chave e nenhuma origem.
        if self.path=='/professor' and self.headers.get('Host')==self.server.address and self.headers.get('X-Gambito')==CHAVE and not self.headers.get('Origin'):
            return self.ensinar()
        # O ícone foi clicado com o Seadevil já aberto. Se há versão nova no disco e nada em andamento, reabre nela.
        if self.path=='/programa' and self.headers.get('Host')==self.server.address and self.headers.get('X-Gambito')==CHAVE and not self.headers.get('Origin'):
            try:
                size=int(self.headers['Content-Length'])
                corpo=json.loads(self.rfile.read(size)) if 0<size<20000 else {}
            except (ValueError,TypeError):corpo={}
            ponte.tocar()
            if corpo.get('arquivo'):
                with trava_arquivos:arquivos[corpo.get('id','1')]=str(corpo['arquivo'])
            volta=programa.instalada()!=VERSAO and not ocupado() and not arena.ativa()
            self.reply(json.dumps({'versao':VERSAO,'reabrindo':volta}).encode())
            if volta:encerrar(True)
            return
        if (self.path not in ('/analyse','/dados','/importar','/guardar','/escuta') or self.headers.get('Host')!=self.server.address
            or self.headers.get('X-Gambito')!=TOKEN
            or self.headers.get('Origin')!='http://'+self.server.address):
            return self.send_error(403)
        if self.path=='/escuta':return self.escutar()
        if self.path!='/analyse':return self.responder_dados()
        stream=False
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<40000:raise ValueError()
            req=json.loads(self.rfile.read(size))
            stream=req.get('stream') is True
            def emit(data):
                try:self.wfile.write(json.dumps(data).encode()+b'\n')
                except OSError:raise InterruptedError('Página fechada')
            if stream:
                # Uma resposta por linha. A última traz done.
                self.send_response(200)
                self.send_header('Content-Type','application/x-ndjson')
                self.send_header('Cache-Control','no-store')
                self.end_headers()
            if req.get('revisar'):result=revisar(req['initial'],req['moves'],req['revisar'],int(req['ms']),req.get('motor') or None,self.desligou,emit)
            else:result=analyse(req['fen'],int(req['ms']),int(req['limit']),int(req['skill']),
                           req.get('initial'),req.get('moves'),req.get('clocks'),self.desligou,emit if stream else None,req.get('motor') or None,req.get('refletir') is True,req.get('limpo') is True)
        except InterruptedError:
            if not jogar.mesa.travado():return
            result={'lines':[],'travado':True}
        except PermissionError:result={'lines':[],'travado':True}
        except Guardada as exc:result={'lines':[],'guardada':idioma.dizer(str(exc))}
        except Exception as exc:
            print('Falha no motor:',str(exc),file=sys.stderr)
            result={'lines':[],'falhou':True}
        try:
            if stream:emit(dict(result,done=True))
            else:self.reply(json.dumps(result).encode())
        except (InterruptedError,BrokenPipeError,ConnectionResetError):pass

def warm():
    # O motor já está aberto quando a página faz o primeiro pedido.
    try:analyse('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1',50,1,-1)
    except Exception as exc:print('Falha no motor:',exc,file=sys.stderr)

def ligar(janela,arquivo='',pedido='1'):
    """Ocupa o endereço. Se outro Seadevil já o usa, a janela instalada fala com ele e devolve None."""
    for vez in range(40):
        try:return Servidor(('127.0.0.1',17864),Handler)
        except OSError as exc:
            if exc.errno!=errno.EADDRINUSE:raise
        if not janela:break
        outro=programa.chamar('abrir',arquivo=arquivo,id=pedido)
        if outro and not outro.get('reabrindo'):return None
        # Ele está reabrindo na versão nova: o lugar é dele. Só se não voltar este processo o assume.
        for _ in range(40 if outro else 0):
            time.sleep(.25)
            outro=programa.chamar('abrir',arquivo=arquivo,id=pedido)
            if outro and not outro.get('reabrindo'):return None
        time.sleep(.25)
    programa.falha('O endereço http://127.0.0.1:17864/ já está em uso. O Seadevil provavelmente já está aberto.\n'
             'Abra esse endereço no navegador ou feche o outro terminal antes de iniciar de novo.')

def main():
    global servidor
    if '--versao' in sys.argv:return print('Seadevil Chess',VERSAO)
    # Com --janela o programa abre como instalado: janela própria, e encerra quando ela se fecha.
    janela='--janela' in sys.argv
    url='http://127.0.0.1:17864/'
    arquivo=programa.pedido()
    pedido=secrets.token_hex(12)
    if arquivo:url+='?abrir='+pedido
    servidor=ligar(janela,arquivo,pedido)
    if servidor is None:return None if '--sem-navegador' in sys.argv else programa.abrir(url)
    if arquivo:arquivos[pedido]=arquivo
    with servidor:
        servidor.address='127.0.0.1:17864'
        # Ctrl+C pede para fechar, em vez de interromper onde o programa estiver: a interrupção às vezes se perdia.
        signal.signal(signal.SIGINT,lambda *_:encerrar())
        # A página fica na memória: um pacote instalado agora não mistura duas versões.
        if janela:PAGINAS.update({i:idioma.pagina(i).read_text(encoding='utf-8') for i in idioma.IDIOMAS})
        limpar()
        diario.ligar()
        programa.proteger()
        threading.Thread(target=copias.diaria,daemon=True).start()
        print('Seadevil Chess',VERSAO,'em http://127.0.0.1:17864/','| Motor:',principal() or 'local',*([] if janela else ['| Ctrl+C para sair.']),flush=True)
        publicar(servidor.address)
        jogar.mesa.retomar()
        correio.ligar()
        if principal() and not jogar.mesa.travado():threading.Thread(target=warm,daemon=True).start()
        threading.Thread(target=zelar,daemon=True).start()
        if janela:
            correio.avisar=programa.avisar
            jogar.ao_chegar=lambda:programa.avisar('Seu amigo entrou. A partida está no tabuleiro.')
            threading.Thread(target=programa.aguardar,args=(ocupado,encerrar),daemon=True).start()
        if '--sem-navegador' not in sys.argv:threading.Thread(target=programa.abrir,args=(url,),daemon=True).start()
        try:servidor.serve_forever()
        except KeyboardInterrupt:pass
        finally:
            # Um convite sem ninguém esperando não fica no ar.
            if jogar.mesa.busca:jogar.mesa.cancelar()
            fechar()
    if reabrir:
        # execv não passa pelo encerramento normal, então ele é feito aqui.
        atexit._run_exitfuncs()
        # O arquivo já foi aberto; reabrir não deve abri-lo outra vez.
        resto=[a for a in sys.orig_argv[1:] if a!='--sem-navegador' and a not in sys.argv[1:] or a.startswith('--janela')]
        os.execv(sys.executable,[sys.executable,*resto,'--sem-navegador'])

if __name__=='__main__':main()
