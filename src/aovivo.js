// Partida contra outra pessoa, no Lichess ou por convite. O programa local fala com o site e avisa cada novidade por /escuta.
// Durante a partida, `locked` fica ligado e nenhuma aba analisa.
// past é a partida que acabou e já virou análise. A conversa, a presença e a revanche continuam enquanto ela estiver no tabuleiro.
let live=null,past=null,room=null,locked=false
const liveOn=()=>!!live&&!live.over
const lockText='Partida em andamento contra outra pessoa. A análise volta quando ela terminar.'
const act=(what,extra={})=>ask('jogar',{'o que':what,...extra})
function onRoom(state){
 room={...state,seen:performance.now()}
 const was=locked,j=state.jogo
 locked=!!state.travado
 if(locked)closePane()
 if(locked&&!was){crowd();running?.();running=null;cancelReview();if(duel)pauseDuel();if(!j){rows=[];threat=null;render()}}
 if(j?.pronta&&j.id!==leftMail&&(j.fim?live?.id===j.id||j.carta&&!live&&past?.id!==j.id:true))syncLive(j)
 const quiet=leftMail
 // Só depois que o programa solta a partida ela pode ser aberta de novo.
 if(!j)leftMail=''
 if(was&&!locked&&!live&&quiet){render();think()}
 else if(was&&!locked&&!live){say('Partida encerrada. A análise voltou.');render();think()}
 if(state.revanche?.de==='dele'&&rematchHeard!==state.revanche.id){rematchHeard=state.revanche.id;sound('talk')}
 liveUI();inviteUI();mailUI();overUI();drawClocks()
 if($('modal').open&&$('lobby'))drawLobby()
 newChallenge(state.desafios)
}
// Um desafio que chega com a sala fechada avisa uma vez. Durante uma partida, espera por ela.
const challenged=new Set()
function newChallenge(list=[]){
 if(liveOn())return
 const fresh=list.filter(d=>!d.revanche&&!challenged.has(d.id))
 for(const d of fresh)challenged.add(d.id)
 if(!fresh.length||$('modal').open&&$('lobby'))return
 sound('talk');say(fresh.at(-1).rival+' desafiou você no Lichess.','Ver o desafio',openLobby)
}
const termsOf=d=>[d.variante||d.casa&&'crazyhouse',d.ritmo,d.vale?'valendo rating':'amistosa',d.cor&&'você de '+cnl(d.cor)].filter(Boolean).join(' · ')
function openLive(j){
 if(deck)endDeck()
 if(ending)quitEnding()
 if(quiz)quitQuiz()
 if(trial){const line=trialLine();finishTrial([...trial.attempts,line].filter(Boolean))}
 cancelReview();closeModal();hidePage()
 live={id:j.id,over:'',sending:'',friend:j.amigo,mail:j.carta};past=null
 const root=node(),day=new Date(j.criada||Date.now()).toLocaleDateString('sv').replaceAll('-','.')
 root.headers={Event:j.carta?'Partida por correspondência':j.amigo?'Partida com um amigo':j.vale?'Partida valendo rating no Lichess':'Partida amistosa no Lichess',Site:j.amigo?'Seadevil Chess':'https://lichess.org/'+j.id,...(j.casa?{Variant:'Crazyhouse'}:{}),Date:day,White:j.brancas.nome,Black:j.pretas.nome,Result:'*'}
 for(const [k,p] of [['WhiteElo',j.brancas],['BlackElo',j.pretas]])if(p.rating)root.headers[k]=String(p.rating)
 replace({live:true,base:j.casa?j.inicial?casaFen(j.inicial,true):casaStart:j.inicial||start,root,choices:[],at:0,mode:'play',power:false,human:j.cor,level,flip:j.cor==='b',gameName:j.carta?'Correspondência com '+rivalName(j):j.amigo?'Partida com um amigo':'Lichess',currentId:''})
 if(j.lances.length)return
 sound('start');say('Partida começou. Você joga de '+cnl(j.cor)+'.')
}
// Deixa a notação igual à do Lichess. O lance que acabou de sair daqui fica até a resposta chegar.
function syncLive(j){
 if(live?.id!==j.id)openLive(j)
 if(live.over)return
 let same=0
 while(same<j.lances.length&&same+1<path.length&&sameMove(path[same+1],j.lances[same]))same++
 const mine=path.length-1
 if(live.sending&&(j.fim||j.lances.length>=mine))live.sending=''
 if(same<j.lances.length||mine>same+(live.sending?1:0)){
  const b=boardAt(same)
  path.length=same+1;path[same].kids=[]
  for(const raw of j.lances.slice(same)){
   const made=b.move(obj(castled(b,raw)))
   if(!made)break
   const n=node(made)
   path.at(-1).kids=[n];path.push(n)
  }
  if(j.lances.length>mine&&(mine||j.lances.length<3))moveSound(path.at(-1).san)
  if(j.lances.length){const n=path.at(-1),mover=path.length%2===0?base.split(' ')[1]:opp(base.split(' ')[1]);if(j[mover]!=null)n.remainingMs=j[mover]}
  go(path.length-1)
 }
 if(j.fim)endLive(j)
}
const castled=(b,u)=>b.get(u.slice(0,2))?.type==='k'&&{e1h1:'e1g1',e1a1:'e1c1',e8h8:'e8g8',e8a8:'e8c8'}[u]||u
const sameMove=(n,u)=>n.m===u||n.san.startsWith('O-O')&&{e1h1:'e1g1',e1a1:'e1c1',e8h8:'e8g8',e8a8:'e8c8'}[u]===n.m
function endLive(j){
 live.over=j.fim;live.sending='';live.done=performance.now()
 path[0].headers.Result=j.venceu==='w'?'1-0':j.venceu==='b'?'0-1':j.fim.startsWith('Empate')?'1/2-1/2':'*'
 if(path.length===1){
  // Cancelada antes de começar: não há o que analisar.
  dropLive();mode='analysis';power=true;go(0);say(j.fim);return
 }
 go(path.length-1);setTimeout(sound,260,'end')
 put('session',{...snapshot(),mode:'analysis',power:true})
 say(j.fim)
 if(!j.amigo)void bringMine(j.id)
}
// A partida acabou: qualquer passo de quem quer rever abre a análise, com motor e setas, sem precisar do botão.
function freeLive(){
 if(!live?.over)return false
 // Quem estava conversando continua a conversa enquanto analisa.
 past={id:live.id,friend:live.friend,heard:live.heard,unread:live.unread,chat:cfg.chat!==false&&(!!$('chatText').value||!!room?.jogo?.conversa.some(x=>x.de!=='site'))};live=null
 mode='analysis';power=true
 return true
}
document.addEventListener('click',e=>{
 if(live?.over&&['power','threat','review','analysis','explore','noteBtn','auto','duel','trainHere','takeOver'].includes(e.target?.closest?.('button')?.id)){
  freeLive();go(at)
  // O botão do motor já fez o que tinha de fazer: ligar.
  if(e.target.closest('#power')){e.preventDefault();e.stopPropagation()}
 }
},true)
// A partida do Lichess entra sozinha em Partidas. O site leva alguns segundos para publicá-la.
let bringing=''
async function bringMine(id){
 if(!dados||bringing===id)return
 bringing=id
 for(const wait of [3,8,20,45]){
  await new Promise(r=>setTimeout(r,wait*1000))
  // Outra partida começou: a próxima busca traz as duas.
  if(bringing!==id||liveOn())return
  if(task||locked)continue
  try{
   await loadBases()
   if(!account)return
   const mine=ownBases().some(b=>b.site==='Lichess'&&b.jogador.toLowerCase()===account.nome.toLowerCase())
   await ask('jogador',{nome:account.nome,quanto:mine?'novas':'1'})
   const end=await new Promise(done=>{hushed=done;task={fase:'Guardando a sua partida',feito:0,total:0};drawTask();taskTimer=setTimeout(watchTask,300)})
   if(end.novas)return say(end.novas>1?count(end.novas)+' partidas suas entraram em Partidas.':'A partida entrou em Partidas.')
  }catch{}
 }
 if(bringing===id)say('A partida ainda não apareceu no Lichess. Em Partidas, use Buscar partidas novas.')
}
function dropLive(){
 if(!live&&!past)return
 const j=room?.jogo
 if(j?.carta)leftMail=j.id
 live=past=null
 return act('fechar').catch(()=>{})
}
async function sendLive(m){
 if(at!==path.length-1)return nav(path.length-1)
 if(live.sending||ended||g.turn()!==human)return
 const made=new Chess(g.fen()).move(m)
 if(!made)return
 const next=node(made),mine=live
 path[at].kids=[next];path.push(next)
 live.sending=next.m;live.sent=performance.now()
 moveSound(made.san);go(at+1);liveUI()
 try{await act('lance',{lance:next.m})}
 catch(e){
  if(live!==mine||mine.sending!==next.m)return
  mine.sending='';say(e.message)
  if(path.at(-1)===next){path.pop();path.at(-1).kids=[];go(path.length-1)}
 }
}
// Relógio: o Lichess manda. Entre uma notícia e outra, desconta o tempo que passou.
function liveTimes(){
 const j=room?.jogo
 if(!j?.pronta||j.w==null||j.ritmo==='Sem relógio')return null
 const left={w:j.w,b:j.b},first=base.split(' ')[1],turn=j.lances.length%2?opp(first):first
 const ticking=!j.fim&&!live?.over&&(j.lances.length>1||j.carta)
 if(ticking)left[turn]=Math.max(0,left[turn]-j.passou-((live?.sending?live.sent:performance.now())-room.seen))
 return {left,turn:ticking?turn:''}
}
function drawLiveClocks(){
 const t=liveTimes()
 for(const c of 'wb'){
  const el=$('clock'+c)
  if(!el||!t)continue
  // O prazo por correspondência é só de quem está na vez.
  el.textContent=room.jogo.carta?t.turn===c?dayText(t.left[c]):'':timeText(t.left[c],t.left[c]<10000)
  el.classList.toggle('active',t.turn===c)
  el.classList.toggle('low',t.left[c]<(room.jogo.carta?6*3600000:10000)&&t.turn===c||!room.jogo.carta&&t.left[c]<10000)
 }
}
let resignWait
function liveUI(){
 clearInterval(liveUI.timer)
 rematchUI();chatUI();pastUI()
 if(pane==='sketch')sketchDraw()
 $('liveBar').hidden=!liveOn()
 if(!liveOn())return
 const j=room?.jogo
 if(!j)return
 liveUI.timer=setInterval(()=>{drawLiveClocks();claimUI()},100)
 const moved=j.lances.length>1,theirs=j.empate==='dele'||j.volta==='dele'
 $('liveTitle').textContent=j.amigo?(j.carta?j.ritmo+' · sem motor':'Com um amigo · '+j.ritmo):'Lichess · '+(j.casa?'Crazyhouse · ':'')+j.ritmo+' · '+(j.vale?'valendo rating':'amistosa')
 $('liveText').textContent=!j.conectado?'Sem conexão com '+(j.amigo?'o servidor de convites':'o Lichess')+'. Tentando de novo…':j.empate==='dele'?'Seu adversário propõe empate.':j.volta==='dele'?'Seu adversário pede para voltar o lance.':j.sumiu?'Seu adversário saiu da partida.':j.empate==='seu'?'Você propôs empate.':j.volta==='seu'?'Você pediu para voltar o lance.':computer()?j.carta?'Vez de '+rivalName(j)+'. Pode guardar a partida: o Seadevil avisa quando for a sua.':'Vez do adversário.':j.carta?'Sua vez.':moved?'Sua vez.':'Sua vez. O relógio começa depois do primeiro lance de cada um.'
 $('liveYes').hidden=$('liveNo').hidden=!theirs
 $('liveYes').textContent=j.empate==='dele'?'Aceitar empate':'Deixar voltar'
 // Posição repetida três vezes: o Lichess só encerra se alguém pedir. Entre amigos, o servidor encerra sozinho.
 const thrice=!j.amigo&&moved&&at===path.length-1&&g.in_threefold_repetition(),soon=!j.amigo&&j.propos!=null&&j.lances.length-j.propos<=20
 $('liveDraw').hidden=!moved||theirs||j.contra_maquina&&!thrice;$('liveDraw').disabled=!thrice&&(j.empate==='seu'||soon)
 $('liveDraw').textContent=thrice?'Reivindicar empate':'Propor empate'
 $('liveDraw').title=thrice?'A posição se repetiu três vezes':soon&&j.empate!=='seu'?'O Lichess só aceita outra proposta dez jogadas depois da anterior':''
 $('liveBack').hidden=!moved||theirs||j.amigo
 $('liveBack').textContent=j.volta==='seu'?'Cancelar o pedido':j.contra_maquina?'Voltar o lance':'Pedir para voltar'
 $('liveAbort').hidden=moved;$('liveResign').hidden=!moved
 $('liveNote').hidden=$('liveLater').hidden=$('liveSketch').hidden=!j.carta
 claimUI()
}
// Só dá para reivindicar na vez do adversário e depois do prazo. Até lá, a tela conta o tempo que falta.
function claimUI(){
 const j=room?.jogo,first=base.split(' ')[1],his=!!j?.pronta&&(j.lances.length%2?opp(first):first)!==j.cor,left=t=>Math.ceil(t-Date.now()/1000),time=s=>Math.floor(s/60)+':'+String(s%60).padStart(2,'0')
 const wait=j?.sumiu?left(j.sumiu):0,can=!!j?.sumiu&&wait<=0&&his,begin=j?.comeco?left(j.comeco):0
 $('liveClaim').hidden=!can;$('liveHalf').hidden=!can||j.amigo;$('liveBar').classList.toggle('alone',can)
 const text=!j?.conectado?'':j.sumiu?wait>0?'Se não voltar, você poderá reivindicar a vitória em '+time(wait)+'.':his?'O prazo para voltar acabou. Você também pode continuar esperando.':'O prazo para voltar acabou. Faça o seu lance: só dá para reivindicar na vez do adversário.':
  begin>0?his?'Se o adversário não jogar em '+time(begin)+', o Lichess cancela a partida.':'Faça o seu primeiro lance em '+time(begin)+', ou o Lichess cancela a partida.':''
 if($('liveWait').textContent!==text)$('liveWait').textContent=text
 $('liveWait').hidden=!text
 if(can&&live&&!live.told){live.told=true;say('Seu adversário não voltou. Você já pode reivindicar a vitória.')}
 if(live&&!j?.sumiu)live.told=false
}
const tell=(what)=>act(what).catch(e=>say(e.message))
$('liveYes').onclick=()=>tell(room.jogo.empate==='dele'?'empate':'devolver')
$('liveNo').onclick=()=>tell(room.jogo.empate==='dele'?'recusar':'manter')
$('liveDraw').onclick=()=>tell('empate')
$('liveAbort').onclick=()=>tell('cancelar')
$('liveClaim').onclick=()=>tell('reivindicar')
$('liveHalf').onclick=()=>tell('repartir')
$('liveBack').onclick=async()=>{const b=$('liveBack');b.disabled=true;await tell(room.jogo.volta==='seu'?'manter':'devolver');b.disabled=false}
// Abandonar pede um segundo clique.
$('liveResign').onclick=()=>{
 const b=$('liveResign')
 clearTimeout(resignWait)
 if(b.dataset.sure){delete b.dataset.sure;b.textContent='Abandonar';return tell('abandonar')}
 b.dataset.sure='1';b.textContent='Confirmar abandono'
 resignWait=setTimeout(()=>{delete b.dataset.sure;b.textContent='Abandonar'},4000)
}
// Revanche. O pedido do adversário aparece mesmo se a pessoa já foi analisar.
let rematchHeard=''
// O Lichess conta se a pessoa está no site e se já joga outra partida. Não conta que página ela está vendo.
const rivalName=j=>j[j.cor==='w'?'pretas':'brancas'].nome
function whoText(j){
 if(!j?.pronta||!j.fim||j.contra_maquina)return ''
 const n=rivalName(j)
 if(j.carta)return ''
 if(j.amigo)return !j.aberta||j.sumiu?n+' saiu da partida.':n+' ainda está na partida.'
 return {online:n+' está online no Lichess.',jogando:n+' já está jogando outra partida.',fora:n+' saiu do Lichess.'}[j.presenca]||''
}
const goneText=j=>j&&!j.carta&&(j.amigo?!j.aberta||j.sumiu:j.presenca==='fora'||j.presenca==='jogando')?'Talvez não responda.':''
const whoTone=j=>j?.carta?'':j?.amigo?(!j.aberta||j.sumiu?'fora':'online'):j?.presenca||''
const canRematch=j=>!!(j?.relogio||j?.carta)&&!room.revanche&&!room.busca&&(!j.amigo||j.aberta)
// Já na análise: quem estava do outro lado ainda está por aí?
function pastUI(){
 const j=past&&room?.jogo?.id===past.id?room.jogo:null,on=!!j?.fim&&!room.revanche&&!j.contra_maquina&&mode==='analysis'&&!trial&&!drill&&!quiz&&!duel
 $('pastBar').hidden=!on
 if(!on)return
 $('pastWho').textContent=whoText(j)||'Partida contra '+rivalName(j);$('pastWho').setAttribute('data-who',whoTone(j))
 $('pastNews').textContent=room.aviso||'';$('pastNews').hidden=!room.aviso
 $('pastRematch').hidden=!canRematch(j)
 $('pastChat').hidden=past.chat||!j.pronta
}
$('pastRematch').onclick=async()=>{const b=$('pastRematch');b.disabled=true;await tell('revanche');b.disabled=false}
$('pastChat').onclick=()=>{past.chat=true;cfg.chat=true;put('cfg',cfg);liveUI()}
$('pastClose').onclick=()=>{dropLive();liveUI()}
function rematchUI(){
 const r=!liveOn()&&room?.revanche
 $('rematchBar').hidden=!r
 if(!r)return
 const his=r.de==='dele'
 $('rematchTitle').textContent=his?r.rival+' quer revanche':'Revanche pedida a '+r.rival
 $('rematchText').textContent=his?termsOf(r):[whoText(room.jogo)||'Esperando a resposta.',goneText(room.jogo)||'Você pode rever a partida enquanto isso.'].join(' ')
 $('rematchYes').hidden=!his;$('rematchNo').textContent=his?'Recusar':'Desistir do pedido'
}
const answerRematch=async yes=>{
 const r=room?.revanche
 if(!r)return
 $('rematchYes').disabled=$('rematchNo').disabled=true
 try{await(r.de==='dele'?act('responder',{id:r.id,aceitar:yes}):act('desistir'))}catch(e){say(e.message)}
 $('rematchYes').disabled=$('rematchNo').disabled=false
}
$('rematchYes').onclick=()=>answerRematch(true)
$('rematchNo').onclick=()=>answerRematch(false)
$('overRematch').onclick=async()=>{const b=$('overRematch');b.disabled=true;await tell('revanche');b.disabled=false}
// Conversa com o adversário. O texto dele entra sempre como texto, nunca como página, e endereço nenhum vira link.
const chatPhrases={start:[['Hello','Olá!'],['Good luck','Boa sorte!'],['Have fun!','Divirta-se!'],['You too!','Você também!']],end:[['Good game','Bom jogo!'],['Well played','Jogou bem!'],['Thank you','Agradeço!'],['Bye!','Tchau!']]}
let chatDrawn=''
function chatUI(){
 const here=live||past,j=here&&room?.jogo?.id===here.id?room.jogo:null,quiet=cfg.chat===false,his=j?.conversa.filter(x=>x.de!=='eu').length||0
 // Na análise, a conversa volta quando o adversário escreve.
 if(j&&past&&his>(past.heard??his)&&!quiet)past.chat=true
 const on=!!j?.pronta&&!j.contra_maquina&&(!!live||!!past.chat)
 $('chat').hidden=!on;$('chatForm').hidden=!!(j?.amigo&&j.fim&&!j.aberta)
 if(!on){chatDrawn='';return}
 const list=j.conversa
 if(his>(here.heard??his)&&!quiet)sound('talk')
 // Com a conversa escondida, o botão conta o que chegou.
 here.unread=quiet?(here.unread||0)+Math.max(0,his-(here.heard??0)):0
 here.heard=his
 const key=[here.id,!!j.fim,j.aberta,quiet,here.unread,list.length,list.at(-1)?.texto].join('|')
 if(key===chatDrawn)return
 chatDrawn=key
 $('chat').classList.toggle('quiet',quiet)
 $('chatMute').textContent=quiet?here.unread?'Mostrar '+count(here.unread)+(here.unread>1?' mensagens novas':' mensagem nova'):'Mostrar':'Esconder'
 $('chatMute').title=quiet?'Mostrar a conversa':'Esconder a conversa nesta e nas próximas partidas'
 const box=$('chatLines')
 box.innerHTML=list.map(x=>'<p class="'+x.de+'">'+(x.de==='rival'?'<b>'+esc(rivalName(j))+'</b> ':x.de==='eu'?'<b>Você</b> ':'')+esc(x.texto)+'</p>').join('')
 box.hidden=!list.length;box.scrollTop=box.scrollHeight
 const mine=new Set(list.filter(x=>x.de==='eu').map(x=>x.texto))
 $('chatQuick').innerHTML=chatPhrases[j.fim?'end':'start'].filter(([t])=>!mine.has(t)&&(j.fim||j.lances.length<12||mine.size===0)).map(([en,pt])=>j.amigo?[pt,en]:[en,pt]).filter(([t])=>!mine.has(t)&&!$('chatForm').hidden).map(([t,other])=>'<button type="button" title="'+other+'">'+t+'</button>').join('')
}
async function talk(text){
 if(!text.trim())return
 $('chatErr').textContent=''
 try{await act('falar',{texto:text});return true}catch(e){
  $('chatErr').textContent=e.message
  const g=room?.jogo
  if(g&&!g.amigo&&/pelo site|on the website/.test(e.message))$('chatErr').insertAdjacentHTML('beforeend',' <a target="_blank" rel="noopener" href="https://lichess.org/'+esc(g.id)+'">Abrir a partida no site</a>')
 }
}
// Depois da partida, esconder vale só para ela.
$('chatMute').onclick=()=>{if(past&&cfg.chat!==false)past.chat=false;else{cfg.chat=cfg.chat===false;put('cfg',cfg)}liveUI()}
$('chatQuick').onclick=e=>{const b=e.target.closest('button');if(b){b.disabled=true;talk(b.textContent).then(()=>{b.disabled=false})}}
$('chatForm').onsubmit=async e=>{
 e.preventDefault()
 const box=$('chatText'),text=box.value
 box.value=''
 if(text.trim()&&!await talk(text)&&!box.value)box.value=text
}
if(globalThis.ResizeObserver)new ResizeObserver(()=>{const box=$('chatLines');box.scrollTop=box.scrollHeight}).observe($('chatLines'))
// Escrever não aciona os atalhos do tabuleiro.
$('chatText').onkeydown=e=>{e.stopPropagation();if(e.key==='Escape')$('chatText').blur()}
// O que tiraria a pessoa da partida, ou ajudaria a jogar, fica fora até o fim.
document.addEventListener('click',e=>{
 const id=e.target?.closest?.('button')?.id
 // Por correspondência, dá para sair a qualquer hora. A partida fica na lista.
 if(liveOn()&&live.mail&&['home','analysis','play','training','database','library','import'].includes(id)){void leaveMail();if(id==='home'||id==='analysis'){e.preventDefault();e.stopPropagation()}return}
 if(liveOn()&&live.mail&&['review','duel','trainHere','explore','power','threat','lesson'].includes(id)){e.preventDefault();e.stopPropagation();return say('Os motores voltam quando a partida acabar. Para experimentar lances, use o tabuleiro ao lado.')}
 if(!liveOn()||!['home','analysis','play','training','database','library','import','export','save','lesson','diaryBtn','review','duel','trainHere','explore','noteBtn','power','threat','auto','takeOver','pace'].includes(id))return
 e.preventDefault();e.stopPropagation();say('Termine a partida ou abandone antes de sair dela.')
},true)
// Sala de espera.
const paces={pessoa:[[5,5],[8,0],[10,0],[10,5],[15,10],[20,0],[30,0],[30,20]],amigo:[[3,2],[5,0],[5,3],[10,0],[10,5],[15,10],[30,0],[30,20]]}
paces.maquina=paces.amigo
const foes=['pessoa','amigo','maquina']
async function openLobby(){
 let d
 try{d=await loadBases()}catch(e){return modal('Jogar no Lichess','<p>'+esc(e.message)+'</p>')}
 if(!account?.jogar){
  modal('Jogar no Lichess','<p>Para jogar, o Seadevil precisa da sua autorização. Você entra no site do Lichess e confirma lá. O Seadevil não vê a sua senha.</p><p>A permissão vale para jogar partidas e responder a desafios. Você pode cancelar quando quiser, em Partidas, Sair.</p><div class="bad" id="lobbyErr" role="alert"></div><button class="primary" id="allowPlay" data-i="Lichess">Autorizar no Lichess</button>')
  $('allowPlay').onclick=async()=>{try{const {url}=await ask('entrar',{jogar:true});put('volta','jogar');remember();location.href=url}catch(e){fail(e,'lobbyErr')}}
  return
 }
 const c=cfg.lichess||{}
 modal('Jogar no Lichess','<div id="lobby"><div class="bad" id="lobbyErr" role="alert"></div><div id="lobbyNews"></div><div id="lobbyForm">'+
  options('liveKind','Jogo',['Xadrez comum','Crazyhouse'],c.kind||0)+
  options('foe','Adversário',['Alguém do meu nível','Um amigo','Computador'],c.foe||0,[],['Target','Users','Cpu'].map(icon))+
  '<label id="friendBox">Nome do amigo no Lichess<input id="friend" maxlength="31" autocomplete="off" spellcheck="false" value="'+esc(c.friend||'')+'"></label>'+
  '<div id="paceBox"></div>'+
  options('aiLevel','Nível do computador do Lichess',['1','2','3','4','5','6','7','8'],c.ai??2)+
  options('liveSide','Suas peças',['Sortear','Brancas','Pretas'],0,[],[icon('RefreshCw'),piece('k','w'),piece('k','b')])+
  options('rated','Tipo de partida',['Amistosa','Valendo rating'],c.rated||0)+
  '<button class="primary" id="findGame"></button></div>'+
  '<small>Até a partida acabar, o Seadevil desliga os motores, as bases, as tabelas de finais e o professor. O Lichess proíbe qualquer ajuda durante o jogo.</small></div>')
 const drawPace=()=>{
  const kind=foes[+$('foe').value],crazy=!!+$('liveKind').value,list=paces[kind],i=Math.max(0,list.findIndex(p=>p.join()===(c.pace||'10,0')))
  $('paceBox').innerHTML=options('livePace','Ritmo',list.map(p=>p.join(' + ')),i)+(crazy&&kind==='pessoa'?'<small>Há menos gente jogando crazyhouse, e a procura pode demorar. Desafiar alguém pelo nome é mais rápido e aceita ritmos curtos.</small>':kind==='pessoa'?'<small>10 + 0, 10 + 5, 15 + 10 e 30 + 0 costumam achar adversário mais depressa.</small>':'')
  $('friendBox').hidden=kind!=='amigo';$('aiLevel').parentElement.hidden=kind!=='maquina'
  $('liveSide').parentElement.hidden=kind==='pessoa';$('rated').parentElement.hidden=kind==='maquina'
  $('findGame').textContent={pessoa:'Procurar adversário',amigo:'Desafiar',maquina:'Começar'}[kind]
 }
 $('foe').onchange=$('liveKind').onchange=drawPace;drawPace()
 $('findGame').onclick=async()=>{
  const kind=foes[+$('foe').value],crazy=!!+$('liveKind').value,[minutos,incremento]=paces[kind][+$('livePace').value]
  $('lobbyErr').textContent='';$('findGame').disabled=true
  Object.assign(c,{kind:+crazy,foe:+$('foe').value,friend:$('friend').value.trim(),pace:minutos+','+incremento,rated:+$('rated').value,ai:+$('aiLevel').value})
  cfg.lichess=c;put('cfg',cfg)
  try{await act('procurar',{tipo:kind,casa:crazy,minutos,incremento,vale:kind!=='maquina'&&!!+$('rated').value,cor:kind==='pessoa'?'random':['random','white','black'][+$('liveSide').value],nome:c.friend,nivel:c.ai+1})}
  catch(e){fail(e,'lobbyErr')}
  if($('findGame'))$('findGame').disabled=false
 }
 drawLobby()
 try{await act('ligar')}catch(e){fail(e,'lobbyErr')}
}
function drawLobby(){
 const r=room||{desafios:[],andamento:[]}
 $('lobbyForm').hidden=!!r.busca||!!r.andamento.length
 $('lobbyNews').innerHTML=(r.aviso&&!r.busca?'<p role="status">'+esc(r.aviso)+'</p>':'')+
  (r.busca?'<div class="waiting" role="status"><b>'+esc(r.busca)+'</b><progress aria-label="Esperando"></progress><button class="secondary" id="stopSearch">Desistir</button></div>':'')+
  r.andamento.map((p,i)=>'<p><b>Partida contra '+esc(p.rival)+' em andamento.</b> '+(p.serve?'':'Este tipo de partida só abre no site do Lichess.')+'</p>'+(p.serve?'<button class="primary" data-resume="'+i+'">Continuar a partida</button>':'')).join('')+
  (r.desafios.length?'<h3>Desafios para você</h3><div class="bases">'+r.desafios.map((d,i)=>'<div><span><b>'+esc(d.rival)+'</b><small>'+esc(termsOf(d))+(d.serve?'':'<br>Este tipo de partida só abre no site do Lichess.')+'</small></span>'+(d.serve?'<button data-accept="'+i+'">Aceitar</button>':'<a href="https://lichess.org/'+esc(d.id)+'" target="_blank" rel="noopener noreferrer">Abrir no site</a>')+'<button data-decline="'+i+'">Recusar</button></div>').join('')+'</div>':'')
 const go=(what,extra)=>async()=>{$('lobbyErr').textContent='';try{await act(what,extra)}catch(e){fail(e,'lobbyErr')}}
 if($('stopSearch'))$('stopSearch').onclick=go('desistir')
 for(const b of $('lobbyNews').querySelectorAll('[data-resume]'))b.onclick=go('continuar',{id:r.andamento[+b.dataset.resume].id})
 for(const b of $('lobbyNews').querySelectorAll('[data-accept]'))b.onclick=go('responder',{id:r.desafios[+b.dataset.accept].id,aceitar:true})
 for(const b of $('lobbyNews').querySelectorAll('[data-decline]'))b.onclick=go('responder',{id:r.desafios[+b.dataset.decline].id})
}
// Fechar a janela desiste da procura. Ninguém é chamado para uma partida que não está esperando.
$('modal').addEventListener('close',()=>{if(room?.busca&&!room.convite)setTimeout(()=>{if(!$('modal').open&&room?.busca&&!room.convite&&!liveOn())act('desistir').catch(()=>{})},0)})
