// Os lances de cada abertura: o tabuleiro pequeno que os mostra sozinho e a procura pelo nome.
let openingList=null
function openingLines(){
 if(openingList)return openingList
 const names=typeof openingData.names==='string'?openingData.names.split('|'):openingData.names,rows=openingData.positions.split('|')
 let was=[];openingList=[]
 openingMoves.split('|').forEach((row,i)=>{
  if(!row)return
  was=[...was.slice(0,parseInt(row[0],36)),...(row.slice(1).match(/[a-h][1-8][a-h][1-8][QRBN]?/g)||[]).map(u=>u.toLowerCase())]
  const name=names[parseInt(rows[i].split(' ')[1],36)]
  openingList.push({name:name.slice(3),eco:name.slice(0,3),moves:was})
 })
 return openingList
}
// Todas as linhas de uma abertura, sem repetir nome: a principal primeiro, e de cada variante a mais curta.
function linesOf(f){
 const by=new Map()
 for(const x of openingLines())if(mother(x.name)===f&&(!by.has(x.name)||by.get(x.name).moves.length>x.moves.length))by.set(x.name,x)
 return [...by.values()].sort((a,b)=>(b.name===f)-(a.name===f)||a.name.localeCompare(b.name,lingua))
}
const defends=f=>/^(Defesa|Contragambito)\b|\b(Defense|Countergambit)\b/.test(f)
function findOpening(text){
 const q=plain(text).replace(/[^a-z0-9 ]+/g,' ').trim(),words=q.split(/\s+/).filter(w=>w.length>2&&!/^(das|dos|the|com|with)$/.test(w));if(!words.length)return null
 let best=null,top=0
 for(const x of openingLines()){
  const name=plain(x.name).replace(/[^a-z0-9 ]+/g,' ').replace(/\s+/g,' ').trim(),hit=words.filter(w=>name.split(' ').some(v=>v===w||w.length>4&&v.slice(0,-1)===w.slice(0,-1))).length/words.length
  const score=hit<1?0:name===q?3:2-name.length/400-x.moves.length/4000
  if(score>top){top=score;best=x}
 }
 return best
}

