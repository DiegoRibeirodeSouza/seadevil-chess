// O juiz é o servidor: esta página desenha, propõe lances e obedece à resposta.
// Nome e mensagem dos outros entram sempre como texto (textContent), nunca como página.
const $=id=>document.getElementById(id),code=location.pathname.split('/').pop(),store='seadevil:'+code
const words={
pt:{lang:'English',invited:'convidou você para uma partida de xadrez',loading:'Abrindo o convite…',clock:'Ritmo',color:'Suas peças',random:'Por sorteio',white:'Brancas',black:'Pretas',name:'Seu nome',enter:'Jogar',away:'Quem convidou não está com o programa aberto agora. Avise e tente de novo.',used:'Este convite já foi usado. Peça outro link.',gone:'Este convite venceu ou foi cancelado. Peça outro link.',noname:'Escreva seu nome.',offline:'Sem conexão. Tentando de novo…',busy:'Muitos pedidos seguidos. Espere um minuto.',failed:'Não deu certo. Tente de novo.',
 mine:'Sua vez',theirs:'Vez do adversário',check:'Xeque',first:'O relógio começa depois do primeiro lance de cada um.',left:'Seu adversário saiu da partida.',drawHis:'Seu adversário propõe empate.',drawMine:'Você propôs empate.',accept:'Aceitar empate',refuse:'Recusar',draw:'Propor empate',resign:'Abandonar',sure:'Confirmar abandono',abort:'Cancelar partida',claim:'Reivindicar vitória',rematch:'Pedir revanche',rematchHis:'Seu adversário quer revanche.',rematchMine:'Revanche pedida. Esperando a resposta…',rematchNo:'Seu adversário não quis a revanche.',playAgain:'Jogar revanche',giveUp:'Desistir do pedido',hisGone:'Seu adversário já saiu.',save:'Baixar a partida (PGN)',
 won:'Você venceu',lost:'Você perdeu',drawn:'Empate',aborted:'Partida cancelada',mate:'por xeque-mate',resigned:'por abandono',outoftime:'por tempo',timeout:'por saída do adversário',stalemate:'por afogamento',rule:'por acordo, repetição, 50 lances ou falta de peças',noMate:'tempo esgotado, sem peças para dar mate',
 chat:'Conversa',say:'Escreva uma mensagem',send:'Enviar',you:'Você',soundOn:'Som ligado',soundOff:'Som desligado',old:'Você está vendo um lance antigo.',pieces:{p:'peão',n:'cavalo',b:'bispo',r:'torre',q:'dama',k:'rei'},letters:{K:'R',Q:'D',R:'T',B:'B',N:'C'},closed:'Partida encerrada.',locale:'pt-BR',deadline:'Prazo',perMove:n=>n===1?'1 dia por lance':n+' dias por lance',engine:'Motor de análise',engineNo:'Combinado: ninguém usa',engineYes:'Liberado para os dois',mailMine:'Jogue quando puder, dentro do prazo.',mailTheirs:'Pode fechar a página. A partida espera por você neste mesmo link.',back:'Copiar meu link de volta',backDone:'Link copiado. Ele abre a sua partida em qualquer aparelho. Guarde só para você: quem tiver esse link joga no seu lugar.',backShow:'Copie este link e guarde só para você:',bell:'Avisar quando for minha vez',bellOn:'Aviso ligado. Ele funciona enquanto esta página ficar aberta.',bellOff:'O navegador não deixou avisar.'},
en:{lang:'Português',invited:'invited you to a game of chess',loading:'Opening the invite…',clock:'Time control',color:'Your pieces',random:'Random',white:'White',black:'Black',name:'Your name',enter:'Play',away:'Your host does not have the program open right now. Let them know and try again.',used:'This invite has already been used. Ask for a new link.',gone:'This invite has expired or was cancelled. Ask for a new link.',noname:'Enter your name.',offline:'Connection lost. Reconnecting…',busy:'Too many requests. Wait a minute.',failed:'That did not work. Try again.',
 mine:'Your turn',theirs:"Opponent's turn",check:'Check',first:'The clock starts after each side has made a move.',left:'Your opponent left the game.',drawHis:'Your opponent offers a draw.',drawMine:'You offered a draw.',accept:'Accept draw',refuse:'Decline',draw:'Offer draw',resign:'Resign',sure:'Confirm resignation',abort:'Abort game',claim:'Claim victory',rematch:'Ask for a rematch',rematchHis:'Your opponent wants a rematch.',rematchMine:'Rematch offered. Waiting for an answer…',rematchNo:'Your opponent declined the rematch.',playAgain:'Play the rematch',giveUp:'Withdraw the offer',hisGone:'Your opponent has already left.',save:'Download the game (PGN)',
 won:'You won',lost:'You lost',drawn:'Draw',aborted:'Game aborted',mate:'by checkmate',resigned:'by resignation',outoftime:'on time',timeout:'opponent left',stalemate:'by stalemate',rule:'by agreement, repetition, 50 moves or insufficient material',noMate:'time ran out, no mating material',
 chat:'Chat',say:'Write a message',send:'Send',you:'You',soundOn:'Sound on',soundOff:'Sound off',old:'You are looking at an earlier move.',pieces:{p:'pawn',n:'knight',b:'bishop',r:'rook',q:'queen',k:'king'},letters:{K:'K',Q:'Q',R:'R',B:'B',N:'N'},closed:'Game over.',locale:'en',deadline:'Deadline',perMove:n=>n===1?'1 day per move':n+' days per move',engine:'Analysis engine',engineNo:'Agreed: nobody uses one',engineYes:'Allowed for both',mailMine:'Play whenever you can, before the deadline.',mailTheirs:'You can close this page. The game waits for you at this same link.',back:'Copy my return link',backDone:'Link copied. It opens your game on any device. Keep it to yourself: whoever has it can play in your place.',backShow:'Copy this link and keep it to yourself:',bell:'Tell me when it is my turn',bellOn:'Notifications on. They work while this page stays open.',bellOff:'The browser did not allow notifications.'}}
