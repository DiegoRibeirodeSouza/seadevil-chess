// --- Início: uma posição por vez ---
// A pessoa joga sem dicas. Só depois aparecem o lance dela em outras partidas, o do mestre e o do motor.
// No fim ela pode escrever uma frase, e a posição volta dias depois para ver se a ideia ficou.
const dayKey=(plus=0)=>{const d=new Date();d.setDate(d.getDate()+plus);return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')}
const plainDay=k=>k.split('-').reverse().join('/')
const waits=[7,30,90]
let meet=null,meetPick='',meetDrag=null,meetTicket=0
const notebook=()=>({vistos:[],notas:[],nao:[],...get('caderno',{})})
const keepNotebook=n=>put('caderno',n)
const greeting=()=>{const h=new Date().getHours();return h<5?'Boa madrugada':h<12?'Bom dia':h<18?'Boa tarde':'Boa noite'}
async function openStart(){
 if(busyLive())return
 page('inicio',greeting(),'<section class="meet" id="meet"><div class="meetTable"><div class="meetBoard"><div class="mini" id="meetGrid" role="img"></div><svg id="meetArrows" viewBox="0 0 800 800" aria-hidden="true"></svg><div id="meetPromo" class="meetPromo" hidden></div></div><div class="meetWalk" id="meetWalk"></div></div><div class="meetSide" id="meetSide"></div></section><section id="ifYouLike"></section><section id="phrases"></section>',openStart,
  '<button class="secondary" id="toMine" data-i="ChartNoAxesCombined">Seu jogo</button>')
 $('toMine').onclick=()=>openMine();
 bindMeet()
 if(meet)drawMeet();else drawWaiting()
 drawPhrases();drawLike()
 let b=null
 if(dados)try{b=await loadGames()}catch{}
 if(view!=='inicio')return
 drawLike()
 if(!meet)nextMeet()
 if(b)Promise.all([loadErrors().catch(()=>{}),loadStudy().catch(()=>{})]).then(()=>{if(view==='inicio')drawLike()})
}

// --- A próxima posição ---
function takeMeet(e,note=null){
 meet={e,note,played:'',cost:null,shown:'',n:0,saved:false}
 meetPick='';if(view==='inicio'){drawMeet();drawPhrases()}
}
async function nextMeet(skip=false){
 const n=notebook(),today=dayKey()
 if(skip&&meet&&!meet.note&&!n.vistos.includes(meet.e.marca)){n.vistos.push(meet.e.marca);keepNotebook(n)}
 // Uma posição com frase volta quando chega o dia dela.
 const old=skip&&meet?.note?meet.note.marca:'',back=n.notas.filter(x=>x.volta<=today&&x.marca!==old).sort((a,b)=>a.volta<b.volta?-1:1)[0]
 if(back)return takeMeet(back.e,back)
 meet=null;const ticket=++meetTicket;drawWaiting()
 let d
 try{d=await ask('encontro',{base:myBase()?.id||'',vistos:n.vistos})}catch(e){if(ticket===meetTicket)drawWaiting(e.message);return}
 if(ticket!==meetTicket)return
 if(!d.encontro?.fen)return drawWaiting('Você já passou por todas as posições que encontrei. Com partidas novas, aparecem outras.')
 takeMeet(d.encontro)
}
function drawWaiting(text=''){
 if(!$('meetGrid'))return
 $('meetGrid').innerHTML=miniBoard(new Chess('8/8/8/8/8/8/8/8 w - - 0 1'),'',false);$('meetArrows').innerHTML='';$('meetWalk').innerHTML=''
 $('meetSide').innerHTML='<p class="meetHint" role="status">'+esc(text||'Procurando uma posição para você…')+'</p>'
}

// --- O tabuleiro ---
const meetTurned=()=>meet.e.cor==='b'
function meetLine(){return meet.shown?meetRows().find(r=>r.id===meet.shown)?.line||[]:meet.played?[meet.played]:[]}
function meetAt(n=meet.n){const b=new Chess(meet.e.fen);for(const u of meetLine().slice(0,n))if(!b.move(obj(u)))break;return b}
function drawMeetBoard(){
 const b=meetAt(),line=meetLine(),turned=meetTurned(),free=!meet.played&&!meet.seen
 const aims=free&&meetPick?b.moves({square:meetPick,verbose:true}).map(m=>m.to):[]
 $('meetGrid').innerHTML=miniBoard(b,meet.n?line[meet.n-1]:meet.e.ultimo||'',turned)
 ;[...$('meetGrid').children].forEach((el,i)=>{
  const k=turned?63-i:i,s='abcdefgh'[k%8]+(8-(k>>3)),p=b.get(s)
  el.dataset.s=s
  if(cfg.coords!==false)el.insertAdjacentHTML('beforeend',(i%8?'':'<span>'+s[1]+'</span>')+(i<56?'':'<span class="file">'+s[0]+'</span>'))
  el.classList.toggle('selected',s===meetPick);if(aims.includes(s))el.classList.add(p?'take':'dot')
  if(b.in_check()&&p?.type==='k'&&p.color===b.turn())el.classList.add('check')
 })
 $('meetGrid').classList.toggle('free',free)
 $('meetGrid').setAttribute('aria-label','Tabuleiro. '+cn(b.turn())+' jogam.')
 // Todas as respostas de uma vez na posição; percorrendo uma delas, só o próximo lance.
 const rows=free?[]:meetRows(),was=flip
 flip=turned
 try{
  const hot=meet.hover||meet.shown,next=meet.n?rows.filter(r=>r.id===meet.shown&&r.line[meet.n]).map(r=>[r.line[meet.n],r.hue]):[...new Map(rows.slice().reverse().filter(r=>!hot||r.id===hot).map(r=>[r.uci,r.hue]))]
  $('meetArrows').innerHTML=next.map(([u,h])=>'<g class="'+h+'">'+arrow(u.slice(0,2),u.slice(2,4),'currentColor',0,b.turn())+'</g>').join('')
 }finally{flip=was}
}
function meetGo(from,to){
 const b=meetAt(),hits=b.moves({square:from,verbose:true}).filter(m=>m.to===to)
 if(hits.length>1&&hits[0].promotion){
  $('meetPromo').innerHTML=['q','n','r','b'].map(t=>'<button type="button" data-t="'+t+'" aria-label="'+promotionNames[t]+'" title="'+promotionNames[t]+'">'+piece(t,b.turn())+'</button>').join('')
  $('meetPromo').hidden=false
  for(const x of $('meetPromo').querySelectorAll('button'))x.onclick=()=>{$('meetPromo').hidden=true;meetPlay(hits.find(m=>m.promotion===x.dataset.t))}
  $('meetPromo').querySelector('button').focus();return true
 }
 const m=hits[0]||castlingOn(b,from,to,b.turn(),k=>b.moves({square:k,verbose:true}))
 if(m)meetPlay(m)
 return !!m
}
async function meetPlay(m){
 const now=meet,u=coord(m),e=now.e
 now.played=u;now.n=1;meetPick='';moveSound(m.san)
 now.cost=e.custo[u]??null
 if(now.cost==null){
  drawMeetBoard();$('meetSide').innerHTML='<p class="meetHint" role="status">Conferindo o seu lance…</p>'
  try{const d=await ask('encontro-lance',{fen:e.fen,uci:u,melhor:e.linhas[0].v});now.cost=d.custo;now.after=d.segue;(e.notas??={})[u]=d.nota}catch(x){now.trouble=x.message}
 }
 meetDone(now)
}
function meetDone(now){
 const n=notebook(),e=now.e
 if(!n.vistos.includes(e.marca))n.vistos.push(e.marca)
 const note=n.notas.find(x=>x.marca===e.marca)
 if(note){
  // Acertou de novo: demora mais para voltar. Errou: volta na semana que vem.
  note.vez=now.played&&now.cost!=null&&now.cost<=4?Math.min(waits.length-1,(note.vez||0)+1):0
  note.volta=dayKey(waits[note.vez]);note.jogou=now.played||note.jogou;note.mexida=Date.now();now.note=note
 }
 keepNotebook(n);if(now.played)did('encontro',1,+(now.cost!=null&&now.cost<=4))
 if(meet===now&&view==='inicio'){
  // A resposta aparece na posição de partida, com as setas lado a lado.
  now.n=0;now.shown='';drawMeet();drawPhrases()
 }
}

// --- As respostas ---
const results=l=>{const w=l.filter(p=>p.ponto===1).length,d=l.filter(p=>p.ponto===.5).length,x=l.filter(p=>p.ponto===0).length;return [w&&w+(w>1?' vitórias':' vitória'),d&&d+(d>1?' empates':' empate'),x&&x+(x>1?' derrotas':' derrota')].filter(Boolean).join(', ')}
// Partidas antigas podem trazer só o ano.
const monthOf=d=>dayOf(d).slice(-7)
function meetRows(){
 const e=meet.e,rows=[]
 if(meet.played)rows.push({id:'now',who:'Você, agora',hue:'hueNow',uci:meet.played,line:meet.after||e.linhas.find(l=>l.uci===meet.played)?.pv||[meet.played],text:meet.note?.jogou&&meet.note.jogou!==meet.played?'Da outra vez foi diferente.':''})
 const groups=new Map();for(const p of e.voce)groups.has(p.uci)?groups.get(p.uci).push(p):groups.set(p.uci,[p])
 for(const [u,l] of [...groups].sort((a,b)=>b[1].length-a[1].length).slice(0,2)){
  const last=l.at(-1),first=l[0]
  rows.push({id:'past'+u,who:'Você, antes',hue:'huePast',uci:u,line:last.segue.length?last.segue:[u],game:last,text:(l.length>1?l.length+(monthOf(first.data)===monthOf(last.data)?' partidas, em '+monthOf(last.data):' partidas, de '+monthOf(first.data)+' a '+monthOf(last.data))+': '+results(l):'Contra '+last.contra+', em '+dayOf(last.data)+': '+resultWord(last).toLowerCase())+'.'})
 }
 const m=e.mestre
 if(m)rows.push({id:'master',who:m.quem,hue:'hueMaster',uci:m.uci,line:m.segue.length?m.segue:[m.uci],game:m.base?m:null,text:(m.ponto===1?'Venceu ':m.ponto===0?'Perdeu para ':'Empatou com ')+m.contra+', '+[m.onde,m.data.slice(0,4)].filter((x,i)=>x&&!(i&&m.onde.includes(x))).join(', ')+'.'})
 const top=e.linhas[0]
 rows.push({id:'engine',who:'O motor',hue:'hueEngine',uci:top.uci,line:top.pv,text:judgeWords(top.v)})
 return rows
}
const judgeWords=v=>v>=300?'Com ele, a posição está ganha.':v>=120?'Com ele, você fica bem melhor.':v>=40?'Com ele, você fica um pouco melhor.':v>-40?'Com ele, a posição fica igual.':v>-120?'Com ele, você fica um pouco pior, mas a partida continua.':'Mesmo assim, a posição é difícil.'
// As notas seguem o padrão do xadrez: positivas quando as brancas estão melhor.
const meetScore=(v,white)=>v==null?'…':scoreText(white?v:-v)
const meetNote=u=>{const e=meet.e;return e.notas?.[u]??e.linhas.find(l=>l.uci===u)?.v}
// Uma posição guardada antes de haver notas recebe as que faltam.
async function fillNotes(now){
 for(const r of meetRows())if(meetNote(r.uci)==null){
  try{const d=await ask('encontro-lance',{fen:now.e.fen,uci:r.uci,melhor:now.e.linhas[0].v});(now.e.notas??={})[r.uci]=d.nota}catch{return}
  if(meet!==now||view!=='inicio')return
  for(const x of $('meetSide').querySelectorAll('[data-row]'))if(meetRows().find(y=>y.id===x.dataset.row)?.uci===r.uci)x.querySelector('.note').textContent=meetScore(meetNote(r.uci),now.e.cor==='w')
 }
}
function meetVerdict(){
 const e=meet.e,c=meet.cost,u=meet.played
 if(!u)return ['As respostas','Compare os lances. Toque em um deles para ver como a partida seguiu.']
 if(c==null)return ['Lance anotado',meet.trouble||'']
 const word=c<=1.5?'Excelente lance':c<=4?'Bom lance':c<=9?'Dá para jogar':c<=18?'Havia coisa melhor':'Aqui mora o perigo'
 const past=meetRows().find(r=>r.id.startsWith('past')),usual=past?e.custo[past.uci]??null:null
 const line=e.mestre?.uci===u&&!e.voce.some(p=>p.uci===u)?'O mesmo de '+e.mestre.quem+'.':
  usual!=null&&c<=4&&usual>c+4?'Melhor do que você costumava jogar aqui.':
  usual!=null&&c>4&&e.voce.some(p=>p.uci===u)?'É o que você já jogou antes. Vale olhar as outras ideias com calma.':
  c>9?'Veja o que muda com os outros lances.':e.mestre&&e.mestre.uci!==u&&(e.custo[e.mestre.uci]??0)<=4?'Há mais de um caminho bom nesta posição.':''
 return [word,line]
}
function drawMeet(){
 if(!$('meetSide')||!meet)return
 const e=meet.e,done=meet.played||meet.seen,times=e.voce.length,b=new Chess(e.fen),side=$('meetSide')
 if(!done){
  const hint=meet.note?'Você escreveu uma frase sobre esta posição em '+plainDay(meet.note.dia)+'. Ela aparece depois do seu lance.':
   e.tipo==='partida'?'Um mestre venceu a partida em que ela apareceu.':
   (times>1?'Você já esteve aqui em '+times+' partidas'+(e.tipo==='voce'?', e nem sempre jogou o mesmo lance':''):'Você já esteve aqui uma vez')+'.'+(e.mestre?' Um mestre também.':'')
  side.innerHTML='<h2>'+cn(e.cor)+' jogam. O que você faria?</h2><p class="meetHint">'+esc(hint)+'</p><p class="soft">Mova a peça no tabuleiro. Não há relógio, e as respostas só aparecem depois.</p><div class="row"><button class="secondary" id="meetShow" data-i="Eye">Mostrar as respostas</button><button id="meetSkip" data-i="RefreshCw">Outra posição</button></div>'
  decorate();$('meetShow').onclick=()=>{meet.seen=true;meetDone(meet)};$('meetSkip').onclick=()=>nextMeet(true)
  $('meetWalk').innerHTML='';drawMeetBoard();return
 }
 const [title,line]=meetVerdict(),note=notebook().notas.find(n=>n.marca===e.marca)
 side.innerHTML='<div role="status"><h2>'+esc(title)+'</h2>'+(line?'<p class="meetHint">'+esc(line)+'</p>':'')+'</div><div class="answers" role="group" aria-label="Respostas">'+meetRows().map(r=>'<button type="button" class="'+r.hue+'" data-row="'+r.id+'" aria-pressed="'+(meet.shown===r.id)+'"><i></i><span><small>'+esc(r.who)+'</small>'+(r.text?'<em>'+esc(r.text)+'</em>':'')+'</span><b>'+local(b.move(obj(r.uci)).san)+(b.undo(),'')+'<span class="note">'+meetScore(meetNote(r.uci),e.cor==='w')+'</span></b></button>').join('')+'<p class="soft">Nota da máquina, em peões. Positiva quando as brancas estão melhor.</p></div>'+
  '<form class="phrase" id="phraseForm"><label for="phraseText">'+(note?'Sua frase sobre esta posição':'O que você quer lembrar quando voltar aqui?')+'</label><div><input id="phraseText" maxlength="180" autocomplete="off" placeholder="Uma frase basta" value="'+esc(note?.frase||'')+'"><button class="secondary">Guardar</button></div><small id="phraseSaid" role="status">'+(note?'Esta posição volta em '+plainDay(note.volta)+'.':'')+'</small></form>'+
  '<div class="row"><button class="primary" id="meetNext" data-i="ArrowRight">Outra posição</button><button class="secondary" id="meetFrom" data-i="Swords">Jogar daqui</button></div>'
 decorate()
 for(const x of side.querySelectorAll('[data-row]')){
  x.onclick=()=>{const same=meet.shown===x.dataset.row;meet.shown=same?'':x.dataset.row;meet.n=same?0:1;meet.hover='';drawRow();if(!same)sound('move')}
  x.onpointerenter=ev=>{if(ev.pointerType==='mouse'&&!meet.n){meet.hover=x.dataset.row;drawMeetBoard()}}
  x.onpointerleave=()=>{if(meet.hover){meet.hover='';drawMeetBoard()}}
 }
 $('phraseForm').onsubmit=ev=>{ev.preventDefault();savePhrase($('phraseText').value.trim())}
 fillNotes(meet)
 $('meetNext').onclick=()=>nextMeet(true)
 $('meetFrom').onclick=()=>{const {fen,cor}=meet.e;hidePage();remember();setup(fen,[],{gameName:'Posição do dia',flip:cor==='b'});configureTrial();if($('side'+cor))$('side'+cor).click()}
 drawRow()
}
function drawRow(){
 for(const x of $('meetSide').querySelectorAll('[data-row]'))x.setAttribute('aria-pressed',meet.shown===x.dataset.row)
 drawMeetBoard()
 const r=meetRows().find(x=>x.id===meet.shown),box=$('meetWalk')
 if(!r){box.innerHTML='<p class="soft">Toque em uma resposta para ver como a partida seguiu.</p>';return}
 box.innerHTML='<button id="walkBack" title="Voltar um lance" aria-label="Voltar um lance"'+(meet.n?'':' disabled')+'>'+icon('ChevronLeft')+'</button><button id="walkNext" title="Avançar um lance" aria-label="Avançar um lance"'+(meet.n<r.line.length?'':' disabled')+'>'+icon('ChevronRight')+'</button><p>'+meetText(r)+'</p><output id="walkScore" title="Nota da máquina nesta posição. Positiva quando as brancas estão melhor."></output>'+(r.game?'<button class="secondary" id="walkOpen" data-i="ArrowUpRight">Abrir a partida</button>':'')
 decorate()
 $('walkBack').onclick=()=>meetStep(-1);$('walkNext').onclick=()=>meetStep(1)
 scoreWalk()
 if($('walkOpen'))$('walkOpen').onclick=()=>openGame({base:r.game.base,id:r.game.id},meet.e.fen).catch(x=>say(x.message))
}
// A nota de cada posição do caminho. Fica guardada enquanto a posição está na mesa.
let stopWalk=null
function scoreWalk(){
 stopWalk?.();stopWalk=null
 const now=meet,b=meetAt(),fen=b.fen(),white=b.turn()==='w',put=v=>{if(meet===now&&$('walkScore')&&meetAt().fen()===fen)$('walkScore').textContent=scoreText(v)}
 now.scores??=new Map()
 if(b.in_checkmate())return put(white?-30000:30000)
 if(b.game_over())return put(0)
 if(now.scores.has(fen))return put(now.scores.get(fen))
 $('walkScore').textContent='…'
 const wait=setTimeout(()=>{stopWalk=request(fen,500,1,d=>{if(d.lines?.[0]?.score==null)return;const v=d.lines[0].score*(white?1:-1);if(d.done)now.scores.set(fen,v);put(v)},-1,-1)},120)
 stopWalk=()=>clearTimeout(wait)
}
function meetText(r){
 const b=new Chess(meet.e.fen),from=Math.max(0,Math.min(meet.n-3,r.line.length-6)),out=[]
 r.line.slice(0,from+6).forEach((u,i)=>{const f=b.fen().split(' '),m=b.move(obj(u));if(m&&i>=from)out.push((f[1]==='w'?f[5]+'. ':i===from?f[5]+'… ':'')+(i===meet.n-1?'<b>'+local(m.san)+'</b>':local(m.san)))})
 return out.join(' ')
}
function meetStep(d){
 if(!meet?.shown)return
 const n=Math.max(0,Math.min(meetLine().length,meet.n+d));if(n===meet.n)return
 const to=d>0?'walkNext':'walkBack',held=document.activeElement?.id===to
 meet.n=n;sound('move');drawRow();if(held)$(to).focus()
}
function savePhrase(text){
 const n=notebook(),e=meet.e,i=n.notas.findIndex(x=>x.marca===e.marca),old=n.notas[i]
 if(!text){
  if(old){n.notas.splice(i,1,{...old,frase:'',volta:'9999',mexida:Date.now()});keepNotebook(n);meet.note=null}
 }else{
  const note={vez:0,volta:dayKey(waits[0]),dia:dayKey(),...old?.frase?old:{},marca:e.marca,frase:text,jogou:meet.played,mexida:Date.now(),e}
  i>=0?n.notas.splice(i,1,note):n.notas.push(note)
  if(!keepNotebook(n))return
  $('phraseSaid').textContent='Guardada. Esta posição volta em '+plainDay(note.volta)+'.'
 }
 drawPhrases()
}

// --- Toque, arraste e teclado ---
function bindMeet(){
 const grid=$('meetGrid'),square=ev=>document.elementFromPoint(ev.clientX,ev.clientY)?.closest('#meetGrid .sq')?.dataset.s||'',free=()=>meet&&!meet.played&&!meet.seen
 grid.onpointerdown=ev=>{
  if(!ev.isPrimary||ev.button||!free())return
  $('meetPromo').hidden=true
  const s=square(ev);if(!s)return
  if(meetPick&&meetPick!==s&&meetGo(meetPick,s))return
  const b=meetAt(),own=b.get(s)?.color===b.turn(),was=meetPick===s
  meetPick=own?s:'';drawMeetBoard()
  if(own){meetDrag={s,was,x:ev.clientX,y:ev.clientY,moved:false};grid.setPointerCapture(ev.pointerId)}
 }
 grid.onpointermove=ev=>{
  const d=meetDrag;if(!d||!d.moved&&Math.hypot(ev.clientX-d.x,ev.clientY-d.y)<5)return
  const svg=grid.querySelector('[data-s="'+d.s+'"] svg'),ghost=$('ghost')
  if(!d.moved){d.moved=true;const w=svg?.getBoundingClientRect().width||50;ghost.className='';ghost.innerHTML=svg?.outerHTML||'';ghost.style.width=ghost.style.height=w+'px';if(svg)svg.style.opacity=.24}
  Object.assign(ghost.style,{display:'grid',left:ev.clientX+'px',top:ev.clientY+'px'});ghost.style.setProperty('zoom','1')
 }
 const drop=()=>{meetDrag=null;$('ghost').style.display='none';$('ghost').style.width=$('ghost').style.height=''}
 grid.onpointerup=ev=>{
  const d=meetDrag;drop();if(!d)return
  const s=square(ev)
  if(!d.moved){if(d.was){meetPick='';drawMeetBoard()}return}
  if(!s||s===d.s||!meetGo(d.s,s))drawMeetBoard()
 }
 grid.onpointercancel=()=>{drop();if(meet)drawMeetBoard()}
}
document.addEventListener('keydown',ev=>{
 if(view!=='inicio'||!meet?.shown||$('modal').open||ev.target.closest?.('input,textarea,select'))return
 const d={ArrowLeft:-1,ArrowRight:1}[ev.key];if(!d)return
 ev.preventDefault();ev.stopImmediatePropagation();meetStep(d)
},true)

// --- Hoje, se quiser: no máximo três coisas, e cada uma pode esperar ---
function likeItems(){
 const p=myGames?.[0],b=myBase(),due=errorList.length?dueToday(errorList).length:0,rep=repDue().length,rev=tactics?.rever||0,out=[]
 // Quem está esperando do outro lado vem primeiro.
 const c=dados&&mailList().find(x=>x.minha);if(c)out.push({id:'carta'+c.id+c.lances,i:'Mail',t:'Sua vez contra '+c.rival+', por correspondência',go:'Jogar',run:()=>openLetter(c.id)})
 if(due||rep||rev)out.push({id:'treino',i:'Target',t:[due&&count(due)+(due>1?' erros seus':' erro seu'),rep&&count(rep)+(rep>1?' posições':' posição')+' do repertório',rev&&count(rev)+(rev>1?' táticas':' tática')].filter(Boolean).join(', ').replace(/, ([^,]+)$/,' e $1')+' para rever',go:'Treinar',run:()=>due?startDeck(dueToday(errorList)):rep?startRep():startTactics('rever')})
 if(p)out.push({id:'ultima'+p.id,i:'History',t:'Sua última partida: '+resultWord(p).toLowerCase()+' contra '+p.contra+(p.abertura?', '+family(p.abertura):''),go:'Rever',run:()=>guideGame({base:b.id,id:p.id})})
 if(path.length>1)out.push({id:'mesa'+currentId+gameName,i:'ChartNoAxesCombined',t:'No tabuleiro: '+(gameName||(path[0].headers?.White?path[0].headers.White+' × '+(path[0].headers.Black||'?'):opening()[2])),go:'Continuar',run:closePage})
 if(dados&&!b)out.push({id:'trazer',i:'Download',t:'Traga suas partidas, e as posições daqui passam a ser as suas',go:'Trazer',run:()=>openBases()})
 return out
}
function drawLike(){
 const box=$('ifYouLike');if(!box)return
 const n=notebook(),today=dayKey(),no=n.nao.filter(x=>x.startsWith(today)),items=likeItems().filter(x=>!no.includes(today+x.id)).slice(0,3)
 box.innerHTML=items.length?'<h2>Hoje, se quiser</h2><div class="likes">'+items.map((x,i)=>'<div>'+icon(x.i)+'<p>'+esc(x.t)+'</p><button class="secondary" data-go="'+i+'">'+x.go+'</button><button data-no="'+i+'">Hoje não</button></div>').join('')+'</div>':''
 for(const x of box.querySelectorAll('[data-go]'))x.onclick=()=>items[+x.dataset.go].run()
 for(const x of box.querySelectorAll('[data-no]'))x.onclick=()=>{const m=notebook();m.nao=[...no,today+items[+x.dataset.no].id];keepNotebook(m);drawLike()}
}

// --- Seu caderno ---
let allPhrases=false
function drawPhrases(){
 const box=$('phrases');if(!box)return
 // A frase da posição que está na mesa espera o lance.
 const wait=meet&&!meet.played&&!meet.seen?meet.e.marca:'',list=notebook().notas.filter(n=>n.frase&&n.marca!==wait).sort((a,b)=>b.mexida-a.mexida),shown=allPhrases?list:list.slice(0,3)
 box.innerHTML=list.length?'<h2>Seu caderno</h2><div class="phrases">'+shown.map((n,i)=>'<button type="button" data-note="'+i+'"><span class="mini">'+miniBoard(new Chess(n.e.fen),n.e.ultimo||'',n.e.cor==='b')+'</span><span><q>'+esc(n.frase)+'</q><small>'+plainDay(n.dia)+'</small></span></button>').join('')+'</div>'+(list.length>3?'<button class="secondary" id="allPhrases">'+(allPhrases?'Mostrar menos':'Ver as '+list.length+' frases')+'</button>':''):''
 for(const x of box.querySelectorAll('[data-note]'))x.onclick=()=>{const n=shown[+x.dataset.note];++meetTicket;takeMeet(n.e,n);$('page').scrollTo({top:0,behavior:'smooth'})}
 if($('allPhrases'))$('allPhrases').onclick=()=>{allPhrases=!allPhrases;drawPhrases()}
}
$('start').onclick=()=>openStart()
