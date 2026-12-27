// Finais básicos contra o motor. As posições de vendor/finais.json foram sorteadas e conferidas
// uma a uma na tabela de finais do Lichess (tools/finais.py). O treino usa uma árvore própria.
const endings=[
 ['dama','Mate de dama','win','Aproxime a dama à distância de um salto de cavalo e leve o rei até a borda. Cuidado com o afogamento.'],
 ['torre','Mate de torre','win','A torre corta fileiras ou colunas. O seu rei fica de frente para o outro, e o xeque empurra o adversário para a borda.'],
 ['bispos','Mate com dois bispos','win','Lado a lado, os bispos fecham as diagonais. O rei ajuda a levar o adversário até um canto.'],
 ['bispo-cavalo','Mate com bispo e cavalo','win','O mate só é forçado num canto da cor do bispo. Primeiro a borda, depois o canto certo.'],
 ['peao','Rei e peão: ganhar','win','O rei vai na frente do peão. Procure a oposição: os dois reis frente a frente, com o adversário na vez.'],
 ['peao-defesa','Rei e peão: empatar','draw','Fique na frente do peão e recue em linha reta, para sempre poder tomar a oposição.'],
 ['peoes','Dois peões contra um','win','Troque ou ganhe o peão na hora certa. Conte os lances antes de correr.'],
 ['dama-peao','Dama contra peão na sétima','win','Dê xeques até o rei adversário entrar na frente do próprio peão. A cada vez, o seu rei ganha um lance.'],
 ['dama-torre','Dama contra torre','win','Aperte o rei contra a borda até a torre ter de se afastar dele. Aí um xeque duplo a ganha.'],
 ['torre-peao','Torre contra peão','win','O seu rei precisa chegar perto. Se der, corte o rei adversário do peão com a torre.'],
 ['lucena','Torre e peão: ganhar','win','Posição de Lucena. Afaste o rei adversário com um xeque e faça a ponte: a torre na quarta fileira protege o rei dos xeques.'],
 ['philidor','Torre e peão: empatar','draw','Posição de Philidor. Mantenha a torre na terceira fileira até o peão avançar. Então dê xeques por trás.']
].map(([id,name,goal,idea])=>({id,name,goal,idea,list:endingData[id]||[]})).filter(e=>e.list.length)
const HOLD=20
let ending=null
const endingDone=id=>get('finais',{})[id]||[]
// O mesmo final visto no espelho e com as cores trocadas. O resultado não muda.
function turned(fen,mirror,swap){
 let rows=fen.split(' ')[0].split('/')
 if(mirror)rows=rows.map(r=>[...r].reverse().join(''))
 if(swap)rows=rows.reverse().map(r=>r.replace(/[a-z]/gi,c=>c<'a'?c.toLowerCase():c.toUpperCase()))
 return rows.join('/')+(swap?' b':' w')+' - - 0 1'
}
const goalText=(goal,c)=>goal==='win'?'Ganhe com as '+cn(c).toLowerCase():'Segure o empate com as '+cn(c).toLowerCase()
function endingShelf(){
 return '<div class="shelf small">'+endings.map((e,i)=>{
  const n=endingDone(e.id).length,b=new Chess(e.list[Math.min(n,e.list.length-1)][0])
  return '<article><button class="open" id="end'+i+'"><div class="mini">'+miniBoard(b,'')+'</div><b>'+e.name+'</b><small>'+(n?n+' de '+e.list.length+' sem ajuda':e.goal==='win'?'Ganhar':'Empatar')+'</small></button></article>'
 }).join('')+'</div>'
}
// A próxima posição é a mais fácil ainda não resolvida sem ajuda.
function startEnding(id,again=false){
 const lesson=endings.find(e=>e.id===id),done=endingDone(id)
 let k=again?ending.k:lesson.list.findIndex((_,i)=>!done.includes(i)&&i!==(ending?.id===id?ending.k:-1))
 if(k<0)k=Math.floor(Math.random()*lesson.list.length)
 haltDuel(false);clearClocks();pausedDuel=false;stopAuto();cancelReview()
 if(deck)endDeck()
 if(quiz)quitQuiz()
 endDrill(false);series=null
 if(puzzle&&get('session',null))replace(get('session'))
 puzzle=null
 let home=ending?.home
 if(!home){remember();home=JSON.parse(JSON.stringify(snapshot()))}
 const fen=again?ending.fen:turned(lesson.list[k][0],Math.random()<.5,Math.random()<.5)
 ending={id,k,fen,home,goal:lesson.goal,name:lesson.name,side:fen.split(' ')[1],trail:[],helped:false,slip:null,done:false,text:lesson.idea}
 base=fen;path=[node()];path[0].headers={}
 mode='play';human=ending.side;level=3;rival='';flip=human==='b';power=false;gameName='';currentId=''
 go(0)
}
const hasPiece=(c,types)=>g.board().flat().some(p=>p&&p.color===c&&types.includes(p.type))
// Chamado depois de cada lance. Reconhece o fim, a volta de lances e a meta cumprida.
function checkEnding(){
 const e=ending,last=at===path.length-1
 if(!last)return
 if(e.done){
  if(path[at]===e.done){ended=e.over;return}
  // Voltou e tentou outro caminho depois do fim.
  Object.assign(e,{done:false,helped:true,text:'Outra tentativa a partir daqui.'})
 }
 if(e.trail[at]!==path[at]&&e.trail.length>at||e.trail.length>at+1)e.helped=true
 e.trail.length=at;e.trail[at]=path[at]
 if(e.slip&&!path.includes(e.slip)){e.slip=null;e.text='Procure um lance melhor.'}
 const foe=opp(e.side)
 let ok=null,text=''
 if(ended){
  const mate=g.in_checkmate()
  ok=e.goal==='win'?mate&&g.turn()===foe:!mate||g.turn()===foe
  text=ok?mate?'Mate! Final ganho em '+Math.ceil(at/2)+' lances.':'Você segurou o empate.':mate?'Você levou mate.':'Terminou empatado. A meta era ganhar.'
 }else if(g.turn()===e.side&&at){
  const alone=!hasPiece(foe,'qrbnp')
  // Daqui em diante é o mate de dama ou de torre, que tem exercício próprio.
  if(e.goal==='win'&&!['dama','torre','bispos','bispo-cavalo'].includes(e.id)&&!e.slip&&hasPiece(e.side,e.id==='lucena'||e.id.startsWith('pe')?'q':'qr')&&(alone||!hasPiece(foe,'qp')&&hasPiece(e.side,'q')&&e.id!=='dama-torre')){ok=true;text='Final ganho. O que resta é o mate básico.'}
  else if(e.goal==='draw'&&at>=HOLD*2&&!e.slip){ok=true;text='Você segurou '+HOLD+' lances. O empate está firme.'}
 }
 if(ok===null)return
 e.done=path[at];e.ok=ok;e.text=text
 e.over=ended||'Final concluído'
 ended=e.over
 if(ok)did('final',1,+!e.helped)
 if(ok&&!e.helped){const all=get('finais',{});all[e.id]=[...new Set([...(all[e.id]||[]),e.k])];put('finais',all)}
}
// O motor acabou de responder. Pela conta dele, a meta ainda está de pé?
function judgeEnding(score){
 const e=ending
 if(score==null||e.slip||e.done)return
 if(e.goal==='win'?score>-90:score>=250){
  e.slip=path[at];e.helped=true
  e.text=local(path[at].san)+(e.goal==='win'?' deixa escapar a vitória.':' perde a partida.')+' Volte o lance e procure outro, ou siga jogando.'
 }
}
function endingUI(){
 $('endingBar').hidden=!ending
 if(!ending)return
 const e=ending
 $('endingTitle').textContent=e.name+' · '+goalText(e.goal,e.side)
 $('endingText').textContent=e.text
 $('endingText').className=e.done&&at===path.length-1?e.ok?'good':'bad':e.slip&&path.includes(e.slip)?'bad':''
 const over=!!e.done&&at===path.length-1
 $('endingBack').disabled=at===0
 $('endingHint').hidden=over;$('endingHint').disabled=computer()||!!ended
 $('endingNext').className=over?'primary':''
 $('endingNext').textContent=over?'Próxima posição':'Outra posição'
}
function quitEnding(){
 const {home}=ending
 ending=null;running?.();running=null
 // O caminho do exercício não é um estudo e não vai para Recentes.
 path=[];replace(home)
}
$('endingBack').onclick=()=>{running?.();running=null;const mine=g.turn()===ending.side;go(Math.max(0,at-(mine&&at>1?2:1)))}
$('endingHint').onclick=()=>{
 const e=ending,here=path[at]
 e.helped=true;e.text='Procurando um bom lance…';endingUI();running?.()
 running=request(g.fen(),900,1,data=>{
  if(ending!==e||path[at]!==here||!data.done)return
  running=null
  if(!data.lines?.length){e.text='O motor não respondeu.';return endingUI()}
  const u=data.lines[0].pv[0]
  e.text='Um bom lance é '+local(new Chess(g.fen()).move(obj(u)).san)+'.'
  endingUI();$('arrows').innerHTML=arrow(u.slice(0,2),u.slice(2,4),colors[0],0)
 })
}
$('endingRetry').onclick=()=>startEnding(ending.id,true)
$('endingNext').onclick=()=>startEnding(ending.id)
$('endingStudy').onclick=()=>{
 const {home,name}=ending,played={...snapshot(),mode:'analysis',power:true,gameName:'Final · '+name}
 ending=null;running?.();running=null
 path=[];replace(home);replace(played)
 say('O estudo que estava aberto continua em Estudos.')
}
$('endingEnd').onclick=quitEnding
// Tabela de finais do Lichess: resultado exato de qualquer posição com até sete peças.
const fewPieces=fen=>fen.split(' ')[0].replace(/[^a-z]/gi,'').length<=7
let askTable=false
const outcome={win:1,'syzygy-win':1,'maybe-win':1,'cursed-win':0,draw:0,'blessed-loss':0,'maybe-loss':-1,'syzygy-loss':-1,loss:-1}
function drawTable(d){
 const box=$('exBody'),turn=g.turn(),r=outcome[d.categoria],b=new Chess(g.fen())
 const inMoves=n=>n?', mate em '+Math.ceil(Math.abs(n)/2):''
 box.innerHTML='<p class="verdict"><b>'+(r==null?'Resultado desconhecido':r?cn(r>0?turn:opp(turn))+' vencem'+inMoves(d.mate):'Empate')+'</b> com jogo perfeito</p><div class="exMoves table">'+d.lances.map(m=>{
  const made=b.move(obj(m.uci));if(!made)return ''
  b.undo()
  // A categoria do lance é a de quem vai responder.
  const v=outcome[m.categoria]
  return '<button data-play="'+m.uci+'"><b>'+local(made.san)+'</b><span class="'+(v==null?'':v<0?'good':v>0?'bad':'')+'">'+(v==null?'Desconhecido':v<0?'Vence'+inMoves(m.mate):v>0?'Perde'+inMoves(m.mate):'Empata')+'</span></button>'
 }).join('')+'</div><small>Tabela de finais do Lichess. A posição do tabuleiro é enviada ao site.</small>'
 box.scrollTop=0
 box.onclick=e=>{const m=e.target.closest('[data-play]');if(m)move(obj(m.dataset.play))}
}
