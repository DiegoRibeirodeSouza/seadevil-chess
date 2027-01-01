function modal(title,html,runClock=false){
 if(duel)pauseDuel()
 else if(!runClock&&matchClock&&!ended&&!matchClock.paused){pauseClock();render();think()}
 stopAuto();$('dialogTitle').textContent=title;$('dialogBody').innerHTML=html;decorate();if(!$('modal').open)$('modal').showModal();$('modal').scrollTop=0
}
function closeModal(){$('modal').close()}
$('close').onclick=closeModal
// Escolha em botões. O valor fica num campo oculto com o mesmo id.
function options(id,label,choices,index=0,titles=[],marks=[]){
 const cols=choices.length===4&&choices.join('').length>34?2:choices.length
 return '<fieldset class="choice"><legend>'+label+'</legend><input type="hidden" id="'+id+'" value="'+index+'"><div class="seg" style="--cols:'+cols+'">'+
  choices.map((v,i)=>'<button type="button" data-for="'+id+'" value="'+i+'" aria-pressed="'+(i===index)+'"'+(titles[i]?' title="'+titles[i]+'"':'')+'>'+(marks[i]?'<span class="mark">'+marks[i]+'</span>':'')+v+'</button>').join('')+'</div></fieldset>'
}
function choose(id,value){
 $(id).value=String(value)
 for(const b of document.querySelectorAll('[data-for="'+id+'"]'))b.setAttribute('aria-pressed',String(b.value===String(value)))
 $(id).onchange?.()
}
$('dialogBody').onclick=$('pageBody').onclick=e=>{const b=e.target.closest('[data-for]');if(b)choose(b.dataset.for,b.value)}
function newGame(first=0,foe=''){
 if(trial)return reviewTrials()
 modal('Nova partida',(dados?'<div class="people"><button id="toFriend"><span class="badge">'+icon('Users')+'</span><span><b>Convidar um amigo</b><small>Mande um link; ele joga pelo navegador</small></span></button><button id="toLichess"><span class="badge">'+icon('Lichess')+'</span><span><b>Jogar no Lichess</b><small>Com alguém do seu nível ou um amigo de lá</small></span></button></div>':'')+'<div class="cols"><div>'+options('kind','Modo',['Contra o computador','Dois jogadores','Análise livre','Máquina × máquina'],first,[],['Cpu','Users','Activity','Swords'].map(icon))+options('variant','Variante',['Xadrez comum','Crazyhouse'],+isCasa(base),['','A peça capturada vai para o seu bolso e pode voltar ao tabuleiro'])+options('games','Partidas',['1','2','4','10','20'])+
 options('side','Suas peças',['Brancas','Pretas','Sortear'],0,[],[piece('k','w'),piece('k','b'),icon('RefreshCw')])+options('pos','Começar da',['Posição inicial','Posição atual'])+'</div><div class="side2">'+foeFields('skill',cfg.lastForce??level,foe||cfg.foe||'')+timeFields()+'</div></div><button id="begin" class="primary">Começar</button>')
 if(dados){$('toLichess').onclick=openLobby;$('toFriend').onclick=openInvite}
 let read
 const readFoe=bindFoe('skill')
 $('kind').onchange=()=>{
  const k=+$('kind').value
  $('skillBox').hidden=$('side').parentElement.hidden=k!==0
  $('timing').hidden=k===2;$('games').parentElement.hidden=k!==3
  read=bindTimes(k===3?'duel':'human',k===3?defaultDuel():cfg.humanTime||{type:'clock',w:300000,b:300000,winc:0,binc:0})
 }
 const wasCrazy=isCasa(base)
 // A posição do tabuleiro só serve para a variante dela.
 $('variant').onchange=()=>{
  const crazy=!!+$('variant').value
  setCasa=crazy
  $('pos').parentElement.hidden=crazy!==wasCrazy;if(crazy!==wasCrazy)choose('pos',0)
  if($('skillKind')){$('skillKind').parentElement.hidden=crazy;if(crazy)choose('skillKind',0);readFoe.show()}
  if(+$('kind').value===3)fillDuelists(cfg.duelTime?.engines)
 }
 $('kind').onchange();$('variant').onchange()
 $('modal').addEventListener('close',()=>{setCasa=null},{once:true})
 $('begin').onclick=()=>{
  const kind=+$('kind').value,side=kind===0?['w','b',Math.random()<.5?'w':'b'][+$('side').value]:'w'
  const spec=kind===2?{type:'none'}:read()
  if(!spec)return
  const crazy=!!+$('variant').value,first=crazy?casaStart:start
  if(crazy&&(kind===0||kind===3)&&(!native||!dados||motorsKnown&&!casaMotor()))return needCasa()
  const foe=kind===0?readFoe():''
  if(foe===null)return
  if(kind!==2){cfg[kind===3?'duelTime':'humanTime']=spec;put('cfg',cfg)}
  const games=[1,2,4,10,20][+$('games').value],from=+$('pos').value?g.fen():first
  closeModal()
  if(kind===3&&games>1)return startSeries(spec,games,from)
  setup(from,[],{mode:kind===0?'play':'analysis',power:kind===2,human:side,level:kind===0?(cfg.lastForce=forceOf('skill')):level,rival:foe,flip:side==='b',timing:kind<2?spec:null})
  if(kind===3)startDuel(spec)
 }
}
$('play').onclick=()=>newGame()
// Vindo de outra página, a partida ou o exercício em curso volta como estava.
$('analysis').onclick=()=>view&&(mode==='play'||deck||ending||quiz||puzzle||drill||trial)?closePage():toAnalysis()
function toAnalysis(){if(deck)return endDeck();if(ending)return quitEnding();if(quiz)return quitQuiz();series=null;haltDuel(false);clearClocks();pausedDuel=false;if(puzzle&&get('session',null))replace(get('session'));puzzle=null;mode='analysis';power=true;go(at)}
// O símbolo do Seadevil leva sempre à página inicial: análise livre, tabuleiro na posição inicial.
$('home').onclick=()=>{
 if(deck)endDeck()
 if(ending)quitEnding()
 if(quiz)quitQuiz()
 toAnalysis()
 if(base===start&&path.length===1)return
 const before=JSON.stringify(get('recent',[])),saved=currentId
 setup()
 if(saved||JSON.stringify(get('recent',[]))!==before)say('Tabuleiro novo. O anterior está em Estudos.')
}
// Com uma janela aberta, o menu continua valendo: fecha a janela e vai para onde a pessoa clicou.
$('modal').addEventListener('click',e=>{
 if(e.target!==$('modal'))return
 const hit=[...$('rail').querySelectorAll('button')].find(b=>{const r=b.getBoundingClientRect();return e.clientX>=r.left&&e.clientX<=r.right&&e.clientY>=r.top&&e.clientY<=r.bottom})
 if(hit){closeModal();hit.click()}
})
// Tempo de análise por posição. O valor que a pessoa já usava entra na régua, mesmo fora dos pontos dela.
const timeStops=()=>[...new Set([250,400,600,800,1000,1250,1500,2000,2500,3000,4000,5000,6000,8000,10000,15000,20000,30000,45000,60000,90000,120000,cfg.ms])].sort((a,b)=>a-b)
const stopText=ms=>ms<60000?comma(ms/1000)+' s':comma(ms/60000)+' min'
function timeSlider(){
 const stops=timeStops(),now=stops.indexOf(cfg.ms)
 return '<div class="ruler"><label for="clock">Tempo de análise por posição</label><output id="clockText" for="clock">'+stopText(cfg.ms)+'</output><input type="range" id="clock" min="0" max="'+(stops.length-1)+'" step="1" value="'+now+'" aria-valuetext="'+stopText(cfg.ms)+'"><small>Mais tempo deixa a sugestão mais confiável. A análise da partida inteira tem ritmo próprio.</small></div>'
}
const loudSlider=()=>'<div class="ruler"><label for="sounds">Volume das peças</label><output id="soundsText" for="sounds">'+loudText(volume())+'</output><input type="range" id="sounds" min="0" max="100" step="5" value="'+volume()+'" aria-valuetext="'+loudText(volume())+'"></div>'
// O português é o idioma oficial. A página em inglês é outro arquivo, montado com os mesmos programas; trocar é abrir a outra.
async function speak(en){
 if(en===ingles)return
 if(remember()===false)return say('Exporte o PGN antes de recarregar a página.')
 put('langAsked',true)
 if(!dados){location.href=en?'Gambito.en.html':'Gambito.html';return}
 try{await ask('idioma',{para:en?'en':'pt'});location.reload()}catch(e){say(e.message)}
}
// Um convite só, para quem usa o navegador em outra língua.
if(!ingles&&!/^pt/i.test(navigator.language||'pt')&&!get('langAsked')){put('langAsked',true);setTimeout(()=>say('Seadevil also speaks English.','Switch to English',()=>speak(true)),1200)}
$('settings').onclick=()=>{
 modal('Preferências',(locked||liveOn()?'':'<div class="langRow">'+options('lang','Idioma · Language',['Português','English'],+ingles)+'</div>')+'<div class="pairButtons"><button class="secondary" id="openLooks">Aparência</button><button class="secondary" id="openMotors">Motores de análise</button></div>'+(dados?options('opens','Ao abrir o programa',['Tabuleiro','Início'],+!!cfg.opens):'')+options('tone','Fundo',['Escuro','Claro','Sistema'],cfg.tone||0,['','','Igual ao sistema'])+timeSlider()+(dados?'<div class="langRow">'+options('cloudKind','Análises prontas do Lichess',['Desligadas','Ligadas'],+!!cfg.cloud,['Só os seus motores analisam','A posição do tabuleiro é enviada ao Lichess'])+'</div>':'')+options('ahead','Lance antecipado (prémove)',['Ligado','Desligado'],+(cfg.pre===false))+options('promo','Promover a dama sem perguntar',['Nunca','No prémove','Sempre'],cfg.promo||0)+options('rock','Roque clicando no rei e na torre',['Ligado','Desligado'],+(cfg.rock===false),['Clique no rei e depois na torre, ou na torre e depois no rei. Levar o rei duas casas continua valendo','O roque sai só levando o rei duas casas'])+options('wheelKind','Roda do mouse no tabuleiro',['Partida','Máquina','Nada'],cfg.wheel||0,wheelNames)+options('coord','Coordenadas',['Exibir','Ocultar'],+!cfg.coords)+loudSlider()+options('woodKind','Madeira das peças',woods.map(w=>w.name),wood())+options('knocks','Batidas',['Uma só','Variadas'],+!!cfg.knocks,['Uma batida seca em qualquer lance','A captura e o roque soam com duas batidas, e o xeque com uma a mais'])+'<small>Avaliação positiva favorece as brancas. Na revisão, ?!, ? e ?? indicam perda de 5, 10 e 15 pontos na chance de vitória.'+(versao?' Você está no Seadevil '+versao+'.':'')+'</small><button id="apply" class="primary">Aplicar</button>')
 $('openMotors').onclick=openMotors
 $('clock').oninput=$('clock').onchange=()=>{const t=stopText(timeStops()[+$('clock').value]);$('clockText').textContent=t;$('clock').setAttribute('aria-valuetext',t)}
 $('knocks').onchange=()=>{const at=[+$('sounds').value||70,+$('woodKind').value];sound(+$('knocks').value?'capture':'move',...at)}
 $('sounds').oninput=()=>{const t=loudText(+$('sounds').value);$('soundsText').textContent=t;$('sounds').setAttribute('aria-valuetext',t)}
 $('sounds').onchange=()=>$('sounds').oninput()??sound('move',+$('sounds').value,+$('woodKind').value)
 $('woodKind').onchange=()=>{const at=[+$('sounds').value||70,+$('woodKind').value];sound('move',...at);if(+$('knocks').value)setTimeout(sound,450,'capture',...at)}
 $('openLooks').onclick=()=>{
  const kept=['tone','ahead','promo','rock','clock','wheelKind','coord','sounds','woodKind','knocks',...(dados?['opens','cloudKind']:[]),...($('lang')?['lang']:[])].map(id=>[id,$(id).value])
  openAppearance()
  $('modal').addEventListener('close',()=>{
   if($('modal').open)return
   $('settings').onclick();kept.forEach(([id,v])=>choose(id,v))
  },{once:true})
 }
 $('apply').onclick=()=>{const other=$('lang')?+$('lang').value:null;cfg.ms=timeStops()[+$('clock').value];cfg.tone=+$('tone').value;if($('opens'))cfg.opens=+$('opens').value;if($('cloudKind')){if(!!cfg.cloud!==!!+$('cloudKind').value)seen=new WeakMap();cfg.cloud=!!+$('cloudKind').value;cloudRest=0};cfg.pre=!+$('ahead').value;cfg.promo=+$('promo').value;cfg.rock=!+$('rock').value;cfg.wheel=+$('wheelKind').value;if(!cfg.pre)pre=null;cfg.coords=!+$('coord').value;if(+$('sounds').value)cfg.loud=+$('sounds').value;cfg.mute=!+$('sounds').value;soundUI();cfg.wood=+$('woodKind').value;cfg.knocks=+$('knocks').value;put('cfg',cfg);theme();closeModal();draw();think();if(other!=null&&!!other!==ingles)speak(!!other)}
}
function checkFen(f){
 const b=isCasa(f)?new Casa():new Chess(),[whole,turn,castle,ep]=f.split(' '),layout=whole.replace(/\[.*/,'')
 if(!b.load(f)||(layout.match(/k/g)||[]).length!==1||(layout.match(/K/g)||[]).length!==1||/[pP]/.test(layout.split('/')[0]+layout.split('/')[7])||b.raw.illegal())throw Error('Posição inválida.')
 for(const [flag,k,r] of [['K','e1','h1'],['Q','e1','a1'],['k','e8','h8'],['q','e8','a8']]){
  const c=k[1]==='1'?'w':'b'
  if(castle.includes(flag)&&!(b.get(k)?.type==='k'&&b.get(r)?.type==='r'&&b.get(k).color===c&&b.get(r).color===c))throw Error('Direitos de roque inválidos.')
 }
 if(ep!=='-'){let p=b.get(ep[0]+(turn==='w'?5:4));if(b.get(ep)||p?.type!=='p'||p.color===turn)throw Error('En passant inválido.')}
 return b.fen()
}
$('export').onclick=()=>{
 const data=pgn()
 modal('Exportar','<label>PGN completo com variantes e anotações<textarea readonly id="out">'+esc(data)+'</textarea></label><button class="primary" id="download" data-i="Download">Baixar PGN</button><label>Posição atual em FEN<input readonly id="fen" value="'+esc(g.fen())+'"></label><button id="copy" class="secondary" data-i="Copy">Copiar FEN</button>')
 $('copy').onclick=async()=>{try{await navigator.clipboard.writeText(g.fen())}catch{if(!$('fen'))return;$('fen').select();if(!document.execCommand('copy'))return} if($('copy'))$('copy').textContent='FEN copiada'}
 $('download').onclick=()=>{let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([data],{type:'application/x-chess-pgn'}));a.download='seadevil.pgn';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}
}
$('save').onclick=()=>{
 modal('Salvar estudo','<label>Nome do estudo<input id="name" maxlength="90" value="'+esc(gameName||opening()[2])+'"></label><small>Inclui as variantes e avaliações da sessão.</small><button class="primary" id="commit">'+(currentId?'Atualizar estudo':'Salvar estudo')+'</button>'+(currentId?'<button id="saveAs" class="secondary">Salvar uma cópia</button>':'')+(dados&&base===start&&path.length>1?'<button id="toRep" class="secondary" data-i="BookOpen">Pôr a linha no repertório</button>':''))
 if($('toRep'))$('toRep').onclick=addLine
 function save(asNew){
  gameName=$('name').value.trim()||opening()[2]
  if(!currentId||asNew)currentId=String(Date.now())
  let lib=get('lib',[]).filter(s=>s.currentId!==currentId)
  if(put('lib',[{...snapshot(),date:new Date().toLocaleDateString(lingua)},...lib])){remember();closeModal();say('Estudo salvo.')}
 }
 $('commit').onclick=()=>save(false)
 if($('saveAs'))$('saveAs').onclick=()=>save(true)
}
const puzzles=[
 ['Corredor','6k1/5ppp/8/8/8/8/6PP/4R1K1 w - - 0 1'],
 ['Ataque relâmpago','f3 e5 g4'],
 ['Alvo em f7','e4 e5 Bc4 Nc6 Qh5 Nf6'],
 ['Rei cercado','6rk/6pp/8/4N3/8/8/8/4K3 w - - 0 1'],
 ['Rede de mate','7k/8/5KQ1/8/8/8/8/8 w - - 0 1'],
 ['Torres coordenadas','8/6k1/8/8/8/8/1r5r/4K3 b - - 0 1']
]
function train(where=''){
 if(busyLive())return
 const solved=get('solved',[]),mastered=endings.filter(e=>endingDone(e.id).length).length
 const setPuzzle=s=>{const b=new Chess();if(s.includes('/'))b.load(s);else s.split(' ').forEach(m=>b.move(m));return b}
 page('treino','Treino',(dados?'<div id="task" hidden></div><div class="bad" id="baseErr" role="alert"></div><section id="teacherPlan" class="panel" hidden></section><div class="cards five"><section id="errors" class="panel"><h2>Meus erros</h2><p>Abrindo…</p></section><section id="rep" class="panel"><h2>Repertório</h2><p>Abrindo…</p></section><section id="tactics" class="panel"><h2>Tática</h2><p>Abrindo…</p></section><section id="race" class="panel"><h2>Corrida</h2><p>Abrindo…</p></section><section id="coords" class="panel"></section></div>':'<div class="cards two"><section id="coords" class="panel"></section></div>')+
  '<section id="endings"><h2>Finais básicos</h2><p class="soft">Você joga contra o motor com toda a força.'+(mastered?' Já resolveu sem ajuda '+mastered+' dos '+endings.length+' temas.':'')+'</p>'+endingShelf()+'</section><section><h2>Mate em um lance</h2><div class="shelf small">'+puzzles.map(([name,s],i)=>{
  const b=setPuzzle(s)
  return '<article><button class="open" id="p'+i+'"><div class="mini">'+miniBoard(b,'',b.turn()==='b')+'</div><b>'+name+'</b><small>'+(solved.includes(name)?'Resolvido':cn(b.turn())+' jogam')+'</small></button></article>'
 }).join('')+'</div></section>',()=>train())
 endings.forEach((e,i)=>$('end'+i).onclick=()=>startEnding(e.id))
 if(dados){drawPlan();openErrors();openStudyCards()}
 const seen=cfg.coordBest||{}
 $('coords').innerHTML='<h2>'+icon('Crosshair')+'Coordenadas</h2><p>Ache no tabuleiro a casa pedida. Em meio minuto por dia, a notação deixa de ser obstáculo.'+(seen.w||seen.b?' <b>Recorde: '+[seen.w&&seen.w+' de brancas',seen.b&&seen.b+' de pretas'].filter(Boolean).join(', ')+'.</b>':'')+'</p><div class="row"><button class="secondary" id="coordOpen" data-i="Play">Treinar 30 segundos</button></div>';decorate()
 $('coordOpen').onclick=()=>openCoords()
 if(where)$(where).scrollIntoView({block:'start'})
 puzzles.forEach(([name,s],i)=>$('p'+i).onclick=()=>{
  const b=setPuzzle(s)
  if(deck)endDeck();if(ending)quitEnding();if(quiz)quitQuiz()
  cancelReview();stopAuto();clearClocks();pausedDuel=false;puzzle={name};base=b.fen();path=[node()];power=false;mode='training';flip=b.turn()==='b';go(0)
 })
}
$('training').onclick=()=>train()
decorate();theme();native=!!bridge
function restore(){const saved=get('session',null);if(saved)replace(saved);else demo()}
try{
 trial=get('trial',null)
 if(trial)replace(trial.current,true)
 else restore()
}catch(e){console.warn(e);trial=null;try{restore()}catch{demo()}}
if(dados&&cfg.opens&&!trial&&!new URLSearchParams(location.search).get('conta'))openStart()
// O sistema mandou abrir um arquivo PGN ou FEN com o Seadevil.
const fileRequest=dados&&new URLSearchParams(location.search).get('abrir')
if(fileRequest){
 history.replaceState(null,'','/')
 ask('arquivo',{id:fileRequest}).then(d=>{if(!d.texto)return;if(trial)return say('Encerre o treino antes de abrir outra partida.');closePage();openText(d.texto)}).catch(e=>say(e.message))
}
