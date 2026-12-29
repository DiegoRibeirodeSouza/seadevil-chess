// Exercícios no tabuleiro que vêm do programa local: repertório de aberturas e tática.
// Os dois usam o mesmo modo, `quiz`: o estudo aberto fica guardado em `home` e volta no fim.
let quiz=null,study={linhas:[],cartoes:{}},tactics=null
const held=()=>!!deck||!!drill?.guided||!!quiz&&quiz.state!=='done'
async function loadStudy(){[study,tactics]=await Promise.all([ask('repertorio'),ask('taticas')])}
function beginQuiz(data){
 haltDuel(false);clearClocks();pausedDuel=false;series=null;stopAuto();cancelReview()
 if(deck)endDeck()
 if(ending)quitEnding()
 endDrill(false)
 if(puzzle&&get('session',null))replace(get('session'))
 puzzle=null
 let home=quiz?.home
 clearTimeout(quiz?.timer)
 if(!home){remember();home=JSON.parse(JSON.stringify(snapshot()))}
 quiz={state:'wait',text:'',missed:false,right:0,seen:0,...data,home}
 mode='analysis';power=false;gameName='';currentId=''
}
function quizPlay(u){
 const made=g.move(obj(u));if(!made)return
 const shown=tried?.m===u
 const n=node(made);path.length=at+1;path[at].kids=[n];path.push(n);appliedBoard=null
 if(!shown)moveSound(made.san)
 go(at+1)
}
// Um passo marcado para daqui a pouco. Sair do exercício ou trocar de posição cancela.
function later(ms,work){const q=quiz;clearTimeout(q.timer);q.timer=setTimeout(()=>{if(quiz===q)work()},ms)}
function quizMove(m){
 if(quiz.state!=='find')return
 const made=new Chess(g.fen()).move(m)
 if(!made){selected='';legal=[];draw();return}
 showTry(made)
 ;({rep:repMove,race:raceMove,tactic:tacticMove})[quiz.kind](made)
}
function quizUI(){
 raceUI();coachUI()
 $('quizBar').hidden=!quiz||quiz.kind==='race'
 if(!quiz||quiz.kind==='race')return
 const q=quiz,done=q.state==='done',rep=q.kind==='rep'
 $('quizTitle').textContent=rep?'Repertório de '+cnl(q.side)+' · linha '+(q.k+1)+' de '+q.queue.length:(q.item.revisao?'Tática para rever':'Tática')+' · '+cn(q.side)+' jogam'
 $('quizText').textContent=q.text;$('quizText').className=q.tone||''
 $('quizHint').hidden=$('quizShow').hidden=done;$('quizHint').disabled=$('quizShow').disabled=q.state!=='find'
 $('quizStudy').hidden=!done
 $('quizNext').textContent=rep?q.k===q.queue.length-1&&done?'Concluir':done?'Próxima linha':'Pular linha':done?'Próximo exercício':'Pular'
 $('quizNext').className=done?'primary':''
}
function quitQuiz(){
 const q=quiz;if(!q)return
 if(q.kind==='tactic')settleTactic()
 clearTimeout(q.timer);clearInterval(raceTimer);quiz=null;running?.();running=null
 path=[];replace(q.home)
 if(q.seen)say(q.right+' de '+q.seen+' de primeira.')
}
$('quizEnd').onclick=quitQuiz
$('quizNext').onclick=()=>quiz.kind==='rep'?quiz.k<quiz.queue.length-1?(quiz.k++,showLine()):quitQuiz():nextTactic()
$('quizHint').onclick=()=>{
 dropTry()
 const u=quiz.kind==='rep'?quiz.line.lances[at]:quiz.item.lances[at],p=g.get(u.slice(0,2))
 miss();quiz.text='Mova '+({p:'um peão',n:'um cavalo',b:'um bispo',r:'uma torre',q:'a dama',k:'o rei'})[p.type]+' que está em '+u.slice(0,2)+'.';quiz.tone='';quizUI();select(u.slice(0,2))
}
$('quizShow').onclick=()=>{
 dropTry()
 const q=quiz,u=(q.kind==='rep'?q.line:q.item).lances[at]
 miss();q.tone='';q.text='O lance é '+local(new Chess(g.fen()).move(obj(u)).san)+'.'
 q.state='wait'
 if(q.kind==='rep'){gradeRep(false);quizPlay(u);later(900,runLine)}else{quizPlay(u);later(700,showRest)}
 quizUI()
}
$('quizStudy').onclick=()=>{
 const q=quiz,played={...snapshot(),mode:'analysis',power:true,gameName:q.kind==='rep'?'Repertório · '+q.line.nome:'Tática · '+q.item.id}
 clearTimeout(q.timer);quiz=null;path=[];replace(q.home);replace(played)
 say('O estudo que estava aberto continua em Estudos.')
}
function miss(){quiz.missed=true}