let openShow=null
function playOpening(f,wanted=''){
 const list=linesOf(f),times=(c,test)=>myGames?.filter(p=>p.cor===c&&test(p.abertura||'')).length||0,mine=o=>mother(o)===f,n=times('w',mine)+times('b',mine)
 if(!list.length)return say('Os lances desta abertura ainda não estão na lista.')
 const played=new Map();for(const p of myGames||[])if(mine(p.abertura||''))played.set(p.abertura,(played.get(p.abertura)||0)+1)
 // Depois da linha principal, as que a pessoa mais jogou.
 list.sort((a,b)=>(b.name===f)-(a.name===f)||(played.get(b.name)||0)-(played.get(a.name)||0))
 clearTimeout(openShow?.timer)
 const s=openShow={f,list,line:list.find(x=>x.name===wanted)||list[0],i:0,play:true,flip:n?times('b',mine)>times('w',mine):defends(f),timer:0}
 const label=x=>x.name===f?'Linha principal':x.name.startsWith(f+' · ')?x.name.slice(f.length+3):x.name
 modal(f,'<div class="openShow"><div class="openLeft"><div class="mini" id="openBoard"></div><p id="openMoves" role="status"></p><div class="row"><button id="openBack" class="secondary" title="Lance anterior" aria-label="Lance anterior" data-i="ChevronLeft"></button><button id="openPlay" class="secondary"></button><button id="openOn" class="secondary" title="Próximo lance" aria-label="Próximo lance" data-i="ChevronRight"></button><button id="openTurn" class="secondary" title="Virar o tabuleiro" aria-label="Virar o tabuleiro" data-i="RefreshCw"></button></div></div>'+
  '<div class="openRight"><p class="soft">'+(n?'Você já jogou esta abertura em '+plural(n,'partida','partidas')+'.':'Esta ainda não apareceu nas suas partidas.')+'</p>'+(list.length>1?'<h3>'+plural(list.length,'linha','linhas')+'</h3>':'')+'<div class="openList">'+(list.length>1?list.map((x,i)=>'<button data-line="'+i+'" aria-pressed="false"><span>'+esc(label(x))+'</span>'+(played.has(x.name)?'<b title="Partidas suas">'+count(played.get(x.name))+'</b>':'')+'</button>').join(''):'')+'</div></div></div>'+
  '<div class="row openFoot"><button class="primary" id="openStudy" data-i="ChartNoAxesCombined">Abrir na análise</button>'+(n?'<button class="secondary" id="openGames" data-i="Database">Ver minhas partidas</button>':'')+'</div>')
 const stop=()=>{s.play=false;clearTimeout(s.timer)}
 const show=()=>{
  const b=new Chess(),out=[];let last=''
  s.line.moves.forEach((u,i)=>{const k=b.fen().split(' ');if(i<s.i)last=u;const c=i<s.i?b:null;const m=c?c.move(obj(u)):null;if(m)out.push((i%2?'':k[5]+'. ')+(i===s.i-1?'<b>'+local(m.san)+'</b>':local(m.san)))})
  $('openBoard').innerHTML=miniBoard(b,last,s.flip)
  $('openMoves').innerHTML=out.join(' ')||'Posição inicial'
  $('openBack').disabled=!s.i;$('openOn').disabled=s.i>=s.line.moves.length
  $('openPlay').innerHTML=icon(s.play?'Pause':s.i>=s.line.moves.length?'RotateCcw':'Play')+(s.play?'Pausar':s.i>=s.line.moves.length?'Rever':'Continuar')
 }
 const tick=()=>{
  clearTimeout(s.timer)
  s.timer=setTimeout(()=>{
   if(openShow!==s||!$('openBoard')||!s.play)return
   s.i++;if(s.i>=s.line.moves.length)s.play=false
   show();if(s.play)tick()
  },s.i?620:700)
 }
 const step=d=>{stop();const i=Math.max(0,Math.min(s.line.moves.length,s.i+d));if(i!==s.i){s.i=i;sound('move')}show()}
 const pick=x=>{s.line=x;s.i=0;s.play=true;for(const b of $('dialogBody').querySelectorAll('[data-line]'))b.setAttribute('aria-pressed',String(list[+b.dataset.line]===x));show();tick()}
 s.step=step
 for(const b of $('dialogBody').querySelectorAll('[data-line]'))b.onclick=()=>pick(list[+b.dataset.line])
 $('openBack').onclick=()=>step(-1);$('openOn').onclick=()=>step(1)
 $('openPlay').onclick=()=>{if(s.play){stop();show()}else{if(s.i>=s.line.moves.length)s.i=0;s.play=true;show();tick()}}
 $('openTurn').onclick=()=>{s.flip=!s.flip;show()}
 $('openStudy').onclick=()=>{stop();const i=s.i||s.line.moves.length;closeModal();studyOpening(s.line,s.flip,i)}
 if(n)$('openGames').onclick=()=>{stop();closeModal();searchBase(myBase(),false,{filters:[],opening:[...new Set([f,...[...albumNames].map(family).filter(x=>mother(x)===f)])].join('|')})}
 rollOver($('openBoard'),step)
 pick(s.line)
}
// A linha vai para o tabuleiro grande. O estudo que estava aberto fica nos recentes.
function studyOpening(line,turned,i=line.moves.length){
 if(busyLive())return
 if(quiz)quitQuiz();if(deck)endDeck();if(ending)quitEnding()
 remember();if(view)hidePage()
 setup(start,line.moves.map(obj),{gameName:line.name,flip:turned});go(i)
}
document.addEventListener('keydown',e=>{
 if(!openShow||!$('modal').open||!$('openBoard'))return
 const d={ArrowLeft:-1,ArrowRight:1}[e.key];if(!d)return
 e.preventDefault();e.stopImmediatePropagation();openShow.step(d)
},true)
