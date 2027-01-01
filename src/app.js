const $=id=>document.getElementById(id), icon=name=>name==='Lichess'?'<svg class="icon" viewBox="0 0 50 50" fill="currentColor">'+'<path d="M38.956.5c-3.53.418-6.452.902-9.286 2.984C5.534 1.786-.692 18.533.68 29.364 3.493 50.214 31.918 55.785 41.329 41.7c-7.444 7.696-19.276 8.752-28.323 3.084S-.506 27.392 4.683 17.567C9.873 7.742 18.996 4.535 29.03 6.405c2.43-1.418 5.225-3.22 7.655-3.187l-1.694 4.86 12.752 21.37c-.439 5.654-5.459 6.112-5.459 6.112-.574-1.47-1.634-2.942-4.842-6.036-3.207-3.094-17.465-10.177-15.788-16.207-2.001 6.967 10.311 14.152 14.04 17.663 3.73 3.51 5.426 6.04 5.795 6.756 0 0 9.392-2.504 7.838-8.927L37.4 7.171z"/></svg>':'<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'+icons[name]+'</svg>'
function decorate(){for(const el of document.querySelectorAll('[data-i]')){el.insertAdjacentHTML('afterbegin',icon(el.dataset.i));el.removeAttribute('data-i');if(el.title)el.setAttribute('aria-label',el.title)}}
const esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';')
const OPENING_PLIES=40,start=new Chess().fen(),colors=['#76eaba','#f6be68','#86baff','#cf9aff','#f98692']
// Em inglês o nome do lado leva maiúscula no meio da frase. O texto da página vem de idiomas/en.json; aqui fica só o que não é troca de palavras.
const cn=c=>c==='w'?'Brancas':'Pretas',cnl=c=>ingles?cn(c):cn(c).toLowerCase(),lingua=ingles?'en-GB':'pt-BR',comma=s=>ingles?String(s):String(s).replace('.',','),opp=c=>c==='w'?'b':'w'
const coord=m=>m.from+m.to+(m.promotion||''), obj=m=>({from:m.slice(0,2),to:m.slice(2,4),promotion:m[4]})
const blank=()=>base===start||base===casaStart
const local=s=>ingles?s:s.replace(/^([KQRBN])/,(_,c)=>({K:'R',Q:'D',R:'T',B:'B',N:'C'})[c]).replace(/=([QRBN])/,(_,c)=>'='+local(c))
let to
// Aviso curto. Texto longo fica mais tempo, e um botão opcional desfaz ou completa o que acabou de acontecer.
function say(s,label='',run=null){
 const box=$('toast');clearTimeout(to);box.textContent=s
 if(label){
  const b=document.createElement('button');b.id='toastGo';b.textContent=label;b.onclick=()=>{box.textContent='';run()}
  box.append(b)
 }
 // Numa camada acima de tudo, o aviso também aparece com uma janela aberta.
 box.hidePopover?.();box.showPopover?.()
 to=setTimeout(()=>box.textContent='',label?8000:Math.max(3000,s.length*60))
}
// Mostra o motivo na janela de onde veio o pedido ou, se ela já foi fechada, no aviso de baixo.
function fail(e,id){
 const box=$(id)
 if(box&&!box.closest('dialog:not([open]),[hidden]'))box.textContent=e.message
 else say(e.message)
}
let cfg={arrows:true,n:3,ms:1250,theme:0,coords:true,...get('cfg',{})}, native=false
let g=new Chess(),base=start,path=[],at=0,flip=false,mode='analysis',power=true,human='w',level=1500,ended='',rival='',puzzle=null,gameName='',currentId='',auto=null
let selected='',legal=[],drag=null,pre=null,handAhead=false,rows=[],running=null,reviewing=false,reviewToken=0
// Reconhece a abertura pela posição. A ordem dos lances não importa.
const openingAt=new Map(),openingSeen=new WeakMap()
function positionKey(b){
 const s=b.fen().split(' ').slice(0,2).join(' ')
 let a=0x811c9dc5,c=0x1b873593
 for(let i=0;i<s.length;i++){const k=s.charCodeAt(i);a=Math.imul(a^k,16777619);c=Math.imul(c^k,0x5bd1e995);c^=c>>>13}
 return ((a>>>0)*1048576+((c>>>0)&1048575)).toString(36)
}
function opening(){
 if(isCasa(base))return ['','','Crazyhouse']
 if(!openingAt.size)for(const row of openingData.positions.split('|')){const [key,i]=row.split(' ');openingAt.set(key,parseInt(i,36))}
 // Depois do lance 20 nenhuma linha da base continua.
 const end=Math.min(at,OPENING_PLIES),names=openingData.names
 if(typeof names==='string')openingData.names=names.split('|')
 let b=null,found
 for(let i=1;i<=end;i++){
  const n=path[i]
  if(!openingSeen.has(n)){
   if(!b){b=new Chess(base);for(let k=1;k<i;k++)b.move(obj(path[k].m))}
   b.move(obj(n.m));openingSeen.set(n,openingAt.get(positionKey(b)))
  }else b?.move(obj(n.m))
  found=openingSeen.get(n)??found
 }
 if(found!=null){const s=openingData.names[found];return ['',s.slice(0,3),s.slice(3)]}
 return base!==start?['','FEN','Posição personalizada']:['',at?'A00':'',at?'Abertura irregular':'Posição inicial']
}
function node(m){return {m:m?coord(m):'',san:m?.san||'',kids:[]}}
function snapshot(){return {clock:clockSnapshot(),base,root:path[0],choices:path.slice(1).map((n,i)=>path[i].kids.indexOf(n)),at,flip,mode,power:power||!!lesson?.quiet,human,level,rival,gameName,currentId,floor:playFloor}}
function remember(){
 if(puzzle||drill||deck||ending||quiz||live)return
 if(trial)return put('trial',{...trial,current:snapshot()})
 return put('session',snapshot())
}
function replace(data,training=false){
 if(liveOn()&&!data.live)return
 if((live||past)&&!data.live)dropLive()
 lesson=null
 if(deck||ending||quiz){const {home}=deck||ending||quiz;clearTimeout(quiz?.timer);deck=ending=quiz=null;drill=null;path=[];replace(home)}
 keepRecent(data)
 endDrill(false);series=null
 if(trial&&!training){trial=null;put('trial',null)}
 haltDuel(false);clearClocks();pausedDuel=false
 stopAuto();cancelReview();puzzle=null
 ;({base,at,flip,mode,power,human,level,gameName,currentId}=data);rival=data.rival||'';playFloor=data.floor||0
 path=[data.root];for(const i of data.choices)path.push(path.at(-1).kids[i])
 if(data.clock){
  g=boardAt(at);attachClocks(data.clock.spec,data.clock.owner,data.clock)
 }else if(data.timing){g=boardAt(at);attachClocks(data.timing,'human');recordTimeControl(data.timing)}
 go(at)
}
function setup(fen=start,moves=[],opts={}){
 let b=new Chess(fen),root=node(),n=root
 for(const m of moves){const action=b.move(m);if(!action)throw Error('Lance inválido');n.kids.push(node(action));n=n.kids[0]}
 replace({base:fen,root,choices:moves.map(()=>0),at:moves.length,mode:'analysis',power:true,human:'w',level,flip:false,gameName:'',currentId:'',...opts})
}
function demo(){setup(start,'e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6'.split(' '),{gameName:'Estudo da Italiana'})}
function boardAt(idx){
 const b=new Chess(base)
 for(let i=1;i<=idx;i++)if(!b.move(obj(path[i].m)))throw Error('Variante inválida')
 return b
}
// Anda a partir da posição atual em vez de refazer a partida inteira.
let applied=[],appliedBoard=null
function seek(idx){
 let same=0
 if(appliedBoard===g)while(same<=idx&&same<applied.length&&applied[same]===path[same])same++
 if(!same){g=boardAt(idx);applied=path.slice(0,idx+1);appliedBoard=g;return}
 while(applied.length>same){g.undo();applied.pop()}
 for(let i=same;i<=idx;i++){
  if(!g.move(obj(path[i].m)))throw Error('Variante inválida')
  applied.push(path[i])
 }
}
function result(b){
 if(b.in_checkmate())return 'Mate · '+cn(opp(b.turn()))+' vencem'
 if(b.in_stalemate())return 'Empate por afogamento'
 if(b.insufficient_material())return 'Material insuficiente'
 if(b.in_threefold_repetition())return 'Empate por repetição'
 if(b.raw.fifty())return 'Empate · 50 lances'
 return ''
}
function computer(){return mode==='play'&&!ended&&at===path.length-1&&g.turn()!==human}
function go(idx){
 if(idx<0||idx>=path.length)return
 if(live?.over&&idx!==path.length-1)freeLive()
 hidePage();dropTry(false)
 if(trial)idx=Math.max(idx,trial.ply)
 if(drill&&path[idx]!==drill.from)endDrill(false)
 threat=null
 if(matchClock&&matchClock.node!==path[idx]){
  haltDuel(false);clearClocks();pausedDuel=false
  if(!trial){mode='analysis';power=true}
  say(trial?'A tentativa continua sem relógio.':'Histórico aberto em análise livre.')
 }
 const hand=handAhead&&idx===at+1?selected:'',held=drag
 seek(idx);at=idx;ended=matchClock?.flag||(live?live.over:result(g))||(trial&&path[idx].timeResult?'Tempo esgotado':idx===path.length-1?closing(path[idx]):'');selected='';legal=[];rows=[];drag=null
 keepHand(hand,held);followPre();followPromotion()
 if(ended&&g.in_checkmate())path[at].ev=g.turn()==='w'?-30000:30000
 else if(ended&&!matchClock?.flag)path[at].ev=0
 if(ended&&at)path[at].by=path[at-1].by
 if(ending)checkEnding()
 remember();render();think()
}
function move(m,bot=false){
 if(liveOn())return bot?undefined:void sendLive(m)
 if(matchClock?.paused||(!bot&&duel))return
 dropTry()
 if(drill)return drillMove(m)
 if(quiz)return quizMove(m)
 if(!bot)pausedDuel=false
 if(ended||(!bot&&computer())||(!bot&&mode==='play'&&g.turn()!==human&&!puzzle))return
 const savedTurn=g.turn()
 if(matchClock&&(!new Chess(g.fen()).move(m)||!freezeClock()))return
 const made=g.move(m)
 if(!made)return
 if(puzzle&&!g.in_checkmate()){g.undo();showTry(made);rejectTry();say('Ainda não é mate. Tente outro lance.');return}
 cancelReview();stopAuto();trialFork()
 let parent=path[at],next=parent.kids.find(n=>n.m===coord(made))
 if(!next){
  next=node(made);parent.kids.push(next)
  if(!bot&&editable())track('lance '+local(made.san),()=>{parent.kids.push(next);show(next)},()=>{parent.kids.splice(parent.kids.indexOf(next),1);show(parent)})
 }
 if(appliedBoard===g&&applied.length===at+1)applied.push(next)
 else appliedBoard=null
 clockAfterMove(savedTurn,next)
 if(!bot&&asked?.node===parent)asked.reply=next
 if(!bot&&matchOn())matchMoved(next)
 path.length=at+1;path.push(next)
 while(mode!=='play'&&path.at(-1).kids.length)path.push(path.at(-1).kids[0])
 moveSound(made.san);go(at+1);if(ended)setTimeout(sound,260,'end')
 if(puzzle&&ended){put('solved',[...new Set([...get('solved',[]),puzzle.name])]);say('Mate! Exercício concluído.')}
}
function chooseBranch(i,node){
 showPause();stopAuto();cancelReview();path.length=i;path.push(node)
 while(path.at(-1).kids.length)path.push(path.at(-1).kids[0])
 const was=at
 go(i);stepSound(was)
}
function stopAuto(){clearInterval(auto);auto=null;$('auto').innerHTML=icon('Play')}
function nav(i){if(held())return;showPause();if(i<0||i>=path.length)return;const was=at;haltDuel();stopAuto();go(i);stepSound(was)}
$('first').onclick=()=>nav(0);$('prev').onclick=()=>nav(at-1);$('next').onclick=()=>nav(at+1);$('last').onclick=()=>nav(path.length-1)
$('auto').onclick=()=>{if(held())return;if(duel)pauseDuel();if(matchClock){clearClocks();if(!trial)mode='analysis';pausedDuel=false}if(auto)return stopAuto();if(at===path.length-1)go(0);$('auto').innerHTML=icon('Pause');auto=setInterval(()=>{if(at<path.length-1){go(at+1);stepSound(at-1)}if(at===path.length-1)stopAuto()},1200)}
function turn(){flip=!flip;remember();draw();strips();meter()}
function key(e){
 if($('modal').open||e.target?.tagName==='SELECT')return
 if(view){if(e.key==='Escape'&&!e.target?.value)closePage();return}
 // Quem escreve num campo escreve: nenhuma tecla vira atalho. Esc sai do campo e devolve os atalhos.
 if(writing(e)){if(e.key==='Escape')e.target.blur();return}
 if(quiz?.state==='done'&&e.key==='Enter'&&e.target?.tagName!=='BUTTON')return $('quizNext').click()
 if(e.key==='Escape'&&duel){pauseDuel();return}
 if(e.key==='Escape'&&matchClock&&!ended&&!matchClock.paused){pauseClock();render();think();return}
 const actions={ArrowLeft:'prev',ArrowRight:'next',Home:'first',End:'last',a:'showArrows',m:'soundBtn',s:'sequence',f:'flip',t:'appearance',d:'view3',x:'threat',b:'explore',Escape:'clear'}
 if(e.key==='h'&&!(e.ctrlKey||e.altKey||e.metaKey)&&!locked){e.preventDefault();return void toggleCrowd()}
 if(!(e.ctrlKey||e.altKey||e.metaKey)&&actions[e.key]){e.preventDefault();if(e.key==='Escape'){closePromotion();dropPre(false);dropTry();select('')}else if(e.key==='m')toggleSound();else if(e.key==='d')set3dOn(!in3d());else if(!puzzle||['f','a','t'].includes(e.key))$(actions[e.key]).click()}
}
document.addEventListener('keydown',key)
// Vantagem material: só as peças a mais de cada lado.
function material(c){
 const count={w:{},b:{}}
 for(const p of g.board().flat())if(p)count[p.color][p.type]=(count[p.color][p.type]||0)+1
 let html='',points=0
 for(const [t,v] of [['p',1],['n',3],['b',3],['r',5],['q',9]]){
  const extra=(count[c][t]||0)-(count[opp(c)][t]||0)
  points+=extra*v
  if(extra>0)html+=piece(t,opp(c)).repeat(extra)
 }
 return html?'<span class="material">'+html+(points>0?'<b>+'+points+'</b>':'')+'</span>':''
}
// Nome de conta do Lichess, sem o título. Computador e anônimo não têm perfil.
const lichessName=player=>{const m=/^(?:(?:W?[GIFCN]M|LM|BOT) )?([a-z0-9][\w-]{1,29})$/i.exec(player||'');return m&&!/^(anonymous|white|black)$/i.test(m[1])?m[1]:''}
function strips(){
 const tags=path[0]?.headers||{},onLichess=!duel&&(live||mode!=='play')&&/^https:\/\/lichess\.org\/\w{8,12}(\/|$)/.test(tags.Site||'')
 for(const [id,c] of [['top',flip?'w':'b'],['bottom',flip?'b':'w']]){
  const player=tags[c==='w'?'White':'Black'],elo=tags[c==='w'?'WhiteElo':'BlackElo']
  const person=player&&player!=='?'?player+(/^\d+$/.test(elo)?' ('+elo+')':''):cn(c)
  const name=duel?(native?duelName(c):'Seadevil')+' · '+cn(c):live?person:mode==='play'?(human===c?'Você':foeName()):person
  const state=tried?.walk?walkText(tried.walk):ended||(matchClock?.paused?'Pausado':live&&computer()?live.mail?'Na vez':'Pensando…':duel||computer()?'Calculando…':g.in_check()?'Xeque':mode==='play'?'Sua vez':'Joga')
  const page=onLichess&&lichessName(player)
  $(id).innerHTML='<div class="identity '+(c==='b'?'black':'')+'"><i></i>'+(page?'<a href="https://lichess.org/@/'+page+'" target="_blank" rel="noopener noreferrer" title="Abrir o perfil de '+page+' no Lichess">'+esc(name)+icon('ArrowUpRight')+'</a>':esc(name))+'</div>'+(isCasa(base)?pocketHTML(c):material(c))+
  (c===shownBoard().turn()?'<span class="status '+(ended||g.in_check()?'red':'')+'">'+state+'</span>':'')+
  '<span class="view" id="view'+c+'" hidden><i class="duo '+c+'"></i><span></span></span>'+
  (matchClock||live&&liveTimes()?'<b class="gameClock" id="clock'+c+'"></b>':'')
 }
 drawClocks();drawRivals()
}
$('flip').onclick=turn
function xy(s){let x=s.charCodeAt(0)-97,y=8-Number(s[1]);return flip?[7-x,7-y]:[x,y]}
function sq(x,y){return 'abcdefgh'[flip?7-x:x]+(flip?y+1:8-y)}
// Lance tentado num treino. Ele aparece no tabuleiro sem entrar na partida: se for errado, fica marcado e a peça volta.
let tried=null
function showTry(made){
 const b=new Chess(g.fen());b.move(obj(coord(made)))
 clearTimeout(tried?.timer);tried={b,m:coord(made),bad:false};moveSound(made.san);selected='';legal=[];draw()
}
function rejectTry(bad=true){
 const mine=tried;if(!mine)return
 mine.bad=bad;draw()
 mine.timer=setTimeout(()=>{if(tried===mine)dropTry()},1100)
}
function dropTry(redraw=true){
 if(!tried)return
 const walked=tried.walk
 clearTimeout(tried.timer);tried=null;if(redraw){draw();if(walked)strips()}
}
function draw(){
 const b=tried?.b||g
 let html='',recent=tried?.m||path[at].m,check=b.in_check()
 for(let y=0;y<8;y++)for(let x=0;x<8;x++){
  let s=sq(x,y),p=b.get(s),target=legal.some(m=>m.to===s)||!!castling(s)
  html+='<div data-s="'+s+'" class="sq '+((x+y)%2?'dark ':'')+(recent.includes(s)?tried?.bad?'wrong ':'recent ':'')+(selected===s?'selected ':'')+(target?p?'take ':'dot ':'')+(check&&p?.type==='k'&&p.color===b.turn()?'check':'')+'">'+(cfg.coords&&x===0?'<span>'+s[1]+'</span>':'')+(cfg.coords&&y===7?'<span class="file">'+s[0]+'</span>':'')+(p&&!in3d()?piece(p.type,p.color):'')+'</div>'
 }
 $('grid').innerHTML=html;stand(b);preMarks();arrows();slide();sealUI()
 if(isCasa(base))markPockets()
}
// Ao andar um lance, a peça desliza até a casa nova. O tabuleiro já está pronto: nada espera a animação.
let slideFrom=null,still=false
function slide(){
 const before=slideFrom,now=path[at]
 slideFrom={node:now,at,root:path[0],flip,tried:tried?.m||'',n:tried?.walk?.n||0}
 const jumped=still;still=false
 if(jumped||!before||before.root!==path[0]||before.flip!==flip||globalThis.matchMedia?.('(prefers-reduced-motion:reduce)').matches)return
 const m0=slideFrom.tried,m1=before.tried
 if(before.node===now&&m0!==m1)return m0&&slideFrom.n>=before.n?glide(m0.slice(0,2),m0.slice(2,4)):glide(m1.slice(2,4),m1.slice(0,2))
 // O lance tentado já está na casa. Quando ele vale, a peça não precisa andar de novo.
 if(before.node===now||Math.abs(before.at-at)!==1||m1&&m1===now.m)return
 const ahead=at>before.at,m=ahead?now.m:before.node.m
 if(ahead?path[at-1]!==before.node:path[at+1]&&path[at+1]!==before.node)return
 glide(...ahead?[m.slice(0,2),m.slice(2,4)]:[m.slice(2,4),m.slice(0,2)])
}
function glide(from,dest){
 const svg=manOn(dest),cell=svg?.parentNode
 if(!svg?.animate)return
 if(from[1]==='@')return void svg.animate([{transform:'scale(1.5)',opacity:.2},{transform:'none',opacity:1}],{duration:130,easing:'ease-out'})
 if(in3d())return glide3(svg,from,dest)
 const [x,y]=xy(from),[u,v]=xy(dest)
 // O caminho vai em proporção da própria peça. Perguntar a medida da casa refaria a tela mais uma vez.
 const size=1e4/(cfg.pieceSize||91)
 cell.style.zIndex=2
 svg.animate([{transform:'translate('+(x-u)*size+'%,'+(y-v)*size+'%)'},{transform:'none'}],{duration:130,easing:'ease-out'})
}
function arrow(a,b,col,i,c){
 if(a[1]==='@')return dropMark(a[0],b,col,i,c)
 let [x,y]=xy(a).map(v=>v*100+50),[u,v]=xy(b).map(z=>z*100+50),d=Math.hypot(u-x,v-y),angle=Math.atan2(v-y,u-x)*180/Math.PI
 if(!d)return '<circle cx="'+x+'" cy="'+y+'" r="43" fill="none" stroke="'+col+'" stroke-width="9"/>'
 let w=i===0?8:6,h=w*2.6
 return '<g transform="translate('+x+' '+y+') rotate('+angle+')" fill="'+col+'" stroke="#10232a" stroke-width="1.6" stroke-opacity=".45" stroke-linejoin="round" opacity="'+(i===0?.94:.84)+'"><path d="M11 '+(-w)+'H'+(d-38)+'V'+(-h)+'L'+(d-4)+' 0 '+(d-38)+' '+h+'V'+w+'H11a'+w+' '+w+' 0 0 1 0 -'+(2*w)+'Z"/></g>'
}
function sequenceArrows(pv,n=cfg.n){
 const moves=pv.slice(0,Math.min(5,n))
 const labels=moves.map((m,i)=>{
  const [x,y]=xy(m.slice(2,4))
  const atSquare=moves.slice(0,i).filter(a=>a.slice(2,4)===m.slice(2,4)).length
  return '<g transform="translate('+(x*100+20+atSquare%3*30)+' '+(y*100+20+Math.floor(atSquare/3)*32)+')"><circle r="15" stroke="#15232c" stroke-width="2" fill="'+colors[i]+'"/><text text-anchor="middle" y="7" font-size="21" font-weight="bold" fill="#101318">'+(i+1)+'</text></g>'
 })
 return moves.map((m,i)=>arrow(m.slice(0,2),m.slice(2,4),colors[i],i,i%2?opp(g.turn()):g.turn())).reverse().join('')+labels.join('')
}
$('sequence').onclick=()=>{
 if(duel){cfg.duelArrows=true;cfg.duelKind=duelKind()===1?0:1;put('cfg',cfg);arrowsUI();arrows();return}
 cfg.sequence=!cfg.sequence
 if(!wantArrows())$('showArrows').onclick()
 put('cfg',cfg);arrows();lines(lastDepth,lastDone)
 say(cfg.sequence?'Sequência numerada da melhor linha':'Alternativas para o próximo lance')
}
// No duelo de motores as setas têm a própria opção: desligá-las lá não mexe na análise.
const wantArrows=()=>duel?cfg.duelArrows!==false:!!cfg.arrows
function arrows(){
 $('sequence').setAttribute('aria-pressed',!!cfg.sequence)
 $('sequence').innerHTML=icon(cfg.sequence?'ArrowRight':'List')
 if(tried?.walk){const w=tried.walk,next=w.moves[w.n];$('arrows').innerHTML=next?arrow(coord(next).slice(0,2),coord(next).slice(2,4),colors[0],0,next.color):'';return}
 const shown=!threat&&!showOn()&&wantArrows()&&power&&!selected&&!computer()?rows.slice(0,duel?duelN():cfg.n):[]
 const chain=duel?duelKind()===1:cfg.sequence
 $('arrows').innerHTML=(threat?.pv?arrow(threat.pv[0].slice(0,2),threat.pv[0].slice(2,4),'#ff6b5c',0,opp(g.turn())):'')+(chain&&shown.length?sequenceArrows(shown[0].pv,duel?duelN():cfg.n):shown.map((l,i)=>arrow(l.pv[0].slice(0,2),l.pv[0].slice(2,4),colors[i],i)).reverse().join(''))+lessonUI()+Object.entries(path[at].drawings||{}).map(([m,c])=>arrow(m.slice(0,2),m.slice(2),paint[c],0)).join('')
}
function select(s){selected=s;handAhead=!!s&&canPre();legal=s?handAhead?preMoves(s):g.moves({square:s,verbose:true}):[];draw()}
// Roque pelas duas peças: rei e depois torre, ou torre e depois rei. É uma opção a mais: levar o rei duas casas continua valendo.
function castling(s){
 return s&&selected?castlingOn(g,selected,s,mover(),k=>canPre()?preMoves(k):g.moves({square:k,verbose:true})):null
}
function castlingOn(b,from,to,c,moves){
 if(cfg.rock===false||from[1]==='@'||from===to)return null
 const x=b.get(from),y=b.get(to)
 if(x?.color!==c||y?.color!==c||!['kr','rk'].includes(x.type+y.type))return null
 const [k,r]=x.type==='k'?[from,to]:[to,from]
 if(k!==(c==='w'?'e1':'e8')||r[1]!==k[1]||!'ah'.includes(r[0]))return null
 return moves(k).find(m=>m.to===(r[0]==='h'?'g':'c')+k[1])||null
}
function castleBy(s){
 const m=castling(s)
 if(!m)return false
 canPre()?setPre(m):move(m)
 return true
}
function tryMove(s,ctrl=false){
 let m=legal.find(m=>m.to===s)
 if(!m)return
 const ahead=canPre()
 if(m.promotion)askPromotion(m,ahead,ctrl)
 else if(ahead)setPre(m)
 else move(m)
}
function targetSquare(e){let r=$('board').getBoundingClientRect();if(in3d())return square3((e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height);let x=Math.floor((e.clientX-r.left)*8/r.width),y=Math.floor((e.clientY-r.top)*8/r.height);return x>=0&&x<=7&&y>=0&&y<=7?sq(x,y):''}
const board=$('board')
board.oncontextmenu=e=>e.preventDefault()
board.onpointerdown=e=>{
 if(!e.isPrimary||matchClock?.paused)return
 if(duel){pauseDuel('Máquina pausada.');return}
 let s=targetSquare(e);if(!s)return
 if(film&&!film.waiting)showPause()
 // Mexer no tabuleiro depois do fim já é análise. Um clique apressado no último lance, não.
 if(live?.over){if(performance.now()-live.done<1200)return;freeLive();go(at)}
 dropTry()
 board.setPointerCapture(e.pointerId)
 // Qualquer clique desfaz o lance antecipado. Com o botão direito, é só isso que ele faz.
 const undone=dropPre()
 if(e.button===2&&undone)return
 if(e.button===2){drag={s,right:true,colour:e.shiftKey?'G':e.ctrlKey?'B':e.altKey?'Y':'R'};return}
 const ahead=canPre()
 if(ended||computer()&&!ahead){arrows();return}
 if(liveOn()&&at!==path.length-1){nav(path.length-1);return}
 if(mode==='play'&&!ahead&&g.turn()!==human){say('Volte à sua vez ou abra Análise.');return}
 // Antes dos outros: no lance antecipado, a torre alcançaria a casa do próprio rei.
 if(castleBy(s))return
 if(legal.some(m=>m.to===s)){tryMove(s,e.ctrlKey);return}
 const p=g.get(s);if(p?.color!==mover()){select('');return}
 drag={s,x:e.clientX,y:e.clientY,was:s===selected};select(s)
}
board.onpointermove=e=>{
 if(!drag||drag.right||Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<5&&!drag.moved)return
 let ghost=$('ghost')
 if(in3d()&&scene.gl&&drag.s[1]!=='@'){const r=board.getBoundingClientRect();drag.moved=true;scene.carry={s:drag.s,...unproject((e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height)};return paintSoon()}
 if(!drag.moved){let p=drag.s[1]==='@'?document.querySelector('.pocket[data-c="'+mover()+'"] [data-drop="'+drag.s+'"] svg'):manOn(drag.s);ghost.className=in3d()&&drag.s[1]!=='@'?'tall':'';ghost.innerHTML=p.outerHTML;p.style.opacity=.24;drag.moved=true}
 Object.assign(ghost.style,{display:'grid',left:e.clientX+'px',top:e.clientY+'px'})
}
board.onpointerup=e=>{
 let d=drag;drag=null;scene.carry=null;$('ghost').style.display='none';if(!d)return
 let s=targetSquare(e)
 if(d.right){if(s)setDrawing(d.s,s,d.colour);return}
 if(d.moved){still=true;draw();still=true;castleBy(s)||tryMove(s,e.ctrlKey);still=false}else if(d.was)select('')
}
board.onpointercancel=()=>{drag=null;scene.carry=null;$('ghost').style.display='none';select('')}
