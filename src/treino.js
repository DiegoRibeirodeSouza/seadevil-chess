// Treinar esta posição. A tentativa vive numa árvore própria. O estudo de origem
// fica intacto em `session` e em trial.origin até o usuário escolher o que guardar.
let trial=null
const trialNames={w:'Você de brancas',b:'Você de pretas',both:'Máquina nos dois lados'}
function trialLine(){
 const moves=path.slice(trial.ply+1).map(n=>n.m),last=path.at(-1)
 if(!moves.length)return null
 return {side:trial.side,moves,result:last.timeResult?'Tempo esgotado · '+last.timeResult:result(boardAt(path.length-1))||'Interrompida'}
}
function archiveTrial(){const line=trialLine();if(line)trial.attempts.push(line)}
// Voltar e jogar de novo abre outra tentativa. Cada uma guarda uma única linha.
function trialFork(){
 if(!trial||at===path.length-1)return
 archiveTrial();path.length=at+1;path[at].kids=[]
}
function startTrial(side,spec,skill,foe=''){
 if(trial)archiveTrial()
 else{
  remember()
  trial={origin:JSON.parse(JSON.stringify(snapshot())),ply:at,prefix:path.slice(1,at+1).map(({m,san})=>({m,san})),attempts:[]}
 }
 Object.assign(trial,{side,spec,level:skill,rival:foe})
 const root=node(),both=side==='both'
 let n=root
 for(const move of trial.prefix){const next={...move,kids:[]};n.kids.push(next);n=next}
 replace({base:trial.origin.base,root,choices:trial.prefix.map(()=>0),at:trial.ply,flip:both?trial.origin.flip:side==='b',
  mode:both?'analysis':'play',power:false,human:both?'w':side,level:skill,rival:both?'':foe,gameName:'Treino',currentId:'',
  timing:!both&&spec.type==='clock'?spec:null},true)
 if(both)startDuel(spec)
}
function configureTrial(){
 if(puzzle||reviewing||(ended&&!trial))return
 holdComputer()
 const first=(trial?boardAt(trial.ply):g).turn()
 let side=trial?.side||first,read,kind
 modal('Treinar esta posição','<div class="timeModes"><button id="sidew">Eu de brancas</button><button id="sideb">Eu de pretas</button><button id="sideboth">Máquina nos dois</button></div>'+
 '<small id="sideHint"></small>'+foeFields('trialLevel',trial?.level??level,trial?.rival)+timeFields()+
 '<small>O estudo fica guardado como está. No fim você escolhe quais tentativas viram variantes.</small>'+
 '<button class="primary" id="beginTrial" data-i="Play">Começar tentativa</button>')
 const pick=s=>{
  side=s
  for(const c of ['w','b','both'])$('side'+c).setAttribute('aria-pressed',String(c===s))
  $('trialLevelBox').hidden=s==='both'
  $('sideHint').textContent=cn(first)+' jogam primeiro. '+(s==='both'?'A máquina conduz os dois lados e você pode pausar para assumir as peças.':s===first?'O primeiro lance é seu.':'A máquina faz o primeiro lance.')
  const next=s==='both'?'duel':'human'
  if(next!==kind)read=bindTimes(next,next==='duel'?defaultDuel():cfg.trialTime||{type:'none'})
  kind=next
 }
 for(const c of ['w','b','both'])$('side'+c).onclick=()=>pick(c)
 const readFoe=bindFoe('trialLevel',configureTrial)
 pick(side)
 $('beginTrial').onclick=()=>{
  const spec=read();if(!spec)return
  const foe=side==='both'?'':readFoe();if(foe===null)return
  cfg[side==='both'?'duelTime':'trialTime']=spec;put('cfg',cfg)
  const skill=forceOf('trialLevel')
  closeModal();startTrial(side,spec,skill,foe)
 }
}
function originNode(){
 let n=trial.origin.root
 for(const i of trial.origin.choices.slice(0,trial.ply))n=n.kids[i]
 return n
}
function originLine(){
 const moves=[]
 let n=originNode()
 for(const i of trial.origin.choices.slice(trial.ply)){n=n.kids[i];moves.push(n.m)}
 return moves
}
function finishTrial(chosen=[]){
 const data=trial.origin,from=originNode()
 for(const attempt of chosen){
  let n=from,b=boardAt(trial.ply),added=false
  for(const u of attempt.moves){
   const m=b.move(obj(u))
   let next=n.kids.find(k=>k.m===u)
   if(!next){next=node(m);n.kids.push(next);added=true}
   n=next
  }
  if(added)n.note='Treino · '+trialNames[attempt.side]+' · '+attempt.result
 }
 // Sem continuação original, a tentativa guardada passa a ser o caminho visível.
 if(data.choices.length===trial.ply)for(let n=from;n.kids.length;n=n.kids[0])data.choices.push(0)
 trial=null
 replace(data);put('trial',null)
 say(chosen.length?'Tentativas guardadas na notação. Use o marcador para salvar o estudo.':'Você voltou ao estudo.')
}
function reviewTrials(){
 holdComputer()
 const original=originLine(),tries=[...trial.attempts,trialLine()].filter(Boolean)
 const listed=[{moves:original},...tries]
 modal('Comparar tentativas','<div class="mini" id="trialBoard"></div><div class="trialList">'+listed.map((t,r)=>{
  const b=boardAt(trial.ply)
  let same=0
  while(r&&same<t.moves.length&&t.moves[same]===original[same])same++
  const moves=t.moves.map((u,j)=>{
   const label=plyLabel(trial.ply+j+1,trial.origin.base),san=local(b.move(obj(u)).san)
   return '<button id="cmp'+r+'_'+j+'" class="'+(r&&j===same&&original.length?'apart':'')+'">'+(j&&label.endsWith('...')?'':label+' ')+san+'</button>'
  }).join('')
  return '<section>'+(r?'<label class="keep"><input type="checkbox" id="keep'+(r-1)+'"><span><b>'+r+' · '+trialNames[t.side]+'</b><small>'+esc(t.result)+'</small></span></label>':'<b>Continuação original</b>')+
   '<div class="pvMoves">'+(moves||'<small>O estudo termina nesta posição. A primeira tentativa guardada passa a ser a continuação.</small>')+'</div></section>'
 }).join('')+'</div>'+(tries.length?'<small>Clique num lance para ver a posição. Marque o que quiser guardar como variante. O lance em destaque é onde a tentativa se separa da original.</small>':'<small>Nenhum lance foi jogado ainda.</small>')+
 '<button class="primary" id="endTrial">Voltar ao estudo</button>')
 const show=(r,j)=>{
  const b=boardAt(trial.ply)
  for(const u of listed[r].moves.slice(0,j+1))b.move(obj(u))
  $('trialBoard').innerHTML=miniBoard(b,listed[r].moves[j])
  listed.forEach((t,a)=>t.moves.forEach((_,k)=>$('cmp'+a+'_'+k).classList.toggle('active',a===r&&k===j)))
 }
 listed.forEach((t,r)=>t.moves.forEach((_,j)=>$('cmp'+r+'_'+j).onclick=()=>show(r,j)))
 show(0,-1)
 const chosen=()=>tries.filter((_,i)=>$('keep'+i).checked)
 tries.forEach((_,i)=>$('keep'+i).onchange=()=>{const n=chosen().length;$('endTrial').textContent=n?'Guardar '+n+' e voltar ao estudo':'Voltar ao estudo'})
 $('endTrial').onclick=()=>{const list=chosen();closeModal();finishTrial(list)}
}
// Fim da partida ou da tentativa: analisar, rever do começo ou jogar outra vez.
function overUI(){
 const over=!!ended&&!liveOn()&&!ending&&!puzzle&&!drill&&!quiz&&!reviewing&&at===path.length-1&&at>0&&!series&&(mode==='play'||!!trial||!!matchClock)
 $('overBar').hidden=!over
 if(!over)return
 keepGame()
 $('duelBar').hidden=true
 const gain=live&&room?.jogo?.variacao
 $('overTitle').textContent=ended+(gain!=null&&live?' · rating '+(gain>0?'+':'')+gain:'')
 $('overAgain').hidden=!!trial||mode!=='play'
 $('overAgainText').textContent=live?live.friend?'Novo convite':'Outro adversário':'Jogar de novo'
 const j=live&&room?.jogo
 $('overRematch').hidden=!canRematch(j)
 $('overWho').textContent=whoText(j);$('overWho').hidden=!$('overWho').textContent;$('overWho').setAttribute('data-who',whoTone(j))
 $('overNews').textContent=j&&room.aviso||'';$('overNews').hidden=!$('overNews').textContent
}
// A tentativa entra no estudo como variante e vira a linha aberta. Nada do original se perde.
function openPlayed(){
 if(!freeLive())dropLive()
 if(trial){
  const line=trialLine(),ply=trial.ply,flipped=flip
  if(!line)return
  finishTrial([...trial.attempts,line])
  let n=path[ply];path.length=ply+1
  for(const u of line.moves){n=n.kids.find(k=>k.m===u);path.push(n)}
  flip=flipped
 }
 haltDuel(false);clearClocks();pausedDuel=false;stopAuto()
 mode='analysis';power=true;go(0)
}
$('overStart').onclick=()=>{openPlayed();say('Use → para rever os lances.')}
$('overReview').onclick=()=>{openPlayed();$('review').click()}
$('overAgain').onclick=()=>{
 if(live)return live.friend?openInvite():openLobby()
 const last=matchClock?.spec||{type:'none'},side=opp(human)
 setup(base,[],{mode:'play',power:false,human:side,level,rival,flip:side==='b',timing:last})
 say('Agora você joga de '+cnl(side)+'.')
}
function trialUI(){
 $('trialBar').hidden=!trial
 if(!trial)return
 $('trialTitle').textContent='Treino · '+trialNames[trial.side]+' · '+(ingles?'attempt '+(trial.attempts.length+1):(trial.attempts.length+1)+'ª tentativa')
 $('trialSwap').hidden=trial.side==='both'
}
$('trainHere').onclick=$('trialMode').onclick=configureTrial
$('trialRepeat').onclick=()=>startTrial(trial.side,trial.spec,trial.level,trial.rival)
$('trialSwap').onclick=()=>startTrial(opp(trial.side),trial.spec,trial.level,trial.rival)
$('trialEnd').onclick=reviewTrials
// Sair por outro botão passa pela comparação, para nenhuma tentativa sumir sem aviso.
document.addEventListener('click',e=>{
 if(!trial||!['home','start','analysis','play','training','database','library','statsRail','diaryRail','import','save'].includes(e.target?.closest?.('button')?.id))return
 e.preventDefault();e.stopPropagation();reviewTrials()
},true)
