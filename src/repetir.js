// Treino dos erros das partidas baixadas, em dias espaçados.
// Quando cada posição volta é decidido pelo FSRS (vendor/fsrs.js), o mesmo cálculo usado no Anki e no En Croissant.
const scheduler=FSRS.fsrs({enable_fuzz:true,enable_short_term:false,maximum_interval:365})
const NEW_A_DAY=10,DUE_AT_ONCE=30
let deck=null,errorList=[],errorsLeft=0
const dayEnd=(now=new Date())=>new Date(now.getFullYear(),now.getMonth(),now.getDate()+1)
// O que treinar hoje: primeiro o que venceu, depois até dez erros ainda não vistos.
function dueToday(list,now=new Date()){
 const end=dayEnd(now),begin=new Date(now.getFullYear(),now.getMonth(),now.getDate())
 const active=list.filter(e=>!e.cartao?.fora),old=active.filter(e=>e.cartao&&new Date(e.cartao.due)<end).sort((a,b)=>new Date(a.cartao.due)-new Date(b.cartao.due))
 const begun=active.filter(e=>e.cartao?.reps===1&&new Date(e.cartao.last_review)>=begin).length
 return [...old.slice(0,DUE_AT_ONCE),...active.filter(e=>!e.cartao).slice(0,Math.max(0,NEW_A_DAY-begun))]
}
function graded(card,ok,now=new Date()){return JSON.parse(JSON.stringify(scheduler.next(card||FSRS.createEmptyCard(now),now,ok?3:1).card))}
const ownBases=()=>baseList.filter(b=>b.jogador)
// De quem, de que site e de que variante são as partidas em uso no Início e no treino. Com plain, só xadrez comum.
function myBase(plain=false){
 const own=ownBases().filter(b=>!plain||!b.variante).sort((a,b)=>b.total-a.total),mine=own.filter(b=>b.site!=='Chess.com'&&b.jogador.toLowerCase()===account?.nome.toLowerCase())
 return own.find(b=>b.id===cfg.errorBase)||mine.find(b=>!b.variante)||mine[0]||own.find(b=>!b.variante)||own[0]
}
function baseLabel(b){
 const own=ownBases(),many=k=>new Set(own.map(x=>k==='jogador'?x.jogador.toLowerCase():x[k])).size>1
 if(b.site==='Gambito')return b.variante?'Contra a máquina, crazyhouse':'Contra a máquina'
 return [many('jogador')||!many('site')&&!many('variante')?b.jogador:'',many('site')?b.site:'',b.variante?'Crazyhouse':many('variante')?'Xadrez comum':''].filter(Boolean).join(' · ')
}
function basePick(id,b,again){
 const own=ownBases();if(own.length<2)return ''
 setTimeout(()=>{if($(id))$(id).onchange=()=>{cfg.errorBase=$(id).value;put('cfg',cfg);again()}})
 return '<label>Partidas de<select id="'+id+'">'+own.map(x=>'<option value="'+x.id+'"'+(x===b?' selected':'')+'>'+esc(baseLabel(x))+'</option>').join('')+'</select></label>'
}
async function loadErrors(){
 await loadBases();drawSources()
 const b=myBase();errorList=[];errorsLeft=0
 if(b){const d=await ask('erros',{base:b.id});errorList=d.erros;errorsLeft=d.falta}
 return b
}
async function openErrors(){
 const box=$('errors');if(!box)return
 let b
 try{b=await loadErrors()}catch(e){if($('errors')===box)box.innerHTML='<p>'+esc(e.message)+'</p>';return}
 if($('errors')!==box)return
 const today=dueToday(errorList),active=errorList.filter(e=>!e.cartao?.fora)
 const next=active.filter(e=>e.cartao).map(e=>new Date(e.cartao.due)).sort((a,b)=>a-b)[0],known=active.filter(e=>e.cartao?.stability>=21).length
 const batch=Math.min(20,errorsLeft)
 box.innerHTML='<h2>'+icon('History')+'Meus erros</h2>'+(!b?'<p>O Seadevil separa os lances em que você errou nas suas partidas e os traz de volta em outros dias. Primeiro, baixe suas partidas.</p><button class="primary" id="errorGames">Baixar partidas</button>':
  basePick('errorBase',b,openErrors)+
  (active.length?'<p><b>'+(today.length?count(today.length)+(today.length>1?' posições':' posição')+' para hoje':'Nada para hoje')+'</b><small>'+count(active.length)+(active.length>1?' erros separados':' erro separado')+' · '+count(known)+(known===1?' firme':' firmes')+' na memória'+(!today.length&&next?' · volta em '+next.toLocaleDateString(lingua):'')+'</small></p>':'<p>'+(errorsLeft?'O motor procura os lances que mais custaram a você. Depois você tenta achar um melhor.':'Nenhum erro importante nas partidas examinadas.')+'</p>')+
  (today.length?'<button class="primary" id="errorsGo" data-i="Target">Treinar agora</button>':'')+
  (batch?'<button class="'+(active.length?'secondary':'primary')+'" id="errorsFind" data-job>'+(batch===1?'Examinar mais 1 partida':'Examinar '+(active.length?'mais ':'')+batch+' partidas')+'</button><small>'+(errorsLeft===1?'Falta 1 partida':'Faltam '+count(errorsLeft)+' partidas')+'. O exame leva até 15 segundos por partida e continua enquanto você faz outra coisa.</small><button class="secondary" id="errorsHow">Escolher quantas e como</button>':''))
 decorate();drawTask()
 if($('errorGames'))$('errorGames').onclick=()=>openBases()
 if($('errorsGo'))$('errorsGo').onclick=()=>startDeck(today)
 if($('errorsHow'))$('errorsHow').onclick=()=>openExam(b)
 if($('errorsFind'))$('errorsFind').onclick=()=>run('examinar',{base:b.id,quantas:batch})
}
function startDeck(list){
 if(!list.length)return
 haltDuel(false);clearClocks();pausedDuel=false;series=null;stopAuto();cancelReview();endDrill(false)
 if(quiz)quitQuiz()
 if(puzzle&&get('session',null))replace(get('session'))
 puzzle=null;remember()
 deck={list,k:0,right:0,seen:0,home:JSON.parse(JSON.stringify(snapshot())),power}
 showCard()
}
function showCard(){
 const e=deck.list[deck.k],b=new Chess(e.inicial),i=e.lance+1
 base=e.inicial;path=[node()];path[0].headers={}
 for(const u of e.lances){const n=node(b.move(obj(u)));path.at(-1).kids.push(n);path.push(n)}
 path[i-1].best=e.melhor;path[i-1].ev=e.antes;path[i].ev=e.depois
 mode='analysis';gameName='';currentId='';flip=whiteMoved(i)===false
 drill={side:flip?'b':'w',list:[i],k:0,right:0,power:false,flip,back:0,from:null,missed:false}
 power=false;drillGo()
}
// Acertar de primeira afasta a próxima vez. Errar ou ver a resposta traz a posição de volta logo.
function gradeCard(){
 if(!deck||drill.graded)return
 const e=deck.list[deck.k],ok=!drill.missed
 drill.graded=true;deck.seen++;if(ok)deck.right++
 e.cartao=graded(e.cartao,ok)
 const days=Math.max(1,Math.round((new Date(e.cartao.due)-new Date(e.cartao.last_review))/864e5))
 drill.text+=' Volta '+(days===1?'amanhã.':'em '+days+' dias.')
 ask('rever',{base:e.base,id:e.id,lance:e.lance,cartao:e.cartao,certo:ok}).catch(x=>say(x.message))
}
function nextCard(){
 running?.();running=null
 if(deck.k<deck.list.length-1){deck.k++;return showCard()}
 endDeck()
}
function endDeck(){
 const d=deck
 deck=null;drill=null;running?.();running=null;threat=null
 // O caminho do exercício não é um estudo e não vai para Recentes.
 path=[];replace(d.home)
 if(d.seen)say(d.right+' de '+d.seen+' de primeira.')
}
$('drillOpen').onclick=()=>{
 const e=deck.list[deck.k],home=deck.home
 deck=null;drill=null;running?.();running=null
 // O estudo que estava aberto fica em Recentes.
 path=[];replace(home)
 openGame({base:e.base,id:e.id}).then(()=>{const i=e.lance+1;if(path[i])go(i)}).catch(x=>say(x.message))
}
$('drillDrop').onclick=()=>{
 const e=deck.list[deck.k]
 e.cartao={fora:true};ask('rever',{base:e.base,id:e.id,lance:e.lance,cartao:e.cartao}).catch(x=>say(x.message))
 nextCard()
}
