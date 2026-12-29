// Raio-x de uma abertura e a opinião do motor no treino do repertório. O motor só fala depois da resposta.
const coached=new Map()
const placeOf=b=>b.fen().split(' ').slice(0,4).join(' ')
// Melhor lance e avaliação de uma posição do repertório, para quem está treinando. Cada posição é medida uma vez.
function coach(fen,ms=350){
 if(!native)return Promise.resolve(null)
 const b=new Chess(fen),key=placeOf(b)
 if(!coached.has(key))coached.set(key,consult(()=>measure(fen,ms,1)).then(d=>{const l=d.lines?.[0];if(!l||l.score==null){coached.delete(key);return null}return {best:l.pv,score:l.score}}))
 return coached.get(key)
}
// Quanto um lance custa em pontos de chance, com a resposta que o castiga.
async function priceOf(fen,u){
 const c=new Chess(fen);if(!c.move(obj(u)))return null
 const first=await coach(fen);if(!first)return null
 if(first.best[0]===u)return {cost:0,best:first.best,score:first.score,reply:[]}
 if(c.game_over())return {cost:c.in_checkmate()?0:Math.max(0,winChance(first.score)-50),best:first.best,score:0,reply:[]}
 const next=await coach(c.fen());if(!next)return null
 return {cost:Math.max(0,winChance(first.score)-winChance(-next.score)),best:first.best,score:-next.score,reply:next.best}
}
// Dito por extenso, o sinal não confunde quem joga de pretas.
const forSide=(v,side)=>scoreText(Math.abs(v)).replace('+','')+' para as '+cnl(v<0?opp(side):side)
// Depois do lance certo: o que o motor acha dele. A lista aparece no fim da linha.
function coachRight(fen,u){
 const q=quiz
 q.opinions??=[]
 const item={fen,u,ply:at};q.opinions.push(item)
 item.ready=priceOf(fen,u).then(p=>{item.p=p}).catch(()=>{})
}
// Depois de um lance fora do repertório: bom, parecido ou ruim, e por quê.
async function coachWrong(fen,u,san){
 const q=quiz,turn=q.turn=(q.turn||0)+1,p=await priceOf(fen,u).catch(()=>null)
 if(quiz!==q||q.turn!==turn||q.state!=='find'||!p)return
 const c=new Chess(fen);c.move(obj(u))
 q.text=san+' não é o lance do seu repertório'+(p.cost<3?', mas é bom: o motor dá '+forSide(p.score,q.side)+'. Procure o seu.':p.cost<8?' e é um pouco pior: '+forSide(p.score,q.side)+'. Tente de novo.':' e custa caro: '+forSide(p.score,q.side)+'. A resposta é '+sanLine(c,p.reply,3)+'. Tente de novo.')
 q.tone=p.cost<3?'':'bad';quizUI()
}
// No fim da linha, a avaliação e os lances do repertório que o motor trocaria.
async function coachEnd(){
 const q=quiz,line=q.line
 if(!native){q.more='';return quizUI()}
 q.more='<small>O motor confere a linha…</small>';quizUI()
 const list=q.opinions||[]
 await Promise.all(list.map(o=>o.ready))
 const b=new Chess();for(const u of line.lances.slice(0,at))b.move(obj(u))
 const end=b.game_over()?null:await coach(b.fen()).catch(()=>null)
 if(quiz!==q||q.line!==line||q.state!=='done')return
 const v=end?end.score*(b.turn()===q.side?1:-1):null,odd=list.filter(o=>o.p?.cost>=3).sort((x,y)=>y.p.cost-x.p.cost).slice(0,3)
 q.odd=odd
 q.more='<div class="coach">'+(v==null?'':'<p>'+(Math.abs(v)<35?'A posição fica equilibrada':v>0?'Você sai melhor':'Você sai pior')+': '+forSide(v,q.side)+'.</p>')+
  (odd.length?odd.map((o,i)=>{const x=new Chess(o.fen);return '<div><p>'+plyLabel(o.ply+1,start)+' '+local(x.move(obj(o.u)).san)+' custa '+Math.round(o.p.cost)+' pontos. O motor prefere '+sanLine(new Chess(o.fen),o.p.best,3)+'.</p><button data-swap="'+i+'">Trocar no repertório</button></div>'}).join(''):list.some(o=>o.p)?'<p>O motor aprova os seus lances desta linha.</p>':'')+
  '<button id="coachPlay">Jogar daqui contra a máquina</button></div>'
 quizUI()
}
let coachShown=''
function coachUI(){
 const box=$('quizMore'),html=quiz?.kind==='rep'&&quiz.more||''
 if(coachShown===html)return
 coachShown=html;box.innerHTML=html;box.hidden=!html
 for(const b of box.querySelectorAll('[data-swap]'))b.onclick=()=>swapMove(quiz.odd[+b.dataset.swap]).catch(e=>say(e.message))
 if($('coachPlay'))$('coachPlay').onclick=()=>playFrom(quiz.line.lances.slice(0,at),quiz.side,quiz.line.nome)
}
// Todas as linhas que passam por ali com o lance antigo mudam juntas. Dali em diante vale a continuação do motor.
async function swapMove(o){
 const cor=quiz.side,key=positionKey(new Chess(o.fen)),old=[],fresh=new Map(),name=u=>local(new Chess(o.fen).move(obj(u)).san)
 for(const l of study.linhas.filter(l=>l.cor===cor)){
  const b=new Chess()
  for(let i=0;i<l.lances.length;i++){
   if(positionKey(b)===key&&l.lances[i]===o.u){
    const list=[...l.lances.slice(0,i),...o.p.best.slice(0,7)].slice(0,40),cut=list.slice(0,lineEnd(list,cor))
    old.push(l.id);fresh.set(cut.join(' '),{cor,nome:lineName(cut),lances:cut});break
   }
   b.move(obj(l.lances[i]))
  }
 }
 if(!old.length)return
 if(!confirm('Trocar '+name(o.u)+' por '+name(o.p.best[0])+'?'+(old.length>1?' A troca vale para as '+old.length+' linhas que passam por esta posição.':'')))return
 await ask('repertorio-trocar',{tirar:old,linhas:[...fresh.values()]});await loadStudy()
 if(quiz){quiz.odd=quiz.odd.filter(x=>x!==o);quiz.more='<p class="good">'+name(o.p.best[0])+' entrou no repertório no lugar de '+name(o.u)+'.</p>';quizUI()}
}
// Leva a posição ao tabuleiro e abre a escolha de força e tempo.
function playFrom(moves,side,name){
 if(quiz)quitQuiz()
 if(view)hidePage()
 remember();setup(start,moves.map(obj),{gameName:name,flip:side==='b'})
 configureTrial()
 if($('side'+side))$('side'+side).click()
}

