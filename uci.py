"""UCI session shared by sequential searches on the local chess board."""
import collections
import math
import itertools
import os
import queue
import random
import re
import subprocess
import threading
import time

# Um núcleo fica livre para a interface. A memória guarda o que já foi calculado.
THREADS = max(1,(os.cpu_count() or 2)-1)
HASH_MB = 256

# No crazyhouse, N@f3 solta em f3 um cavalo do bolso.
MOVE = re.compile(r'[a-h][1-8][a-h][1-8][qrbn]?|[PNBRQ]@[a-h][1-8]')


# O que o Seadevil pede aos motores e o que eles respondem, para a janela Conversa com os motores.
CONVERSA = collections.deque(maxlen=6000)
contagem = itertools.count(1)


def anotar(quem, sentido, texto, quando=None):
    CONVERSA.append((next(contagem), quando or time.time(), quem, sentido, texto[:600]))


def conversa(desde=0, limite=1200):
    linhas = [l for l in CONVERSA.copy() if l[0] > desde][-limite:]
    return dict(ultima=linhas[-1][0] if linhas else desde, linhas=[[n, time.strftime('%H:%M:%S', time.localtime(t)) + '.%03d' % (t % 1 * 1000), quem, s, texto] for n, t, quem, s, texto in linhas])


def resumir(desde, limite=40):
    """As falas novas, só com o último cálculo de cada busca: serve para mandar a outro processo."""
    linhas, saida = [l for l in CONVERSA.copy() if l[0] > desde], []
    for l in linhas:
        if saida and l[4].startswith('info ') and saida[-1][4].startswith('info ') and saida[-1][2] == l[2]:saida[-1] = l
        else:saida.append(l)
    return linhas[-1][0] if linhas else desde, [l[1:] for l in saida[-limite:]]


def opcao(linha):
    """Lê uma linha 'option name ...' do motor. Devolve None se não for uma opção."""
    m=re.match(r'option name (.+?) type (check|spin|combo|button|string)\b(.*)',linha)
    if not m:return None
    o=dict(nome=m[1],tipo=m[2])
    if m[2]=='string':
        padrao=re.sub(r'^\s*default\s?','',m[3]).strip()
        return dict(o,padrao='' if padrao=='<empty>' else padrao)
    partes=re.split(r'\s+(default|min|max|var)(?=\s|$)',m[3])
    for k,v in zip(partes[1::2],partes[2::2]):
        if k=='var':o.setdefault('var',[]).append(v.strip())
        else:o['padrao' if k=='default' else k]=v.strip()
    if m[2]=='check':o['padrao']=o.get('padrao')=='true'
    if m[2]=='spin':
        for k in ('padrao','min','max'):
            try:o[k]=int(o[k])
            except (KeyError,ValueError):o[k]=None
    return o


def command(ms, clocks=None):
    if type(ms) is not int or not 50 <= ms <= 120000:
        raise ValueError("Tempo por lance inválido")
    if clocks is None:
        return f"go movetime {ms}"
    fields = ('wtime','btime','winc','binc')
    if not isinstance(clocks,dict) or set(clocks) != set(fields):
        raise ValueError("Relógios inválidos")
    for k in fields:
        value = clocks[k]
        lo, hi = (0,300000) if k.endswith('inc') else (1,1000000000)
        if type(value) is not int or not lo <= value <= hi:
            raise ValueError(k)
    return 'go ' + ' '.join(f'{k} {clocks[k]}' for k in fields)