// --- Repertório ---
const lineEnd=(l,cor)=>{const n=l.length;return n-(n%2===(cor==='w'?0:1)?1:0)}
// Cada posição em que é a vez da pessoa, uma vez só, com os lances que o repertório aceita ali.
function repPositions(cor){
 const seen=new Map()
 for(const line of study.linhas){
  if(cor&&line.cor!==cor)continue
  const b=new Chess()
  line.lances.forEach((u,ply)=>{
   if(b.turn()===line.cor){
    const key=line.cor+'|'+positionKey(b)
    if(!seen.has(key))seen.set(key,{key,line,ply,moves:new Set(),cartao:study.cartoes[key]})
    seen.get(key).moves.add(u)
   }
   b.move(obj(u))
  })
 }
 return [...seen.values()]
}
const repDue=cor=>dueToday(repPositions(cor))
function startRep(cor='',all=false,nome=''){
 const list=repPositions(cor).filter(p=>!nome||family(p.line.nome)===nome),due=all?list:dueToday(list)
 if(!due.length)return say('Nada do repertório para hoje.')
 const lines=new Map()
 for(const p of due){if(!lines.has(p.line))lines.set(p.line,new Map());lines.get(p.line).set(p.ply,p)}
 beginQuiz({kind:'rep',k:0,queue:[...lines],known:new Map(list.map(p=>[p.key,p]))});showLine()
}
function showLine(){
 const [line,asks]=quiz.queue[quiz.k],first=Math.min(...asks.keys())
 Object.assign(quiz,{line,asks,opinions:[],odd:[],more:'',side:line.cor,state:'wait',missed:false,tone:'',text:line.nome})
 base=start;path=[node()];path[0].headers={};flip=line.cor==='b'
 const b=new Chess()
 for(const u of line.lances.slice(0,Math.max(0,first-1))){const n=node(b.move(obj(u)));path.at(-1).kids.push(n);path.push(n)}
 go(path.length-1);later(first?550:0,runLine)
}
// Joga sozinho até o próximo lance que precisa ser lembrado.
function runLine(){
 const q=quiz,u=q.line.lances[at]
 if(at>=lineEnd(q.line.lances,q.side)||![...q.asks.keys()].some(p=>p>=at)){
  q.state='done';q.text='Linha completa: '+q.line.nome+'.';q.tone='good';render();coachEnd();return
 }
 if(q.asks.has(at)){coach(g.fen()).catch(()=>{});q.state='find';q.missed=false;q.tone='';q.text=(at?plyLabel(at)+' '+local(path[at].san)+'. ':'')+'Qual é o seu lance?';render();return}
 quizPlay(u);later(420,runLine)
}
function gradeRep(ok){
 const p=quiz.asks.get(at);if(!p||p.asked)return
 p.asked=true;quiz.seen++;if(ok)quiz.right++
 p.cartao=study.cartoes[p.key]=graded(p.cartao,ok)
 ask('repertorio-cartao',{chave:p.key,cartao:p.cartao,certo:ok}).catch(e=>say(e.message))
}
function repMove(made){
 const q=quiz,u=coord(made),p=q.asks.get(at),right=q.line.lances[at],san=local(made.san)
 if(u!==right){
  const other=q.known.get(p.key)?.moves.has(u)
  rejectTry(!other)
  if(!other)miss()
  q.tone=other?'':'bad';q.text=other?san+' também está no seu repertório. Nesta linha é outro lance.':san+' não é o lance do seu repertório. Tente de novo.'
  if(!other)coachWrong(g.fen(),u,san)
  return quizUI()
 }
 gradeRep(!q.missed);coachRight(g.fen(),u);q.state='wait';q.tone='good';q.text=san+'. Certo.'
 quizPlay(u);later(500,runLine)
}
function lineName(moves){
 opening()
 const b=new Chess();let found='Linha sem nome'
 for(const u of moves){b.move(obj(u));const i=openingAt.get(positionKey(b));if(i!=null)found=(typeof openingData.names==='string'?openingData.names.split('|'):openingData.names)[i].slice(3)}
 return found
}
function lineText(moves){
 const b=new Chess()
 return moves.map((u,i)=>(i%2?'':(i/2+1)+'. ')+local(b.move(obj(u)).san)).join(' ')
}
async function keepLines(list){
 const {mudou}=await ask('repertorio-guardar',{linhas:list})
 await loadStudy();return mudou
}
function addLine(){
 if(base!==start)return say('O repertório começa na posição inicial.')
 const upto=at||path.length-1,moves=path.slice(1,Math.min(upto,40)+1).map(n=>n.m)
 if(!moves.length)return say('Faça no tabuleiro os lances da linha e volte aqui.')
 modal('Pôr no repertório','<p>'+esc(lineText(moves))+'</p>'+options('lineSide','Você joga de',['Brancas','Pretas'],+flip,[],[piece('k','w'),piece('k','b')])+'<label>Nome<input id="lineName" maxlength="110" value="'+esc(lineName(moves))+'"></label><div class="bad" id="err"></div><button class="primary" id="keepLine">Guardar linha</button>')
 $('keepLine').onclick=async()=>{
  const cor='wb'[+$('lineSide').value],list=moves.slice(0,lineEnd(moves,cor))
  if(!list.length)return $('err').textContent='A linha ainda não tem um lance seu.'
  try{const n=await keepLines([{cor,nome:$('lineName').value.trim()||lineName(list),lances:list}]);closeModal();say(n?'Linha guardada no repertório.':'Essa linha já estava no repertório.');if(view==='treino')train('rep')}catch(e){fail(e,'err')}
 }
}
// Parte do que a pessoa já joga. O motor troca só o que custa caro.
async function buildRep(cor,nome=''){
 const b=myBase(true);if(!b)return openBases()
 modal(nome||'Montar repertório de '+cnl(cor),'<p id="buildText">Lendo suas partidas…</p><progress id="buildBar" aria-label="Andamento"></progress>')
 const mine=$('buildText'),alive=()=>$('buildText')===mine&&$('modal').open
 try{
  const {total,linhas}=await ask('repertorio-sugerir',{base:b.id,cor,abertura:nome})
  if(!alive())return
  if(!linhas.length){mine.textContent='Ainda não há partidas suficientes de '+cnl(cor)+' para montar um repertório.';$('buildBar').hidden=true;return}
  const spots=new Map()
  for(const l of linhas){const c=new Chess();l.lances.forEach((u,i)=>{if(c.turn()===cor){const key=positionKey(c)+u;if(!spots.has(key))spots.set(key,{fen:c.fen(),u})}c.move(obj(u))})}
  let k=0
  if(native)await consult(async()=>{
   for(const s of spots.values()){
    if(!alive())return
    mine.textContent='Conferindo seus lances com o motor · '+(++k)+' de '+spots.size;$('buildBar').max=spots.size;$('buildBar').value=k
    const first=await measure(s.fen,nome?300:160,1),c=new Chess(s.fen);c.move(obj(s.u))
    if(!first.lines?.length||first.lines[0].pv[0]===s.u||c.game_over())continue
    const next=await measure(c.fen(),nome?300:160,1);if(!next.lines?.length)continue
    if(winChance(first.lines[0].score)-winChance(-next.lines[0].score)>=10)s.better=first.lines[0].pv[0]
   }
  })
  if(!alive())return
  const list=[],known=new Set()
  for(const l of linhas){
   const c=new Chess(),out=[];let note=''
   for(const u of l.lances){
    const s=c.turn()===cor&&spots.get(positionKey(c)+u)
    if(s?.better){note='No lance '+Math.ceil((out.length+1)/2)+', '+local(new Chess(s.fen).move(obj(u)).san)+' custava caro. O motor sugere '+local(new Chess(s.fen).move(obj(s.better)).san)+'.';out.push(s.better);break}
    c.move(obj(u));out.push(u)
   }
   if(known.has(out.join()))continue
   known.add(out.join());list.push({lances:out,note,nome:lineName(out),partidas:l.partidas})
  }
  if(nome){await deepen(list,cor,mine,alive);if(!alive())return}
  modal('Repertório de '+cnl(cor),'<p>'+(nome?'Linhas que saem de '+count(total)+' partidas suas, completadas até o lance 14.':'Linhas que mais aparecem em '+count(total)+' partidas suas.')+' Desmarque o que não quer treinar.</p><div class="lineList">'+list.map((l,i)=>'<label class="keep"><input type="checkbox" id="line'+i+'" checked><span><b>'+esc(l.nome)+'</b><small>'+esc(lineText(l.lances))+'</small>'+(l.note?'<small class="warn">'+esc(l.note)+'</small>':'')+'</span></label>').join('')+'</div><div class="bad" id="err"></div><button class="primary" id="keepAll">Guardar no repertório</button>')
  $('keepAll').onclick=async()=>{
   const pick=list.filter((_,i)=>$('line'+i).checked);if(!pick.length)return closeModal()
   try{await keepLines(pick.map(l=>({cor,nome:l.nome,lances:l.lances})));closeModal();say('Repertório pronto para treinar.');train('rep')}catch(e){fail(e,'err')}
  }
 }catch(e){if(alive()){mine.textContent=e.message;$('buildBar').hidden=true}}
}
// Completa cada linha: nos lances da pessoa vale o motor; nos do adversário, o mais jogado nas bases, se houver.
async function deepen(list,cor,mine,alive){
 if(!native)return
 for(const [k,l] of list.entries()){
  const b=new Chess(),own=l.lances.length;for(const u of l.lances)b.move(obj(u))
  while(l.lances.length<28&&alive()&&!b.game_over()){
   mine.textContent='Completando as linhas com o motor · '+(k+1)+' de '+list.length;$('buildBar').max=list.length*28;$('buildBar').value=k*28+l.lances.length
   let u=''
   if(b.turn()!==cor){const top=(await ask('posicao',{base:'todas',fen:b.fen()}).catch(()=>null))?.lances[0];if(top?.n>=3)u=plainCastle(b,top.uci)}
   if(!u||!new Chess(b.fen()).move(obj(u))){const r=await coach(b.fen(),300);if(!r)break;u=r.best[0]}
   b.move(obj(u));l.lances.push(u)
  }
  l.lances.length=lineEnd(l.lances,cor)
  if(l.lances.length>own)l.note=(l.note?l.note+' ':'')+'Do lance '+(Math.floor(own/2)+1)+' em diante, a continuação é do motor e das bases.'
 }
}
function drawRep(){
 const box=$('rep');if(!box)return
 const due=repDue(),all=repPositions(),firm=all.filter(p=>p.cartao?.stability>=21).length
 box.innerHTML='<h2>'+icon('BookOpen')+'Repertório</h2>'+(all.length?'<p><b>'+(due.length?count(due.length)+(due.length>1?' posições':' posição')+' para hoje':'Nada para hoje')+'</b><small>'+count(study.linhas.length)+(study.linhas.length>1?' linhas':' linha')+' · '+count(all.length)+' posições · '+count(firm)+' firmes na memória</small></p><div class="row">'+(due.length?'<button class="primary" id="repGo" data-i="Target">Treinar agora</button>':'<button class="secondary" id="repAll">Repassar tudo</button>')+'</div>':
  '<p>As aberturas que você quer saber de cor, repetidas nos dias certos. Dá para partir do que você já joga.</p>')+
  '<div class="row"><button class="secondary" data-build="w">Montar de brancas</button><button class="secondary" data-build="b">Montar de pretas</button><button class="secondary" id="repAdd" data-i="Plus">Linha do tabuleiro</button></div>'+
  (study.linhas.length?'<details><summary>Ver as linhas</summary>'+['w','b'].map(c=>{const l=study.linhas.filter(x=>x.cor===c);return l.length?'<h3><i class="pawnDot '+c+'"></i>De '+cnl(c)+'</h3><div class="bases">'+l.map(x=>'<div><button data-line="'+x.id+'"><b>'+esc(x.nome)+'</b><small>'+esc(lineText(x.lances))+'</small></button><button data-cut="'+x.id+'" title="Tirar esta linha do repertório" aria-label="Tirar '+esc(x.nome)+'">'+icon('Trash2')+'</button></div>').join('')+'</div>':''}).join('')+'</details>':'')
 decorate()
 if($('repGo'))$('repGo').onclick=()=>startRep()
 if($('repAll'))$('repAll').onclick=()=>startRep('',true)
 $('repAdd').onclick=addLine
 for(const b of box.querySelectorAll('[data-build]'))b.onclick=()=>buildRep(b.dataset.build)
 for(const b of box.querySelectorAll('[data-line]'))b.onclick=()=>{const l=study.linhas.find(x=>x.id===+b.dataset.line);setup(start,l.lances.map(obj),{gameName:l.nome,flip:l.cor==='b'})}
 for(const b of box.querySelectorAll('[data-cut]'))b.onclick=async()=>{
  const l=study.linhas.find(x=>x.id===+b.dataset.cut)
  if(!confirm('Tirar "'+l.nome+'" do repertório?'))return
  try{await ask('repertorio-tirar',{id:l.id});await loadStudy();drawRep();box.querySelector('details')?.setAttribute('open','')}catch(e){say(e.message)}
 }
}