// --- Raio-x ---
let xray=null
async function openXray(cor,nome){
 if(busyLive())return
 let b,d
 try{b=await loadGames();if(!b)return openBases();d=await ask('raio-x',{base:b.id,cor,abertura:nome})}catch(e){return say(e.message)}
 xray=d
 const saved=study.linhas.filter(l=>l.cor===cor&&family(l.nome)===nome).length
 page('abertura','Raio-x · '+esc(nome),'<div id="task" hidden></div><div class="bad" id="baseErr" role="alert"></div><button class="back" id="xrayBack" data-i="ChevronLeft">Parecer</button>'+xrayHTML(d,saved),()=>openXray(cor,nome))
 decorate();drawTask()
 $('xrayBack').onclick=openVerdict
 if($('xrayExam'))$('xrayExam').onclick=()=>run('examinar',{base:b.id,quantas:d.total,nivel:2,filtros:{cor,abertura:nome}})
 $('xrayBuild').onclick=()=>buildRep(cor,nome)
 if($('xrayTrain'))$('xrayTrain').onclick=()=>startRep(cor,true,nome)
 for(const x of $('pageBody').querySelectorAll('[data-moment]'))x.onclick=()=>{
  const m=d.momentos[+x.dataset.moment],what=x.dataset.what
  if(what==='play')return playFrom(m.caminho,cor,nome)
  if(what==='game')return openGame({base:b.id,id:m.exemplo.id}).then(()=>go(Math.min(m.exemplo.lance,path.length-1))).catch(e=>say(e.message))
  hidePage();remember();setup(start,m.caminho.map(obj),{gameName:nome,flip:cor==='b'})
  // Com o explorador aberto, os lances de mestres e máquinas nesta posição aparecem ao lado.
  if(!cfg.explorer)$('explore').click()
 }
 // O que o motor jogaria em cada uma, calculado depois de a página aparecer.
 for(const [i,m] of d.momentos.entries()){
  const c=new Chess();for(const u of m.caminho)c.move(obj(u))
  const r=await coach(c.fen(),500).catch(()=>null),box=$('best'+i)
  if(xray!==d||!box)return
  if(r)box.innerHTML='O motor joga <b>'+sanLine(c,r.best,5)+'</b> ('+scoreText(cor==='w'?r.score:-r.score)+')'
 }
}
function xrayVerdict(d){
 if(d.avaliadas<8)return ['Ainda não dá para concluir','Só '+d.avaliadas+' de '+d.total+' partidas foram avaliadas. Com o exame das outras, o raio-x mostra onde a abertura desanda.']
 const low=d.previsto!=null&&d.pontos<=d.previsto-5
 if(d.saida!=null&&d.saida<46)return ['O problema está na abertura','No lance 10, a chance média já é de '+d.saida+'%. Vale aprender melhor as posições abaixo ou trocar um lance.']
 if(low)return ['A abertura vai bem, o problema vem depois','No lance 10, a chance média é de '+(d.saida??50)+'%, mas o resultado fica abaixo do previsto. Vale treinar o meio-jogo que nasce dela.']
 return ['Esta abertura funciona para você','No lance 10, a chance média é de '+(d.saida??50)+'%, e os pontos estão dentro do que o rating previa.']
}
// O trecho de dois lances seguidos em que a chance mais cai.
function steepest(curve){
 let worst=null
 for(let i=2;i<curve.length;i++){const fall=curve[i-2][1]-curve[i][1];if(fall>=5&&(!worst||fall>worst.fall))worst={fall,from:curve[i-2],to:curve[i]}}
 return worst
}
function xrayHTML(d,saved){
 const [title,text]=xrayVerdict(d),fall=steepest(d.curva),left=d.total-d.avaliadas
 const half=(t,p)=>'<div><b>'+(p.pontos==null?'—':p.pontos+'%')+'</b><small>'+t+(p.n?', em '+p.n+(p.n>1?' partidas':' partida'):'')+'</small></div>'
 return '<section class="panel headline"><div class="bigGrade"><b>'+(d.pontos==null?'—':d.pontos+'%')+'</b><span>dos pontos de '+cnl(d.cor)+'</span></div><div><h2>'+title+'</h2><p>'+text+'</p><small>'+count(d.total)+(d.total>1?' partidas':' partida')+', '+count(d.avaliadas)+' avaliadas.'+(d.previsto!=null?' O rating previa '+d.previsto+'% dos pontos.':'')+'</small></div>'+
   (left?'<button class="'+(d.avaliadas<d.total*.6?'primary':'secondary')+'" id="xrayExam" data-job>'+(left===1?'Examinar a que falta':'Examinar as '+left+' que faltam')+'</button>':'')+'</section>'+
  '<div class="cards two"><section class="panel"><h3>Chance de vitória, lance a lance</h3>'+curveChart(d.curva)+(fall?'<p>A maior queda é do lance '+(fall.from[0]/2+1)+' ao '+fall.to[0]/2+': de '+Math.round(fall.from[1])+'% para '+Math.round(fall.to[1])+'%.</p>':'')+'</section>'+
  '<section class="panel"><h3>O que acontece depois</h3><div class="tiles pair2">'+half('dos pontos quando sai bem da abertura',d.bem)+half('dos pontos quando sai mal',d.mal)+'</div><div class="row"><button class="primary" id="xrayBuild" data-i="BookOpen">Montar linhas até o lance 14</button>'+(saved?'<button class="secondary" id="xrayTrain" data-i="Target">Treinar esta abertura</button>':'')+'</div><p class="soft">As linhas partem das suas partidas. O motor troca o que custa caro e completa o que falta com as respostas mais comuns.</p></section></div>'+
  (d.momentos.length?'<section><h3 class="loose">Posições que mais custaram</h3><div class="moments">'+d.momentos.map((m,i)=>{
   const c=new Chess();let last='';for(const u of m.caminho){c.move(obj(u));last=u}
   const usual=m.lances.map(l=>local(new Chess(c.fen()).move(obj(l.uci)).san)+' ('+l.n+(l.n>1?' vezes':' vez')+(l.custo!=null&&m.medidos>1?', custa '+decimal(l.custo):'')+')').join(', ')
   return '<article class="panel"><button class="open" data-moment="'+i+'" data-what="board" title="Abrir no tabuleiro"><div class="mini">'+miniBoard(c,last,d.cor==='b')+'</div></button><div><b>Lance '+(Math.floor(m.caminho.length/2)+1)+' · '+(m.medidos>1?'custa '+decimal(m.custo)+' pontos, em média':'custou '+Math.round(m.custo)+' pontos')+'</b><small>'+esc(lineText(m.caminho))+'</small><p>Você jogou '+usual+'.</p><p id="best'+i+'" class="soft">&nbsp;</p><div class="row"><button class="secondary" data-moment="'+i+'" data-what="play">Jogar daqui</button>'+(m.exemplo?'<button class="secondary" data-moment="'+i+'" data-what="game">Partida contra '+esc(m.exemplo.contra)+'</button>':'')+'</div></div></article>'}).join('')+'</div></section>':'')
}
function curveChart(list){
 if(list.length<4)return '<p class="soft">Faltam partidas avaliadas.</p>'
 const last=list.at(-1)[0],x=k=>+(k*600/last).toFixed(1),lo=Math.min(35,Math.floor(Math.min(...list.map(p=>p[1]))/5)*5),hi=Math.max(65,Math.ceil(Math.max(...list.map(p=>p[1]))/5)*5),y=v=>+(130-(v-lo)*124/(hi-lo)).toFixed(1)
 return '<div class="trend"><div class="axis"><span>'+hi+'%</span><span>'+lo+'%</span></div><div class="plot"><svg viewBox="0 0 600 134" preserveAspectRatio="none" role="img" aria-label="Chance média, de '+Math.round(list[0][1])+'% a '+Math.round(list.at(-1)[1])+'%"><path class="rule" d="M0 '+y(50)+'h600"/><path class="curve" d="M'+list.map(p=>x(p[0])+' '+y(p[1])).join('L')+'"/></svg>'+
  list.map((p,i)=>'<span class="probe" style="left:'+(p[0]-(i?1:0))*100/last+'%;width:'+(i&&i<list.length-1?2:1)*100/last+'%" title="Depois do lance '+p[0]/2+': '+Math.round(p[1])+'%, em '+p[2]+' partidas"></span>').join('')+'</div></div><p class="soft ends"><span>Começo</span><span>Lance '+last/2+'</span></p>'
}