# Força do adversário em pontos, como o rating. De 1320 para cima quem imita é o próprio Stockfish.
# Abaixo, ele pensa raso e às vezes escolhe um lance pior: quanto menos pontos, mais descuido.
MAXIMA=3200
ANTIGOS=(1320,1950,2850,MAXIMA)  # os quatro níveis de até a 0.47, nas partidas já guardadas
# Profundidade e descuido medidos em partidas entre degraus vizinhos e contra o 1320 do Stockfish (28/12/2026).
FRACO=((400,3),(1049,3),(1050,4),(1259,4),(1260,5),(1319,5))
DESCUIDO=((400,230),(500,150),(875,90),(1049,72),(1050,78),(1180,65),(1259,58),(1260,62),(1319,56))
NIVEL=((1320,0),(1950,4),(2850,11),(3190,19))
NOS=((400,1),(1320,1),(1950,40),(2850,250),(3190,2000))
# Sem descuido: o motor joga o melhor que sabe, mas olha poucas posições por lance, com um núcleo. Os pontos até 3000 foram medidos contra a régua do
# próprio Stockfish 19 em 31/12/2026, em poucas partidas cada (dados no REGISTRO); dali em diante são estimativa.
POSICOES=((1900,75),(2100,180),(2300,350),(2500,850),(2700,2000),(3000,6700),(3250,30000),(3500,180000),(3750,1000000))
INTEIRA=4000  # Força toda. Até a 0.50 era 3200, que continua valendo nas partidas guardadas.
LIMPO=1900     # Abaixo disto, pensar menos não basta: até com poucas posições o motor joga melhor que isso.
ABERTURA=12    # Nos primeiros meios-lances, sorteia entre os lances quase iguais, para as partidas não se repetirem.
def posicoes(pontos):return round(math.exp(em_curva(pontos,[(x,math.log(n)) for x,n in POSICOES])))
FUNDO=((400,1),(1320,1),(1950,3),(2850,6),(3190,12))
def em_curva(x,curva):
    for (a,u),(b,v) in zip(curva,curva[1:]):
        if x<=b:return u+(v-u)*max(0,x-a)/(b-a)
    return curva[-1][1]
def pontuar(skill):return None if skill<0 else ANTIGOS[skill] if skill<=3 else MAXIMA if skill==MAXIMA or skill>=INTEIRA else skill
def descuidar(r,descuido,nome):
    """Sorteia entre os lances vistos: quem perde pouco sai muito, quem perde muito sai pouco."""
    linhas=[l for l in r['lines'] if l['score'] is not None]
    if not linhas:return dict(r,best=r['lines'][0]['pv'][0]) if r['lines'] else r
    nota=[max(-1500,min(1500,l['score'])) for l in linhas]
    l=random.choices(linhas,[math.exp((n-nota[0])/descuido) for n in nota])[0]
    return dict(lines=[l],depth=l['depth'],best=l['pv'][0],engine=nome)