const keep=(k,v)=>{try{v===undefined?0:v===null?localStorage.removeItem(k):localStorage.setItem(k,JSON.stringify(v));return JSON.parse(localStorage.getItem(k))}catch{return null}}
let lang=keep('seadevil:lang')||(/^pt/i.test(navigator.language)?'pt':'en'),quiet=!!keep('seadevil:mute')
const t=k=>words[lang][k]
// O link de volta traz o lugar depois do #, que o navegador não manda a servidor nenhum. Lido uma vez, sai do endereço.
const ticket=/^#([A-Za-z0-9]{8})\.([\w-]{40,50})$/.exec(location.hash)
if(ticket){keep(store,{id:ticket[1],token:ticket[2]});history.replaceState(null,'',location.pathname)}
let seat=ticket?{id:ticket[1],token:ticket[2]}:keep(store),invite=null,game=null,room=null,at=0,seen=0,picked='',sending='',notice='',online=true,rematch='',goneAt=0,sureTimer,flow=0
const art=(type,color)=>'<svg viewBox="0 0 45 45" aria-hidden="true">'+pieces[color+type]+'</svg>'
// ---- Conversa com o servidor ----
const known={'No such invite':'gone','Invite already used':'used','Host is away':'away','Missing name':'noname','Too many requests':'busy','Opponent left':'hisGone'}
async function call(path,body){
 let r
 try{r=await fetch(path,{method:body?'POST':'GET',headers:seat?{Authorization:'Bearer '+seat.token}:{},body:body&&new URLSearchParams(body)})}catch{throw Error(t('offline'))}
 const d=await r.json().catch(()=>({}))
 if(!r.ok)throw Object.assign(Error(t(known[d.error])||t('failed')),{code:d.error,status:r.status})
 return d
}
const act=what=>call('/api/board/game/'+seat.id+'/'+what,{})
const tell=what=>act(what).catch(e=>{notice=e.message;draw()})
async function listen(){
 const mine=++flow
 let pause=500
 while(mine===flow&&seat){
  const stop=new AbortController();let last=performance.now()
  // O servidor dá sinal a cada 5 segundos. Celular que dormiu ou trocou de rede volta por aqui.
  const watch=setInterval(()=>{if(performance.now()-last>13000)stop.abort()},1000)
  try{
   const r=await fetch('/api/board/game/stream/'+seat.id,{headers:{Authorization:'Bearer '+seat.token},signal:stop.signal})
   if(r.status===404){if(mine===flow)lost();return}
   if(!r.ok)throw 0
   const reader=r.body.pipeThrough(new TextDecoderStream()).getReader();let rest=''
   for(;;){
    const {done,value}=await reader.read()
    if(mine!==flow)return stop.abort()
    if(done)break
    last=performance.now();pause=500;rest+=value
    const lines=rest.split('\n');rest=lines.pop()
    for(const l of lines)if(l&&hear(JSON.parse(l))==='closed')return
    if(!online){online=true;draw()}
   }
  }catch{}finally{clearInterval(watch)}
  if(mine!==flow)return
  if(online){online=false;draw()}
  await new Promise(r=>setTimeout(r,pause));pause=Math.min(8000,pause*2)
 }
}
function lost(){
 // A partida foi apagada do servidor. A tela com o resultado fica, se havia.
 keep(store,null)
 if(game){flow++;seat=null;draw()}else{seat=null;door()}
}
function hear(e){
 if(e.type==='gameFull'){
  const again=game?.id===e.id
  game={id:e.id,mine:e.youAre==='white'?'w':'b',names:{w:e.white.name,b:e.black.name},clock:e.clock,days:e.daysPerTurn||0,assist:!!e.assist,chat:e.chat,created:e.createdAt}
  rematch=e.rematch?(e.rematch===e.youAre?'mine':'his'):'';goneAt=0;notice=''
  if(!again){at=0;sending='';picked='';flash();sound('start');awake()}
  $('door').hidden=true;$('table').hidden=false
  take(e.state,again)
 }else if(e.type==='gameState')take(e)
 else if(e.type==='chatLine'){game.chat=[...game.chat,e].slice(-100);if(!isMine(e))sound('talk')}
 else if(e.type==='opponentGone')goneAt=e.gone?performance.now()+e.claimWinInSeconds*1000+1:0
 else if(e.type==='rematch'){
  const own=isMine(e)
  if(e.offer){rematch=own?'mine':'his';notice='';if(!own)sound('talk')}else{if(rematch==='mine'&&!own)notice=t('rematchNo');rematch=''}
 }else if(e.type==='next'){seat={...seat,id:e.id};keep(store,seat);rematch='';listen();return 'closed'}
 else if(e.type==='closed'){rematch='';game.closed=true;draw();return 'closed'}
 draw()
}
const isMine=e=>e.color===(game.mine==='w'?'white':'black')
// ---- Partida ----
const over=()=>room&&room.status!=='started'
const parse=u=>({from:u.slice(0,2),to:u.slice(2,4),promotion:u[4]})
let line=[],boards=[]
function take(s,again){
 const moves=s.moves?s.moves.split(' '):[],before=line.length,ending=!over()&&s.status!=='started',follow=at===line.length
 room=s;seen=performance.now()
 // Ao reconectar, vale o que o servidor tem: o lance que se perdeu no caminho volta para a mão.
 if(sending&&(again!==undefined||moves.length>=line.length||ending))sending=''
 if(!sending||moves.length>=line.length)setLine(moves)
 if(follow||line.length!==before)at=line.length
 if(line.length>before&&boards.length)sound('move')
 if(ending)setTimeout(sound,250,'end')
 if(!over()&&turn()===game.mine&&!sending)flash()
}
function setLine(moves){
 const g=new Chess();line=[];boards=[g.fen()]
 for(const u of moves){const m=g.move(parse(u));if(!m)break;line.push({u,san:m.san,from:m.from,to:m.to});boards.push(g.fen())}
}
const turn=()=>line.length%2?'b':'w'
const canMove=()=>!over()&&online&&!sending&&at===line.length&&turn()===game.mine
async function play(from,to,promotion){
 const g=new Chess(boards.at(-1)),m=g.move({from,to,promotion})
 picked=''
 if(!m)return draw()
 const u=from+to+(m.promotion||''),kept={...room},id=game.id
 line.push({u,san:m.san,from,to});boards.push(g.fen());at=line.length;sending=u
 // O relógio para aqui e volta a valer com a resposta.
 const left=times();room={...room,wtime:left.w,btime:left.b,held:true};seen=performance.now()
 sound('move');draw()
 try{await act('move/'+u)}catch(e){
  if(sending!==u||game.id!==id)return
  // Sem resposta, só o servidor sabe se o lance chegou: a reconexão conta.
  if(!e.status)return listen()
  sending='';line.pop();boards.pop();at=line.length;room=kept;notice=e.message;draw()
 }
}
function tap(s){
 if(!canMove()){if(at!==line.length){at=line.length;draw()}return}
 const g=new Chess(boards.at(-1)),p=g.get(s)
 if(p?.color===game.mine&&p){picked=picked===s?'':s;return draw()}
 if(!picked)return
 const fit=g.moves({square:picked,verbose:true}).filter(m=>m.to===s)
 if(!fit.length){picked='';return draw()}
 if(fit[0].promotion)return choosePiece(picked,s)
 play(picked,s)
}
function choosePiece(from,to){
 const box=$('promote');box.hidden=false;box.replaceChildren()
 for(const p of 'qnrb'){const b=document.createElement('button');b.innerHTML=art(p,game.mine);b.setAttribute('aria-label',t('pieces')[p]);b.onclick=e=>{e.stopPropagation();box.hidden=true;play(from,to,p)};box.append(b)}
 box.onclick=()=>{box.hidden=true;picked='';draw()}
 box.firstChild.focus()
}
function times(){
 const left={w:room.wtime,b:room.btime}
 if(!over()&&!room.held&&(line.length>1||game.days))left[turn()]=Math.max(0,left[turn()]-(performance.now()-seen))
 return left
}
const show=ms=>{const s=ms<10000?Math.floor(ms/100)/10:Math.ceil(ms/1000),h=Math.floor(s/3600),m=Math.floor(s/60)%60,r=ms<10000?s.toFixed(1).padStart(4,'0'):String(s%60).padStart(2,'0');return (h?h+':'+String(m).padStart(2,'0'):m)+':'+r}
// Por correspondência, o prazo é em dias. Só quem está na vez tem prazo correndo.
const inDays=ms=>{const m=Math.floor(ms/60000),h=Math.floor(m/60),d=Math.floor(h/24);return d?d+' d'+(h%24?' '+h%24+' h':''):h?h+' h'+(m%60?' '+m%60+' min':''):show(ms)}
// ---- Desenho ----
const cells=new Map()
function build(){
 $('board').replaceChildren();cells.clear();build.side=game.mine
 const ranks=game.mine==='w'?'87654321':'12345678',files=game.mine==='w'?'abcdefgh':'hgfedcba'
 for(const r of ranks)for(const f of files){
  const b=document.createElement('button');b.className='sq'+((f.charCodeAt(0)+ +r)%2?'':' dark');b.type='button';b.dataset.s=f+r
  b.innerHTML='<span></span>'+(r===ranks[7]?'<small class="file">'+f+'</small>':'')+(f===files[0]?'<small class="rank">'+r+'</small>':'')
  // Teclado: Enter e espaço chegam como clique sem ponteiro.
  b.onclick=e=>{if(!e.detail)tap(b.dataset.s)}
  $('board').append(b);cells.set(f+r,b)
 }
}
function drawBoard(){
 if(build.side!==game.mine)build()
 const g=new Chess(boards[at]),last=line[at-1],targets=picked?new Map(g.moves({square:picked,verbose:true}).map(m=>[m.to,m])):new Map(),danger=g.in_check()
 for(const [s,b] of cells){
  const p=g.get(s),key=p?p.color+p.type:''
  if(b.dataset.p!==key){b.dataset.p=key;b.firstChild.innerHTML=p?art(p.type,p.color):''}
  b.setAttribute('aria-label',s+(p?', '+t('pieces')[p.type]+' '+t(p.color==='w'?'white':'black').toLowerCase():''))
  for(const [k,v] of Object.entries({last:!!last&&(last.from===s||last.to===s),on:picked===s,to:targets.has(s),full:targets.has(s)&&!!p,check:danger&&p?.type==='k'&&p.color===g.turn()}))b.classList.toggle(k,v)
 }
 const value={p:1,n:3,b:3,r:5,q:9},had={p:8,n:2,b:2,r:2,q:1},n={w:{},b:{}};let sum=0
 for(const row of g.board())for(const p of row)if(p){n[p.color][p.type]=(n[p.color][p.type]||0)+1;if(value[p.type])sum+=p.color==='w'?value[p.type]:-value[p.type]}
 for(const [id,c] of [['top',game.mine==='w'?'b':'w'],['bottom',game.mine]]){
  const his=c==='w'?'b':'w',lead=c==='w'?sum:-sum
  $(id).className='strip '+(c==='b'?'black':'')+(id==='top'&&goneAt?' gone':'')
  $(id).querySelector('.who').textContent=game.names[c]
  $(id).querySelector('.taken').innerHTML=Object.keys(had).flatMap(p=>Array(Math.max(0,had[p]-(n[his][p]||0))).fill(art(p,his))).join('')+(lead>0?'<b>+'+lead+'</b>':'')
 }
}
function drawClocks(){
 if(!room||!game)return
 const left=times()
 for(const [id,c] of [['top',game.mine==='w'?'b':'w'],['bottom',game.mine]]){const e=$(id).querySelector('.clock'),text=!game.days?show(left[c]):!over()&&turn()===c?inDays(left[c]):'';if(e.textContent!==text)e.textContent=text;e.classList.toggle('active',!over()&&turn()===c);e.classList.toggle('low',left[c]<(game.days?21600000:20000)&&!over()&&(!game.days||turn()===c))}
 const claim=$('answers').querySelector('[data-claim]');if(claim)claim.disabled=performance.now()<goneAt
}
function verdict(){
 const s=room.status,mine=game.mine==='w'?'white':'black'
 if(s==='aborted')return [t('aborted'),'']
 if(!room.winner)return [t('drawn'),t({stalemate:'stalemate',outoftime:'noMate'}[s]||'rule')]
 return [t(room.winner===mine?'won':'lost'),t({mate:'mate',resign:'resigned',outoftime:'outoftime',timeout:'timeout'}[s])]
}
const button=(label,run,kind='')=>{const b=document.createElement('button');b.textContent=label;b.className=kind;b.onclick=run;return b}
const san=x=>x.san.replace(/^[KQRBN]/,c=>t('letters')[c]).replace(/=([QRBN])/,(_,c)=>'='+t('letters')[c])
function draw(){
 labels()
 if(!game||!room)return
 drawBoard();drawClocks()
 const his=game.mine==='w'?'b':'w',answers=[],actions=[]
 let title,text=notice
 if(over()){
  let why;[title,why]=verdict();text=notice||why
  if(seat&&!game.closed&&room.status!=='aborted'){
   if(rematch==='his'){text=t('rematchHis');answers.push(button(t('playAgain'),()=>tell('rematch/yes'),'primary'),button(t('refuse'),()=>tell('rematch/no')))}
   else if(rematch==='mine'){text=t('rematchMine');answers.push(button(t('giveUp'),()=>tell('rematch/no')))}
   else answers.push(button(t('rematch'),()=>{notice='';tell('rematch/yes')},'primary'))
  }
  if(line.length)actions.push(button(t('save'),save))
 }else{
  const own=turn()===game.mine&&!sending,danger=new Chess(boards.at(-1)).in_check()
  title=(own?t('mine'):t('theirs'))+(danger?' · '+t('check'):'')
  if(!online)text=t('offline')
  else if(room[his+'draw']){text=t('drawHis');answers.push(button(t('accept'),()=>tell('draw/yes'),'primary'),button(t('refuse'),()=>tell('draw/no')))}
  else if(goneAt){text=t('left');const b=button(t('claim'),()=>tell('claim-victory'),'primary');b.dataset.claim=1;b.disabled=performance.now()<goneAt;if(line.length>1&&turn()!==game.mine)answers.push(b)}
  else if(at!==line.length)text=t('old')
  else if(room[game.mine+'draw'])text=t('drawMine')
  else if(!text&&game.days)text=t(own?'mailMine':'mailTheirs')
  else if(!text&&line.length<2)text=t('first')
  if(line.length<2)actions.push(button(t('abort'),()=>tell('abort')))
  else{
   if(!room[game.mine+'draw']&&!room[his+'draw'])actions.push(button(t('draw'),()=>tell('draw/yes')))
   const b=button(draw.sure?t('sure'):t('resign'),()=>{clearTimeout(sureTimer);if(draw.sure){draw.sure=false;return tell('resign')}draw.sure=true;sureTimer=setTimeout(()=>{draw.sure=false;draw()},4000);draw()});actions.push(b)
  }
 }
 if(seat&&game.days&&!over()){
  actions.push(button(t('back'),backLink))
  if(globalThis.Notification?.permission==='default'&&matchMedia('(pointer:fine)').matches)actions.push(button(t('bell'),()=>Notification.requestPermission().then(p=>{notice=t(p==='granted'?'bellOn':'bellOff');draw()})))
 }
 $('newsTitle').textContent=title;$('newsText').textContent=text||''
 swap('answers',answers);swap('actions',actions)
 const list=line.map((x,i)=>(i%2?'':'<span>'+(i/2+1)+'.</span>')+'<b data-at="'+(i+1)+'"'+(i+1===at?' class="on"':'')+'>'+san(x)+'</b>').join('')
 if($('moves').dataset.was!==list){$('moves').dataset.was=list;$('moves').innerHTML=list;const on=$('moves').querySelector('.on');if(on)$('moves').scrollTop=on.offsetTop-$('moves').offsetTop-40}
 for(const b of $('walk').children)b.disabled=/first|prev/.test(b.dataset.walk)?!at:at===line.length
 $('walk').hidden=!line.length
 const chatKey=lang+game.id+game.chat.length+game.chat.at(-1)?.text
 if(draw.chat!==chatKey){
  draw.chat=chatKey
  $('lines').replaceChildren(...game.chat.map(x=>{const p=document.createElement('p'),b=document.createElement('b');p.className=isMine(x)?'me':'rival';b.textContent=isMine(x)?t('you'):x.username;p.append(b,' '+x.text);return p}))
  $('lines').scrollTop=$('lines').scrollHeight
 }
 $('chatForm').hidden=!seat||!!game.closed
 document.title=(!over()&&turn()===game.mine?'● '+t('mine')+' · ':'')+'Seadevil Chess'
}
async function backLink(){
 const link=location.origin+location.pathname+'#'+seat.id+'.'+seat.token
 try{await navigator.clipboard.writeText(link);notice=t('backDone');draw()}catch{prompt(t('backShow'),link)}
}
// Troca os botões só quando mudam, para não perder o foco nem um clique no meio.
function swap(id,list){const key=lang+list.map(b=>b.textContent+(b.dataset.claim||'')).join('|');if($(id).dataset.key===key)return;$(id).dataset.key=key;$(id).replaceChildren(...list)}
function labels(){
 document.documentElement.lang=t('locale');$('lang').textContent=t('lang');$('mute').textContent=t(quiet?'soundOff':'soundOn')
 $('nameLabel').textContent=t('name');$('enter').textContent=t('enter');$('chatTitle').textContent=t('chat');$('text').placeholder=t('say');$('text').setAttribute('aria-label',t('say'));$('send').textContent=t('send')
 $('moves').setAttribute('aria-label',lang==='pt'?'Lances':'Moves');$('lines').setAttribute('aria-label',t('chat'))
}
// ---- Porta de entrada ----
async function door(){
 labels();$('door').hidden=false;$('table').hidden=true
 if(!invite){
  $('doorTitle').textContent='Seadevil Chess';$('doorText').textContent=t('loading');$('doorForm').hidden=true
  try{invite=await call('/api/invite/'+code)}catch(e){$('doorText').textContent=e.message;if(!e.status)setTimeout(door,3000);return}
 }
 $('doorTitle').textContent=invite.host+' '+t('invited')
 $('doorForm').hidden=!invite.open;$('doorText').textContent=invite.open?'':t('used')
 const days=invite.daysPerTurn,info=[days?[t('deadline'),t('perMove')(days)]:[t('clock'),invite.clock.limit/60+' + '+invite.clock.increment],[t('color'),t(invite.color)],...(days?[[t('engine'),t(invite.assist?'engineYes':'engineNo')]]:[])]
 $('doorInfo').replaceChildren(...info.flatMap(([a,b])=>{const x=document.createElement('dt'),y=document.createElement('dd');x.textContent=a;y.textContent=b;return [x,y]}))
 if(!$('name').value)$('name').value=keep('seadevil:name')||''
}
$('doorForm').onsubmit=async e=>{
 e.preventDefault()
 const name=$('name').value.trim();$('doorErr').textContent=''
 if(!name){$('doorErr').textContent=t('noname');return $('name').focus()}
 $('enter').disabled=true
 try{const d=await call('/api/invite/'+code+'/join',{name});seat={id:d.id,token:d.token};keep(store,seat);keep('seadevil:name',name);listen()}
 catch(x){$('doorErr').textContent=x.message;if(x.code==='Invite already used'){invite.open=false;door()}}
 $('enter').disabled=false
}
// ---- Mouse, toque e teclado ----
let hand=null
$('board').onpointerdown=e=>{
 const s=e.target.closest('.sq')?.dataset.s;if(!s||e.button)return
 e.preventDefault()
 const had=picked;tap(s)
 if(picked===s||had===s&&canMove()){if(had===s)picked=s;hand={s,had,x:e.clientX,y:e.clientY,moved:false,id:e.pointerId};$('board').setPointerCapture(e.pointerId);draw()}
}
$('board').onpointermove=e=>{
 if(!hand||e.pointerId!==hand.id)return
 if(!hand.moved&&Math.hypot(e.clientX-hand.x,e.clientY-hand.y)<6)return
 const cell=cells.get(hand.s),w=cell.offsetWidth
 if(!hand.moved){hand.moved=true;hand.ghost=document.createElement('div');hand.ghost.id='ghost';hand.ghost.innerHTML=cell.firstChild.innerHTML;hand.ghost.style.width=hand.ghost.style.height=w+'px';document.body.append(hand.ghost);cell.classList.add('held')}
 hand.ghost.style.left=e.clientX-w/2+'px';hand.ghost.style.top=e.clientY-w*(e.pointerType==='touch'?.9:.5)+'px'
}
const drop=(e,done)=>{
 if(!hand||e.pointerId!==hand.id)return
 const h=hand;hand=null;h.ghost?.remove();cells.get(h.s).classList.remove('held')
 if(h.moved){
  const r=$('board').getBoundingClientRect(),x=Math.floor((e.clientX-r.x)/r.width*8),y=Math.floor((e.clientY-(e.pointerType==='touch'?r.height*.05:0)-r.y)/r.height*8)
  const to=x>=0&&x<8&&y>=0&&y<8&&$('board').children[y*8+x].dataset.s
  if(done&&to&&to!==h.s&&picked===h.s&&new Chess(boards.at(-1)).moves({square:h.s,verbose:true}).some(m=>m.to===to))return tap(to)
  picked='';draw()
 }else if(h.had===h.s){picked='';draw()}
}
$('board').onpointerup=e=>drop(e,true);$('board').onpointercancel=e=>drop(e,false)
$('board').oncontextmenu=e=>e.preventDefault()
const walk=i=>{at=Math.max(0,Math.min(line.length,i));picked='';draw()}
$('walk').onclick=e=>{const w=e.target.dataset.walk;if(w)walk({first:0,prev:at-1,next:at+1,last:line.length}[w])}
$('moves').onclick=e=>{if(e.target.dataset.at)walk(+e.target.dataset.at)}
document.onkeydown=e=>{if(!game||e.target.tagName==='INPUT')return;const to={ArrowLeft:at-1,ArrowRight:at+1,Home:0,End:line.length}[e.key];if(to!==undefined){e.preventDefault();walk(to)}else if(e.key==='Escape'){$('promote').hidden=true;picked='';draw()}}
$('chatForm').onsubmit=async e=>{
 e.preventDefault();const text=$('text').value.trim();if(!text)return
 $('text').value='';$('chatErr').textContent=''
 try{await call('/api/board/game/'+seat.id+'/chat',{room:'player',text})}catch(x){$('chatErr').textContent=x.message;if(!$('text').value)$('text').value=text}
}
$('lang').onclick=()=>{lang=lang==='pt'?'en':'pt';keep('seadevil:lang',lang);game?draw():door()}
$('mute').onclick=()=>{quiet=!quiet;keep('seadevil:mute',quiet);labels();sound('move')}
function save(){
 const day=new Date(game.created).toLocaleDateString('sv').replaceAll('-','.'),clean=s=>s.replace(/["\\]/g,"'"),end=room.winner==='white'?'1-0':room.winner==='black'?'0-1':room.status==='aborted'?'*':'1/2-1/2'
 const text=[['Event','Seadevil Chess'],['Site','?'],['Date',day],['Round','-'],['White',game.names.w],['Black',game.names.b],['Result',end],['TimeControl',game.days?'1/'+game.days*86400:game.clock.initial/1000+'+'+game.clock.increment/1000]].map(([k,v])=>'['+k+' "'+clean(v)+'"]').join('\n')+'\n\n'+line.map((x,i)=>(i%2?'':i/2+1+'. ')+x.san).join(' ')+' '+end+'\n'
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type:'application/x-chess-pgn'}));a.download='seadevil-'+day+'.pgn';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
// ---- Som, tela acesa e aviso ----
let audio;const buffers={}
function sound(kind){
 if(quiet||!audio)return
 try{
  if(audio.state!=='running')audio.resume()
  if(!buffers[kind]){const data=synth(kind,audio.sampleRate);buffers[kind]=audio.createBuffer(1,data.length,audio.sampleRate);buffers[kind].copyToChannel(data,0)}
  const s=audio.createBufferSource();s.buffer=buffers[kind];s.connect(audio.destination);s.start()
 }catch{}
}
// O navegador só deixa tocar depois do primeiro toque na página.
addEventListener('pointerdown',()=>{if(!audio&&globalThis.AudioContext)audio=new AudioContext();if(audio?.state==='suspended')audio.resume()},true)
function flash(){
 if(!document.hidden||quiet)return
 try{navigator.vibrate?.(80)}catch{}
 try{if(game.days&&Notification.permission==='granted')new Notification('Seadevil Chess',{body:t('mine')+' · '+game.names[game.mine==='w'?'b':'w'],tag:game.id})}catch{}
}
const awake=()=>{if(!document.hidden&&game&&!game.days&&!over())navigator.wakeLock?.request('screen').catch(()=>{})}
document.addEventListener('visibilitychange',awake)
setInterval(drawClocks,100)
labels();if(seat)listen();else door()