// --- Tática ---
const themes={fork:'Garfo',pin:'Cravada',skewer:'Espeto',discoveredAttack:'Ataque descoberto',doubleCheck:'Xeque duplo',hangingPiece:'Peça solta',trappedPiece:'Peça presa',capturingDefender:'Tomar o defensor',deflection:'Desvio',attraction:'Atração',sacrifice:'Sacrifício',intermezzo:'Lance intermediário',quietMove:'Lance silencioso',defensiveMove:'Defesa',backRankMate:'Mate do corredor',mateIn1:'Mate em 1',mateIn2:'Mate em 2',mateIn3:'Mate em 3',kingsideAttack:'Ataque na ala do rei',exposedKing:'Rei exposto',advancedPawn:'Peão avançado',promotion:'Promoção',zugzwang:'Zugzwang',opening:'Na abertura',middlegame:'No meio-jogo',endgame:'No final',rookEndgame:'Final de torres',pawnEndgame:'Final de peões'}
const fetchTactic=tema=>{const p=ask('tatica',{tema});p.catch(()=>{});return p}
async function startTactics(tema=''){
 let item
 try{item=await fetchTactic(tema)}catch(e){return say(e.message)}
 beginQuiz({kind:'tactic',tema,item,side:'w'});showTactic(item)
}
async function nextTactic(){
 const q=quiz
 settleTactic();clearTimeout(q.timer)
 let item
 try{await q.saved;item=await fetchTactic(q.tema)}catch(e){if(quiz===q){q.text=e.message;q.tone='';quizUI()}return}
 if(quiz===q)showTactic(item)
}
function showTactic(item){
 base=item.fen;path=[node()];path[0].headers={}
 const side=opp(base.split(' ')[1])
 Object.assign(quiz,{item,side,state:'wait',missed:false,settled:false,saved:null,tone:'',text:'Observe o último lance.'})
 flip=side==='b';go(0)
 later(500,()=>{quizPlay(item.lances[0]);quiz.state='find';quiz.text='Encontre o melhor lance das '+cnl(side)+'.';render()})
}
function tacticMove(made){
 const q=quiz,u=coord(made),b=new Chess(g.fen());b.move(obj(u))
 // Qualquer mate serve, mesmo que não seja o da solução.
 if(u!==q.item.lances[at]&&!b.in_checkmate()){rejectTry();miss();settleTactic();q.tone='bad';q.text=local(made.san)+' não resolve. Tente outro lance.';return quizUI()}
 quizPlay(u)
 if(b.in_checkmate()||at>=q.item.lances.length)return tacticDone()
 q.state='wait';q.tone='good';q.text='Isso! Continue.';quizUI()
 later(420,()=>{quizPlay(q.item.lances[at]);q.state='find';render()})
}
function showRest(){
 if(at<quiz.item.lances.length){quizPlay(quiz.item.lances[at]);return later(700,showRest)}
 tacticDone()
}
function tacticDone(){
 const q=quiz
 q.state='done';settleTactic()
 const names=q.item.temas.map(t=>themes[t]).filter(Boolean).sort((a,b)=>/^(N[ao]|In the) /.test(a)-/^(N[ao]|In the) /.test(b)).join(', ').toLowerCase()
 q.tone=q.missed?'':'good';q.text=(q.missed?'Esta volta em outro dia.':'Resolvido!')+(names?' Tema: '+names+'.':'')
 render()
 q.saved?.then(r=>{if(quiz===q&&q.state==='done'&&r?.mudou){q.text+=' Sua nota foi a '+r.nota+' ('+(r.mudou>0?'+':'−')+Math.abs(r.mudou)+').';quizUI()}})
}
// O resultado vale pela primeira tentativa. Quem errou reencontra o exercício em dias espaçados.
function settleTactic(){
 const q=quiz
 if(q.settled||q.state!=='done'&&!q.missed)return
 q.settled=true;q.seen++;if(!q.missed)q.right++
 let cartao=q.missed||q.item.cartao?graded(q.item.cartao,!q.missed):null
 if(cartao&&!q.missed&&cartao.scheduled_days>60)cartao=null
 q.saved=ask('tatica-feita',{id:q.item.id,certo:!q.missed,cartao}).catch(e=>say(e.message))
}
function drawTactics(){
 const box=$('tactics');if(!box)return
 const t=tactics,known=Object.entries(t?.temas||{}).filter(([k,[n]])=>themes[k]&&n>=5).map(([k,[n,ok]])=>({k,n,rate:ok/n})).sort((a,b)=>a.rate-b.rate).slice(0,4)
 box.innerHTML='<h2>'+icon('Lightbulb')+'Tática</h2>'+(!t?.prontas?'<p>Cem mil exercícios tirados de partidas reais do Lichess, por tema e na sua dificuldade.</p><div class="row"><button class="primary" id="getTactics" data-i="Download" data-job>Baixar exercícios</button></div><small>São 22 MB, uma vez só. Depois funciona sem internet.</small>':
  '<p><b>Sua nota: '+t.nota+'</b><small>'+(t.feitas?count(t.feitas)+(t.feitas>1?' resolvidas':' resolvida')+(t.rever?' · '+count(t.rever)+' para rever hoje':''):'A nota se ajusta nos primeiros exercícios')+'</small></p><div class="row"><button class="primary" id="tacticGo" data-i="Target">Treinar</button>'+(known.length?'<button class="secondary" id="tacticWeak">Meu ponto fraco</button>':'')+'</div>'+
  '<label>Um tema só<select id="tacticTheme"><option value="">Escolher…</option>'+Object.entries(themes).map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join('')+'</select></label>'+
  (known.length?'<div class="weak">'+known.map(x=>'<button data-theme="'+x.k+'" title="'+x.n+' exercícios feitos"><span>'+themes[x.k]+'</span><b>'+Math.round(x.rate*100)+'%</b></button>').join('')+'</div>':''))
 decorate();drawTask()
 if($('getTactics'))$('getTactics').onclick=()=>run('baixar-taticas')
 if($('tacticGo'))$('tacticGo').onclick=()=>startTactics()
 if($('tacticWeak'))$('tacticWeak').onclick=()=>startTactics('fracos')
 if($('tacticTheme'))$('tacticTheme').onchange=()=>{if($('tacticTheme').value)startTactics($('tacticTheme').value)}
 for(const b of box.querySelectorAll('[data-theme]'))b.onclick=()=>startTactics(b.dataset.theme)
}
async function openStudyCards(){
 try{await loadStudy()}catch(e){if($('rep'))$('rep').innerHTML='<p>'+esc(e.message)+'</p>';return}
 drawRep();drawTactics();drawRace()
 loadActivity().then(drawRace).catch(()=>{})
}