class Engine:
    def __init__(self):
        self.lock = threading.Lock()
        self.process = None
        self.last = None
        self.ajustes = {}
        self.options = {}
        self.closing = False
        self.reflexao = None
        self.quem, self.numero = 'Motor', 0
        self.usado = time.monotonic()

    def _close(self):
        p, self.process, self.reflexao = self.process, None, None
        if not p:
            return
        try:
            if p.poll() is None:
                print('quit', file=p.stdin, flush=True)
                p.wait(timeout=.35)
        except (OSError, subprocess.TimeoutExpired):
            if p.poll() is None:
                p.kill()
        p.wait()
        self.thread.join(timeout=1)
        p.stdout.close()
        p.stdin.close()

    def close(self):
        # Interrompe a busca em curso. Sem isso, sair esperaria até 120 segundos.
        self.closing = True
        with self.lock:
            self._close()
            self.closing = False

    def soltar(self, parado):
        """Fecha o motor sem uso há tantos segundos. Se houver busca em curso, não faz nada. A próxima busca o reabre."""
        if not self.lock.acquire(blocking=False):return False
        try:
            # Quem reflete na vez do outro está em uso, mas não para sempre.
            if not self.process or time.monotonic()-self.usado<(max(parado,600) if self.reflexao else parado):return False
            self._close()
            return True
        finally:self.lock.release()

    def _send(self, message):
        anotar(self.quem, '>', message)
        print(message, file=self.process.stdin, flush=True)

    def _receive(self):
        while True:
            if self.closing or self.cancelled():
                raise InterruptedError('Busca cancelada')
            remaining = self.deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError('O motor excedeu o prazo')
            try:
                line = self.messages.get(timeout=min(.02,remaining))
            except queue.Empty:
                continue
            if line is None:
                raise RuntimeError('Motor encerrado')
            return line

    def _launch(self, binary, ajustes=None):
        self._close()
        self.last = None
        self.binary = binary
        self.ajustes = ajustes or {}
        self.name = 'Stockfish'
        self.quem = os.path.basename(binary)[:40]
        self.options = {}
        self.nucleos = None
        self.messages = messages = queue.Queue()
        self.process = p = subprocess.Popen([os.path.abspath(binary)], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
            errors='replace', bufsize=1,
            cwd=os.path.dirname(os.path.abspath(binary)))
        def read():
            try:
                for line in p.stdout:
                    line=line.strip()
                    if line.startswith('id name '):self.quem=line[8:].strip()[:40]+(f' · {self.numero}' if self.numero else '')
                    if line:anotar(self.quem,'<',line)
                    messages.put(line)
            finally:
                anotar(self.quem,'.','o motor fechou')
                messages.put(None)
        self.thread = threading.Thread(target=read, daemon=True)
        self.thread.start()
        self._send('uci')
        while True:
            msg=self._receive()
            if msg.startswith('id name '):
                self.name=msg[8:].strip()[:60]
            o=opcao(msg)
            if o:self.options[o['nome']]=o
            if msg=='uciok':
                break
        # O que o usuário ajustou vale por último. Opção que este motor não tem fica de fora.
        nomes={n.lower():n for n in self.options}
        padrao={'Threads':THREADS,'Hash':HASH_MB}
        # O Pawnocchio recusa partida sem acréscimo se isto não estiver ligado.
        if 'EnableWeirdTCs' in self.options:padrao['EnableWeirdTCs']=True
        for name,value in {**padrao,**self.ajustes}.items():
            if self.options and name.lower() not in nomes:continue
            name=nomes.get(name.lower(),name)
            top=self.options.get(name,{}).get('max')
            if top is not None and type(value) is int:value=min(value,top)
            self._send(f'setoption name {name} value {str(value).lower() if type(value) is bool else value if value!="" else "<empty>"}')

    def describe(self, binary):
        """Abre o motor só para saber quais opções ele tem."""
        with self.lock:
            self.cancelled=lambda: False
            self.deadline=time.monotonic()+12
            try:self._launch(binary)
            except BaseException:
                self._close()
                raise
            return list(self.options.values())

    def pronto(self,binary,ajustes=None):
        """Deixa o motor aberto e com tudo carregado, antes de o relógio começar."""
        with self.lock:
            self.cancelled=lambda: False
            self.deadline=time.monotonic()+20
            self.usado=time.monotonic()
            if self.process and self.process.poll() is None and self.binary==binary and self.ajustes==(ajustes or {}):return
            try:
                self._launch(binary,ajustes)
                self._send('isready')
                while self._receive()!='readyok':pass
            except BaseException:
                self._close()
                raise

    def parar_reflexao(self):
        """O duelo parou ou a partida acabou: o motor deixa de calcular na vez do outro."""
        with self.lock:self._calar()

    def _calar(self):
        if not self.reflexao:return
        self.reflexao=None
        if not self._stop():self._close()

    def _refletir(self,r,position,seq,ms,limit,clocks,vez,gasto):
        """Enquanto o outro pensa, calcula a resposta ao lance que espera dele. Só guarda o pedido: a resposta vem na busca seguinte."""
        linha=r['lines'][0]['pv'] if r['lines'] else []
        feito=r.get('best') or (linha[0] if linha else None)
        espera=self.espera or (linha[1] if len(linha)>1 and linha[0]==feito else None)
        if not feito or not espera or not MOVE.fullmatch(espera) or 'Ponder' not in self.options:return
        go=f'go ponder movetime {ms}'
        if clocks:
            clocks=clocks.copy()
            clocks[vez+'time']=max(1,clocks[vez+'time']-gasto+clocks[vez+'inc'])
            go='go ponder '+' '.join(f'{k} {v}' for k,v in clocks.items())
        futuro=seq+(feito,espera)
        self._send('position fen '+position+' moves '+' '.join(futuro))
        self._send(go)
        self.reflexao=(position,futuro,limit,bool(clocks))

    def search(self,binary,fen,ms,limit,skill,initial,moves,clocks,cancelled,emit=None,ajustes=None,humano=None,limite=None,refletir=False,limpo=False):
        go = 'go '+limite if limite else command(ms,clocks)
        entered=time.monotonic()
        with self.lock:
            if cancelled():
                raise InterruptedError('Pedido cancelado')
            # A abertura do motor não é interrompida, pois serve à próxima busca.
            self.cancelled=lambda: False
            self.deadline=time.monotonic()+12
            searching=False
            try:
                if not self.process or self.process.poll() is not None or self.binary!=binary or self.ajustes!=(ajustes or {}):
                    self._launch(binary,ajustes)
                if humano:self.name=humano
                # Motor sem várias linhas devolve só a melhor.
                if self.options and 'MultiPV' not in self.options:limit=1
                position=initial or fen
                seq=tuple(moves or [])
                acertou=self.reflexao==(position,seq,limit,True) and bool(clocks) and refletir
                if acertou:
                    # O outro fez o lance esperado: o cálculo já começou e o relógio passa a correr.
                    self.reflexao=None
                    self.deadline=time.monotonic()+clocks[fen.split()[1]+'time']/1000+6
                    self._send('ponderhit')
                    searching=True
                    self.cancelled=cancelled
                    r=self._collect(limit,skill,emit)
                    self._refletir(r,position,seq,ms,limit,clocks,fen.split()[1],round((time.monotonic()-entered)*1000))
                    return r
                # Outro lance, ou tempo fixo: recomeça, com o que já ficou na memória.
                self._calar()
                if not self.process:self._launch(binary,ajustes)
                self.deadline=time.monotonic()+12
                # Voltar um lance ou trocar de variante aproveita o cálculo anterior.
                if self.last!=(position,skill):
                    self._send('ucinewgame')
                self.last=(position,skill)
                # A força vem em pontos. Quem não tem ajuste de força pensa menos fundo.
                pontos=pontuar(skill)
                inteiro=pontos is None or pontos==MAXIMA
                # Acima do que o motor sabe imitar, ou sem régua própria, a força só pode vir de pensar menos.
                poucas=not inteiro and not humano and 'Centi_CPuct_Init' not in self.options and pontos>=LIMPO and (limpo or pontos>MAXIMA or not ('UCI_Elo' in self.options or 'Skill Level' in self.options))
                fraco,forte=self._ajustar(None if poucas else pontos)
                if poucas:
                    if 'UCI_LimitStrength' in self.options:self._send('setoption name UCI_LimitStrength value false')
                self._nucleos(1 if poucas else None)
                variar=poucas and len(seq)<ABERTURA and 'MultiPV' in self.options
                self._send('setoption name MultiPV value '+str(16 if fraco else 5 if variar else limit))
                if 'Ponder' in self.options:self._send('setoption name Ponder value '+str(bool(refletir)).lower())
                self._send('isready')
                while self._receive()!='readyok':
                    pass
                self._send('position fen '+position+(' moves '+' '.join(seq) if seq else ''))
                if clocks:
                    clocks=clocks.copy()
                    key=fen.split()[1]+'time'
                    clocks[key]=max(1,clocks[key]-round((time.monotonic()-entered)*1000))
                    go=command(ms,clocks)
                    ms=clocks[key]
                # Sem ajuste de força, o nível vem de pensar menos fundo.
                if poucas:go=f'go nodes {posicoes(pontos)*3 if variar else posicoes(pontos)} movetime {max(50,min(ms,3000))}'
                elif fraco:go=f'go depth {fraco[0]}'
                elif not forte:
                    go=f"go nodes {round(em_curva(pontos,NOS))}" if 'Centi_CPuct_Init' in self.options else f"go depth {round(em_curva(pontos,FUNDO))}"
                # A Maia imita gente pela primeira impressão da rede. Calcular a deixaria forte demais.
                if humano:go='go nodes 1'
                self.deadline=time.monotonic()+ms/1000+6
                self._send(go)
                searching=True
                self.cancelled=cancelled
                if humano:return self._first_sight(fen)
                if fraco:return descuidar(self._collect(16,-1),fraco[1],self.name)
                if variar:
                    r=self._collect(5,-1)
                    iguais=[l for l in r['lines'] if l['score'] is not None and r['lines'][0]['score']-l['score']<=25]
                    return dict(r,lines=[random.choice(iguais)]) if iguais else r
                r=self._collect(limit,skill,emit)
                if refletir and forte and not limite:self._refletir(r,position,seq,ms,limit,clocks,fen.split()[1],round((time.monotonic()-entered)*1000) if clocks else 0)
                return r
            except InterruptedError:
                if not (searching and self._stop()):
                    self._close()
                raise
            except BaseException:
                self._close()
                raise
            finally:
                self.cancelled=None
                self.usado=time.monotonic()

    def _stop(self):
        """Encerra só a busca. O processo e a memória continuam para a próxima."""
        self.cancelled=lambda: False
        self.deadline=time.monotonic()+1.5
        try:
            self._send('stop')
            while not self._receive().startswith('bestmove'):
                pass
            return True
        except (OSError,RuntimeError,TimeoutError,InterruptedError):
            return False

    def _first_sight(self,fen):
        """Chance de cada lance para um jogador daquele nível. Na abertura sorteia por ela, para as partidas não se repetirem."""
        chances={}
        king=re.sub(r'\d',lambda m:' '*int(m[0]),fen.split()[0]).split('/')
        while True:
            words=self._receive().split()
            if words[:1]==['bestmove']:
                best=words[1]
                break
            if words[:2]==['info','string'] and '(P:' in words and MOVE.fullmatch(words[2]):
                m=words[2]
                # O roque vem como rei toma torre.
                if m in ('e1h1','e1a1') and king[7][4]=='K' or m in ('e8h8','e8a8') and king[0][4]=='k':m=m[:2]+('g' if m[2]=='h' else 'c')+m[3]
                try:p=float(words[words.index('(P:')+1].rstrip('%)'))
                except (IndexError,ValueError):continue
                if 0<=p<=100:chances[m]=p
        if not MOVE.fullmatch(best):return dict(lines=[],depth=0,engine=self.name)
        usual=[m for m,p in chances.items() if p>=10]
        opening=int((fen.split()+['1']*6)[5])<=8 and sum(c.isalpha() for c in fen.split()[0])>=26
        if opening and len(usual)>1:best=random.choices(usual,[chances[m] for m in usual])[0]
        return dict(lines=[dict(pv=[best],score=None)],depth=0,best=best,engine=self.name,chances=chances)

    def _nucleos(self,quantos):
        """Com poucas posições, vários núcleos só atrapalham a conta. None devolve o que valia."""
        if 'Threads' not in self.options or quantos==self.nucleos:return
        self.nucleos=quantos
        normal=(self.ajustes or {}).get('Threads',THREADS)
        self._send(f"setoption name Threads value {quantos or min(normal,self.options['Threads'].get('max') or normal)}")

    def _ajustar(self,pontos):
        """Devolve ((profundidade, descuido), None) para força abaixo do que o motor sabe imitar, ou (None, se ele mesmo cuida da força)."""
        elo=self.options.get('UCI_Elo')
        inteiro=pontos is None or pontos>=MAXIMA
        if elo and 'UCI_LimitStrength' in self.options:
            menor,maior=int(elo.get('min') or 1320),int(elo.get('max') or 3190)
            fraco=not inteiro and pontos<menor
            # Na força inteira vale o que a pessoa escolheu nos ajustes do motor.
            meu=self.ajustes or {}
            limitar=str(meu.get('UCI_LimitStrength',False)).lower() if inteiro else 'false' if fraco else 'true'
            self._send('setoption name UCI_LimitStrength value '+limitar)
            if inteiro and 'UCI_Elo' in meu:self._send(f"setoption name UCI_Elo value {meu['UCI_Elo']}")
            if not inteiro and not fraco:self._send(f'setoption name UCI_Elo value {min(maior,pontos)}')
            return ((round(em_curva(pontos,FRACO)),em_curva(pontos,DESCUIDO)) if fraco else None),True
        if not self.options or 'Skill Level' in self.options:
            self._send('setoption name Skill Level value '+str(20 if inteiro else round(em_curva(pontos,NIVEL))))
            return None,True
        return None,inteiro

    def _collect(self,limit,skill,emit=None):
        batches={}
        best=nota=None
        # O CrazyAra calcula por amostragem: a profundidade sobe e desce, e vale sempre a última resposta.
        amostra,vez='Centi_CPuct_Init' in self.options,0
        def complete(row):
            seen=set()
            for i in range(1,limit+1):
                if i not in row or row[i]['pv'][0] in seen:break
                seen.add(row[i]['pv'][0])
            return len(seen)
        def answer():
            if not batches:
                ok=MOVE.fullmatch(best or '')
                return dict(lines=[dict(pv=[best],score=None)] if ok else [],depth=0,engine=self.name)
            depth=max(batches,key=lambda d:(complete(batches[d]),d))
            row=batches[depth]
            return dict(lines=[row[i] for i in range(1,complete(row)+1)],depth=row[1]['depth'] if amostra else depth,engine=self.name)
        # Os primeiros milissegundos só trazem profundidades sem valor.
        next_emit=time.monotonic()+.04
        while True:
            words=self._receive().split()
            if not words:continue
            if words[0]=='bestmove':
                best=words[1]
                self.espera=words[3] if words[2:3]==['ponder'] and len(words)>3 else None
                break
            if words[0]!='info':continue
            # Tudo depois de string é texto livre, mesmo que pareça uma avaliação.
            if 'string' in words:words=words[:words.index('string')]
            if 'lowerbound' in words or 'upperbound' in words:continue
            try:
                i=words.index('score')
                if words[i+1] not in ('cp','mate'):continue
                v=int(words[i+2])
                n=int(words[words.index('multipv')+1]) if 'multipv' in words else 1
                depth=int(words[words.index('depth')+1])
                start=words.index('pv')+1
            except (ValueError,IndexError):continue
            if words[i+1]=='mate':v=(1 if v>0 else -1)*(30000-2*abs(v))
            else:v=max(-20000,min(20000,v))
            pv=[]
            for m in words[start:]:
                if not MOVE.fullmatch(m):break
                pv.append(m)
            if pv:
                if n==1:vez+=1
                batches.setdefault(vez if amostra else depth,{})[n]=dict(pv=pv,score=v,depth=depth)
                if n==1:nota=v
                if emit and n==limit and time.monotonic()>=next_emit:
                    emit(answer())
                    next_emit=time.monotonic()+.1
        if skill>=0 and MOVE.fullmatch(best):
            for depth in sorted(batches,reverse=True):
                for info in batches[depth].values():
                    if info['pv'][0]==best:
                        return dict(lines=[info],depth=info['depth'],best=best,engine=self.name)
            # O motor mudou de ideia no último instante: vale a nota que ele deu por último.
            return dict(lines=[dict(pv=[best],score=None)],depth=0,best=best,engine=self.name,nota=nota)
        return answer()
