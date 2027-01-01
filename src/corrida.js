// Corrida: táticas cada vez mais difíceis contra o relógio. Três erros encerram.
const raceNames={3:'3 minutos',5:'5 minutos',0:'Sem relógio'}
let raceTimer=null
async function startRace(minutes=3){
 let d
 try{d=await ask('corrida')}catch(e){return say(e.message)}
 if(!d.taticas.length)return say('Não há exercícios para a corrida.')
 beginQuiz({kind:'race',minutes,queue:d.taticas,k:0,errors:0,streak:0,longest:0,top:0,since:null,failed:[],log:[],item:d.taticas[0]})
 clearInterval(raceTimer);raceTimer=setInterval(raceTick,200);showRace()
}
const raceLeft=()=>Math.max(0,quiz.minutes*60000-(quiz.since?performance.now()-quiz.since:0))
function raceTick(){
 if(quiz?.kind!=='race')return clearInterval(raceTimer)
 if(quiz.minutes&&quiz.since&&!raceLeft())return raceOver()
 raceClock()
}
function raceClock(){
 const s=Math.ceil(raceLeft()/1000),text=quiz.minutes?Math.floor(s/60)+':'+String(s%60).padStart(2,'0'):raceNames[0]
 if($('raceClock').textContent!==text)$('raceClock').textContent=text
 $('raceClock').className=quiz.minutes&&s<=15?'bad':''
}
function showRace(){
 const q=quiz,item=q.item=q.queue[q.k],side=opp(item.fen.split(' ')[1])
 base=item.fen;path=[node()];path[0].headers={}
 Object.assign(q,{side,state:'wait'});flip=side==='b';go(0)
 later(q.k?220:700,()=>{quizPlay(item.lances[0]);q.since??=performance.now();q.state='find';render()})
}
function raceMove(made){
 const q=quiz,u=coord(made),b=new Chess(g.fen());b.move(obj(u))
 if(u!==q.item.lances[at]&&!b.in_checkmate()){
  rejectTry();q.state='wait';q.errors++;q.streak=0;q.log.push(false);q.failed.push(q.item)
  // O que escapou volta no treino comum, em outro dia. A nota da pessoa não muda numa corrida.
  ask('tatica-feita',{id:q.item.id,certo:false,cartao:graded(null,false),corrida:true}).catch(()=>{})
  quizUI();return later(480,raceNext)
 }
 quizPlay(u)
 if(!b.in_checkmate()&&at<q.item.lances.length){q.state='wait';return later(170,()=>{quizPlay(q.item.lances[at]);q.state='find';render()})}
 q.state='wait';q.right++;q.streak++;q.longest=Math.max(q.longest,q.streak);q.top=Math.max(q.top,q.item.nota);q.log.push(true)
 quizUI();later(130,raceNext)
}
function raceNext(){
 if(quiz.errors>=3||quiz.k===quiz.queue.length-1)return raceOver()
 quiz.k++;showRace()
}
function raceUI(){
 const q=quiz?.kind==='race'?quiz:null
 $('raceBar').hidden=!q
 if(!q)return
 $('raceScore').textContent=q.right
 $('raceSide').textContent=cn(q.side)+' jogam · nota '+q.item.nota
 $('raceLives').innerHTML=[0,1,2].map(i=>'<i class="'+(i<q.errors?'gone':'')+'">'+icon('X')+'</i>').join('');$('raceLives').setAttribute('aria-label',q.errors+' de 3 erros')
 $('raceLog').innerHTML=q.log.slice(-40).map(ok=>'<i class="'+(ok?'ok':'no')+'"></i>').join('')
 raceClock()
}
async function raceOver(){
 const q=quiz;if(q?.kind!=='race'||q.over)return
 q.over=true;q.state='wait';clearInterval(raceTimer);clearTimeout(q.timer)
 let r={recorde:0,novo:false,ultimas:[]}
 if(q.log.length)try{r=await ask('corrida-fim',{modo:q.minutes,certas:q.right,erros:q.errors,maior:q.top,seguidas:q.longest})}catch(e){say(e.message)}
 if(quiz!==q)return
 q.seen=0;quitQuiz();sound('end')
 const top=Math.max(1,...r.ultimas.map(x=>x.certas))
 modal('Corrida · '+raceNames[q.minutes],'<div class="raceEnd"><div class="bigScore"><b>'+q.right+'</b><span>'+(q.right===1?'resolvida':'resolvidas')+'</span></div><div><h3>'+(r.novo&&q.right?r.recorde?'Novo recorde! O anterior era '+r.recorde+'.':'Seu primeiro recorde.':'Seu recorde é '+r.recorde+'.')+'</h3><p>'+(q.top?'A mais difícil tinha nota '+q.top+'. ':'')+(q.longest>1?q.longest+' seguidas sem errar.':'')+'</p>'+
  (r.ultimas.length>1?'<div class="runs" role="img" aria-label="Últimas corridas: '+r.ultimas.map(x=>x.certas).join(', ')+'">'+r.ultimas.map((x,i)=>'<span title="'+x.quando.slice(0,10).split('-').reverse().join('/')+': '+x.certas+'"><b>'+x.certas+'</b><i style="height:'+Math.max(4,x.certas*52/top)+'px"'+(i===r.ultimas.length-1?' class="last"':'')+'></i></span>').join('')+'</div>':'')+'</div></div>'+
  (q.failed.length?'<h3>As que escaparam</h3><div class="shelf small">'+q.failed.map((t,i)=>{const b=new Chess(t.fen);b.move(obj(t.lances[0]));const flipped=b.turn()==='b',m=b.move(obj(t.lances[1]));b.undo();return '<article><button class="open" data-miss="'+i+'"><div class="mini">'+miniBoard(b,t.lances[0],flipped)+'</div><b>'+local(m.san)+'</b><small>Nota '+t.nota+' · ver na análise</small></button></article>'}).join('')+'</div><small>Elas voltam em “Tática para rever”, em outro dia.</small>':'')+
  '<div class="pairButtons"><button class="primary" id="raceAgain" data-i="RefreshCw">Correr de novo</button><button class="secondary" id="raceDone">Voltar ao treino</button></div>')
 $('raceAgain').onclick=()=>{closeModal();startRace(q.minutes)}
 $('raceDone').onclick=()=>{closeModal();train()}
 for(const b of $('dialogBody').querySelectorAll('[data-miss]'))b.onclick=()=>{
  const t=q.failed[+b.dataset.miss];closeModal()
  const x=new Chess(t.fen),moves=t.lances.map(u=>x.move(obj(u)).san)
  setup(t.fen,moves,{gameName:'Tática · '+t.id,flip:t.fen.split(' ')[1]==='w'});go(1)
 }
}
$('raceStop').onclick=()=>raceOver()
function drawRace(){
 const box=$('race');if(!box)return
 const best=m=>activity?.corridas.find(c=>c.modo===m)?.certas
 box.innerHTML='<h2>'+icon('Timer')+'Corrida</h2>'+(!tactics?.prontas?'<p>Táticas cada vez mais difíceis contra o relógio. Baixe os exercícios de tática para liberar.</p>':
  '<p>Resolva o máximo que puder. As táticas vão ficando mais difíceis, e três erros encerram.</p><div class="races">'+[3,5,0].map(m=>'<button class="'+(m===3?'primary':'secondary')+'" data-race="'+m+'"><b>'+raceNames[m]+'</b><small>'+(best(m)?'Recorde '+best(m):'Sem recorde')+'</small></button>').join('')+'</div>')
 for(const b of box.querySelectorAll('[data-race]'))b.onclick=()=>startRace(+b.dataset.race)
}
// --- Coordenadas: achar a casa pelo nome em 30 segundos ---
let coordRun=null
function openCoords(side=cfg.coordSide||0){
 modal('Coordenadas','<div class="coords"><div class="mini" id="coordBoard"></div><div>'+options('coordSide','Você olha o tabuleiro',['De brancas','De pretas'],side)+'<div class="coordAsk" id="coordAsk" role="status"><b>—</b><span></span></div><p id="coordText">Clique na casa pedida. São 30 segundos.</p><button class="primary" id="coordGo" data-i="Play">Começar</button><p class="soft" id="coordBest"></p></div></div>')
 const best=()=>{const r=cfg.coordBest||{},s=+$('coordSide').value?'b':'w';$('coordBest').textContent=r[s]?'Seu recorde '+(s==='w'?'de brancas':'de pretas')+': '+r[s]+'.':''}
 const board=()=>{let h='';const turned=!!+$('coordSide').value;for(let i=0;i<64;i++){const k=turned?63-i:i;h+='<button type="button" tabindex="-1" class="sq '+(((k>>3)+k)%2?'dark':'')+'" data-c="'+'abcdefgh'[k%8]+(8-(k>>3))+'"></button>'}$('coordBoard').innerHTML=h}
 const stop=()=>{clearInterval(coordRun?.timer);coordRun=null}
 const pick=not=>{let s;do s='abcdefgh'[Math.floor(Math.random()*8)]+(1+Math.floor(Math.random()*8));while(s===not);return s}
 const ask2=()=>{$('coordAsk').innerHTML='<b>'+coordRun.want+'</b><span>'+coordRun.next+'</span>'}
 $('coordSide').onchange=()=>{stop();cfg.coordSide=+$('coordSide').value;put('cfg',cfg);board();best();$('coordGo').hidden=false}
 $('coordGo').onclick=()=>{
  const want=pick();coordRun={want,next:pick(want),right:0,wrong:0,end:performance.now()+30000};$('coordGo').hidden=true;ask2()
  coordRun.timer=setInterval(()=>{
   if(!$('coordText'))return stop()
   const left=coordRun.end-performance.now()
   if(left>0)return void($('coordText').textContent=Math.ceil(left/1000)+' s · '+coordRun.right+(coordRun.right===1?' certa':' certas'))
   const {right,wrong}=coordRun,s=+$('coordSide').value?'b':'w',old=cfg.coordBest?.[s]||0
   stop();$('coordAsk').innerHTML='<b>'+right+'</b>';$('coordText').textContent=(right===1?'casa certa':'casas certas')+(wrong?', '+wrong+(wrong===1?' erro':' erros'):', sem erros')+'.'+(right>old?old?' Novo recorde!':' Seu primeiro recorde.':'')
   if(right>old){cfg.coordBest={...cfg.coordBest,[s]:right};put('cfg',cfg)}
   best();$('coordGo').hidden=false;$('coordGo').textContent='De novo'
   if(right)did('coordenadas',1,1)
  },100)
 }
 $('coordBoard').onpointerdown=e=>{
  const cell=e.target.closest('[data-c]');if(!coordRun||!cell)return
  const ok=cell.dataset.c===coordRun.want
  cell.classList.remove('hit','miss');void cell.clientWidth;cell.classList.add(ok?'hit':'miss');setTimeout(()=>cell.classList.remove('hit','miss'),260)
  if(!ok){coordRun.wrong++;return}
  coordRun.right++;coordRun.want=coordRun.next;coordRun.next=pick(coordRun.want);ask2()
 }
 $('modal').addEventListener('close',stop,{once:true})
 board();best()
}
// --- Constância: o que foi feito em cada dia ---
let activity=null
const deeds={tatica:['tática','táticas'],corrida:['tática na corrida','táticas na corrida'],repertorio:['posição do repertório','posições do repertório'],erros:['erro seu revisto','erros seus revistos'],final:['final jogado','finais jogados'],partida:['partida contra a máquina','partidas contra a máquina'],analise:['partida analisada','partidas analisadas'],encontro:['posição do dia','posições do dia'],coordenadas:['treino de coordenadas','treinos de coordenadas']}
const did=(tipo,n=1,certos=0)=>{if(dados)ask('feito',{tipo,n,certos}).catch(()=>{})}
async function loadActivity(){activity=await ask('dias')}
function drawActivity(){
 const box=$('activity');if(!box||!activity)return
 const a=activity,today=new Date(a.hoje+'T12:00'),weeks=26,key=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')
 const first=new Date(today);first.setDate(first.getDate()-(first.getDay()+6)%7-(weeks-1)*7)
 let cells='',months='',month=-1,week=0
 for(let w=0;w<weeks;w++)for(let k=0;k<7;k++){
  const d=new Date(first);d.setDate(d.getDate()+w*7+k)
  if(d>today)continue
  if(!k&&d.getMonth()!==month){month=d.getMonth();if(w<weeks-1&&(w||d.getDate()<15))months+='<span style="grid-column:'+(w+1)+'">'+d.toLocaleDateString(lingua,{month:'short'}).replace('.','')+'</span>'}
  const day=a.dias[key(d)]||{},n=Object.values(day).reduce((s,[x])=>s+x,0)
  if(w===weeks-1)week+=n
  cells+='<i class="l'+(n?n<5?1:n<15?2:n<30?3:4:0)+'" style="grid-area:'+(k+1)+'/'+(w+1)+'" title="'+d.toLocaleDateString(lingua)+': '+(n?Object.entries(day).map(([t,[x]])=>x+' '+(deeds[t]||[t,t])[+(x>1)]).join(', '):'nada')+'"></i>'
 }
 box.innerHTML='<div class="streak'+(a.seguidos?'':' none')+'"><b>'+a.seguidos+'</b><span>'+(a.seguidos===1?'dia seguido':'dias seguidos')+'</span><small>'+(!a.maior?'Qualquer treino, partida ou análise já conta. ':a.maior>1?'Seu recorde é de '+a.maior+' dias. ':'')+(week?week+(week>1?' atividades':' atividade')+' nesta semana.':'Nada ainda nesta semana.')+'</small></div><div class="heat" style="--weeks:'+weeks+'"><div class="months">'+months+'</div><div class="days">'+cells+'</div><p class="soft">Menos <i class="l0"></i><i class="l1"></i><i class="l2"></i><i class="l3"></i><i class="l4"></i> Mais</p></div>'
}
