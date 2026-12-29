// Conexão em espera com o programa local. Traz as novidades das partidas e os pedidos do professor.
// Parada, ela não faz nada: a análise não perde tempo com isso.
const tabId=Math.random().toString(36).slice(2)+Date.now().toString(36)
let lastTouch=performance.now()
if(dados)for(const type of ['focus','pointerdown','keydown'])addEventListener(type,()=>{lastTouch=performance.now()},true)
async function listen(since=0){
 let pause=0
 try{
  const r=await fetch('/escuta',{method:'POST',headers:{'Content-Type':'application/json','X-Gambito':dados},body:JSON.stringify({aba:tabId,desde:since,foco:Math.round(performance.now()-lastTouch)})})
  // O programa foi reaberto e esta página é antiga. A nova continua de onde esta parou.
  if(r.status===403){
   if(remember()===false)return say('Exporte o PGN antes de recarregar a página.')
   location.reload();return
  }
  if(!r.ok)throw Error()
  const d=await r.json()
  if(d.versao!==since)onRoom(d.partida)
  since=d.versao
  freshUI(d.nova)
  cupUI(d.torneio)
  for(const p of d.pedidos)answer(p)
 }catch(e){pause=3000}
 setTimeout(listen,pause,since)
}
// Ao fechar, a página se despede. Sem nenhuma aberta, o programa instalado se encerra.
if(dados)addEventListener('pagehide',()=>{fetch('/escuta',{method:'POST',keepalive:true,headers:{'Content-Type':'application/json','X-Gambito':dados},body:JSON.stringify({aba:tabId,tchau:true})}).catch(()=>{})})
// Um pacote novo foi instalado com o Seadevil aberto.
let fresh=''
function freshUI(v){
 if(!v||v===fresh||liveOn())return
 fresh=v
 $('freshText').textContent='O Seadevil '+v+' já está instalado. Esta janela ainda usa o '+versao+'.'
 $('fresh').hidden=false
 $('freshLater').onclick=()=>{$('fresh').hidden=true}
 $('freshNow').onclick=async()=>{if(remember()===false)return;try{await ask('atualizar');$('fresh').hidden=true;say('Reabrindo na versão nova')}catch(e){say(e.message)}}
}
async function answer({id,nome,dados:args}){
 let resposta
 try{resposta=await lessons[nome](args||{})}catch(e){resposta={erro:e.message||'Não foi possível atender.'}}
 await ask('resposta',{id,resposta}).catch(()=>{})
}
// O professor aponta uma posição, desenha setas e escreve um recado. Nada disso entra no estudo.
// asked: a pergunta que está na tela e a resposta jogada. aula: posição montada por ele e a partida que ficou guardada.
let lesson=null,asked=null,aula=null,measuring=0
const inAula=()=>!!aula&&aula.root===path[0]
const lineFrom=root=>{const l=[root];while(l.at(-1).kids.length)l.push(l.at(-1).kids[0]);return l}
// Último ponto da linha aberta que ainda pertence à partida.
function lastCommon(){const m=lineFrom(path[0]);let i=0;while(i<at&&path[i+1]===m[i+1])i++;return i}
const strayed=()=>lastCommon()<at
// Faz uma conta sobre a partida, sem mexer na tela, mesmo com uma variante ou uma aula aberta.
function onGame(work){
 const kept=[base,path],home=inAula()?aula.home:null
 try{if(home)base=home.base;path=lineFrom(home?home.root:path[0]);return work()}finally{[base,path]=kept}
}
function plyOf(d){
 const top=onGame(()=>path.length-1),i=+d.meio_lance
 if(!(Number.isInteger(i)&&i>=0&&i<=top))throw Error('A partida aberta vai do meio-lance 0 ao '+top+'.')
 return i
}
// Volta à partida e à linha principal. As variantes continuam na notação.
function backToGame(i){
 const home=inAula()&&aula.home
 if(home){aula=null;replace({...home,power:true})}
 i??=lastCommon()
 haltDuel();stopAuto();cancelReview();path=lineFrom(path[0]);go(Math.min(i,path.length-1))
}
function lessonUI(){
 const away=!live&&(inAula()||!!lesson&&strayed())
 $('lessonBar').hidden=!(lesson||away)||!!live
 $('lessonText').textContent=lesson?.text||'';$('lessonEnd').hidden=!lesson||showOn();$('lessonBack').hidden=!away||showOn();showUI()
 return lesson?.arrows&&path[at]===lesson.node&&!live?[['strong','#4fb286'],['weak','#ff6b5c']].flatMap(([k,c])=>(lesson[k]||[]).map(s=>{const [x,y]=xy(s);return '<rect x="'+(x*100+3)+'" y="'+(y*100+3)+'" width="94" height="94" rx="8" fill="'+c+'" fill-opacity=".34" stroke="'+c+'" stroke-width="5"/>'})).join('')+lesson.arrows.map((m,i)=>arrow(m.slice(0,2),m.slice(2,4)||m.slice(0,2),colors[i%colors.length],i)).join(''):''
}
function endLesson(){const quiet=lesson?.quiet;lesson=asked=null;if(quiet&&mode==='analysis')power=true}
$('lessonEnd').onclick=()=>{endLesson();remember();render();think()}
$('lessonBack').onclick=()=>{endLesson();backToGame()}
const free=()=>{
 if(live||locked)throw Error('Há uma partida contra outra pessoa em andamento.')
 if(puzzle||drill||deck||ending||quiz||trial||duel||mode==='play')throw Error('A pessoa está no meio de um exercício ou de uma partida contra o computador. Peça que ela termine ou volte para Análise.')
}
// Aceita lances em notação inglesa (Nf3), em português (Cf3) ou por casas (g1f3).
function readMove(b,text){
 const s=String(text).trim().replace(/^\d+\.*\s*/,''),clean=s.replace(/[!?+#]+$/,'')
 if(/^[a-h][1-8][a-h][1-8][qrbn]?$/.test(clean))return b.move(obj(clean))
 const list=b.moves({verbose:true}),bare=t=>t.replace(/[+#]$/,'')
 const ours=list.find(m=>bare(local(m.san))===clean),english=list.find(m=>bare(m.san)===clean)
 // R é rei em português e torre em inglês. Se os dois lances existem, é melhor perguntar do que adivinhar.
 if(ours&&english&&coord(ours)!==coord(english))throw Error(s+' pode ser rei ou torre. Escreva por casas: '+coord(ours)+' (rei) ou '+coord(english)+' (torre).')
 return ours||english?b.move(ours||english):b.move(clean)
}
function place(d){
 const b=new Chess(d.fen?checkFen(casaFen(String(d.fen).trim())):d.meio_lance!=null?onGame(()=>boardAt(plyOf(d))).fen():g.fen()),made=[]
 for(const t of d.lances||[]){const m=readMove(b,t);if(!m)throw Error('Lance impossível nesta posição: '+t+'. FEN: '+b.fen());made.push(m)}
 return {b,made}
}
const evalText=v=>v==null?null:Math.abs(v)>=29000?(v<0?'pretas dão mate em ':'brancas dão mate em ')+Math.ceil((30000-Math.abs(v))/2):Math.abs(v)>=19000&&Math.abs(v)<=20000?(v>0?'brancas ganham':'pretas ganham')+' pela tabela de finais':(v>0?'+':'')+(v/100).toFixed(2)
function sanLine(b,pv,max=10){
 const c=new Chess(b.fen()),out=[]
 for(const u of pv.slice(0,max)){
  const n=c.fen().split(' '),m=c.move(obj(u));if(!m)break
  out.push((n[1]==='w'?n[5]+'. ':out.length?'':n[5]+'... ')+local(m.san))
 }
 return out.join(' ')
}
const handText=h=>[...'qrbnp'].map(t=>t.repeat(h[t])).join('')||'vazio'
const picture=b=>b.board().map((r,i)=>(8-i)+' '+r.map(p=>p?p.color==='w'?p.type.toUpperCase():p.type:'.').join(' ')).join('\n')+'\n  a b c d e f g h'+(b.pocket?'\nBolso das brancas: '+handText(b.pocket('w')).toUpperCase()+'\nBolso das pretas: '+handText(b.pocket('b')):'')
const measure=(fen,ms,n)=>new Promise(done=>{request(fen,ms,n,data=>{if(data.done)done(data)},-1,-1);setTimeout(done,ms+9000,{lines:[]})})
// Enquanto o professor consulta o motor, a análise da tela espera a vez.
async function consult(work){
 measuring++;running?.();running=null
 try{return await work()}finally{if(!--measuring)think()}
}
const forWhite=(b,data)=>{const v=data.lines?.[0]?.score;return v==null?null:v*(b.turn()==='w'?1:-1)}
const settled=b=>b.in_checkmate()?(b.turn()==='w'?-30000:30000):0
const pawns=v=>Math.round(Math.max(0,v))/100
// Compara o lance da pessoa com o melhor do motor.
async function judgeMove(fen,m){
 const b=new Chess(fen),white=b.turn()==='w',c=new Chess(fen);c.move(obj(m))
 return consult(async()=>{
  const first=await measure(fen,1000,1)
  if(!first.lines?.length)return {}
  const next=c.game_over()?null:await measure(c.fen(),1000,1)
  const best=first.lines[0].pv,before=forWhite(b,first),after=next?forWhite(c,next):settled(c)
  if(before==null||after==null)return {}
  const same=best[0]===m||c.in_checkmate(),clip=v=>Math.max(-1000,Math.min(1000,v)),drop=same?0:(winChance(before)-winChance(after))*(white?1:-1)
  return {classificacao:same?'melhor lance':drop<2?'tão bom quanto o melhor':drop<5?'bom lance':verdictNames[drop>=15?3:drop>=10?2:1].toLowerCase(),
   avaliacao_antes:evalText(before),avaliacao_depois:c.in_checkmate()?'xeque-mate':evalText(after),perda_em_peoes:same?0:pawns((clip(before)-clip(after))*(white?1:-1)),
   melhor:sanLine(b,best,8),...(next?.lines?.length?{resposta_do_adversario:sanLine(c,next.lines[0].pv,6)}:{})}
 })
}
const whereNow=()=>inAula()?{linha:'aula',observacao_linha:'Posição montada por você. A partida está guardada: use voltar_a_partida.'}:strayed()?{linha:'variante',saiu_da_partida_no_meio_lance:lastCommon()}:{linha:'principal',meio_lance_atual:at}
function moveList(line,from,mark){
 const b=new Chess(base),out=[]
 for(let i=1;i<line.length;i++){
  const n=line[i],num=b.fen().split(' ');b.move(obj(n.m))
  if(i>from)out.push({...(mark?{meio_lance:i}:{}),lance:num[5]+(num[1]==='w'?'. ':'... ')+local(n.san),...(n.ev!=null?{avaliacao:evalText(n.ev)}:{}),...(n.note?{comentario:n.note}:{}),...(n===path[at]?{atual:true}:{})})
 }
 return out
}
const moments=least=>faults(null,least).map(i=>({meio_lance:i,quem:cnl(whiteMoved(i)?'w':'b'),jogou:plyLabel(i)+' '+local(path[i].san),gravidade:verdictNames[verdict(path[i-1],path[i],whiteMoved(i))],
 antes:evalText(path[i-1].ev),depois:evalText(path[i].ev),perda_em_peoes:pawns((Math.max(-1000,Math.min(1000,path[i-1].ev))-Math.max(-1000,Math.min(1000,path[i].ev)))*(whiteMoved(i)?1:-1)),melhor:sanLine(boardAt(i-1),path[i-1].best,8),posicao_antes:boardAt(i-1).fen()}))
const lessons={
 tabuleiro(){
  const tags=path[0].headers||{},line=lineFrom(path[0]),off=strayed()
  const busy=puzzle?'mate em um lance':drill?.guided?'revisão da partida com perguntas':drill||deck?'treino de erros':quiz?quiz.kind==='rep'?'treino do repertório':'exercício de tática':ending?'final básico: '+ending.name:trial?'treino de posição':mode==='play'?'partida contra o computador':''
  return {...(isCasa(base)?{variante:'crazyhouse: a peça capturada vai para o bolso de quem capturou e pode voltar ao tabuleiro no lugar de um lance (C@f3)'}:{}),posicao:g.fen(),vez:cnl(g.turn()),tabuleiro:picture(g),...whereNow(),ultimo_lance:path[at].san?local(path[at].san):null,abertura:opening()[2],
   jogadores:{brancas:tags.White||null,pretas:tags.Black||null,resultado:tags.Result||null},lado_da_pessoa:mode==='play'?cnl(human):flip?'provavelmente pretas (tabuleiro virado)':'provavelmente brancas',
   lances:moveList(line,0,!inAula()),...(off?{variante_na_tela:moveList(path,lastCommon(),false)}:{}),
   ...(busy||inAula()?{}:onGame(()=>report()&&path.some(n=>n.best))?{momentos_criticos:onGame(()=>moments(2))}:{partida_analisada:false}),...(ended?{fim:ended}:{}),...(busy?{exercicio_em_andamento:busy}:{sugestoes_na_tela:power?rows.map(l=>({avaliacao:evalText(l.score==null?null:l.score*(g.turn()==='w'?1:-1)),linha:sanLine(g,l.pv)})):[],motor_ligado:power}),
   ...(showOn()?{apresentacao:showState()}:lesson?{seu_recado_na_tela:lesson.text}:{})}
 },
 async avaliar(d){
  if(locked)throw Error(lockText)
  const {b,made}=place(d),fen=b.fen(),after=made.map(m=>local(m.san)).join(' ')
  if(b.game_over())return {posicao:fen,depois_de:after,fim:result(b)}
  const r=await consult(()=>measure(fen,Math.max(300,Math.min(8000,(d.segundos||1.5)*1000)),Math.max(1,Math.min(5,d.linhas||3))))
  if(!r.lines?.length)throw Error('O motor não respondeu.')
  return {posicao:fen,vez:cnl(b.turn()),...(after?{depois_de:after}:{}),tabuleiro:picture(b),profundidade:r.depth,motor:r.engine||analystName(),
   linhas:r.lines.map(l=>({avaliacao:evalText(l.score==null?null:l.score*(b.turn()==='w'?1:-1)),linha:sanLine(b,l.pv)}))}
 },
 async analisar(){
  free()
  if(inAula()||strayed()||path.some((n,i)=>n!==lineFrom(path[0])[i]))backToGame()
  if(path.length<3)throw Error('Não há partida aberta no tabuleiro.')
  if(!report()||!path.some(n=>n.best)){
   closeModal();closePage()
   if(!reviewing)$('review').click()
   while(reviewing)await new Promise(r=>setTimeout(r,200))
  }
  const r=report()
  if(!r)throw Error('A análise foi interrompida.')
  const side=c=>r[c]&&{precisao:r[c].accuracy+'%',imprecisoes:r[c].count[1],erros:r[c].count[2],erros_graves:r[c].count[3]}
  return {brancas:side('w'),pretas:side('b'),momentos:moments(1)}
 },
 mostrar(d){
  free();endShow(false);cancelReview();closeModal();closePage()
  if(d.fen){
   const {b,made}=place({fen:d.fen})
   const home=inAula()?aula.home:snapshot()
   setup(b.fen(),[],{gameName:'Aula',flip:b.turn()==='b'})
   aula={root:path[0],home}
  }else if(d.meio_lance!=null){
   const i=plyOf(d);backToGame(i)
  }
  if(d.lances?.length){
   const {made}=place({lances:d.lances}),target=at+made.length
   addPV(made.map(coord));nav(target)
  }
  const marks=(d.setas||[]).map(s=>String(s).toLowerCase().replace(/[^a-h1-8]/g,'')).filter(s=>/^([a-h][1-8]){1,2}$/.test(s)).slice(0,8)
  const quiet=!!d.pergunta
  power=!quiet
  asked={node:path[at],fen:g.fen(),reply:null}
  lesson={node:path[at],text:String(d.texto||'').slice(0,1200),arrows:marks,quiet}
  remember();render();think()
  return {posicao:g.fen(),vez:cnl(g.turn()),...whereNow(),tabuleiro:picture(g),na_tela:true}
 },
 async esperar(d){
  const until=performance.now()+Math.max(5,Math.min(50,d.segundos||45))*1000
  if(!asked)asked={node:path[at],fen:g.fen(),reply:null}
  const mine=asked,spoke=tutorSpoke
  while(performance.now()<until){
   if(live||locked)throw Error(lockText)
   if(asked!==mine)throw Error('A pergunta saiu da tela.')
   if(mine.reply){
    // A resposta conta uma vez. A próxima espera quer um lance novo.
    const m=mine.reply;mine.reply=null
    return {respondeu:true,lance:local(m.san),...await judgeMove(mine.fen,m.m),posicao_antes:mine.fen,posicao_agora:g.fen()}
   }
   if(tutorSpoke!==spoke)return {respondeu:false,observacao:'A pessoa escreveu na conversa em vez de jogar. Encerre com uma frase curta: a mensagem dela chega em seguida.'}
   await new Promise(r=>setTimeout(r,200))
  }
  return {respondeu:false,observacao:'A pessoa ainda não jogou. Chame de novo para continuar esperando, ou converse com ela.'}
 },
 // Lance nulo: o que o adversário faria se a vez fosse dele.
 async ameaca(d){
  if(locked)throw Error(lockText)
  const {b}=place(d),fen=b.fen()
  if(b.game_over())return {posicao:fen,fim:result(b)}
  if(b.in_check())return {posicao:fen,vez:cnl(b.turn()),ameaca:null,observacao:'O rei de quem joga está em xeque. Essa já é a ameaça.'}
  const f=fen.split(' ');f[1]=opp(f[1]);f[3]='-'
  const c=new Chess(f.join(' '))
  if(!c.moves().length)return {posicao:fen,ameaca:null,observacao:'O adversário não teria lance.'}
  const [now,then]=await consult(async()=>[await measure(fen,800,1),await measure(c.fen(),1300,1)])
  if(!then.lines?.length||!now.lines?.length)throw Error('O motor não respondeu.')
  const before=forWhite(b,now),after=forWhite(c,then),drop=(winChance(before)-winChance(after))*(b.turn()==='w'?1:-1)
  return {posicao:fen,vez:cnl(b.turn()),quem_ameaca:cnl(c.turn()),ameaca:sanLine(c,then.lines[0].pv,7),avaliacao_atual:evalText(before),avaliacao_se_ignorar:evalText(after),
   gravidade:drop>=15?'ameaça séria':drop>=5?'ameaça moderada':'nenhuma ameaça importante'}
 },
 voltar(d){
  free();endShow(false);const i=d.meio_lance==null?undefined:plyOf(d)
  closeModal();closePage();endLesson();backToGame(i);power=true;remember();render();think()
  return {posicao:g.fen(),vez:cnl(g.turn()),...whereNow(),tabuleiro:picture(g)}
 },
 async abrir(d){free();await openGame({base:d.base,id:d.id});return lessons.tabuleiro()}
}
if(dados)listen()
